#!/usr/bin/env python3
"""共享质量门禁回归；只用中性合成素材，临时工程限指定测试目录。"""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import content_metrics as metrics
import validate_wangchuan_entry as validator
import verify_effective_content as verifier

TEST_BASE = Path("${WORKSPACE}/制作文件夹/制卡工作流聚合_v4.2/测试")
BODY = "门房把铜钥匙放在桌上。他看见窗外的信使便打开了门。"


class QualityGateTests(unittest.TestCase):
    def setUp(self):
        TEST_BASE.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix="quality-unit-", dir=TEST_BASE)
        self.root = Path(self.temp.name)
        (self.root / "src/entries").mkdir(parents=True)
        (self.root / "sources").mkdir()
        self.std = deepcopy(validator.DEFAULT_STD)
        self.std["targets"] = {}
        self.std["keywords"]["check_proper_noun_guidance"] = False
        self.std["budgets"]["effective_content_min_ratio"] = 0
        self.std["style_guards"]["ban_ruler_words"] = False
        validator.save_json(self.root / "card_standard.json", self.std)

    def tearDown(self):
        self.temp.cleanup()

    def entry(self, **extra):
        return {"comment": "中性条目", "category": "通用", "content": BODY,
                "keys": ["铜钥匙"], "constant": False, "position": "before_char",
                "depth": 0, "order": 10, "scanDepth": 2, **extra}

    def check(self, entry, ledger=None, commit=False, audit=True):
        return validator.check_entry(self.root, entry, self.std, ledger or {"facts": {}, "approved_entries": {}}, commit=commit, audit=audit, sources={})

    def card(self, entries):
        path = self.root / "card.json"
        validator.save_json(path, {"spec": "chara_card_v2", "data": {"name": "中性测试卡", "character_book": {"entries": entries}}})
        return path

    def cli(self, script, *args):
        command = (["node", str(SCRIPTS / script)] if script.endswith(".cjs") else [sys.executable, "-B", str(SCRIPTS / script)]) + list(map(str, args))
        return subprocess.run(command, cwd=self.root, capture_output=True, text=True, timeout=30)

    def test_shared_count_and_cross_entry_exact_dedup(self):
        entries = [self.entry(), self.entry(comment="第二条", content=BODY + "\n\n信使留下封好的信。")]
        summary = metrics.summarize_entries(entries)
        self.assertEqual(summary["total_raw_han"], metrics.han_count(BODY) * 2 + metrics.han_count("信使留下封好的信。"))
        self.assertEqual(summary["total_effective_han"], metrics.han_count(BODY + "信使留下封好的信。"))
        self.assertEqual(summary["exclusions"]["duplicate_han"], metrics.han_count(BODY))
        self.assertEqual(validator.effective_han(BODY), verifier.effective_han(BODY))
        self.assertEqual(validator.cross_entry_audit(entries, self.std)[2]["total_effective_han"], summary["total_effective_han"])
        report = self.cli("verify_effective_content.py", self.card(entries), "--standard", self.root / "card_standard.json", "--json")
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertEqual(json.loads(report.stdout)["total_raw_han"], summary["total_raw_han"])
        self.assertEqual(json.loads(report.stdout)["effective_ratio"], summary["effective_ratio"])

    def test_rule_sentence_and_narrative_rule_section_survive(self):
        text = "城门的规则由守门人讲清，信使照着规则递上木牌。"
        self.assertEqual(metrics.effective_han(text), metrics.han_count(text))
        self.assertEqual(metrics.effective_han("【规则】\n" + text), metrics.han_count(text))

    def test_disabled_variants_not_in_numerator_denominator_or_constant(self):
        entries = [self.entry(constant=True)] + [self.entry(comment=str(i), content="不可计入正文", constant=True, **flag) for i, flag in enumerate(({"enabled": False}, {"disable": True}, {"disabled": True}))]
        result = metrics.summarize_entries(entries)
        self.assertEqual(result["total_raw_han"], metrics.han_count(BODY))
        self.assertEqual(result["total_effective_han"], metrics.han_count(BODY))
        self.assertEqual(result["constant_han"], metrics.han_count(BODY))
        self.assertEqual(len(result["rows"]), 1)

    def test_raw_denominator_keeps_code_templates_protocol_and_duplicate(self):
        text = BODY + "\n\n```json\n{\"模板\":\"占据原始分母\"}\n```\n\n{{random::晴天::雨天}}\n\n【纯协议】\n输出应遵循固定接口。\n【现场】\n" + BODY
        result = metrics.summarize_entries([self.entry(content=text)])
        self.assertEqual(result["total_raw_han"], metrics.han_count(text))
        self.assertEqual(result["total_effective_han"], metrics.han_count(BODY))
        self.assertLess(result["effective_ratio"], 1)
        for key in ("code_template_han", "protocol_han", "heading_han", "duplicate_han"):
            self.assertGreater(result["exclusions"][key], 0)

    def character(self, prefix="欲望：找到信使。\n厌恶或恐惧：害怕门锁丢失。\n红线：不出卖同伴。"):
        self.std["character_template"] = {"require_three_elements": True, "required_markers": ["【外貌】", "【经历】"]}
        return self.entry(category="人物", content="【核心三要素】\n" + prefix + "\n【外貌】\n他穿灰色外衣。\n【经历】\n他守门多年。")

    def test_three_elements_each_nonempty_and_fear_alternative(self):
        self.assertFalse(self.check(self.character())[0]["errors"])
        self.assertFalse(self.check(self.character("欲望：找到信使。\n恐惧：害怕门锁丢失。\n演法红线：不出卖同伴。"))[0]["errors"])
        for bad in ("欲望：\n厌恶：怕门锁丢失。\n红线：不出卖同伴。", "欲望：找到信使。\n厌恶：\n红线：不出卖同伴。", "欲望：找到信使。\n恐惧：害怕门锁丢失。\n红线：", "欲望：无\n厌恶：怕门锁丢失。\n红线：不出卖同伴。", "欲望：（____）\n厌恶：怕门锁丢失。\n红线：不出卖同伴。"):
            with self.subTest(bad=bad):
                self.assertIn("缺少三要素", self.check(self.character(bad))[0]["errors"])

    def test_empty_required_section_and_placeholder_rejected(self):
        entry = self.character()
        entry["content"] = entry["content"].replace("他穿灰色外衣。", "")
        self.assertIn("人物骨架空节", self.check(entry)[0]["errors"])
        for slot in ("待补充", "(填入经历)", "【填写背景】", "{{}}", "{{random::}}"):
            self.assertIn("占位词未填", self.check(self.entry(content=BODY + slot))[0]["errors"])

    def test_user_and_nonempty_random_macros_are_legal(self):
        entry = self.entry(content=BODY + "他对{{user}}递上木牌。{{random::晴天::雨天}}")
        self.assertNotIn("占位词未填", self.check(entry)[0]["errors"])

    def test_locked_fact_source_is_reread_in_audit(self):
        source = self.root / "sources/facts.txt"
        source.write_text("铜钥匙放在桌上。\n", encoding="utf-8")
        fact = {"subject": "铜钥匙", "field": "位置", "value": "桌上", "version": "共通", "period": "共通", "evidence": {"file": "sources/facts.txt", "line": 1, "quote": "铜钥匙放在桌上。"}}
        entry = self.entry(quality={"fact_refs": {"key-location": {"value": "桌上", "quote": "门房把铜钥匙放在桌上。"}}})
        ledger = {"facts": {"key-location": fact}, "approved_entries": {}}
        self.assertNotIn("事实账本", self.check(entry, ledger)[0]["errors"])
        source.write_text("铜钥匙已经放进柜子。\n", encoding="utf-8")
        result = self.check(entry, ledger)[0]
        self.assertIn("事实账本", result["errors"])
        self.assertTrue(any("来源引文未匹配" in issue for issue in result["errors"]["事实账本"]))

    def test_quality_export_roundtrip_fingerprint(self):
        entry = self.entry(quality={"trigger_check": {"positive": ["请拿起铜钥匙"], "negative": ["门口无人"]}})
        built = validator.build_card(self.root, [entry], self.root / "built.json")
        exported = validator.load_json(built)["data"]["character_book"]["entries"][0]
        self.assertEqual(exported["extensions"]["strict_quality"], entry["quality"])
        self.assertEqual(validator.entry_fingerprint(entry), validator.entry_fingerprint(exported))
        self.assertEqual(validator.entry_quality(exported), entry["quality"])
        result, job, _ = self.check(exported)
        self.assertEqual(job["positive"], ["请拿起铜钥匙"])
        self.assertFalse(any("未覆盖" in warning for warning in result["warnings"]))
        validator.run_node_scan([(result, job, {})])
        self.assertFalse(result["errors"])

    def test_fingerprint_normalizes_build_defaults(self):
        entry = {"comment": "中性条目", "content": BODY, "keys": ["铜钥匙"], "quality": {"note": "原句链"}}
        exported = validator.load_json(validator.build_card(self.root, [entry], self.root / "built.json"))["data"]["character_book"]["entries"][0]
        self.assertEqual(validator.entry_fingerprint(entry), validator.entry_fingerprint(exported))

    def test_alias_conflicts_rejected_in_validator_and_audit(self):
        for a, b, left, right in (("order", "insertion_order", 10, 11), ("scanDepth", "scan_depth", 2, 3), ("useRegex", "use_regex", True, False)):
            entry = self.entry(**{a: left, b: right})
            self.assertIn("同义字段冲突", self.check(entry)[0]["errors"])
            proc = self.cli("pipeline/card_audit.cjs", self.card([entry]))
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("conflicting aliases", proc.stdout)
        self.assertNotIn("同义字段冲突", self.check(self.entry(order=10, insertion_order=10, scan_depth=2, useRegex=False, use_regex=False))[0]["errors"])

    def test_position_enum_and_depth(self):
        for position in validator.POSITIONS:
            self.assertNotIn("插入位置", self.check(self.entry(position=position))[0]["errors"])
        for position in (4, "unknown", "", None):
            self.assertIn("插入位置", self.check(self.entry(position=position))[0]["errors"])
        for depth in (-1, 1.5, True, "2", None):
            self.assertIn("插入深度", self.check(self.entry(position="at_depth", depth=depth))[0]["errors"])
        self.assertNotIn("插入深度", self.check(self.entry(position="at_depth", depth=0))[0]["errors"])

    def test_comma_regex_requires_valid_slash_flags_and_plain_rejected(self):
        for regex, key, expected in ((True, "/铜.{0,4}钥匙/i", 0), (True, "铜.{0,4}钥匙", 1), (True, "/铜.{0,4}钥匙/bad", 1), (False, "/铜.{0,4}钥匙/i", 1), (False, "铜，钥匙", 1)):
            entry = self.entry(keys=[key], useRegex=regex)
            proc = self.cli("pipeline/card_audit.cjs", self.card([entry]))
            self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
            self.assertEqual("触发词" in self.check(entry)[0]["errors"], bool(expected))

    def test_trigger_examples_missing_warn_not_keys_selftest(self):
        result, job, _ = self.check(self.entry())
        self.assertTrue(any("未覆盖" in warning for warning in result["warnings"]))
        self.assertEqual(job["positive"], [])
        self.assertEqual(job["negative"], [])
        validator.run_node_scan([(result, job, {})])
        self.assertFalse(result["errors"])

    def test_parent_child_location_keys_allow_intentional_context_coloading(self):
        entries = [
            self.entry(comment="蒙德国度", category="L2地点", keys=["蒙德", "晨曦酒庄"]),
            self.entry(comment="晨曦酒庄", category="L4地点", keys=["晨曦酒庄"]),
        ]
        errors, _, _ = validator.cross_entry_audit(entries, self.std)
        self.assertFalse(any("地点交错自触发风险" in error for error in errors), errors)

    def test_child_location_keys_cannot_include_parent_keys(self):
        entries = [
            self.entry(comment="蒙德国度", category="L2地点", keys=["蒙德"]),
            self.entry(comment="晨曦酒庄", category="L4地点", keys=["晨曦酒庄", "蒙德"]),
        ]
        errors, _, _ = validator.cross_entry_audit(entries, self.std)
        self.assertTrue(any("子条" in error and "包含父条" in error for error in errors), errors)

    def test_child_key_containing_parent_key_is_rejected(self):
        entries = [
            self.entry(comment="蒙德国度", category="L2地点", keys=["蒙德"]),
            self.entry(comment="晨曦酒庄", category="L4地点", keys=["晨曦酒庄·蒙德"]),
        ]
        errors, _, _ = validator.cross_entry_audit(entries, self.std)
        self.assertTrue(any("子条" in error and "包含父条" in error for error in errors), errors)

    def test_parent_child_location_keys_can_also_remain_independent(self):
        entries = [
            self.entry(comment="蒙德国度", category="L2地点", keys=["蒙德"]),
            self.entry(comment="晨曦酒庄", category="L4地点", keys=["晨曦酒庄"]),
        ]
        errors, _, _ = validator.cross_entry_audit(entries, self.std)
        self.assertFalse(errors, errors)

    def test_total_raw_target_default_tolerance_and_effective_min_preserved(self):
        entry = self.entry(content="甲" * 100)
        self.std["budgets"].update({"total_raw_target_chars": 100, "total_effective_min_chars": 90})
        for raw, expected in ((94, 1), (95, 0), (100, 0), (105, 0), (106, 1)):
            entry["content"] = "甲" * raw
            validator.save_json(self.root / "card_standard.json", self.std)
            errors, _, stats = validator.cross_entry_audit([entry], self.std)
            self.assertEqual(bool(errors), bool(expected), errors)
            self.assertEqual(stats["total_raw_han"], raw)
            proc = self.cli("verify_effective_content.py", self.card([entry]), "--standard", self.root / "card_standard.json")
            self.assertEqual(proc.returncode, expected, proc.stdout + proc.stderr)
        self.std["budgets"]["total_effective_min_chars"] = 101
        entry["content"] = "甲" * 100
        self.assertTrue(any("有效正文" in error for error in validator.cross_entry_audit([entry], self.std)[0]))

    def test_strict_category_is_report_only_with_original_denominator(self):
        entries = [self.entry(category="特化", comment="特化·天气", content="门房打开了窗户。"), self.entry(comment="日常", content=BODY)]
        proc = self.cli("verify_effective_content.py", self.card(entries), "--strict", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        strict = report["strict_category_report"]
        self.assertTrue(report["pass"])
        self.assertEqual(strict["total_raw_han"], report["total_raw_han"])
        self.assertLess(strict["effective_ratio"], report["effective_ratio"])
        self.assertTrue(strict["report_only"])

    def test_validator_cli_and_verify_default_metric_agree(self):
        entries = [self.entry(), self.entry(comment="第二条", content=BODY + "\n\n信使留下木牌。")]
        card_path = self.card(entries)
        audit_path = self.root / "audit.json"
        validator_proc = self.cli("validate_wangchuan_entry.py", "--root", self.root, "--card", card_path, "--report", audit_path)
        verify_proc = self.cli("verify_effective_content.py", card_path, "--json")
        self.assertEqual(validator_proc.returncode, 0, validator_proc.stdout + validator_proc.stderr)
        self.assertEqual(verify_proc.returncode, 0, verify_proc.stdout + verify_proc.stderr)
        stats, report = validator.load_json(audit_path)["stats"], json.loads(verify_proc.stdout)
        for key in ("total_raw_han", "total_effective_han", "effective_ratio", "constant_han"):
            self.assertEqual(stats[key], report[key])
        self.assertIn("仅估算", stats["measurement_scope"])


if __name__ == "__main__":
    unittest.main()
