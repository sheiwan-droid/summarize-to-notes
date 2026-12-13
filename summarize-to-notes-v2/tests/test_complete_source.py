import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'build_from_source.py'


class CompleteSourceTests(unittest.TestCase):
    def test_source_can_be_supplied_without_saving_a_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = json.loads((ROOT / 'examples' / 'demo-content.json').read_text(encoding='utf-8'))
            data.pop('original_text', None)
            (root / 'content.json').write_text(json.dumps(data), encoding='utf-8')
            (root / 'manifest.json').write_text(json.dumps({'status': 'complete', 'evidence': '完整文字已讀取', 'source_file': '-', 'save_permission': 'unknown'}), encoding='utf-8')
            result = subprocess.run([sys.executable, str(SCRIPT), str(root / 'manifest.json'), str(root / 'content.json'), str(root / 'note.html')], input='不存入原文', capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn('不存入原文', (root / 'note.html').read_text(encoding='utf-8'))

    def test_invalid_notice_fails_cleanly_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'source.txt').write_text('完整來源', encoding='utf-8')
            data = json.loads((ROOT / 'examples' / 'demo-content.json').read_text(encoding='utf-8'))
            data.pop('original_text', None)
            data['notice'] = None
            (root / 'content.json').write_text(json.dumps(data), encoding='utf-8')
            (root / 'manifest.json').write_text(json.dumps({'status': 'complete', 'evidence': '讀畢', 'source_file': 'source.txt', 'save_permission': 'unknown'}), encoding='utf-8')
            output = root / 'note.html'
            output.write_text('原有筆記', encoding='utf-8')
            result = subprocess.run([sys.executable, str(SCRIPT), str(root / 'manifest.json'), str(root / 'content.json'), str(output)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
            self.assertEqual(output.read_text(encoding='utf-8'), '原有筆記')

    def test_complete_source_respects_permission_and_preserves_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source.txt'
            original = '原始文字 <script>\r\n第二行'
            source.write_bytes(original.encode('utf-8'))
            data = json.loads((ROOT / 'examples' / 'demo-content.json').read_text(encoding='utf-8'))
            data.pop('original_text', None)
            data['source_name'] = '使用者提供的來源'
            content = root / 'content.json'
            content.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            manifest = root / 'manifest.json'
            output = root / 'note.html'
            for permission in ('allowed', 'unknown'):
                with self.subTest(permission=permission):
                    manifest.write_text(json.dumps({'status': 'complete', 'evidence': '逐頁核對', 'source_file': source.name, 'save_permission': permission}, ensure_ascii=False), encoding='utf-8')
                    result = subprocess.run([sys.executable, str(SCRIPT), str(manifest), str(content), str(output)], capture_output=True, text=True, encoding='utf-8')
                    self.assertEqual(result.returncode, 0, result.stderr)
                    page = output.read_text(encoding='utf-8')
                    self.assertIn('逐頁核對', page)
                    if permission == 'allowed':
                        self.assertIn('原始文字 &lt;script&gt;&#13;\n第二行', page)
                    else:
                        self.assertNotIn('原始文字', page)
                        self.assertIn('原文保存權限未確認', page)

    def test_unconfirmed_source_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest = root / 'source.json'
            manifest.write_text(json.dumps({'status': 'unknown', 'evidence': '頁數未知'}), encoding='utf-8')
            output = root / 'note.html'
            output.write_text('既有內容', encoding='utf-8')
            result = subprocess.run([sys.executable, str(SCRIPT), str(manifest), str(ROOT / 'examples' / 'demo-content.json'), str(output)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 2)
            self.assertIn('完整性', result.stderr)
            self.assertEqual(output.read_text(encoding='utf-8'), '既有內容')
