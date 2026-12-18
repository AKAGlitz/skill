#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""视觉基调一致性审计：从开场白、正文容器、UI 模板里抽色值，看它们是不是同一套。

发布门禁只规定了「视觉值必须来自本卡自己的视觉基调，并在宿主合成背景上复核」，
但没有自动化检查。本脚本只做静态统计，不证明最终渲染好看，也不替代 computed style。

用法：
  python3 -B scripts/style_palette_audit.py 卡.json [--json]
退出码：0 = 面之间至少有一个共用色且每面色数不过量；1 = 可疑。
"""
import json
import re
import sys
from collections import Counter

HEX = re.compile(r"#[0-9a-fA-F]{3,8}\b")
MAX_COLORS_PER_SURFACE = 20
MIN_SHARED = 1


def surfaces(card):
    data = card.get("data", card)
    ext = data.get("extensions") or {}
    out = {}
    for s in ext.get("regex_scripts") or []:
        name = s.get("name") or s.get("scriptName") or ""
        body = s.get("replacement") or s.get("replaceString") or ""
        if not body:
            continue
        if "开场" in name or "opening" in name.lower():
            out["开场白"] = body
        elif "容器" in name or "container" in name.lower():
            out["正文容器"] = body
    uis = data.get("uiTemplates") or []
    if uis:
        out["UI模板"] = uis[0].get("htmlTemplate") or ""
    return out


def audit(card):
    surf = surfaces(card)
    report = {"surfaces": {}, "shared": [], "warnings": [], "ok": True}
    sets = {}
    for name, text in surf.items():
        c = Counter(x.lower() for x in HEX.findall(text))
        sets[name] = set(c)
        report["surfaces"][name] = {
            "hex_total": sum(c.values()),
            "distinct": len(c),
            "top": c.most_common(8),
            "too_many": len(c) > MAX_COLORS_PER_SURFACE,
        }
        if len(c) > MAX_COLORS_PER_SURFACE:
            report["warnings"].append(f"{name}: {len(c)} 种色值，超过 {MAX_COLORS_PER_SURFACE}")
    if len(sets) >= 2:
        common = set.intersection(*sets.values())
        report["shared"] = sorted(common)
        if len(common) < MIN_SHARED:
            report["warnings"].append("各面之间没有共用色值，视觉基调可能不一致")
    report["ok"] = not report["warnings"] and all(not v["too_many"] for v in report["surfaces"].values())
    return report


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    card = json.load(open(args[0], encoding="utf-8"))
    r = audit(card)
    if "--json" in sys.argv:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print("视觉基调审计")
        for name, v in r["surfaces"].items():
            print(f"  {name}: {v['hex_total']} 处 / {v['distinct']} 种 | top {v['top'][:4]}")
        print("  共用色:", r["shared"] or "无")
        for w in r["warnings"]:
            print("  WARN:", w)
        print("  结论:", "OK" if r["ok"] else "CHECK")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
