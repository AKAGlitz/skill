#!/usr/bin/env python3
"""启用世界书content静态汉字计数，与validator默认口径共用；不证明语义质量。
用法：python3 -B scripts/verify_effective_content.py PATH [--strict] [--standard PATH]
--strict 额外报告剥除特化/体位整类的量，不改变默认门禁或退出码。
"""
import argparse
import json
from pathlib import Path
import re
from content_metrics import han_count, prose_paragraphs, effective_han, summarize_entries


def load_entries(card):
    root = card.get("data") or card
    book = root.get("character_book") or root
    entries = book.get("entries") or []
    return list(entries.values()) if isinstance(entries, dict) else entries


def strict_report(entries, raw):
    retained, excluded_raw = [], 0
    for entry in entries:
        if entry.get("enabled") is False or entry.get("disable") is True or entry.get("disabled") is True:
            continue
        name = entry.get("comment") or entry.get("name") or ""
        category = entry.get("category") or (entry.get("extensions") or {}).get("category") or ""
        if re.match(r"^(?:特化|体位)(?:·|$)", name) or category in ("特化", "体位", "NSFW特化", "玩法特化", "动作特化"):
            excluded_raw += han_count(entry.get("content") or "")
        else:
            retained.append(entry)
    metrics = summarize_entries(retained)
    return {"total_raw_han": raw, "total_effective_han": metrics["total_effective_han"],
            "effective_ratio": metrics["total_effective_han"] / raw if raw else 1.0,
            "category_excluded_raw_han": excluded_raw, "report_only": True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--standard", type=Path)
    parser.add_argument("--json", action="store_true", help="输出可比较的静态计数报告")
    args = parser.parse_args(argv)
    card = json.loads(args.path.read_text(encoding="utf-8-sig"))
    entries = load_entries(card)
    # 未显式指定时与validator一致：当前工程工作目录card_standard.json，否则默认标准。
    standard_path = args.standard or Path.cwd() / "card_standard.json"
    standard = json.loads(standard_path.read_text(encoding="utf-8-sig")) if standard_path.exists() else {}
    budgets = standard.get("budgets") or {}
    metrics = summarize_entries(entries)
    raw, effective = metrics["total_raw_han"], metrics["total_effective_han"]
    errors = []
    minimum_ratio = budgets.get("effective_content_min_ratio", 0.80)
    if raw and metrics["effective_ratio"] < minimum_ratio:
        errors.append(f"有效占比 {metrics['effective_ratio']:.1%} < {minimum_ratio:.1%}")
    minimum_total = budgets.get("total_effective_min_chars", 0)
    if minimum_total and effective < minimum_total:
        errors.append(f"有效正文 {effective} < {minimum_total}")
    target = budgets.get("total_raw_target_chars")
    tolerance = budgets.get("total_raw_tolerance_ratio", 0.05)
    if target is not None:
        if type(target) not in (int, float) or target < 0 or type(tolerance) not in (int, float) or not 0 <= tolerance <= 1:
            errors.append("总原始目标与容差配置非法")
        elif not target * (1 - tolerance) <= raw <= target * (1 + tolerance):
            errors.append(f"原始content汉字 {raw} 不在目标 {target} ±{tolerance:.1%} 范围")
    report = {**metrics, "pass": not errors, "errors": errors,
              "measurement_scope": "静态计数，不是语义质量证明；--strict只作额外报告"}
    if args.strict:
        report["strict_category_report"] = strict_report(entries, raw)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"{'PASS' if not errors else 'FAIL'} 原始启用content汉字={raw} | 有效汉字={effective} | 有效占比={metrics['effective_ratio']:.1%} | 常驻汉字={metrics['constant_han']}")
        print("剔除量：", json.dumps(metrics["exclusions"], ensure_ascii=False))
        for error in errors:
            print("ERROR:", error)
        if args.strict:
            strict = report["strict_category_report"]
            print(f"STRICT额外报告：原始分母={raw}，有效={strict['total_effective_han']}，占比={strict['effective_ratio']:.1%}；不改变默认判定")
        print(report["measurement_scope"])
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
