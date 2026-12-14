import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'summarize-to-notes-v2'


class ManualPackageTests(unittest.TestCase):
    def test_zip_install_and_existing_output_protection(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'release'
            command = [sys.executable, str(ROOT / 'scripts/package_uploads.py'), str(out)]
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
            skill_zip = out / f'{NAME}-skill.zip'
            plugin_zip = out / f'{NAME}-plugin.zip'
            with zipfile.ZipFile(skill_zip) as skill, zipfile.ZipFile(plugin_zip) as plugin:
                self.assertIsNone(skill.testzip())
                self.assertIsNone(plugin.testzip())
                for rel in ('SKILL.md', 'references/content-contract.md', 'references/source-input.md', 'references/youtube.md', 'references/podcast.md', 'references/multiple-sources.md', 'scripts/build_note.py', 'scripts/build_from_source.py', 'scripts/build_multiple.py', 'scripts/extract_document.py', 'scripts/check_youtube_source.py', 'scripts/check_podcast_source.py', 'scripts/transcribe_podcast.py', 'requirements.txt', 'requirements-podcast-asr.txt'):
                    self.assertEqual(skill.read(f'{NAME}/{rel}'),
                                     plugin.read(f'{NAME}/skills/{NAME}/{rel}'))
                self.assertIn(f'{NAME}/plugin.json', plugin.namelist())
                skill.extractall(Path(tmp) / 'installed')
            installed = Path(tmp) / 'installed' / NAME
            result = Path(tmp) / 'note.html'
            run = subprocess.run([sys.executable, str(installed / 'scripts/build_note.py'),
                                  str(installed / 'examples/demo-content.json'), str(result)],
                                 capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(result.read_text(encoding='utf-8'), (ROOT / 'demo-note.html').read_text(encoding='utf-8'))
            before = skill_zip.read_bytes()
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(skill_zip.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
