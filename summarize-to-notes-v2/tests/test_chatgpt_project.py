import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ProjectCompatibilityTests(unittest.TestCase):
    def test_flat_resources_and_direct_original_merge(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            files = [ROOT / 'scripts/build_note.py', ROOT / 'references/content-contract.md',
                     ROOT / 'references/workflow.md', ROOT / 'examples/demo-content.json']
            for source in files:
                shutil.copy2(source, root / source.name)
                self.assertGreater(len((root / source.name).read_bytes()), 0)
            data = json.loads((root / 'demo-content.json').read_text(encoding='utf-8'))
            data.pop('original_text', None)
            data['title'] = '<script>unsafe()</script>'
            content = root / 'content.json'
            content.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            original = '\n原文 <script>不能執行</script>\r\n次行 & 結尾\n'
            (root / 'original.txt').write_bytes(original.encode('utf-8'))
            output = root / 'notes.html'
            run = subprocess.run([sys.executable, str(root / 'build_note.py'), str(content),
                                  str(output), '--original-file', str(root / 'original.txt')],
                                 cwd=root, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            page = output.read_text(encoding='utf-8')
            self.assertNotIn('<script>unsafe()</script>', page)
            self.assertEqual(html.unescape(re.search(r'<pre>(.*?)</pre>', page, re.S).group(1)), original)


if __name__ == '__main__':
    unittest.main()
