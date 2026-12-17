import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('package_plugins', ROOT / 'scripts' / 'package_plugins.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class PluginPackageTests(unittest.TestCase):
    def test_both_manifests_share_current_skill_and_built_archive_runs(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / 'package'
            plugin, archive = module.build(output)
            codex = json.loads((plugin / 'plugin.json').read_text(encoding='utf-8'))
            claude = json.loads((plugin / '.claude-plugin' / 'plugin.json').read_text(encoding='utf-8'))
            self.assertEqual((codex['name'], codex['version']), (claude['name'], claude['version']))
            with zipfile.ZipFile(archive) as z:
                base = f'{module.NAME}/skills/{module.NAME}/'
                self.assertEqual(z.read(base + 'SKILL.md'), (ROOT / 'SKILL.md').read_bytes())
                self.assertNotIn(base + 'scripts/package_release.py', z.namelist())
                for folder in ('references', 'scripts', 'examples'):
                    for original in (ROOT / folder).rglob('*'):
                        if original.is_file() and '__pycache__' not in original.parts and original.name not in ('package_plugins.py', 'package_release.py', 'package_uploads.py') and original.suffix != '.pyc':
                            self.assertEqual(z.read(base + folder + '/' + original.relative_to(ROOT / folder).as_posix()), original.read_bytes())
                z.extractall(Path(td) / 'extracted')
            extracted = Path(td) / 'extracted' / module.NAME / 'skills' / module.NAME
            result = Path(td) / 'result.html'
            run = subprocess.run([sys.executable, str(extracted / 'scripts' / 'build_note.py'),
                                  str(extracted / 'examples' / 'demo-content.json'), str(result)],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertNotIn('互動式記憶測驗', result.read_text(encoding='utf-8'))

    def test_refuses_to_overwrite_nonempty_output(self):
        with tempfile.TemporaryDirectory() as td:
            marker = Path(td) / 'keep.txt'
            marker.write_text('keep', encoding='utf-8')
            with self.assertRaises(ValueError): module.build(td)
            self.assertEqual(marker.read_text(encoding='utf-8'), 'keep')


if __name__ == '__main__':
    unittest.main()
