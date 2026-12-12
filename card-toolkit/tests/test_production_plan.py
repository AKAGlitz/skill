#!/usr/bin/env python3
"""本地规划器单测；validator subprocess 用 mock，不代表真实集成验收。

python3 -m unittest discover -s tests -p 'test_production_plan.py' -v
测试临时项目只创建在指定制卡工作流测试目录。
"""

from copy import deepcopy
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import plan_card as planner

TEST_BASE = Path("${WORKSPACE}/制作文件夹/制卡工作流聚合_v4.2/测试")
BODY = "他把铜钥匙放在桌面上。她拿起钥匙转向门口。他伸手拦住她并指向柜子。"
SENTENCES = ["他把铜钥匙放在桌面上。", "她拿起钥匙转向门口。", "他伸手拦住她并指向柜子。"]


class ProductionPlanTests(unittest.TestCase):
    def setUp(self):
        TEST_BASE.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(prefix="production-unit-", dir=TEST_BASE)
        self.base = Path(self.temporary.name)
        self.root = self.base / "project"
        (self.root / "src/entries").mkdir(parents=True)
        (self.root / "sources").mkdir()
        self.standard = {
            "card_name": "中性测试卡", "preset": "standard", "budgets": {},
            "targets": {"人物": {"min_chars": 3000}, "概念": {"min_chars": 300},
                        "剧情": {"min_chars": 1500}},
        }
        self.write_json(self.root / "card_standard.json", self.standard)
        self.write_json(self.root / "src/facts_ledger.json", {"facts": {}, "approved_entries": {}})
        self.source = self.base / "reference.txt"
        self.source.write_text("# 钥匙\n铜钥匙存放在桌面上。\n她拿起铜钥匙走向门口。\n\n# 柜子\n他指向柜子拦住她。\n", encoding="utf-8")
        self.intake_path = self.base / "intake.json"
        self.intake = {
            "card_name": "中性测试卡", "preset": "standard", "target_total_chars": 6000,
            "sources": [{"id": "reference", "path": "reference.txt"}],
            "entries": [self.entry("a", representative=True), self.entry("b", representative=False)],
        }

    def tearDown(self):
        self.temporary.cleanup()

    @staticmethod
    def write_json(path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @staticmethod
    def entry(task_id, representative=False, category="人物", **extra):
        return {"id": task_id, "comment": f"[测试]{task_id}", "category": category,
                "template_id": "char-mask-v4", "scenario": "她拿起钥匙走向门口，他拦住她并指出柜子。",
                "must_facts": ["铜钥匙在桌上。", "他指向柜子。"],
                "source_refs": [{"source_id": "reference", "start_line": 2, "end_line": 3},
                                {"source_id": "reference", "start_line": 6, "end_line": 6}],
                "dependencies": [], "weight": 1, "representative": representative, **extra}

    def prepare(self, intake=None):
        self.write_json(self.intake_path, self.intake if intake is None else intake)
        return planner.prepare(self.root, self.intake_path)

    def plan(self):
        return planner.load_json(self.root / planner.PLAN_FILE)

    def draft(self, task_id):
        task = next(t for t in self.plan()["tasks"] if t["id"] == task_id)
        entry = {"comment": task["comment"], "category": task["category"], "content": BODY,
                 "keys": ["铜钥匙"], "position": 4, "depth": 1, "order": 10, "scanDepth": 2}
        path = self.root / task["entry_path"]
        self.write_json(path, entry)
        return path, entry

    def review(self, file_task_id, **extra):
        path = self.base / f"review-{file_task_id}.json"
        self.write_json(path, {"task_id": file_task_id, "verdict": "pass", "source_checked": True,
                               "playable_sentences": SENTENCES, **extra})
        return path

    def mocked_validator(self, command, **kwargs):
        # 模拟当前 validator 成功时批准实际条目指纹的副作用。
        entry_path = self.root / command[-1]
        entry = planner.load_json(entry_path)
        ledger_path = self.root / "src/facts_ledger.json"
        ledger = planner.load_json(ledger_path)
        ledger["approved_entries"][entry["comment"]] = planner.validator_module().entry_fingerprint(entry)
        self.write_json(ledger_path, ledger)
        return subprocess.CompletedProcess(command, 0, stdout="mock validator PASS\n", stderr="")

    def pass_task(self, task_id):
        planner.update(self.root, task_id, "writing")
        self.draft(task_id)
        planner.update(self.root, task_id, "review")
        with patch.object(planner.subprocess, "run", side_effect=self.mocked_validator):
            return planner.update(self.root, task_id, "passed", self.review(task_id))

    def test_template_recipe_is_embedded_and_unknown_id_rejected(self):
        self.prepare()
        task = planner.load_json(self.root / 'production_tasks/a.json')
        self.assertIn('【面具机制】', task['recipe']['sections'])
        self.intake['entries'][0]['template_id'] = 'unknown'
        with self.assertRaises(planner.PlanError):
            self.prepare()

    def test_budget_sum_and_floor_without_compressing_characters(self):
        self.intake["target_total_chars"] = 11001
        self.intake["entries"][0]["weight"] = 2
        self.prepare()
        tasks = self.plan()["tasks"]
        self.assertEqual(sum(t["target_chars"] for t in tasks), 11001)
        self.assertEqual([t["target_chars"] for t in tasks], [6334, 4667])
        self.assertTrue(all(t["target_chars"] >= 3000 for t in tasks))
        self.assertTrue(all(sum(c["target_chars"] for c in t["chunks"]) == t["target_chars"] for t in tasks))
        self.assertTrue(all(1500 <= c["target_chars"] <= 2500 for t in tasks for c in t["chunks"]))
        standard = planner.load_json(self.root / "card_standard.json")
        self.assertEqual(standard["targets"], self.standard["targets"])
        self.assertEqual(standard["budgets"]["total_raw_target_chars"], 11001)
        self.assertEqual(standard["budgets"]["total_raw_tolerance_ratio"], 0.05)

    def test_explicit_target_and_remaining_weights(self):
        self.intake["target_total_chars"] = 10000
        self.intake["entries"][0]["target_chars"] = 3500
        self.prepare()
        self.assertEqual([t["target_chars"] for t in self.plan()["tasks"]], [3500, 6500])

    def test_all_explicit_targets_must_close_exactly(self):
        self.intake["target_total_chars"] = 7000
        for entry in self.intake["entries"]:
            entry["target_chars"] = 3000
        with self.assertRaisesRegex(planner.PlanError, "全部显式"):
            self.prepare()
        self.assertFalse((self.root / planner.PLAN_FILE).exists())

    def test_oversmall_and_explicit_below_floor_rejected(self):
        self.intake["target_total_chars"] = 5999
        with self.assertRaisesRegex(planner.PlanError, "不压人物"):
            self.prepare()
        self.intake["target_total_chars"] = 6000
        self.intake["entries"][0]["target_chars"] = 2999
        with self.assertRaisesRegex(planner.PlanError, "低于"):
            self.prepare()
        self.intake["entries"][0].pop("target_chars")
        self.intake["entries"][0]["min_chars"] = 4000
        with self.assertRaisesRegex(planner.PlanError, "不足"):
            self.prepare()

    def test_invalid_required_inputs(self):
        cases = [
            ("sources", []), ("target_total_chars", True), ("target_total_chars", -1),
            ("tolerance_ratio", 1), ("tolerance_ratio", float("nan")),
            ("chunk_chars", 1000), ("card_name", "另一张卡"), ("preset", "other"),
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                intake = deepcopy(self.intake)
                intake[field] = value
                with self.assertRaises(planner.PlanError):
                    self.prepare(intake)
        self.assertEqual(list((self.root / "sources").iterdir()), [])

    def test_invalid_entry_fields_and_safe_filename(self):
        cases = [("id", "../escape"), ("id", "."), ("must_facts", []), ("must_facts", [""]),
                 ("scenario", " "), ("source_refs", []), ("weight", 0), ("weight", -1),
                 ("weight", float("inf")), ("representative", "yes"), ("template_id", {}),
                 ("category", "未知")]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                intake = deepcopy(self.intake)
                intake["entries"][0][field] = value
                with self.assertRaises(planner.PlanError):
                    self.prepare(intake)

    def test_invalid_refs_and_blank_material_rejected(self):
        cases = [{"source_id": "missing", "start_line": 1, "end_line": 1},
                 {"source_id": "reference", "start_line": 0, "end_line": 1},
                 {"source_id": "reference", "start_line": 3, "end_line": 2},
                 {"source_id": "reference", "start_line": 2, "end_line": 99},
                 {"source_id": "reference", "start_line": True, "end_line": 1},
                 {"source_id": "reference", "start_line": 4, "end_line": 4}]
        for ref in cases:
            with self.subTest(ref=ref):
                intake = deepcopy(self.intake)
                intake["entries"][0]["source_refs"] = [ref]
                with self.assertRaises(planner.PlanError):
                    self.prepare(intake)

    def test_exact_excerpt_lines_and_source_hashes(self):
        original = self.source.read_bytes()
        self.prepare()
        task = planner.load_json(self.root / "production_tasks/a.json")
        self.assertEqual(task["source_refs"][0]["lines"], [
            {"line": 2, "text": "铜钥匙存放在桌面上。"}, {"line": 3, "text": "她拿起铜钥匙走向门口。"}])
        self.assertEqual(task["source_refs"][1]["lines"], [{"line": 6, "text": "他指向柜子拦住她。"}])
        self.assertEqual(self.source.read_bytes(), original)
        source = self.plan()["sources"]["reference"]
        self.assertEqual(source["sha256"], planner.file_hash(self.root / source["snapshot_path"]))
        self.assertEqual(source["line_count"], 6)
        self.assertEqual(source["chunks"][-1]["end_line"], 6)
        self.assertNotIn("text", source["chunks"][0])
        self.assertTrue((self.root / "coverage.json").exists())

    def test_large_source_index_only_selected_excerpt(self):
        self.source.write_text("# 素材\n" + "无关行。\n" * 5000 + "目标事实。\n", encoding="utf-8")
        for entry in self.intake["entries"]:
            entry["source_refs"] = [{"source_id": "reference", "start_line": 5002, "end_line": 5002}]
        self.prepare()
        task = planner.load_json(self.root / "production_tasks/a.json")
        self.assertEqual(task["source_refs"][0]["lines"], [{"line": 5002, "text": "目标事实。"}])
        self.assertGreater(len(self.plan()["sources"]["reference"]["chunks"]), 20)
        self.assertNotIn("无关行", json.dumps(task, ensure_ascii=False))

    def test_source_same_name_different_content_never_overwritten(self):
        destination = self.root / "sources/reference.txt"
        destination.write_text("旧素材不能覆盖。\n", encoding="utf-8")
        with self.assertRaisesRegex(planner.PlanError, "拒绝覆盖"):
            self.prepare()
        self.assertEqual(destination.read_text(encoding="utf-8"), "旧素材不能覆盖。\n")
        self.assertFalse((self.root / planner.PLAN_FILE).exists())

    def test_source_invalid_utf8_and_empty_rejected(self):
        self.source.write_bytes(b"\xff\n")
        with self.assertRaisesRegex(planner.PlanError, "UTF-8"):
            self.prepare()
        self.source.write_bytes(b"")
        with self.assertRaisesRegex(planner.PlanError, "为空"):
            self.prepare()

    def test_sample_dependencies_and_cycle_detection(self):
        self.prepare()
        self.assertEqual(self.plan()["tasks"][1]["dependencies"], ["a"])
        with self.assertRaisesRegex(planner.PlanError, "依赖"):
            planner.update(self.root, "b", "writing")
        self.assertEqual([t["id"] for t in planner.next_tasks(self.root, 2)["tasks"]], ["a"])
        self.assertEqual(planner.next_tasks(self.root, 2)["tasks"], [])
        cycle_root = self.base / "cycle"
        (cycle_root / "src/entries").mkdir(parents=True)
        (cycle_root / "sources").mkdir()
        self.write_json(cycle_root / "card_standard.json", self.standard)
        self.write_json(cycle_root / "src/facts_ledger.json", {"approved_entries": {}})
        intake = deepcopy(self.intake)
        intake["entries"][0]["dependencies"] = ["b"]
        self.write_json(self.intake_path, intake)
        with self.assertRaisesRegex(planner.PlanError, "循环"):
            planner.prepare(cycle_root, self.intake_path)

    def test_missing_representative_and_unknown_dependencies(self):
        self.intake["entries"][0]["representative"] = False
        with self.assertRaisesRegex(planner.PlanError, "缺少"):
            self.prepare()
        self.intake["entries"][0]["representative"] = True
        self.intake["entries"][0]["dependencies"] = ["does-not-exist"]
        with self.assertRaisesRegex(planner.PlanError, "不存在"):
            self.prepare()

    def test_inflight_limit_and_manual_pause_resume(self):
        self.intake["target_total_chars"] = 12000
        self.intake["entries"] = [self.entry(i, representative=True) for i in ("a", "b", "c", "d")]
        self.prepare()
        self.assertEqual(planner.next_tasks(self.root, 2)["claimed"], 2)
        self.assertEqual(planner.next_tasks(self.root, 2)["claimed"], 0)
        with self.assertRaisesRegex(planner.PlanError, "最多"):
            planner.update(self.root, "c", "writing")
        planner.update(self.root, "c", "repair")
        self.draft("c")
        with self.assertRaisesRegex(planner.PlanError, "最多"):
            planner.update(self.root, "c", "review")
        before = planner.status(self.root)
        self.assertEqual(before["states"]["writing"], 2)
        self.assertIn("a", before["reconcile"]["interrupted_writing"])
        planner.update(self.root, "a", "writing")
        self.assertIn("restart/resume", self.plan()["tasks"][0]["history"][-1]["reason"])
        planner.update(self.root, "a", "repair")
        self.assertEqual(planner.next_tasks(self.root, 1)["tasks"][0]["id"], "a")
        for invalid in (0, 3, True):
            with self.assertRaises(planner.PlanError):
                planner.next_tasks(self.root, invalid)

    def test_prepare_idempotent_preserves_progress_refuses_changed_input(self):
        self.prepare()
        planner.next_tasks(self.root)
        before = self.plan()
        result = self.prepare()
        self.assertEqual(result["result"], "existing")
        self.assertEqual(self.plan(), before)
        self.intake["target_total_chars"] = 7000
        with self.assertRaisesRegex(planner.PlanError, "拒绝重置"):
            self.prepare()
        self.assertEqual(self.plan(), before)

    def test_passed_requires_review_three_real_unique_prose_sentences(self):
        self.prepare()
        planner.next_tasks(self.root)
        self.draft("a")
        invalid_reviews = [
            {"playable_sentences": SENTENCES[:2]},
            {"playable_sentences": [SENTENCES[0]] * 3},
            {"playable_sentences": [SENTENCES[0], SENTENCES[1], "不存在的正文句。"]},
            {"playable_sentences": ["铜钥匙", SENTENCES[1], SENTENCES[2]]},
            {"task_id": "b"}, {"source_checked": False}, {"verdict": "fail"},
        ]
        with patch.object(planner.subprocess, "run") as gate:
            with self.assertRaisesRegex(planner.PlanError, "--review"):
                planner.update(self.root, "a", "passed")
            for changes in invalid_reviews:
                with self.subTest(changes=changes):
                    with self.assertRaises(planner.PlanError):
                        planner.update(self.root, "a", "passed", self.review("a", **changes))
            gate.assert_not_called()
        self.assertEqual(self.plan()["tasks"][0]["state"], "writing")

    def test_code_and_rule_section_cannot_supply_playable_sentences(self):
        self.prepare()
        planner.next_tasks(self.root)
        path, entry = self.draft("a")
        for content in (f"```json\n{BODY}\n```", f"## 写作规则\n{BODY}"):
            with self.subTest(content=content):
                entry["content"] = content
                self.write_json(path, entry)
                with self.assertRaisesRegex(planner.PlanError, "完整句"):
                    planner.update(self.root, "a", "passed", self.review("a"))

    def test_quoted_dialogue_sentences_are_accepted_as_real_prose(self):
        self.prepare()
        planner.next_tasks(self.root)
        path, entry = self.draft("a")
        sentences = ["他推开门说：“钥匙在这里。”", "她捧起钥匙问：“柜子在哪里？”", "他指向窗边说：“跟我过来。”"]
        entry["content"] = "".join(sentences)
        self.write_json(path, entry)
        with patch.object(planner.subprocess, "run", side_effect=self.mocked_validator):
            result = planner.update(self.root, "a", "passed", self.review("a", playable_sentences=sentences))
        self.assertEqual(result["state"], "passed")

    def test_failed_validator_never_passed(self):
        self.prepare()
        planner.next_tasks(self.root)
        self.draft("a")
        with patch.object(planner.subprocess, "run", return_value=subprocess.CompletedProcess([], 1, "FAIL test", "")):
            with self.assertRaisesRegex(planner.PlanError, "退出码 1"):
                planner.update(self.root, "a", "passed", self.review("a"))
        task = self.plan()["tasks"][0]
        self.assertEqual(task["state"], "writing")
        self.assertIsNone(task["proof"])
        self.assertFalse((self.root / "production_reviews/a.json").exists())

    def test_validator_success_without_ledger_fingerprint_rejected(self):
        self.prepare()
        planner.next_tasks(self.root)
        self.draft("a")
        with patch.object(planner.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "PASS mock", "")):
            with self.assertRaisesRegex(planner.PlanError, "entry_fingerprint"):
                planner.update(self.root, "a", "passed", self.review("a"))
        self.assertNotEqual(self.plan()["tasks"][0]["state"], "passed")

    def test_passed_proof_and_dependent_becomes_ready(self):
        self.prepare()
        result = self.pass_task("a")
        self.assertEqual(result["state"], "passed")
        proof = result["proof"]
        self.assertEqual(proof["entry_sha256"], planner.file_hash(self.root / "src/entries/a.json"))
        self.assertEqual(proof["review_sha256"], planner.file_hash(self.root / proof["review_path"]))
        self.assertEqual(proof["source_hashes"]["reference"], planner.file_hash(self.root / "sources/reference.txt"))
        self.assertEqual(planner.reconcile(self.root)["stale"], [])
        self.assertEqual(planner.next_tasks(self.root)["tasks"][0]["id"], "b")

    def test_reconcile_body_key_placement_change_repairs_downstream(self):
        for field, value in (("content", BODY + "她把门关上。"), ("keys", ["柜子"]), ("position", 3)):
            with self.subTest(field=field):
                if not (self.root / planner.PLAN_FILE).exists():
                    self.prepare()
                self.pass_task("a")
                self.pass_task("b")
                path = self.root / "src/entries/a.json"
                entry = planner.load_json(path)
                entry[field] = value
                self.write_json(path, entry)
                result = planner.reconcile(self.root)
                self.assertEqual(result["stale"], ["a"])
                self.assertEqual(result["repair"], ["a", "b"])
                self.assertTrue(all(t["state"] == "repair" and t["proof"] is None for t in self.plan()["tasks"]))

    def test_reconcile_missing_or_changed_review(self):
        self.prepare()
        self.pass_task("a")
        review = self.root / "production_reviews/a.json"
        review.unlink()
        self.assertEqual(planner.reconcile(self.root)["repair"], ["a", "b"])
        self.pass_task("a")
        self.write_json(review, {"verdict": "not pass"})
        self.assertEqual(planner.status(self.root)["completed"], 0)
        self.assertEqual(self.plan()["tasks"][0]["state"], "repair")

    def test_reconcile_changed_source_snapshot(self):
        self.prepare()
        self.pass_task("a")
        snapshot = self.root / "sources/reference.txt"
        snapshot.chmod(0o644)
        snapshot.write_text("被修改的来源。\n", encoding="utf-8")
        result = planner.reconcile(self.root)
        self.assertEqual(result["repair"], ["a", "b"])
        self.assertIn("hash", result["reasons"]["a"])
        with self.assertRaisesRegex(planner.PlanError, "hash"):
            planner.next_tasks(self.root)

    def test_reconcile_missing_ledger_approval(self):
        self.prepare()
        self.pass_task("a")
        self.write_json(self.root / "src/facts_ledger.json", {"approved_entries": {}})
        self.assertEqual(planner.reconcile(self.root)["repair"], ["a", "b"])

    def test_status_raw_count_unplanned_and_remaining(self):
        self.prepare()
        self.draft("a")
        self.write_json(self.root / "src/entries/unplanned.json", {"content": "另一个条目。ABC123"})
        report = planner.status(self.root)
        self.assertEqual(report["completed"], 0)
        self.assertEqual(report["total_tasks"], 2)
        self.assertEqual(report["actual_raw_chars"], planner.han_chars(BODY) + 5)
        self.assertEqual(report["remaining_raw_chars"], 6000 - planner.han_chars(BODY) - 5)
        self.assertEqual(len(report["unplanned_entries"]), 1)

    def test_project_lock_prevents_concurrent_mutation(self):
        with planner.project_lock(self.root):
            with self.assertRaisesRegex(planner.PlanError, "其它进程"):
                self.prepare()
        self.assertFalse((self.root / ".production_plan.lock").exists())

    def test_exited_process_lock_recovered_without_reassigning_writing(self):
        self.prepare()
        planner.next_tasks(self.root)
        lock = self.root / ".production_plan.lock"
        self.write_json(lock, {"pid": 99999999, "created_at": "old"})
        self.assertEqual(planner.next_tasks(self.root)["claimed"], 0)
        self.assertEqual(self.plan()["tasks"][0]["state"], "writing")
        self.assertFalse(lock.exists())

    def test_cli_contract_and_intake_example_can_prepare(self):
        example = SCRIPTS.parent / "templates/production_intake.example.json"
        data = planner.load_json(example)
        self.standard["card_name"] = data["card_name"]
        self.write_json(self.root / "card_standard.json", self.standard)
        result = planner.prepare(self.root, example)
        self.assertEqual(result["target_sum"], data["target_total_chars"])
        # CLI parser/输出测试不使用 mock subprocess 冒称真实 validator。
        with patch("sys.stdout") as output:
            self.assertEqual(planner.main(["status", "--root", str(self.root)]), 0)
            self.assertTrue(output.write.called)
        with patch("sys.stderr"):
            self.assertEqual(planner.main(["update", "--root", str(self.root), "--task", "unknown", "--state", "writing"]), 1)


if __name__ == "__main__":
    unittest.main()
