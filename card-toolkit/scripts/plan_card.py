#!/usr/bin/env python3
"""资料驱动的本地制卡生产计划；只派任务包，不调用模型、不联网。

CLI: prepare --root ROOT --intake JSON; next --root ROOT --limit 1|2;
update --root ROOT --task ID --state writing|review|repair|passed [--review JSON];
status --root ROOT; reconcile --root ROOT.

相对 source.path 按 intake 文件目录解析。条目数、具体事实与场景由读过素材的
助手明确提供；本工具不做语义提取。所有条目始终交付到 src/entries/<ID>.json，
chunks 是同一条目的续写建议而不是拆卡文件。next 原子认领最多两项，写作中断
保持 writing；显式 update writing 可人工恢复，update repair 可退回返修队列。
"""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import importlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile

PLAN_FILE = "production_plan.json"
SCHEMA_VERSION = 1
SAFE_ID = re.compile(r"^[\w-]{1,128}$", re.UNICODE)
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufa6d\ufa70-\ufad9]")
STATES = {"pending", "writing", "review", "repair", "passed"}


class PlanError(ValueError):
    """输入、状态或门禁不满足契约。"""


def now():
    return datetime.now(timezone.utc).isoformat()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def object_hash(value):
    return sha256(canonical(value).encode("utf-8")).hexdigest()


def file_hash(path):
    h = sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise PlanError(f"JSON 无法读取 {path}: {exc}") from exc


def safe_path(root, relative):
    """目录/文件均不能经符号链接逃逸工程。"""
    root = Path(root).resolve()
    result = root / relative
    if not result.resolve().is_relative_to(root):
        raise PlanError(f"路径跨出工程: {relative}")
    return result


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                prefix=".production-", delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(value, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


@contextmanager
def project_lock(root):
    root = Path(root).resolve()
    if not root.is_dir():
        raise PlanError("--root 必须是已 init 的工程目录")
    path = safe_path(root, ".production_plan.lock")
    owner = {"pid": os.getpid(), "created_at": now()}
    try:
        handle = path.open("x", encoding="utf-8")
    except FileExistsError:
        # proot / 手机存储不实现 flock；使用与 validator 相同的 O_EXCL 文件锁。
        # 仅回收已退出进程留下的锁，活进程或未知锁绝不强抢。
        try:
            previous = load_json(path)
            pid = integer(previous.get("pid"), "lock.pid")
            os.kill(pid, 0)
        except ProcessLookupError:
            if load_json(path) != previous:
                raise PlanError("工程锁已改变，请稍后重试")
            path.unlink()
            try:
                handle = path.open("x", encoding="utf-8")
            except FileExistsError as exc:
                raise PlanError("工程生产计划正在被其它进程操作") from exc
        except (PlanError, PermissionError) as exc:
            raise PlanError("工程生产计划锁未知/仍在使用；确认退出后人工清理 .production_plan.lock") from exc
        else:
            raise PlanError("工程生产计划正在被其它进程操作")
    with handle:
        json.dump(owner, handle)
        handle.flush()
        try:
            yield root
        finally:
            if path.exists() and load_json(path) == owner:
                path.unlink()


def nonempty(value, field):
    if not isinstance(value, str) or not value.strip():
        raise PlanError(f"{field} 必须是非空字符串")
    return value.strip()


def identifier(value, field):
    if not isinstance(value, str) or not SAFE_ID.fullmatch(value):
        raise PlanError(f"{field} 只允许字母、数字、汉字、下划线、连字符，最长128字符")
    return value


def integer(value, field, minimum=1):
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise PlanError(f"{field} 必须是 >= {minimum} 的整数")
    return value


def positive_decimal(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PlanError(f"{field} 必须为有限正数")
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise PlanError(f"{field} 必须为有限正数") from exc
    if not number.is_finite() or number <= 0:
        raise PlanError(f"{field} 必须为有限正数")
    return number


def inspect_source(path):
    """流式哈希/UTF-8 校验及段落索引，不把整本资料读进内存。

    chunk 只存行号与字节偏移；标题、空行、200行或16KiB处简单分片。
    物理行按 LF/CRLF 计数，保留原始行号；引用时仅 seek 相关索引片。
    """
    path = Path(path)
    digest = sha256()
    chunks = []
    offset = 0
    start_line, start_byte, chars = 1, 0, 0
    line_no = 0
    with path.open("rb") as handle:
        for line_no, raw in enumerate(handle, 1):
            digest.update(raw)
            try:
                text = raw.decode("utf-8-sig" if line_no == 1 else "utf-8")
            except UnicodeDecodeError as exc:
                raise PlanError(f"来源必须是 UTF-8: {path}:{line_no}") from exc
            heading = bool(re.match(r"\s*(?:#{1,6}\s+|【[^】]+】)", text))
            if heading and line_no > start_line:
                chunks.append({"start_line": start_line, "end_line": line_no - 1,
                               "start_byte": start_byte, "end_byte": offset})
                start_line, start_byte, chars = line_no, offset, 0
            offset += len(raw)
            chars += len(text)
            if not text.strip() or line_no - start_line + 1 >= 200 or chars >= 16384:
                chunks.append({"start_line": start_line, "end_line": line_no,
                               "start_byte": start_byte, "end_byte": offset})
                start_line, start_byte, chars = line_no + 1, offset, 0
    if line_no >= start_line:
        chunks.append({"start_line": start_line, "end_line": line_no,
                       "start_byte": start_byte, "end_byte": offset})
    if not line_no:
        raise PlanError(f"来源为空: {path}")
    return {"sha256": digest.hexdigest(), "line_count": line_no,
            "size_bytes": offset, "chunks": chunks}


def excerpt_lines(path, index, start, end):
    lines = []
    with Path(path).open("rb") as handle:
        for chunk in index["chunks"]:
            if chunk["end_line"] < start or chunk["start_line"] > end:
                continue
            handle.seek(chunk["start_byte"])
            for number in range(chunk["start_line"], min(end, chunk["end_line"]) + 1):
                raw = handle.readline()
                if number >= start:
                    text = raw.decode("utf-8-sig" if number == 1 else "utf-8")
                    lines.append({"line": number, "text": text.rstrip("\r\n")})
    if len(lines) != end - start + 1 or not any(row["text"].strip() for row in lines):
        raise PlanError("来源引用为空或行号与索引不一致")
    return lines


def copy_source_readonly(source, destination, expected_hash):
    """同名不同内容拒绝；只创建快照，不覆盖任何已存在的 source。"""
    destination = Path(destination)
    if destination.exists():
        if file_hash(destination) != expected_hash:
            raise PlanError(f"已有同名素材内容不同，拒绝覆盖: {destination.name}")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile("wb", dir=destination.parent,
                                prefix=".source-", delete=False) as handle:
            temporary = Path(handle.name)
            with Path(source).open("rb") as original:
                shutil.copyfileobj(original, handle, length=1024 * 1024)
            handle.flush()
            os.fsync(handle.fileno())
        if file_hash(temporary) != expected_hash:
            raise PlanError("准备期间外部素材发生变化，请重新 prepare")
        # 全部 planner 进程持有同一个工程锁；快照只从完整临时文件原子发布。
        if destination.exists():
            if file_hash(destination) != expected_hash:
                raise PlanError(f"已有同名素材内容不同，拒绝覆盖: {destination.name}")
            return
        temporary.chmod(0o444)
        os.replace(temporary, destination)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def allocate_targets(entries, total):
    floor_sum = sum(e["floor_chars"] for e in entries)
    fixed = [e for e in entries if e.get("explicit_target_chars") is not None]
    free = [e for e in entries if e.get("explicit_target_chars") is None]
    reserved = sum(e["explicit_target_chars"] for e in fixed) + sum(e["floor_chars"] for e in free)
    if reserved > total:
        raise PlanError(f"总字数 {total} 不足：类别/条目底线合计 {floor_sum}，含显式目标需 {reserved}；不压人物")
    for entry in fixed:
        entry["target_chars"] = entry["explicit_target_chars"]
    if not free:
        if reserved != total:
            raise PlanError("全部显式 target_chars 之和不足/不等于 target_total_chars")
        return
    extra = total - reserved
    weight_sum = sum(Decimal(str(e["weight"])) for e in free)
    fractions = []
    for order, entry in enumerate(free):
        share = Decimal(extra) * Decimal(str(entry["weight"])) / weight_sum
        whole = int(share)
        entry["target_chars"] = entry["floor_chars"] + whole
        fractions.append((share - whole, -order, entry))
    remaining = total - sum(e["target_chars"] for e in entries)
    for _, _, entry in sorted(fractions, key=lambda x: (x[0], x[1]), reverse=True)[:remaining]:
        entry["target_chars"] += 1
    if any(e["target_chars"] < 1 for e in entries):
        raise PlanError("每条目标必须为正；请提高预算或设 min_chars")
    if sum(e["target_chars"] for e in entries) != total:
        raise PlanError("目标分配未精确闭合")


def chunk_suggestions(total, preferred):
    low, high = math.ceil(total / 2500), total // 1500
    if low <= high:
        count = min(high, max(low, round(total / preferred)))
    else:
        count = max(1, math.ceil(total / preferred))
    base, extra = divmod(total, count)
    return [{"index": n + 1, "target_chars": base + (n < extra),
             "suggested_range": [1500, 2500],
             "short_chunk": base + (n < extra) < 1500,
             "instruction": "续写同一完整条目；最终合并到 entry_path，不建立分人物子卡"}
            for n in range(count)]


def merge_dependencies(entries):
    ids = {e["id"] for e in entries}
    representatives = {}
    for entry in entries:
        key = (entry["category"], entry["template_id"])
        if entry["representative"]:
            representatives.setdefault(key, []).append(entry["id"])
    for entry in entries:
        deps = list(entry["dependencies"])
        if any(dep not in ids or dep == entry["id"] for dep in deps):
            raise PlanError(f"{entry['id']}: 依赖不存在或自依赖")
        if not entry["representative"]:
            samples = representatives.get((entry["category"], entry["template_id"]), [])
            if not samples:
                raise PlanError(f"{entry['id']}: 同 category/template_id 缺少 representative 样条")
            deps.extend(samples)
        entry["dependencies"] = list(dict.fromkeys(deps))
    by_id = {e["id"]: e for e in entries}
    visiting, visited = set(), set()

    def visit(task_id):
        if task_id in visiting:
            raise PlanError(f"任务依赖存在循环: {task_id}")
        if task_id in visited:
            return
        visiting.add(task_id)
        for dependency in by_id[task_id]["dependencies"]:
            visit(dependency)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in by_id:
        visit(task_id)


def normalize_intake(root, intake_path, standard):
    intake_path = Path(intake_path).resolve()
    data = load_json(intake_path)
    if not isinstance(data, dict):
        raise PlanError("intake 必须是对象")
    name = nonempty(data.get("card_name"), "card_name")
    preset = nonempty(data.get("preset"), "preset")
    if preset not in {"standard", "compact"}:
        raise PlanError("preset 仅支持 standard/compact")
    if standard.get("card_name") != name or standard.get("preset") != preset:
        raise PlanError("intake card_name/preset 须与已 init 工程一致")
    total = integer(data.get("target_total_chars"), "target_total_chars")
    tolerance = data.get("tolerance_ratio", 0.05)
    if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float)) or not math.isfinite(tolerance) or not 0 <= tolerance < 1:
        raise PlanError("tolerance_ratio 必须在 [0,1) 内")
    chunk = integer(data.get("chunk_chars", 2000), "chunk_chars")
    if not 1500 <= chunk <= 2500:
        raise PlanError("chunk_chars 应在1500-2500之间")
    supplied_sources = data.get("sources")
    supplied_entries = data.get("entries")
    if not isinstance(supplied_sources, list) or not supplied_sources:
        raise PlanError("sources 必须是非空数组；没有素材不能写作")
    if not isinstance(supplied_entries, list) or not supplied_entries:
        raise PlanError("entries 必须是非空数组，由助手明确规划条目数")
    sources, basenames = {}, {}
    for source in supplied_sources:
        if not isinstance(source, dict):
            raise PlanError("source 必须是对象")
        source_id = identifier(source.get("id"), "source.id")
        if source_id in sources:
            raise PlanError(f"source.id 重复: {source_id}")
        path = Path(nonempty(source.get("path"), "source.path")).expanduser()
        if not path.is_absolute():
            path = intake_path.parent / path
        path = path.resolve()
        if not path.is_file():
            raise PlanError(f"来源不存在: {path}")
        snapshot = safe_path(root, Path("sources") / path.name)
        meta = inspect_source(path)
        if path.name in basenames and basenames[path.name] != meta["sha256"]:
            raise PlanError(f"素材同名不同内容: {path.name}")
        basenames[path.name] = meta["sha256"]
        if snapshot.exists() and file_hash(snapshot) != meta["sha256"]:
            raise PlanError(f"已有同名素材内容不同，拒绝覆盖: {path.name}")
        sources[source_id] = {"id": source_id, "original_path": str(path),
                              "snapshot_path": str(Path("sources") / path.name), **meta}
    entries, ids = [], set()
    recipes = load_json(Path(__file__).resolve().parent.parent / "templates/entry_recipes.json")["recipes"]
    targets = standard.get("targets") or {}
    for source_entry in supplied_entries:
        if not isinstance(source_entry, dict):
            raise PlanError("entry 必须是对象")
        task_id = identifier(source_entry.get("id"), "entry.id")
        if task_id in ids:
            raise PlanError(f"entry.id 重复: {task_id}")
        ids.add(task_id)
        category = nonempty(source_entry.get("category"), "entry.category")
        template_id = nonempty(source_entry.get("template_id"), "entry.template_id")
        if template_id not in recipes:
            raise PlanError(f"未注册内容模板ID: {template_id}；先在templates/entry_recipes.json登记")
        if category not in targets:
            raise PlanError(f"类别没有 card_standard.targets 底线: {category}")
        floor = integer(targets[category].get("min_chars", 0) or 0, "类别min_chars", 0)
        if source_entry.get("min_chars") is not None:
            floor = max(floor, integer(source_entry["min_chars"], "entry.min_chars", 0))
        explicit = source_entry.get("target_chars")
        if explicit is not None:
            explicit = integer(explicit, "entry.target_chars")
            if explicit < floor:
                raise PlanError(f"{task_id}: 显式目标 {explicit} 低于有效字数底线 {floor}")
        facts = source_entry.get("must_facts")
        if not isinstance(facts, list) or not facts:
            raise PlanError(f"{task_id}: must_facts 须列出具体事实")
        facts = [nonempty(fact, "must_facts[]") for fact in facts]
        references = source_entry.get("source_refs")
        if not isinstance(references, list) or not references:
            raise PlanError(f"{task_id}: 无素材 source_refs 不派写作")
        refs = []
        for reference in references:
            if not isinstance(reference, dict) or reference.get("source_id") not in sources:
                raise PlanError(f"{task_id}: source_ref 未登记来源")
            start = integer(reference.get("start_line"), "start_line")
            end = integer(reference.get("end_line"), "end_line")
            meta = sources[reference["source_id"]]
            if end < start or end > meta["line_count"]:
                raise PlanError(f"{task_id}: source_ref 行号范围非法")
            refs.append({"source_id": meta["id"], "start_line": start, "end_line": end,
                         "file": meta["snapshot_path"], "sha256": meta["sha256"],
                         "lines": excerpt_lines(meta["original_path"], meta, start, end)})
        dependencies = source_entry.get("dependencies", [])
        if not isinstance(dependencies, list):
            raise PlanError("dependencies 须为ID数组")
        dependencies = [identifier(d, "dependency") for d in dependencies]
        sample = source_entry.get("representative", False)
        if not isinstance(sample, bool):
            raise PlanError("representative 须为 boolean")
        weight = source_entry.get("weight", 1)
        positive_decimal(weight, "entry.weight")
        entries.append({"id": task_id, "comment": nonempty(source_entry.get("comment"), "entry.comment"),
                        "category": category, "template_id": template_id,
                         "recipe": recipes[template_id],
                        "scenario": nonempty(source_entry.get("scenario"), "entry.scenario"),
                        "must_facts": facts, "source_refs": refs, "dependencies": dependencies,
                        "weight": weight, "floor_chars": floor, "explicit_target_chars": explicit,
                        "representative": sample, "entry_path": f"src/entries/{task_id}.json"})
    merge_dependencies(entries)
    allocate_targets(entries, total)
    for entry in entries:
        entry["chunks"] = chunk_suggestions(entry["target_chars"], chunk)
    return {"card_name": name, "preset": preset, "target_total_chars": total,
            "tolerance_ratio": tolerance, "chunk_chars": chunk,
            "sources": sources, "entries": entries}


def task_package(plan, task):
    return {"schema_version": SCHEMA_VERSION, "card_name": plan["card_name"],
            "preset": plan["preset"], **task,
            "delivery": {"entry_path": task["entry_path"], "template_id": task["template_id"],
                         "review_path": f"production_reviews/{task['id']}.json",
                         "review_required": {"task_id": task["id"], "verdict": "pass", "source_checked": True,
                                             "playable_sentences": "正文中真实存在、互不相同的三句完整可演句"},
                         "note": "按 must_facts 与逐行摘录写作；模板骨架查 entry_recipes；不凭空补事实"}}


def save_plan(root, plan):
    plan["updated_at"] = now()
    for task in plan["tasks"]:
        atomic_json(safe_path(root, f"production_tasks/{task['id']}.json"), task_package(plan, task))
    coverage = {"schema_version": SCHEMA_VERSION, "planning_basis": "助手显式素材计划，非自动语义提取",
                "target_total_chars": plan["target_total_chars"],
                "entries": [{"id": t["id"], "state": t["state"], "target_chars": t["target_chars"],
                             "must_facts": t["must_facts"], "source_refs": [
                                 {k: r[k] for k in ("source_id", "file", "start_line", "end_line", "sha256")}
                                 for r in t["source_refs"]]} for t in plan["tasks"]]}
    atomic_json(safe_path(root, "coverage.json"), coverage)
    # plan 为权威提交记录；task 包与 coverage 可在下一次 save 重建。
    atomic_json(safe_path(root, PLAN_FILE), plan)


def read_plan(root):
    plan = load_json(safe_path(root, PLAN_FILE))
    if plan.get("schema_version") != SCHEMA_VERSION:
        raise PlanError("生产计划版本不匹配")
    return plan


def prepare(root, intake):
    with project_lock(root) as root:
        standard_path = safe_path(root, "card_standard.json")
        for required in (standard_path, safe_path(root, "src/facts_ledger.json")):
            if not required.is_file():
                raise PlanError("工程未 init：缺少 card_standard/facts_ledger")
        if not safe_path(root, "src/entries").is_dir():
            raise PlanError("工程未 init：缺少 src/entries")
        standard = load_json(standard_path)
        normalized = normalize_intake(root, intake, standard)
        intake_hash = object_hash(normalized)
        path = safe_path(root, PLAN_FILE)
        if path.exists():
            existing = read_plan(root)
            if existing.get("intake_sha256") != intake_hash:
                raise PlanError("已有生产计划，prepare 拒绝重置；相同输入才能幂等保留进度")
            return {"result": "existing", "preserved_progress": True,
                    "tasks": len(existing["tasks"]), "intake_sha256": intake_hash}
        # 全部验证完才创建只读来源快照。
        for source in normalized["sources"].values():
            copy_source_readonly(source["original_path"], safe_path(root, source["snapshot_path"]), source["sha256"])
        budgets = standard.setdefault("budgets", {})
        budgets["total_raw_target_chars"] = normalized["target_total_chars"]
        budgets["total_raw_tolerance_ratio"] = normalized["tolerance_ratio"]
        atomic_json(standard_path, standard)
        plan = {"schema_version": SCHEMA_VERSION, "created_at": now(), "intake_sha256": intake_hash,
                "planning_basis": "fixed entries from explicit assistant intake, no semantic extraction",
                **{k: v for k, v in normalized.items() if k != "entries"},
                "tasks": [{**e, "state": "pending", "proof": None, "history": []} for e in normalized["entries"]]}
        save_plan(root, plan)
        return {"result": "prepared", "tasks": len(plan["tasks"]), "target_total_chars": plan["target_total_chars"],
                "target_sum": sum(t["target_chars"] for t in plan["tasks"]), "plan": PLAN_FILE}


def validator_module():
    return importlib.import_module("validate_wangchuan_entry")


def han_chars(content):
    # shared 模块由同事提供；旧安装缺模块时使用完全相同 Unicode 汉字范围。
    try:
        from content_metrics import han_count
    except ModuleNotFoundError as exc:
        if exc.name != "content_metrics":
            raise
        return len(HAN.findall(content or ""))
    return han_count(content or "")


def checked_sources(root, plan, task, cache=None):
    cache = {} if cache is None else cache
    result = {}
    for ref in task["source_refs"]:
        source_id = ref["source_id"]
        meta = plan["sources"][source_id]
        path = safe_path(root, meta["snapshot_path"])
        if source_id not in cache:
            cache[source_id] = file_hash(path)
        if cache[source_id] != meta["sha256"] or cache[source_id] != ref["sha256"]:
            raise PlanError(f"来源快照 hash 变化: {source_id}")
        result[source_id] = cache[source_id]
    return result


def dependencies_passed(plan, task):
    by_id = {t["id"]: t for t in plan["tasks"]}
    return all(by_id[task_id]["state"] == "passed" for task_id in task["dependencies"])


def mark_repair(plan, ids, reason):
    affected = set(ids)
    while True:
        downstream = {t["id"] for t in plan["tasks"] if any(d in affected for d in t["dependencies"])}
        if downstream <= affected:
            break
        affected.update(downstream)
    for task in plan["tasks"]:
        if task["id"] not in affected:
            continue
        task["state"] = "repair"
        task["proof"] = None
        task["repair_reason"] = reason
        task["history"].append({"at": now(), "state": "repair", "reason": reason})
    return sorted(affected)


def reconcile_locked(root, plan):
    stale, reasons, source_cache = [], {}, {}
    ledger = load_json(safe_path(root, "src/facts_ledger.json"))
    for task in plan["tasks"]:
        if task["state"] != "passed":
            continue
        try:
            proof = task.get("proof") or {}
            path = safe_path(root, task["entry_path"])
            entry = load_json(path)
            fingerprint = validator_module().entry_fingerprint(entry)
            if fingerprint != proof.get("entry_fingerprint") or file_hash(path) != proof.get("entry_sha256"):
                raise PlanError("正文/键/placement 或条目文件变更")
            if (ledger.get("approved_entries") or {}).get(entry.get("comment") or entry.get("name")) != fingerprint:
                raise PlanError("facts_ledger 已批准指纹缺失或过期")
            review_path = safe_path(root, proof.get("review_path", "production_reviews/missing.json"))
            if file_hash(review_path) != proof.get("review_sha256"):
                raise PlanError("评审文件变更")
            source_hashes = checked_sources(root, plan, task, source_cache)
            if source_hashes != proof.get("source_hashes"):
                raise PlanError("来源证明 hash 不匹配")
        except (PlanError, OSError, KeyError, TypeError) as exc:
            stale.append(task["id"])
            reasons[task["id"]] = str(exc)
    affected = []
    if stale:
        affected = mark_repair(plan, stale, "过期证明：" + "; ".join(f"{i}: {reasons[i]}" for i in stale))
        save_plan(root, plan)
    return {"stale": stale, "repair": affected, "reasons": reasons,
            "interrupted_writing": [t["id"] for t in plan["tasks"] if t["state"] == "writing"],
            "restart": "writing 不会自动再派；人工 update --task ID --state writing 恢复，或 --state repair 退回"}


def reconcile(root):
    with project_lock(root) as root:
        return reconcile_locked(root, read_plan(root))


def next_tasks(root, limit=1):
    if isinstance(limit, bool) or limit not in (1, 2):
        raise PlanError("limit 只能为1或2")
    with project_lock(root) as root:
        plan = read_plan(root)
        recon = reconcile_locked(root, plan)
        in_flight = sum(t["state"] in {"writing", "review"} for t in plan["tasks"])
        capacity = min(limit, max(0, 2 - in_flight))
        ready = [t for t in plan["tasks"] if t["state"] in {"pending", "repair"} and dependencies_passed(plan, t)]
        # 样条优先，其后保留显式 intake 顺序。
        ready.sort(key=lambda t: not t["representative"])
        selected = ready[:capacity]
        for task in selected:
            checked_sources(root, plan, task)
        for task in selected:
            task["state"] = "writing"
            task["history"].append({"at": now(), "state": "writing", "reason": "next 原子认领"})
        if selected:
            save_plan(root, plan)
        return {"tasks": [task_package(plan, task) for task in selected], "claimed": len(selected),
                "in_flight": in_flight + len(selected), "reconcile": recon,
                "note": "这是助手调用的本地任务包；未请求模型，未自动生成正文"}


def validate_review(review, task, entry):
    if not isinstance(review, dict) or review.get("task_id") != task["id"] or review.get("verdict") != "pass" or review.get("source_checked") is not True:
        raise PlanError("passed 须提供匹配 task_id、verdict=pass、source_checked=true 的评审")
    sentences = review.get("playable_sentences")
    if not isinstance(sentences, list) or len(sentences) != 3:
        raise PlanError("passed 须列出正文真实存在的三句 playable_sentences")
    content = entry.get("content")
    if not isinstance(content, str):
        raise PlanError("条目 content 必须为正文字符串")
    real_sentences = set()
    for paragraph in validator_module().prose_paragraphs(content):
        for sentence in re.findall(r'[^。！？!?]+[。！？!?][”’"』」）)]*', paragraph):
            real_sentences.add(sentence.strip().lstrip("-*•"))
    checked = []
    for sentence in sentences:
        sentence = nonempty(sentence, "playable_sentences[]")
        compact = re.sub(r"\s+", "", sentence)
        if sentence not in content or compact not in real_sentences or han_chars(sentence) < 2:
            raise PlanError("playable_sentences 须为正文中真实存在的完整句，不能拿标题/代码/片段充数")
        checked.append(sentence)
    if len(set(checked)) != 3:
        raise PlanError("playable_sentences 三句必须互不相同")


def run_validator(root, entry_path):
    command = [sys.executable, str(Path(__file__).resolve().parent / "validate_wangchuan_entry.py"),
               "--root", str(root), entry_path]
    result = subprocess.run(command, cwd=root, capture_output=True, text=True, check=False)
    if result.returncode:
        raise PlanError(f"单条 validator 失败（退出码 {result.returncode}）: {(result.stdout + result.stderr)[-4000:]}")
    return {"command": command, "exit_code": result.returncode, "stdout": result.stdout[-4000:]}


def approve_task(root, plan, task, review_path):
    if review_path is None:
        raise PlanError("passed 必须传 --review review.json")
    path = safe_path(root, task["entry_path"])
    entry = load_json(path)
    if (entry.get("comment") or entry.get("name")) != task["comment"] or validator_module().infer_category(entry) != task["category"]:
        raise PlanError("交付条目的 comment/category 与任务不一致")
    review = load_json(review_path)
    validate_review(review, task, entry)
    source_hashes = checked_sources(root, plan, task)
    entry_sha = file_hash(path)
    fingerprint = validator_module().entry_fingerprint(entry)
    evidence = run_validator(root, task["entry_path"])
    if file_hash(path) != entry_sha:
        raise PlanError("validator 运行期间条目发生变化")
    if checked_sources(root, plan, task) != source_hashes:
        raise PlanError("validator 运行期间素材发生变化")
    ledger = load_json(safe_path(root, "src/facts_ledger.json"))
    if (ledger.get("approved_entries") or {}).get(task["comment"]) != fingerprint:
        raise PlanError("validator 未在 facts_ledger 批准实际 entry_fingerprint")
    stored_review = f"production_reviews/{task['id']}.json"
    atomic_json(safe_path(root, stored_review), review)
    task["proof"] = {"approved_at": now(), "entry_fingerprint": fingerprint, "entry_sha256": entry_sha,
                     "review_path": stored_review, "review_sha256": file_hash(safe_path(root, stored_review)),
                     "source_hashes": source_hashes, "validator": evidence}
    task.pop("repair_reason", None)


def update(root, task_id, state, review=None):
    identifier(task_id, "task")
    if state not in STATES - {"pending"}:
        raise PlanError("state 只能为 writing/review/repair/passed")
    with project_lock(root) as root:
        plan = read_plan(root)
        reconcile_locked(root, plan)
        task = next((t for t in plan["tasks"] if t["id"] == task_id), None)
        if task is None:
            raise PlanError(f"未知任务: {task_id}")
        old = task["state"]
        if state in {"writing", "review", "passed"} and not dependencies_passed(plan, task):
            raise PlanError("依赖/同类型样条尚未 passed")
        if state == "writing":
            if old == "passed":
                raise PlanError("passed 任务须先显式 --state repair 才可重写")
            others = sum(t["id"] != task_id and t["state"] in {"writing", "review"} for t in plan["tasks"])
            if others >= 2:
                raise PlanError("最多同时处理两条 writing/review 任务")
            checked_sources(root, plan, task)
        elif state == "review":
            if old not in {"writing", "review", "repair"}:
                raise PlanError("只有已写作/返修的任务可以进入 review")
            others = sum(t["id"] != task_id and t["state"] in {"writing", "review"} for t in plan["tasks"])
            if others >= 2:
                raise PlanError("最多同时处理两条 writing/review 任务")
            if not safe_path(root, task["entry_path"]).is_file():
                raise PlanError("进入 review 前须落盘完整条目")
        elif state == "passed":
            if old == "pending":
                raise PlanError("pending 任务须先认领写作")
            approve_task(root, plan, task, review)
        elif state == "repair":
            affected = mark_repair(plan, [task_id], "人工退回返修")
            save_plan(root, plan)
            return {"task_id": task_id, "state": state, "repair": affected}
        task["state"] = state
        reason = "人工 restart/resume；保留已落盘内容" if state == old == "writing" else "显式更新"
        task["history"].append({"at": now(), "from": old, "state": state, "reason": reason})
        save_plan(root, plan)
        return {"task_id": task_id, "state": state, "entry_path": task["entry_path"], "proof": task.get("proof")}


def status(root):
    with project_lock(root) as root:
        plan = read_plan(root)
        recon = reconcile_locked(root, plan)
        rows, total_raw, unplanned = [], 0, []
        paths = {t["entry_path"] for t in plan["tasks"]}
        for path in sorted(safe_path(root, "src/entries").glob("*.json")):
            relative = str(path.relative_to(root))
            entry = load_json(safe_path(root, relative))
            raw = han_chars(entry.get("content") or "")
            total_raw += raw
            if relative not in paths:
                unplanned.append({"entry_path": relative, "actual_raw_chars": raw})
        for task in plan["tasks"]:
            path = safe_path(root, task["entry_path"])
            raw = han_chars(load_json(path).get("content") or "") if path.exists() else 0
            rows.append({"id": task["id"], "state": task["state"], "target_chars": task["target_chars"],
                         "actual_raw_chars": raw, "remaining_chars": max(0, task["target_chars"] - raw),
                         "ready": task["state"] in {"pending", "repair"} and dependencies_passed(plan, task),
                         "dependencies": task["dependencies"], "repair_reason": task.get("repair_reason"),
                         "manual_resume": f"update --root {root} --task {task['id']} --state writing" if task["state"] == "writing" else None})
        counts = {state: sum(t["state"] == state for t in plan["tasks"]) for state in sorted(STATES)}
        total = plan["target_total_chars"]
        tolerance = plan["tolerance_ratio"]
        return {"card_name": plan["card_name"], "completed": counts["passed"], "total_tasks": len(rows),
                "remaining_tasks": len(rows) - counts["passed"], "states": counts,
                "target_total_chars": total, "actual_raw_chars": total_raw,
                "planned_actual_raw_chars": sum(r["actual_raw_chars"] for r in rows),
                "remaining_raw_chars": max(0, total - total_raw), "raw_delta_chars": total_raw - total,
                "tolerance_ratio": tolerance, "within_total_budget": abs(total_raw - total) <= total * tolerance,
                "unplanned_entries": unplanned, "tasks": rows, "reconcile": recon}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "next", "update", "status", "reconcile"):
        sub = commands.add_parser(name)
        sub.add_argument("--root", type=Path, required=True)
        if name == "prepare":
            sub.add_argument("--intake", type=Path, required=True)
        if name == "next":
            sub.add_argument("--limit", type=int, choices=(1, 2), default=1)
        if name == "update":
            sub.add_argument("--task", required=True)
            sub.add_argument("--state", choices=("writing", "review", "repair", "passed"), required=True)
            sub.add_argument("--review", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "prepare":
            result = prepare(args.root, args.intake)
        elif args.command == "next":
            result = next_tasks(args.root, args.limit)
        elif args.command == "update":
            result = update(args.root, args.task, args.state, args.review)
        elif args.command == "status":
            result = status(args.root)
        else:
            result = reconcile(args.root)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (PlanError, OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
