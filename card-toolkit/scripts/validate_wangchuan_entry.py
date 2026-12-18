#!/usr/bin/env python3
"""忘川可配置世界书逐条门禁、分层交错审计与一键构建引擎 v4.2。

融合外部 strict 引擎核心优势（纯汉字计数 / 占位词拦截 / RP Hub 扫描器正反例回放 /
facts_ledger 双向原文行号校验 / SHA256 指纹锁死）并完全按忘川校准规则改造：
  1. 单轮触发量硬拒绝线 = 110,000 汉字（30,000 仅提示，不拦卡）
  2. 常驻不死卡，按 card_standard.json 配置弹性统计
  3. 保留核心三要素（欲望/厌恶/红线）+ 魔裁 v1.9 正统面具结构检查
  4. 非专名普通词 2 字优先（≥3 字给触发率提示）；专名检查 L1/上级条目喂词覆盖；
     轻量特化条目白名单放行直观单字动作键（如吻、亲）；含逗号正则强制 /.../ 包裹；
     放行双人共现正则与单前瞻事件池正则，拦截贪婪 [\\s\\S]* 卡顿前瞻与 scanDepth=0 死条
  5. 父级地点 keys 可选包含子级 key，反向禁止子级包含父级 key；关系总览零人名键防扇出
  6. 共用静态80%内容计数，构建前备份并核对生产审稿白名单；不是语义质量证明

用法：
  python3 validate_wangchuan_entry.py --root <工程> --prepare
  python3 validate_wangchuan_entry.py --root <工程> src/entries/080_L999_人物.json
  python3 validate_wangchuan_entry.py --root <工程> --audit [--report 报告.json]
  python3 validate_wangchuan_entry.py --root <工程> --build --out outputs/成品卡.json
  python3 validate_wangchuan_entry.py --card 成品卡.json [--standard card_standard.json] [--report 报告.json]
"""

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import NamedTemporaryFile

from content_metrics import han_count, prose_paragraphs, effective_han, summarize_entries

POSITIONS = {"system_top", "global_note", "before_char", "after_char", "at_depth", "user_top", "user_bottom", "assistant_top"}
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
GARBLED_RE = re.compile(r"[\ud800-\udfff\ufffd]")
PLACEHOLDERS = re.compile(r"\.{3}略|…{1,2}略|待(?:补充|填写|填充|完善)|以此类推|此处省略|\b(?:TODO|TBD)\b|[（(\[【<](?:请)?(?:填入|填写|列出|只点名|按阶段列)|\{\{\s*\}\}|\{\{random::\s*\}\}", re.I)
META_POLLUTION_RE = re.compile(r"(?:〔\s*据楼[^\s〕]*〕|据楼\d+|原文没有|原文未(?:明|提|交代|给出|写明|记载)|原著没有|原著未(?:明|提|交代|给出|写明)|本书未|书中未|材料不足|来源(?:于|自)[：:]?第|详见原文|出自第\s*\d+\s*章|条目按[「『\"']?待核|卡里按[「『\"']?待核|这里不编|此处不编|暂不编造|按待核处理|本条(?:目)?(?:负责|用于|旨在)|本层负责|（\s*待核\s*）|\[\s*待核\s*\]|（\s*第\s*[0-9一二三四五六七八九十百千万]+\s*章[^）]{0,12}）)")
MERGED_ENTITY_RE = re.compile(r"(?:总览$|合集$|·[^·]+·)")
GREEDY_LOOKAHEAD = re.compile(r"\(\?=\[\\s\\S\]\*")

SCAN_NODE = r"""
const jobs = JSON.parse(require('fs').readFileSync(0, 'utf8'));
function compile(key) {
  const slash = key.lastIndexOf('/');
  const wrapped = key.startsWith('/') && slash > 0 && /^[dgimsuvy]*$/.test(key.slice(slash + 1));
  const source = wrapped ? key.slice(1, slash) : key;
  let flags = wrapped ? key.slice(slash + 1).replaceAll('g', '') : '';
  if (!flags.includes('i')) flags += 'i';
  if (/\\[pP]\{/.test(source) && !flags.includes('u')) flags += 'u';
  return new RegExp(source, flags);
}
console.log(JSON.stringify(jobs.map(({keys, regex, positive, negative}) => {
  try {
    const patterns = regex ? keys.map(compile) : [];
    const matches = text => regex ? patterns.some(p => { p.lastIndex = 0; return p.test(text); })
                                  : keys.some(k => text.toLowerCase().includes(k.toLowerCase()));
    return {
      misses: (positive || []).filter(t => !matches(t)),
      leaks: (negative || []).filter(t => matches(t))
    };
  } catch (e) {
    return { invalid: e.message };
  }
})));
"""

DEFAULT_STD = {
    "card_name": "未命名卡片",
    "budgets": {
        "single_turn_hard_reject_chars": 110000,
        "single_turn_warn_chars": 30000,
        "constant_max_chars": None,
        "effective_content_min_ratio": 0.80,
        "total_effective_min_chars": 0,
        "total_raw_target_chars": None,
        "total_raw_tolerance_ratio": 0.05,
    },
    "targets": {
        "人物": {"min_chars": 3000, "max_chars": None},
        "L2地点": {"min_chars": 800, "max_chars": None},
        "L3地点": {"min_chars": 1000, "max_chars": None},
        "L4地点": {"min_chars": 1200, "max_chars": None},
        "剧情": {"min_chars": 1500, "max_chars": None},
        "关系": {"min_chars": 200, "max_chars": None},
        "概念": {"min_chars": 300, "max_chars": None},
        "事件池": {"min_chars": 400, "max_chars": None},
        "特化": {"min_chars": 150, "max_chars": None},
    },
    "character_template": {
        "require_three_elements": True,
        "required_markers": [
            "【外貌与随身物】",
            "【身份与经历】",
            "【面具机制】",
            "【深层动力】",
            "【压力应对与转向",
            "【关系发展与专属互动】",
            "【语言指纹总表】",
        ],
    },
    "keywords": {
        "allow_single_char_categories": ["特化", "NSFW特化", "玩法特化", "动作特化"],
        "single_char_max_entry_chars": 1200,
        "plain_non_proper_warn_len": 3,
        "require_slash_wrap_for_comma_regex": True,
        "check_proper_noun_guidance": True,
    },
    "style_guards": {
        "ban_emoji": True,
        "ban_ruler_words": True,
        "ruler_words": ["半寸", "半尺", "三息", "十五度", "十厘米", "三寸"],
        "ban_placeholders": True,
    },
    "strict_facts": {"require_facts_ledger": False},
    "characters": [],
    "renames": {},
    "banned_words": [],
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as h:
        tmp = Path(h.name)
        json.dump(data, h, ensure_ascii=False, indent=2)
        h.write("\n")
    os.replace(tmp, path)


@contextmanager
def file_lock(path: Path):
    lk = path.with_suffix(".lock")
    with lk.open("x", encoding="utf-8"):
        pass
    try:
        yield
    finally:
        lk.unlink(missing_ok=True)


def entry_quality(entry: dict) -> dict:
    quality = entry.get("quality")
    if quality is None:
        quality = (entry.get("extensions") or {}).get("strict_quality")
    return quality if isinstance(quality, dict) else {}


def nonempty_value(value: str) -> bool:
    original = value
    value = re.sub(r"[\W_]+", "", value, flags=re.UNICODE)
    return bool(value) and value.lower() not in {"无", "暂无", "空", "none", "null", "na"} and not PLACEHOLDERS.search(original)


def three_element_values(content: str):
    labels = r"(?:欲望|厌恶(?:[/／或]恐惧)?|恐惧|(?:演法)?红线)"
    pattern = re.compile(r"(?P<label>" + labels + r")[ \t*]*(?:[：:]|[ \t]+[—-])[ \t*]*(?P<value>[^\r\n]*?)(?=(?:[|｜;；][ \t*]*)?" + labels + r"[ \t*]*[：:]|$)", re.M)
    values = {"欲望": [], "厌恶或恐惧": [], "红线": []}
    for match in pattern.finditer(content):
        label = match["label"]
        group = "红线" if "红线" in label else "欲望" if label == "欲望" else "厌恶或恐惧"
        values[group].append(match["value"])
    return values


def section_body(content: str, marker: str):
    start = content.find(marker)
    if start < 0:
        return None
    end = start + len(marker)
    # required_markers允许只登记标题前缀（压力应对与转向）。
    if marker.startswith("【") and not marker.endswith("】"):
        close = content.find("】", end)
        if close < 0:
            return ""
        end = close + 1
    next_title = re.search(r"【[^】\r\n]+】|(?m:^[ \t]*#{1,6}[ \t]+[^\r\n]+)", content[end:])
    return content[end:end + next_title.start()] if next_title else content[end:]


def infer_category(entry: dict) -> str:
    ext = entry.get("extensions") or {}
    cat = entry.get("category") or ext.get("category")
    if cat:
        return cat
    name = entry.get("comment") or entry.get("name") or ""
    if name.startswith("L0"):
        return "L0协议"
    if name.startswith("L1b"):
        return "L1b补丁"
    if name.startswith("L1"):
        return "L1导引"
    if "[剧情]" in name:
        return "剧情"
    if "[事件]" in name:
        return "事件池"
    if "[关系总览]" in name:
        return "关系总览"
    if "[关系]" in name:
        return "关系"
    if "[人物]" in name:
        return "人物"
    if "[特化]" in name:
        return "特化"
    if "[概念]" in name:
        return "概念"
    if name.startswith("L2"):
        return "L2地点"
    if name.startswith("L3"):
        return "L3地点"
    if name.startswith("L4"):
        return "L4地点"
    return "通用"


def is_enabled(entry: dict) -> bool:
    return entry.get("enabled") is not False and entry.get("disable") is not True and entry.get("disabled") is not True


def loc_own_name(entry: dict) -> str:
    """地点条目自身地名：comment/name 去掉 L# 层号与方括号标记后的名字。"""
    raw = str(entry.get("comment") or entry.get("name") or "")
    raw = re.sub(r"^L\d+b?", "", raw).strip()
    raw = re.sub(r"^\[[^\]]*\]", "", raw).strip()
    return raw


def is_regex_entry(entry: dict) -> bool:
    return bool(entry.get("useRegex", entry.get("use_regex", False)))


def entry_keys(entry: dict):
    ks = entry.get("keys")
    if ks is None:
        ks = entry.get("key") or []
    return [str(k).strip() for k in ks if str(k).strip()]


def entry_fingerprint(entry: dict) -> str:
    payload = [
        entry.get("comment") or entry.get("name") or "",
        infer_category(entry),
        (entry.get("content") or "").strip(),
        entry_keys(entry),
        is_regex_entry(entry),
        bool(entry.get("constant")),
        entry.get("position") or "before_char",
        entry.get("depth", 0),
        entry.get("order", entry.get("insertion_order", 100)),
        entry.get("scanDepth", entry.get("scan_depth", 2)),
        entry_quality(entry),
    ]
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def evidence_problem(root: Path, evidence: dict, sources: dict):
    src = (root / evidence["file"]).resolve()
    line_no = evidence["line"]
    quote = evidence["quote"]
    if not src.is_relative_to(root) or not isinstance(line_no, int) or line_no < 1 or not str(quote).strip():
        return "来源须在工程目录内，且有有效行号和引文"
    try:
        if src not in sources:
            sources[src] = src.read_text(encoding="utf-8-sig").splitlines()
        lines = sources[src]
    except OSError:
        return f"找不到来源文件 {evidence['file']}"
    if line_no > len(lines) or quote not in lines[line_no - 1]:
        return f"来源引文未匹配 {evidence['file']}:{line_no}"
    return None


def fact_conflict(a: dict, b: dict) -> bool:
    if (a.get("subject"), a.get("field")) != (b.get("subject"), b.get("field")):
        return False
    same_ver = a.get("version") == b.get("version") or "共通" in (a.get("version"), b.get("version"))
    same_per = a.get("period") == b.get("period") or "共通" in (a.get("period"), b.get("period"))
    return same_ver and same_per and a.get("value") != b.get("value")


def check_entry(root: Path, entry: dict, std: dict, ledger: dict, commit=False, audit=False, sources=None):
    errors = {}
    warnings = []
    name = entry.get("comment") or entry.get("name") or "(未命名)"
    content = entry.get("content") or ""
    cat = infer_category(entry)
    chars = effective_han(content)
    raw_han = han_count(content)
    kw_cfg = std.get("keywords", {})
    sg = std.get("style_guards", {})

    # 插入位置与同义字段必须在装配前一致，不能由导出静默择一。
    position = entry.get("position", "before_char")
    if position not in POSITIONS:
        errors["插入位置"] = f"非法 position: {position}"
    if position == "at_depth" and (type(entry.get("depth")) is not int or entry["depth"] < 0):
        errors["插入深度"] = "at_depth 需显式非负整数 depth"
    for primary, alias in (("order", "insertion_order"), ("scanDepth", "scan_depth"), ("useRegex", "use_regex")):
        if primary in entry and alias in entry and (type(entry[primary]) is not type(entry[alias]) or entry[primary] != entry[alias]):
            errors.setdefault("同义字段冲突", []).append(f"{primary}/{alias} 不一致")

    # 1. Word count target
    tcfg = (std.get("targets") or {}).get(cat) or {}
    min_c = tcfg.get("min_chars") or 0
    max_c = tcfg.get("max_chars")
    if min_c and chars < min_c:
        errors["字数不足"] = f"有效纯汉字 {chars} < 目标下限 {min_c}（类别：{cat}）"
    if max_c and chars > max_c:
        errors["字数超限"] = f"有效纯汉字 {chars} > 目标上限 {max_c}（类别：{cat}）"

    if not content.strip():
        errors["正文为空"] = "content 必须有正文"
    if GARBLED_RE.search(content):
        errors["乱码字符"] = "正文含代理区或替换乱码字符(\\ud800-\\udfff / \\ufffd)"

    # 2. Style guards (placeholders, emoji, ruler words, renames, banned words)
    if sg.get("ban_placeholders", True):
        m = PLACEHOLDERS.search(content)
        if m:
            errors["占位词未填"] = m.group(0)
    if sg.get("ban_meta_pollution", True) and cat not in ("L0协议",):
        mm = META_POLLUTION_RE.findall(content)
        if mm:
            errors["正文元词污染"] = list(dict.fromkeys(mm))[:6]
    if sg.get("ban_merged_entities", True) and cat in ("人物", "L2地点", "L3地点", "L4地点", "概念", "机制"):
        clean_title = re.sub(r"^(?:\[?L\d+[a-z]?\]?|\[\w+\]|【[^】]+】)\s*", "", name).strip()
        if MERGED_ENTITY_RE.search(clean_title) and not clean_title.startswith(("世界", "地点", "人物", "剧情")):
            errors["疑似多实体硬合并"] = f"标题「{name}」疑似合并多个独立实体，请拆分为单一实体条目"
    if sg.get("ban_emoji", True):
        em = EMOJI_RE.findall(content)
        if em:
            errors["禁用Emoji"] = "".join(em[:5])
    if sg.get("ban_ruler_words", True) and cat not in ("L0协议",):
        rw_hits = [w for w in sg.get("ruler_words", []) if w in content]
        if rw_hits:
            errors["尺规度量词"] = rw_hits
    for old_name, new_name in (std.get("renames") or {}).items():
        if old_name in content or old_name in name:
            errors.setdefault("旧译名残留", []).append(f"{old_name} -> {new_name}")
    for bw in std.get("banned_words") or []:
        if bw in content:
            errors.setdefault("禁用词", []).append(bw)

    # 3. Character template check (忘川魔裁 v1.9 正统面具模板)
    if cat == "人物":
        ct = std.get("character_template") or {}
        if ct.get("require_three_elements", True):
            values = three_element_values(content)
            missing = [label for label, items in values.items() if not any(nonempty_value(v) for v in items)]
            if missing:
                errors["缺少三要素"] = f"人物三要素逐项须有非空值：{', '.join(missing)}"
        missing_sec, empty_sec = [], []
        for sec in ct.get("required_markers", []):
            body = section_body(content, sec)
            if body is None:
                missing_sec.append(sec)
            elif not nonempty_value(body) or effective_han(body) == 0:
                empty_sec.append(sec)
        if missing_sec:
            errors["人物骨架缺节"] = missing_sec
        if empty_sec:
            errors["人物骨架空节"] = empty_sec

    # 4. Keys & scanDepth & regex protection
    scan_job = None
    if not entry.get("constant"):
        keys = entry_keys(entry)
        sd = entry.get("scanDepth", entry.get("scan_depth"))
        k_issues = []
        if not keys:
            k_issues.append("非常驻条目 keys 为空（永不激活）")
        if sd == 0:
            k_issues.append("非常驻条目 scanDepth=0（永不激活）")
        if sd is None:
            warnings.append("未显式设置 scanDepth（平台将默认仅扫最近 2 楼）")

        regex = is_regex_entry(entry)
        allow_single = (
            cat in (kw_cfg.get("allow_single_char_categories") or [])
            and raw_han <= (kw_cfg.get("single_char_max_entry_chars") or 1200)
        )
        warn_len = kw_cfg.get("plain_non_proper_warn_len", 3)

        for k in keys:
            if regex:
                if kw_cfg.get("require_slash_wrap_for_comma_regex", True) and ("," in k or "，" in k):
                    if not (k.startswith("/") and k.rfind("/") > 0 and re.fullmatch(r"[dgimsuvy]*", k[k.rfind("/") + 1:])):
                        k_issues.append(f"含逗号正则未用 /.../ 包裹保护: {k[:40]}")
                if GREEDY_LOOKAHEAD.search(k):
                    k_issues.append(f"禁止昂贵贪婪前瞻 (?=[\\s\\S]*: {k[:40]}")
            else:
                if "," in k or "，" in k:
                    k_issues.append(f"普通键含逗号会被拆分: {k}")
                if len(k) == 1 and not allow_single:
                    k_issues.append(f"非轻量特化条目禁止单字键: {k}（仅允许 {kw_cfg.get('allow_single_char_categories')} 且 ≤{kw_cfg.get('single_char_max_entry_chars')} 字豁免）")
                elif len(k) >= warn_len and cat not in ("人物", "L2地点", "L3地点", "L4地点", "概念", "剧情", "事件池"):
                    warnings.append(f"非专名普通键「{k}」长度 {len(k)}≥{warn_len}，实战触发概率下降，建议压到 2 字或改轻量动作词")

        if k_issues:
            errors["触发词"] = k_issues

        quality = entry_quality(entry)
        tc = quality.get("trigger_check") or {}
        positive, negative = tc.get("positive") or [], tc.get("negative") or []
        missing_cases = [label for label, cases in (("正例", positive), ("反例", negative)) if not cases]
        if missing_cases:
            warnings.append(f"触发回放未覆盖：缺{'/'.join(missing_cases)}；keys 字面匹配不代表自然聊天实测")
        if keys:
            scan_job = {"keys": keys, "regex": regex, "positive": positive, "negative": negative}

    # 5. Optional strict facts ledger check
    additions = {}
    quality = entry_quality(entry)
    if std.get("strict_facts", {}).get("require_facts_ledger") or quality.get("fact_refs") or quality.get("new_facts"):
        locked = ledger.get("facts") or {}
        proposed = quality.get("new_facts") or {}
        declared = quality.get("fact_refs") or {}
        f_issues = []
        if std.get("strict_facts", {}).get("require_facts_ledger") and cat in ("人物", "L2地点", "L3地点", "L4地点") and not declared:
            f_issues.append("strict_facts 模式下人物/地点需在 quality.fact_refs 登记支撑正文的硬事实")
        known = {**locked, **proposed}
        for fid, fobj in proposed.items():
            if fid not in declared:
                f_issues.append(f"{fid} 缺 fact_refs 正文引用")
            if fid in locked:
                if locked[fid] != fobj:
                    f_issues.append(f"{fid} 已在账本锁定且值不一致")
                continue
            if not commit:
                f_issues.append(f"{fid} 尚未通过单条门禁提交")
                continue
            try:
                prob = evidence_problem(root, fobj["evidence"], sources if sources is not None else {})
                if prob:
                    f_issues.append(f"{fid} {prob}")
                for oid, other in {**locked, **additions}.items():
                    if fact_conflict(fobj, other):
                        f_issues.append(f"{fid} 与 {oid} 同范围设定冲突")
                additions[fid] = fobj
            except (KeyError, TypeError, ValueError) as exc:
                f_issues.append(f"{fid} 格式错误: {exc}")
        for fid, ex in declared.items():
            fobj = known.get(fid)
            if not isinstance(fobj, dict):
                f_issues.append(f"{fid} 未在账本或 new_facts 登记")
                continue
            # 已锁定事实也重读当前原句；只证明来源→账本→正文字符串链。
            try:
                prob = evidence_problem(root, fobj["evidence"], sources if sources is not None else {})
                if prob:
                    f_issues.append(f"{fid} {prob}")
            except (KeyError, TypeError, ValueError) as exc:
                f_issues.append(f"{fid} 来源格式错误: {exc}")
            if not isinstance(ex, dict) or ex.get("value") != fobj.get("value"):
                f_issues.append(f"{fid} 引用值与账本不一致")
            q = ex.get("quote", "") if isinstance(ex, dict) else ""
            if not q or q not in content:
                f_issues.append(f"{fid} 正文摘句未匹配")
        if f_issues:
            errors["事实账本"] = f_issues

    # 6. Approval fingerprint check in strict_facts mode
    if not commit and not audit and std.get("strict_facts", {}).get("require_facts_ledger"):
        if (ledger.get("approved_entries") or {}).get(name) != entry_fingerprint(entry):
            errors["逐条门禁"] = "条目变更后需先重跑单条门禁提交指纹"

    res = {
        "comment": name,
        "category": cat,
        "effective_han": chars,
        "raw_han": raw_han,
        "constant": bool(entry.get("constant")),
        "position": entry.get("position"),
        "depth": entry.get("depth"),
        "order": entry.get("order", entry.get("insertion_order")),
        "errors": errors,
        "warnings": warnings,
    }
    return res, scan_job, additions


def run_node_scan(checks):
    jobs = [(res, job) for res, job, _ in checks if job is not None]
    if not jobs:
        return
    proc = subprocess.run(
        ["node", "-e", SCAN_NODE],
        input=json.dumps([j for _, j in jobs], ensure_ascii=False),
        capture_output=True,
        encoding="utf-8",
        check=True,
        timeout=30,
    )
    for (res, _), out in zip(jobs, json.loads(proc.stdout)):
        faults = {k: v for k, v in out.items() if v}
        if faults:
            res["errors"]["触发回放"] = faults


def cross_entry_audit(entries: list, std: dict):
    """分层交错架构级审计：子级地点keys不得包含父级keys；父级可选包含子级keys联动背景。"""
    cross_errors = []
    cross_warnings = []
    active = [e for e in entries if is_enabled(e)]

    # 1. Duplicate titles
    titles = Counter((e.get("comment") or e.get("name") or "") for e in active)
    dups = [t for t, n in titles.items() if n > 1]
    if dups:
        cross_errors.append(f"重复标题: {dups}")

    # 2. 父级 keys 可以收录子级 key（联动加载上级风物人文）；子级 keys 不得反向挂父级地名。
    #    判据取父条自身地名（comment 去层号后），不取父条 keys —— 父条 keys 里本来就可能合法地放着子级键。
    big_locs = [e for e in active if infer_category(e) in ("L2地点", "L3地点") and not is_regex_entry(e)]
    small_locs = [e for e in active if infer_category(e) in ("L3地点", "L4地点") and not is_regex_entry(e)]
    for parent in big_locs:
        pname = loc_own_name(parent)
        if len(pname) < 2:
            continue
        variants = {pname, pname.replace("“", "").replace("”", "").replace('"', "")}
        variants = {v for v in variants if len(v) >= 2}
        for child in small_locs:
            if parent is child:
                continue
            for child_key in entry_keys(child):
                hit = next((v for v in variants if v in child_key or (child_key in v and len(child_key) >= 2)), None)
                if hit:
                    cross_errors.append(
                        f"地点层级键方向错误: 子条「{child.get('comment')}」键({child_key}) 挂了父级地名({hit})，子级不得反向包含父键"
                    )

    # 3. Group relation overview anti-fanout (no individual character names in keys)
    char_names = set(std.get("characters") or [])
    for e in active:
        if infer_category(e) == "人物":
            for k in entry_keys(e):
                if len(k) >= 2 and not is_regex_entry(e):
                    char_names.add(k)
    for e in active:
        if infer_category(e) == "关系总览":
            hit_names = [k for k in entry_keys(e) if k in char_names]
            if hit_names:
                cross_errors.append(f"关系总览人名扇出风险: 「{e.get('comment')}」keys 不得挂单人名 {hit_names}")

    # 4. Proper noun guidance coverage (L999 概念/人物/L2-L4 地点的 >=3 字专名应在 L1 或上级正文出现)
    if std.get("keywords", {}).get("check_proper_noun_guidance", True):
        upper_corpus = "\n".join(
            (e.get("content") or "")
            for e in active
            if infer_category(e) in ("L0协议", "L1导引", "L2地点", "L3地点", "L4地点", "剧情", "关系总览")
        )
        if upper_corpus.strip():
            for e in active:
                cat = infer_category(e)
                if cat in ("人物", "概念") and not e.get("constant") and not is_regex_entry(e):
                    long_keys = [k for k in entry_keys(e) if len(k) >= 3]
                    if long_keys and not any(k in upper_corpus for k in long_keys):
                        cross_warnings.append(
                            f"专名喂词提醒: 「{e.get('comment')}」的专名键 {long_keys} 未在 L1 导引或上级地点/剧情正文出现，AI 可能说不出来"
                        )

    # 5. Constant & single-turn trigger budget
    const_entries = [e for e in active if e.get("constant")]
    metrics = summarize_entries(entries)
    const_han = metrics["constant_han"]
    total_raw_han = metrics["total_raw_han"]
    total_eff_han = metrics["total_effective_han"]

    budgets = std.get("budgets") or {}
    c_max = budgets.get("constant_max_chars")
    if c_max is not None and const_han > c_max:
        cross_errors.append(f"常驻纯汉字 {const_han} 超过本项目配置上限 {c_max}")

    # Worst-case single-turn upper bound check (all enabled entries triggered at once cannot exceed 110,000 if card is smaller;
    # for large cards, estimate typical turn = constant + top 12 largest non-constant entries)
    non_const_sizes = sorted([han_count(e.get("content") or "") for e in active if not e.get("constant")], reverse=True)
    est_turn_han = const_han + sum(non_const_sizes[:12])
    hard_reject = budgets.get("single_turn_hard_reject_chars", 110000)
    warn_line = budgets.get("single_turn_warn_chars", 30000)
    if est_turn_han > hard_reject:
        cross_errors.append(f"估算重负载单轮触发量 {est_turn_han} 超过硬拒绝线 {hard_reject}")
    elif est_turn_han > warn_line:
        cross_warnings.append(f"估算重负载单轮触发量 {est_turn_han}（超过提醒线 {warn_line}，未触及 {hard_reject} 拒绝线）")

    # Effective content ratio
    ratio = (total_eff_han / total_raw_han) if total_raw_han else 1.0
    min_ratio = budgets.get("effective_content_min_ratio", 0.80)
    if total_raw_han > 0 and ratio < min_ratio:
        cross_errors.append(f"有效内容占比 {ratio*100:.1f}% < 门槛 {min_ratio*100:.0f}%")

    min_total = budgets.get("total_effective_min_chars", 0)
    if min_total and total_eff_han < min_total:
        cross_errors.append(f"全书有效正文 {total_eff_han} < 项目总目标 {min_total}")

    raw_target = budgets.get("total_raw_target_chars")
    raw_range = None
    if raw_target is not None:
        tolerance = budgets.get("total_raw_tolerance_ratio", 0.05)
        if type(raw_target) not in (int, float) or raw_target < 0 or type(tolerance) not in (int, float) or not 0 <= tolerance <= 1:
            cross_errors.append("总原始目标与容差配置非法")
        else:
            raw_range = [raw_target * (1 - tolerance), raw_target * (1 + tolerance)]
            if not raw_range[0] <= total_raw_han <= raw_range[1]:
                cross_errors.append(f"全书原始content汉字 {total_raw_han} 不在项目总目标 {raw_target} 的 ±{tolerance*100:g}% 范围 [{raw_range[0]:g}, {raw_range[1]:g}]")

    stats = {
        "enabled_entries": len(active),
        "constant_entries": len(const_entries),
        "constant_han": const_han,
        "total_raw_han": total_raw_han,
        "total_effective_han": total_eff_han,
        "effective_ratio": ratio,
        "exclusions": metrics["exclusions"],
        "content_rows": metrics["rows"],
        "total_raw_target_chars": raw_target,
        "total_raw_allowed_range": raw_range,
        "measurement_scope": "静态计数与字符串链，不证明语义质量；top12仅估算，不是实际单轮命中量",
        "estimated_heavy_turn_han": est_turn_han,
        "hard_reject_line": hard_reject,
    }
    return cross_errors, cross_warnings, stats


def build_card(root: Path, entries: list, out_path: Path):
    meta_path = root / "card_meta.json"
    meta = load_json(meta_path) if meta_path.exists() else {}
    std = load_json(root / "card_standard.json") if (root / "card_standard.json").exists() else DEFAULT_STD

    if out_path.exists():
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        bak_dir = out_path.parent / "backup"
        bak_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(out_path, bak_dir / f"{out_path.stem}_{ts}_更新前.json")

    wb_entries = []
    for i, e in enumerate(entries):
        item = {
            "id": i,
            "comment": e.get("comment") or e.get("name") or f"entry_{i}",
            "content": (e.get("content") or "").strip(),
            "keys": entry_keys(e),
            "secondary_keys": e.get("secondary_keys") or [],
            "enabled": is_enabled(e),
            "constant": bool(e.get("constant")),
            "selective": bool(e.get("selective", False)),
            "useRegex": is_regex_entry(e),
            "use_regex": is_regex_entry(e),
            "position": e.get("position") or "before_char",
            "order": e.get("order", e.get("insertion_order", 100)),
            "insertion_order": e.get("order", e.get("insertion_order", 100)),
            "depth": e.get("depth", 0),
            "scanDepth": e.get("scanDepth", e.get("scan_depth", 2)),
            "probability": e.get("probability", 100),
            "useProbability": e.get("useProbability", True),
            "scope": e.get("scope", "character"),
            "extensions": {**(e.get("extensions") or {}), "category": infer_category(e), "strict_quality": entry_quality(e)},
            "scan_depth": e.get("scanDepth", e.get("scan_depth", 2)),
        }
        wb_entries.append(item)

    raw_ui = meta.get("ui_templates", [])
    raw_regex = []
    for r in (meta.get("regex_scripts") or []):
        rr = dict(r)
        rep = rr.get("replacement") if "replacement" in rr else rr.get("replaceString", "")
        rr["replacement"] = rep
        rr["replaceString"] = rep
        if "enabled" not in rr:
            rr["enabled"] = not bool(rr.get("disabled", False))
        raw_regex.append(rr)

    card = {
        "spec": "chara_card_v2",
        "spec_version": "2.0",
        "data": {
            "name": meta.get("name") or std.get("card_name", "未命名卡片"),
            "description": meta.get("description", ""),
            "personality": meta.get("personality", ""),
            "scenario": meta.get("scenario", ""),
            "first_mes": meta.get("first_mes", ""),
            "mes_example": "",
            "creator_notes": meta.get("creator_notes", ""),
            "system_prompt": "",
            "post_history_instructions": "",
            "tags": meta.get("tags", []),
            "creator": meta.get("creator", "忘川工作室"),
            "character_version": std.get("version", "1.0"),
            "uiTemplates": json.loads(json.dumps(raw_ui)),
            "ui_templates": json.loads(json.dumps(raw_ui)),
            "extensions": {
                "regex_scripts": raw_regex,
                "ui_templates": json.loads(json.dumps(raw_ui)),
                "rp_hub_ui_templates": json.loads(json.dumps(raw_ui)),
            },
            "character_book": {
                "name": meta.get("name") or std.get("card_name", "世界书"),
                "entries": wb_entries,
            },
        },
    }
    save_json(out_path, card)
    return out_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("entry", type=Path, nargs="?", help="单条待校验的条目 JSON 路径")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="工程根目录")
    parser.add_argument("--prepare", action="store_true", help="打印当前标准与事实账本")
    parser.add_argument("--audit", action="store_true", help="对工程内全部条目做全量交错审计")
    parser.add_argument("--build", action="store_true", help="全量审计通过后打包输出成品卡 JSON")
    parser.add_argument("--out", type=Path, help="--build 输出路径")
    parser.add_argument("--card", type=Path, help="对已有成品卡 JSON 做只读审计")
    parser.add_argument("--standard", type=Path, help="指定 card_standard.json 路径")
    parser.add_argument("--report", type=Path, help="保存审计报告 JSON")
    args = parser.parse_args()
    if args.card and args.build:
        parser.error('--card是只读成品审计，不能与--build混用；构建只读取本工程已审稿条目')

    root = args.root.resolve()
    std_path = args.standard.resolve() if args.standard else (root / "card_standard.json")
    std = load_json(std_path) if std_path.exists() else DEFAULT_STD
    ledger_path = root / "src" / "facts_ledger.json"
    ledger = load_json(ledger_path) if ledger_path.exists() else {"facts": {}, "approved_entries": {}}

    if args.prepare:
        print("=== 当前项目标准 card_standard.json ===")
        print(json.dumps(std, ensure_ascii=False, indent=2))
        print("\n=== 当前事实账本 facts_ledger.json ===")
        print(json.dumps(ledger, ensure_ascii=False, indent=2))
        return 0

    if args.entry:
        ep = args.entry if args.entry.is_absolute() else (root / args.entry)
        draft = load_json(ep)
        if ledger_path.exists():
            with file_lock(ledger_path):
                ledger = load_json(ledger_path)
                chk = check_entry(root, draft, std, ledger, commit=True, sources={})
                run_node_scan([chk])
                res, _, additions = chk
                if res["errors"]:
                    print("FAIL", res["comment"], json.dumps(res["errors"], ensure_ascii=False))
                    return 1
                ledger.setdefault("facts", {}).update(additions)
                ledger.setdefault("approved_entries", {})[res["comment"]] = entry_fingerprint(draft)
                save_json(ledger_path, ledger)
        else:
            chk = check_entry(root, draft, std, ledger, commit=True, sources={})
            run_node_scan([chk])
            res, _, additions = chk
            if res["errors"]:
                print("FAIL", res["comment"], json.dumps(res["errors"], ensure_ascii=False))
                return 1
        print(f"PASS {res['comment']} | 类别={res['category']} | 有效纯汉字={res['effective_han']} | 写入新事实={len(additions)}")
        if res["warnings"]:
            print("  WARNINGS:", json.dumps(res["warnings"], ensure_ascii=False))
        return 0

    if args.card:
        card = load_json(args.card)
        cb = (card.get("data") or {}).get("character_book") or card.get("character_book") or card
        entries = cb.get("entries") or []
        if isinstance(entries, dict):
            entries = list(entries.values())
        audit_mode = True
    else:
        entries = [load_json(p) for p in sorted((root / "src" / "entries").glob("*.json"))]
        audit_mode = False

    sources = {}
    checks = [check_entry(root, e, std, ledger, commit=False, audit=audit_mode, sources=sources) for e in entries if is_enabled(e)]
    run_node_scan(checks)
    rows = [r for r, _, _ in checks]
    cross_errors, cross_warnings, stats = cross_entry_audit(entries, std)
    if args.build and (root / 'production_plan.json').is_file():
        # A planned project may only export current reviewed tasks, not just lexical PASS.
        import plan_card
        try:
            plan_card.reconcile(root)
            plan = plan_card.read_plan(root)
            unfinished = [task['id'] for task in plan['tasks'] if task['state'] != 'passed']
            if unfinished:
                cross_errors.append(f"生产任务尚未审稿通过: {unfinished}")
            expected = {str((root / task['entry_path']).resolve()) for task in plan['tasks']}
            actual = {str(p.resolve()) for p in (root / 'src/entries').glob('*.json') if is_enabled(load_json(p))}
            if actual != expected:
                cross_errors.append("生产白名单与启用条目文件不一致，拒绝混装计划外文件或漏装任务")
        except (plan_card.PlanError, OSError, ValueError) as exc:
            cross_errors.append(f"生产计划证据异常: {exc}")
    passed = sum(1 for r in rows if not r["errors"])
    ok = bool(rows) and passed == len(rows) and not cross_errors

    report = {
        "pass": ok,
        "entries_passed": passed,
        "entries_total": len(rows),
        "stats": stats,
        "cross_errors": cross_errors,
        "cross_warnings": cross_warnings,
        "details": rows,
    }
    if args.report:
        save_json(args.report, report)

    print(
        f"{'PASS' if ok else 'FAIL'} 条目={passed}/{len(rows)} | "
        f"常驻={stats['constant_entries']}条/{stats['constant_han']}字 | "
        f"有效占比={stats['effective_ratio']*100:.1f}% | "
        f"重负载单轮估测={stats['estimated_heavy_turn_han']}/{stats['hard_reject_line']}"
    )
    if cross_errors:
        print("CROSS ERRORS:", json.dumps(cross_errors, ensure_ascii=False))
    if cross_warnings:
        print("CROSS WARNINGS:", json.dumps(cross_warnings, ensure_ascii=False))
    for r in rows:
        if r["errors"]:
            print(f"  ENTRY FAIL [{r['comment']}]: {json.dumps(r['errors'], ensure_ascii=False)}")

    if args.build:
        if not ok:
            print("BUILD ABORTED: 全量门禁未通过，拒绝输出成品卡。")
            return 1
        out = args.out or (root / "outputs" / f"{std.get('card_name', 'card')}.json")
        built = build_card(root, entries, out)
        print(f"BUILD OK -> {built}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
