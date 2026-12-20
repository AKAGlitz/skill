#!/usr/bin/env python3
"""card-toolkit v5.0 一键硬门禁与交付总检脚本。

串行执行全部硬检，任何硬红线不通过直接非零退出；同时生成可读性/可达性账本供人工审读，
拒绝把机械死词率当成一刀切枪毙标准。

用法：
  python3 scripts/gate_all.py <成品卡.json> [--standard card_standard.json] [--reachability-out 账本.md]
                              [--require-ui] [--pack <封面图.png>] [--out-png <输出.png>]
"""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

TOOLKIT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = TOOLKIT_ROOT / "scripts"
KR_SCRIPTS = SCRIPTS_DIR / "audit"
sys.path.insert(0, str(SCRIPTS_DIR))
from content_metrics import han_count, effective_han

META_POLLUTION_RE = re.compile(
    r"(?:〔\s*据楼[^\s〕]*〕|据楼\d+|原文没有|原文未(?:明|提|交代|给出|写明|记载)|"
    r"原著没有|原著未(?:明|提|交代|给出|写明)|本书未|书中未|材料不足|来源(?:于|自)[：:]?第|"
    r"详见原文|出自第\s*\d+\s*章|条目按[「『\"']?待核|卡里按[「『\"']?待核|"
    r"这里不编|此处不编|暂不编造|按待核处理|本条(?:目)?(?:负责|用于|旨在)|本层负责|"
    r"（\s*待核\s*）|\[\s*待核\s*\]|（\s*第\s*[0-9一二三四五六七八九十百千万]+\s*章[^）]{0,12}）)"
)
MERGED_ENTITY_RE = re.compile(r"(?:总览$|合集$|·[^·]+·)")
GARBLED_RE = re.compile(r"[\ud800-\udfff\ufffd]")
INLINE_EVENT_RE = re.compile(r"\bon(?:click|change|input|submit|load|mouseover|keydown|keyup)\s*=", re.I)
VAR_PLACEHOLDER_RE = re.compile(r"\{\{\s*([A-Za-z0-9_\u4e00-\u9fff]+)\s*\}\}")
EMPTY_CLICHE_RE = re.compile(r"(?:风景优美|物产丰富|人民勤劳|民风淳朴|人杰地灵|底蕴深厚|历史悠久|错综复杂|暗流涌动|危机四伏)")


def run_step(title, cmd):
    print(f"\n=== [{title}] ===")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.stdout.strip():
        print(r.stdout.strip())
    if r.stderr.strip():
        print(r.stderr.strip())
    ok = r.returncode == 0
    print(f"--> {title}: {'PASS' if ok else f'FAIL (exit {r.returncode})'}")
    return ok


def check_card_hard_rules(card_path: Path, require_ui: bool):
    print("\n=== [硬门禁：元词污染 / 正则双字段 / 开场白 / UI 完整性] ===")
    raw = json.loads(card_path.read_text(encoding="utf-8"))
    data = raw.get("data", raw)
    entries = (data.get("character_book") or {}).get("entries") or []
    regexes = (data.get("extensions") or {}).get("regex_scripts") or data.get("regex_scripts") or []
    ui_list = (
        data.get("uiTemplates")
        or data.get("ui_templates")
        or (data.get("extensions") or {}).get("rp_hub_ui_templates")
        or (data.get("extensions") or {}).get("ui_templates")
        or []
    )
    first_mes = str(data.get("first_mes") or "")

    errors = []
    warnings = []

    # 1. Meta pollution scan across enabled entries (skip L0 protocol)
    meta_hits = []
    merged_hits = []
    garbled_hits = []
    low_eff_entries = []
    dup_para_entries = []
    cliche_entries = []
    seen_paras = {}
    order_seen = {}
    dup_orders = []
    total_raw_han = 0
    for e in entries:
        enabled = e.get("enabled", True) and not e.get("disabled", False)
        if not enabled:
            continue
        title = str(e.get("comment") or e.get("name") or "")
        pos = str(e.get("position") or "before_char")
        ord_val = e.get("order", e.get("insertion_order"))
        if ord_val is not None:
            bucket = (pos, ord_val)
            if bucket in order_seen:
                dup_orders.append(f"{pos}@{ord_val}: {order_seen[bucket]} / {title}")
            else:
                order_seen[bucket] = title
        content = str(e.get("content") or "")
        raw_h = han_count(content)
        total_raw_han += raw_h
        if GARBLED_RE.search(content):
            garbled_hits.append(title)
        if title.startswith(("L0", "[L0]", "【L0")):
            continue
        if raw_h >= 300:
            eff_h = effective_han(content)
            ratio = eff_h / raw_h if raw_h else 1.0
            if ratio < 0.70:
                low_eff_entries.append(f"{title} ({eff_h}/{raw_h}={ratio*100:.0f}%)")
        # Cross-entry duplicate paragraph check (anti template-padding / water injection)
        for para in re.split(r"\n\s*\n", content):
            norm = re.sub(r"\s+", "", para)
            if len(norm) >= 40:
                if norm in seen_paras and seen_paras[norm] != title:
                    dup_para_entries.append(f"{title} 重复了「{seen_paras[norm]}」的段落({len(norm)}字)")
                    break
                seen_paras[norm] = title
        cliches = EMPTY_CLICHE_RE.findall(content)
        if len(cliches) >= 3:
            cliche_entries.append(f"{title} ({','.join(dict.fromkeys(cliches))})")
        ms = META_POLLUTION_RE.findall(content)
        if ms:
            meta_hits.append((title, list(dict.fromkeys(ms))[:4]))
        clean_title = re.sub(r"^(?:\[?L\d+[a-z]?\]?|\[\w+\]|【[^】]+】)\s*", "", title).strip()
        if (
            not e.get("constant")
            and "关系" not in title
            and MERGED_ENTITY_RE.search(clean_title)
            and not clean_title.startswith(("世界", "地点", "人物", "剧情"))
        ):
            merged_hits.append(title)

    if meta_hits:
        errors.append(f"正文元词/章号污染 {len(meta_hits)} 条，示例：{meta_hits[:5]}")
    if garbled_hits:
        errors.append(f"正文含代理区/替换乱码字符 {len(garbled_hits)} 条，示例：{garbled_hits[:5]}")
    if dup_orders:
        warnings.append(f"同 position 下存在重复 order（可能静默合并）{len(dup_orders)} 处，示例：{dup_orders[:5]}")
    if low_eff_entries:
        errors.append(f"垃圾注水条拦截：逐条有效占比 <70% 共 {len(low_eff_entries)} 条，示例：{low_eff_entries[:5]}")
    if dup_para_entries:
        warnings.append(f"跨条重复模板段（疑似批量注水）{len(dup_para_entries)} 处，示例：{dup_para_entries[:5]}")
    if cliche_entries:
        warnings.append(f"空洞套话密集条目（风景优美/暗流涌动等 ≥3 处）{len(cliche_entries)} 条，示例：{cliche_entries[:5]}")
    if merged_hits:
        warnings.append(f"疑似多实体硬合并 {len(merged_hits)} 条，示例：{merged_hits[:5]}")

    # 2. Regex replacement == replaceString & markdownOnly/promptOnly mutual exclusion
    for r in regexes:
        nm = r.get("scriptName") or r.get("name") or r.get("id") or "(未命名正则)"
        if "replacement" in r and "replaceString" in r and r["replacement"] != r["replaceString"]:
            errors.append(f"正则「{nm}」replacement 与 replaceString 不一致")
        elif "replacement" not in r:
            errors.append(f"正则「{nm}」缺少 replacement 字段（RP-Hub 以 replacement 为准）")
        if r.get("markdownOnly") and r.get("promptOnly"):
            errors.append(f"正则「{nm}」markdownOnly 与 promptOnly 同时为 true")
        # Anti-swallow check: hide regex with replacement=="" using "|$" fallback swallows trailing prose on unclosed tag
        pat_str = str(r.get("findRegex") or r.get("regex") or "")
        rep_str = str(r.get("replacement") if "replacement" in r else r.get("replaceString", ""))
        if rep_str == "" and re.search(r"\|\$(?:\)|/[a-z]*$)", pat_str):
            warnings.append(f"正则「{nm}」为隐藏/清理正则且含 `|$` 兜底，若模型漏闭合标签可能吞掉后续正文")

    # 3. Raw HTML in first_mes check
    if "<html" in first_mes.lower() or "<style" in first_mes.lower() or "<script" in first_mes.lower():
        errors.append("first_mes 直接裸放了 HTML/CSS/JS，必须改为 ASCII 占位符 + 显示正则")

    # 4. Require complete UI kit when requested
    if require_ui:
        if not ui_list:
            errors.append("缺少 UI 模板（rp_hub_ui_templates / uiTemplates 为空）")
        else:
            for tpl in ui_list:
                if not isinstance(tpl, dict):
                    continue
                tname = tpl.get("name") or tpl.get("id") or "UI模板"
                thtml = str(tpl.get("htmlTemplate") or "")
                init_vars = set((tpl.get("initialVariableState") or {}).keys())
                schema_vars = set((tpl.get("variableSchema") or {}).keys())
                used_vars = set(VAR_PLACEHOLDER_RE.findall(thtml))
                if schema_vars and init_vars != schema_vars:
                    diff = sorted(init_vars ^ schema_vars)
                    errors.append(f"UI「{tname}」initialVariableState 与 variableSchema 不一致：{diff[:8]}")
                missing_in_schema = sorted(used_vars - (schema_vars or init_vars))
                if (schema_vars or init_vars) and missing_in_schema:
                    errors.append(f"UI「{tname}」模板使用了未声明变量：{missing_in_schema[:8]}")
        if len(regexes) < 4:
            errors.append(f"正则数量过少（{len(regexes)} 条），未达到开场+正文+样式+隐藏基础集")
        opening_regs = [
            r for r in regexes
            if r.get("enabled", True) and not r.get("disabled", False)
            and "<html" in str(r.get("replacement") or "").lower()
        ]
        if not opening_regs:
            errors.append("未检测到以 <html> 包裹的开场白显示正则（iframe 安全渲染路径）")
        else:
            for r in opening_regs:
                if INLINE_EVENT_RE.search(str(r.get("replacement") or "")):
                    nm = r.get("scriptName") or r.get("name") or "开场白正则"
                    errors.append(f"开场白正则「{nm}」存在内联事件处理器（须全部改用 addEventListener）")

    # 5. Soft publish-metadata check (creator_notes #tags & 大世界 size guard)
    cnotes = str(data.get("creator_notes") or "")
    hash_tags = re.findall(r"#[^\s#，,。；;]{1,20}", cnotes)
    if len(hash_tags) < 2:
        warnings.append(f"发布提示：creator_notes 当前仅 {len(hash_tags)} 个 #标签（广场投稿至少需要 2 个 #标签）")
    if any("大世界" in t for t in hash_tags) and total_raw_han < 100000:
        warnings.append(f"发布提示：标注了 #大世界 但世界书原始汉字仅 {total_raw_han}（广场要求 ≥100,000）")

    print(f"条目数: {len(entries)} | 正则数: {len(regexes)} | UI模板数: {len(ui_list)}")
    if warnings:
        print("WARN:")
        for w in warnings:
            print("  -", w)
    if errors:
        print("FAIL:")
        for err in errors:
            print("  -", err)
        return False
    print("--> 硬门禁: PASS")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("card", type=Path, help="成品卡 JSON 路径")
    ap.add_argument("--standard", type=Path, help="可选 card_standard.json")
    ap.add_argument("--reachability-out", type=Path, help="输出逐条可达性账本路径（默认同目录 _可达性账本.md）")
    ap.add_argument("--require-ui", action="store_true", help="强制要求开场白表单 + UI 终端 + 正则集齐全")
    ap.add_argument("--pack", type=Path, help="可选封面 PNG 路径，硬检全绿后自动封包双块 PNG")
    ap.add_argument("--out-png", type=Path, help="可选输出 PNG 路径（默认与 JSON 同名）")
    args = ap.parse_args()

    card = args.card.resolve()
    if not card.is_file():
        raise SystemExit(f"找不到卡文件: {card}")

    ok = True

    # 1. Hard rules (meta pollution, regex dual fields, first_mes, optional UI completeness)
    ok = check_card_hard_rules(card, args.require_ui) and ok

    # 2. Effective content >= 80% & word budget
    eff_cmd = [sys.executable, "-B", str(SCRIPTS_DIR / "verify_effective_content.py"), str(card)]
    if args.standard:
        eff_cmd += ["--standard", str(args.standard.resolve())]
    ok = run_step("有效内容与字数占比", eff_cmd) and ok

    # 3. Four-way UI sync check
    ok = run_step("UI 四路字段同步", [sys.executable, "-B", str(SCRIPTS_DIR / "sync_ui_fields.py"), str(card)]) and ok

    # 4. Static card audit (syntax / regex / first_mes trigger)
    ok = run_step("静态结构与正则语法审计", ["node", str(SCRIPTS_DIR / "pipeline" / "card_audit.cjs"), str(card)]) and ok

    # 5. Regex doctor
    ok = run_step("正则渲染与性能体检", ["node", str(SCRIPTS_DIR / "flow" / "regex-doctor.mjs"), str(card)]) and ok

    # 6. Soft readability / reachability ledger (never hard-fails mechanically; produces ledger for human/AI review)
    reach_out = args.reachability_out.resolve() if args.reachability_out else card.with_name(card.stem + "_可达性账本.md")
    reach_script = KR_SCRIPTS / "reachability_audit.py"
    if reach_script.is_file():
        run_step(
            "逐条可达性账本（供人工场景可读性复核，非机械否决）",
            [sys.executable, "-B", str(reach_script), str(card), "--out", str(reach_out)],
        )
        print(f"账本已写出: {reach_out}")

    if not ok:
        print("\n[GATE REJECTED] 存在硬门禁失败项，禁止交付与封包。")
        return 1

    if args.pack:
        cover = args.pack.resolve()
        out_png = args.out_png.resolve() if args.out_png else card.with_suffix(".png")
        packed = run_step(
            "双块 PNG 封包与回读校验",
            [sys.executable, "-B", str(SCRIPTS_DIR / "pack_card_png.py"), "--card", str(card), "--cover", str(cover), "-o", str(out_png), "--format", "dual"],
        )
        if not packed:
            return 1

    print("\n[GATE PASSED] 所有自动化硬门禁通过。请结合可达性账本完成人工场景复核，真机/流式未跑须如实标注未执行。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
