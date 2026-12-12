#!/usr/bin/env python3
"""真实CLI链：init→字数计划→原句包→写稿/审稿→门禁→构建→证据失效。无需网络和模型。"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from content_metrics import han_count

TEST_BASE = Path(os.environ.get('CARD_TOOLKIT_TEST_DIR', '${WORKSPACE}/制作文件夹/制卡工作流聚合_v4.2/测试'))

class RealProductionIntegration(unittest.TestCase):
    def setUp(self):
        TEST_BASE.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(prefix='real-integration-', dir=TEST_BASE)
        self.base = Path(self.tmp.name)
        self.project = self.base / 'project'
        self.source = self.base / '原句.txt'
        self.source.write_text('铜钥匙放在登记台上。\n来客用钥匙打开锁柜。\n', encoding='utf-8')
        self.run_cli('init_layered_card.py', str(self.project), '锁柜演练卡', '--preset', 'compact', '--strict-facts', '--no-sample-entries')
        self.sentences = {}
        self.entries = {}
        for task_id, word, quote, line in [('C01', '钥匙登记', '铜钥匙放在登记台上。', 1), ('C02', '锁柜记录', '来客用钥匙打开锁柜。', 2)]:
            statements = [quote, '管理员将木牌交到来客手里。', '来客把木牌放回左边的格子。']
            prefix = '## 当前现场\n\n' + ''.join(statements) + '\n\n## 人物处理\n\n'
            sentences = [f'{word}第{i}次登记时管理员翻开簿子核对门牌把新回执交给来客并说明锁柜里实际保存的材料。' for i in range(1, 40)]
            content = prefix
            for sentence in sentences:
                if han_count(content + sentence) <= 800:
                    content += sentence
            content += '记' * (800 - han_count(content))
            self.assertEqual(han_count(content), 800)
            fact_id = task_id + '_fact'
            fact_value = '登记台' if line == 1 else '打开锁柜'
            self.entries[task_id] = {
                'id': task_id, 'comment': word, 'category': '概念', 'content': content,
                'keys': [word], 'constant': False, 'position': 'after_char', 'depth': 0,
                'order': 9100 if line == 1 else 9110, 'scanDepth': 2, 'useRegex': False,
                'enabled': True,
                'quality': {
                    'fact_refs': {fact_id: {'value': fact_value, 'quote': quote}},
                    'new_facts': {fact_id: {'subject': word, 'field': '状态', 'version': '共通',
                                          'period': '共通', 'value': fact_value,
                                          'evidence': {'file': 'sources/原句.txt', 'line': line, 'quote': quote}}},
                    'trigger_check': {'positive': [word + '现在怎样'], 'negative': ['普通问候']}
                }
            }
            self.sentences[task_id] = statements
        self.intake = self.base / 'intake.json'
        data = {'card_name': '锁柜演练卡', 'preset': 'compact', 'target_total_chars': 1600,
                'tolerance_ratio': 0, 'sources': [{'id': 'source', 'path': str(self.source)}],
                'entries': [{'id': task_id, 'comment': e['comment'], 'category': '概念',
                             'template_id': 'concept-v4', 'scenario': '登记员核对材料并交还钥匙',
                             'must_facts': [self.sentences[task_id][0]],
                             'source_refs': [{'source_id': 'source', 'start_line': 1, 'end_line': 2}],
                             'target_chars': 800, 'representative': task_id == 'C01',
                             'dependencies': []} for task_id, e in self.entries.items()]}
        self.write_json(self.intake, data)
        self.run_cli('plan_card.py', 'prepare', '--root', str(self.project), '--intake', str(self.intake))

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod
    def write_json(path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')

    def run_cli(self, script, *args, expected=0):
        p = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts' / script), *args], cwd=ROOT,
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, expected, p.stdout + '\n' + p.stderr)
        return p.stdout

    def test_card_audit_cannot_be_combined_with_build(self):
        self.run_cli('validate_wangchuan_entry.py', '--root', str(self.project),
                     '--card', str(self.base / 'external.json'), '--build', expected=2)

    def test_real_pipeline_and_stale_source_invalidates_dependency(self):
        for task_id, e in self.entries.items():
            result = json.loads(self.run_cli('plan_card.py', 'next', '--root', str(self.project), '--limit', '1'))
            self.assertIn(task_id, json.dumps(result))
            self.write_json(self.project / 'src/entries' / (task_id + '.json'), e)
            self.run_cli('plan_card.py', 'update', '--root', str(self.project), '--task', task_id, '--state', 'review')
            review = self.base / ('review-' + task_id + '.json')
            self.write_json(review, {'task_id': task_id, 'verdict': 'pass', 'source_checked': True,
                                     'playable_sentences': self.sentences[task_id]})
            self.run_cli('plan_card.py', 'update', '--root', str(self.project), '--task', task_id, '--state', 'passed', '--review', str(review))
        output = self.project / 'outputs/锁柜演练卡_v1.0.json'
        self.run_cli('validate_wangchuan_entry.py', '--root', str(self.project), '--build', '--out', str(output))
        self.run_cli('verify_effective_content.py', str(output), '--standard', str(self.project / 'card_standard.json'))
        card = json.loads(output.read_text())
        self.assertEqual(len(card['data']['character_book']['entries']), 2)
        self.assertIn('strict_quality', card['data']['character_book']['entries'][0]['extensions'])
        self.assertEqual(sum(han_count(e['content']) for e in card['data']['character_book']['entries']), 1600)
        p = subprocess.run(['node', str(ROOT / 'scripts/pipeline/card_audit.cjs'), str(output)], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.run_cli('validate_wangchuan_entry.py', '--root', str(self.project), '--card', str(output))
        snapshot = self.project / 'sources/原句.txt'
        snapshot.chmod(0o644)
        snapshot.write_text('铜钥匙移到门后。\n来客没有打开锁柜。\n', encoding='utf-8')
        self.run_cli('plan_card.py', 'reconcile', '--root', str(self.project))
        plan = json.loads((self.project / 'production_plan.json').read_text())
        self.assertTrue(all(t['state'] == 'repair' for t in plan['tasks']))
        self.run_cli('validate_wangchuan_entry.py', '--root', str(self.project), '--build', '--out', str(output), expected=1)

if __name__ == '__main__':
    unittest.main()
