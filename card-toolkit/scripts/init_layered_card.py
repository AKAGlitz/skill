#!/usr/bin/env python3
"""按忘川分层交错导引预设模板初始化角色卡工程。

用法：
  python3 init_layered_card.py <工程目录> <卡名> [--preset standard|compact] [--strict-facts] [--no-sample-entries]
"""

import argparse
import json
import os
from pathlib import Path


def write_text_atomic(path, text):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(text, encoding='utf-8')
    os.replace(temporary, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_dir", type=Path, help="新建工程目录")
    parser.add_argument("card_name", type=str, help="角色卡名称")
    parser.add_argument("--preset", choices=["standard", "compact"], default="standard")
    parser.add_argument("--strict-facts", action="store_true", help="开启双向事实账本硬校验")
    parser.add_argument("--no-sample-entries", action="store_true", help="只建目录与配置，不生成示例占位条目")
    args = parser.parse_args()

    toolkit_root = Path(__file__).resolve().parent.parent
    preset_path = toolkit_root / "templates" / "layered_interleaved_preset.json"
    std_path = toolkit_root / "templates" / "card_standard.example.json"

    dst = args.project_dir.resolve()
    if dst.exists() and any(dst.iterdir()):
        raise SystemExit(f"FAIL: 目标目录非空 -> {dst}")

    for sub in ["sources", "src/entries", "outputs/backup", "preview"]:
        (dst / sub).mkdir(parents=True, exist_ok=True)

    # 1. Write card_standard.json
    std = json.loads(std_path.read_text(encoding="utf-8"))
    std["card_name"] = args.card_name
    std["preset"] = args.preset
    std["strict_facts"]["require_facts_ledger"] = bool(args.strict_facts)
    write_text_atomic(dst / "card_standard.json", json.dumps(std, ensure_ascii=False, indent=2) + "\n")

    # 2. Write empty facts_ledger.json
    ledger = {
        "timeline": {},
        "rules": [],
        "facts": {},
        "approved_entries": {},
        "forbidden_conflicts": {},
    }
    write_text_atomic(dst / "src" / "facts_ledger.json", json.dumps(ledger, ensure_ascii=False, indent=2) + "\n")

    # 3. Write card meta files
    write_text_atomic(dst / "card_meta.json",
        json.dumps(
            {
                "name": args.card_name,
                "description": "",
                "personality": "",
                "scenario": "",
                "first_mes": "",
                "creator_notes": "",
                "tags": [],
                "regex_scripts": [],
                "ui_templates": [],
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
    )

    # 3.5 Copy starter ui_config.json for build_ui_kit.py
    ui_example = toolkit_root / "templates" / "ui_kit" / "ui_config.example.json"
    if ui_example.is_file():
        ui_cfg = json.loads(ui_example.read_text(encoding="utf-8"))
        ui_cfg["title"] = f"{args.card_name} · 入场档案"
        write_text_atomic(dst / "ui_config.json", json.dumps(ui_cfg, ensure_ascii=False, indent=2) + "\n")

    # 3.6 Copy S1 system-view templates (mechanism_map.md & alignment_table.md)
    for tpl_name, out_name in (
        ("mechanism_map.example.md", "机制图谱.md"),
        ("alignment_table.example.md", "系统对齐表.md"),
    ):
        src_tpl = toolkit_root / "templates" / tpl_name
        if src_tpl.is_file():
            write_text_atomic(dst / out_name, src_tpl.read_text(encoding="utf-8"))

    # 4. Populate layered interleaved preset entries if requested
    count = 0
    if not args.no_sample_entries:
        presets = json.loads(preset_path.read_text(encoding="utf-8"))["presets"]
        slots = presets[args.preset]["slots"]
        for slot in slots:
            entry = {k: v for k, v in slot.items() if k != "file"}
            entry["enabled"] = True
            entry["secondary_keys"] = []
            entry["selective"] = False
            entry["probability"] = 100
            entry["useProbability"] = True
            entry["scope"] = "character"
            write_text_atomic(dst / "src" / "entries" / slot["file"],
                json.dumps(entry, ensure_ascii=False, indent=2) + "\n"
            )
            count += 1

    print(f"OK: 已按预设 [{args.preset}] 初始化工程 -> {dst}")
    print(f"  - 配置文件: {dst / 'card_standard.json'}")
    print(f"  - 事实账本: {dst / 'src' / 'facts_ledger.json'} (strict_facts={args.strict_facts})")
    print(f"  - 预设槽位: {count} 条 -> {dst / 'src' / 'entries'}")


if __name__ == "__main__":
    main()
