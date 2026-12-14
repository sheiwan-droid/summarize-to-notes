import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'build_multiple.py'


class MultipleSourcesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.data = json.loads((ROOT / 'examples/demo-content.json').read_text(encoding='utf-8'))
        self.data.pop('original_text')
        self.batch = {'sources': []}
        for n in (1, 2):
            self.write(f'source{n}.txt', f'原始來源 {n}')
            self.write_json(f'manifest{n}.json', {'status': 'complete', 'evidence': '完整讀取', 'source_file': f'source{n}.txt', 'save_permission': 'allowed'})
            self.data['source_name'] = f'來源 {n}'
            self.write_json(f'content{n}.json', self.data)
            self.batch['sources'].append({'id': f's{n}', 'manifest': f'manifest{n}.json', 'content': f'content{n}.json', 'output': f'note{n}.html'})
        self.comparison = {'title': '比較', 'required_source_ids': ['s1', 's2'], 'one_liner': {'text': '共同重點', 'source_ids': ['s1', 's2']}, 'key_points': [{'text': f'重點 {i}', 'source_ids': ['s1' if i % 2 else 's2']} for i in range(3)], 'sections': [{'heading': '比較內容', 'claims': [{'text': '來源 1 的主張', 'source_ids': ['s1']}, {'text': '來源 2 的主張', 'source_ids': ['s2']}]}]}

    def write(self, name, text):
        (self.root / name).write_text(text, encoding='utf-8')

    def write_json(self, name, data):
        self.write(name, json.dumps(data, ensure_ascii=False))

    def run_batch(self):
        self.write_json('batch.json', self.batch)
        return subprocess.run([sys.executable, str(SCRIPT), str(self.root / 'batch.json')], capture_output=True, text=True, encoding='utf-8')

    def enable_comparison(self):
        self.write_json('comparison.json', self.comparison)
        self.batch['comparison'] = {'content': 'comparison.json', 'output': 'compare.html'}

    def test_default_separate_notes(self):
        result = self.run_batch()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['comparison']['status'], 'not_requested')
        self.assertTrue((self.root / 'note1.html').exists())
        self.assertTrue((self.root / 'note2.html').exists())
        self.assertFalse((self.root / 'compare.html').exists())

    def test_partial_failure_blocks_comparison_and_preserves_previous_files(self):
        self.enable_comparison()
        self.write_json('manifest2.json', {'status': 'unknown', 'evidence': '未確認'})
        self.write('note2.html', '舊筆記')
        self.write('compare.html', '舊比較')
        result = self.run_batch()
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertEqual([s['status'] for s in report['sources']], ['ok', 'error'])
        self.assertEqual(report['comparison']['status'], 'blocked')
        self.assertIn('s2', report['comparison']['error'])
        self.assertTrue((self.root / 'note1.html').exists())
        self.assertEqual((self.root / 'note2.html').read_text(encoding='utf-8'), '舊筆記')
        self.assertEqual((self.root / 'compare.html').read_text(encoding='utf-8'), '舊比較')

    def test_comparison_attribution_and_html_escaping(self):
        self.comparison['sections'][0]['claims'][0]['text'] = '<script>alert(1)</script>'
        self.enable_comparison()
        result = self.run_batch()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        page = (self.root / 'compare.html').read_text(encoding='utf-8')
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;（來源：來源 1 [s1]）', page)
        self.assertIn('來源 2 [s2]', page)

    def test_unattributed_claim_rejected(self):
        self.comparison['sections'][0]['claims'][0]['source_ids'] = []
        self.enable_comparison()
        result = self.run_batch()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)['comparison']['status'], 'error')
        self.assertFalse((self.root / 'compare.html').exists())

    def test_cross_source_overwrite_is_rejected_before_writes(self):
        self.batch['sources'][0]['output'] = 'source2.txt'
        result = self.run_batch()
        self.assertEqual(result.returncode, 2)
        self.assertIn('覆蓋', result.stderr)
        self.assertEqual((self.root / 'source2.txt').read_text(encoding='utf-8'), '原始來源 2')
        self.assertFalse((self.root / 'note2.html').exists())

    def test_duplicate_output_is_rejected(self):
        self.batch['sources'][1]['output'] = 'note1.html'
        result = self.run_batch()
        self.assertEqual(result.returncode, 2)
        self.assertIn('重複', result.stderr)


if __name__ == '__main__':
    unittest.main()
