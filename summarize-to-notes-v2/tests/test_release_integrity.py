import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'summarize-to-notes-v2'


class ReleaseIntegrityTests(unittest.TestCase):
    def test_all_skill_files_match_across_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'uploads'
            result = subprocess.run([sys.executable, str(ROOT/'scripts/package_uploads.py'), str(out)], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            with zipfile.ZipFile(out/(NAME+'-skill.zip')) as skill, zipfile.ZipFile(out/(NAME+'-plugin.zip')) as plugin:
                self.assertIsNone(skill.testzip()); self.assertIsNone(plugin.testzip())
                sprefix=NAME+'/'; pprefix=NAME+'/skills/'+NAME+'/'
                skill_files={n[len(sprefix):]:skill.read(n) for n in skill.namelist() if not n.endswith('/')}
                plugin_files={n[len(pprefix):]:plugin.read(n) for n in plugin.namelist() if n.startswith(pprefix) and not n.endswith('/')}
                self.assertEqual(skill_files,plugin_files)
                for name in list(skill_files)+plugin.namelist():
                    self.assertFalse(name.startswith(('/', '\\')) or '..' in name.replace('\\','/').split('/'), name)

    def test_complete_release_preserves_existing_zip(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'release.zip'; out.write_bytes(b'existing')
            result=subprocess.run([sys.executable,str(ROOT/'scripts/package_release.py'),str(out)],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(out.read_bytes(),b'existing')

    def test_complete_release_contains_both_install_archives_and_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'release.zip'
            result=subprocess.run([sys.executable,str(ROOT/'scripts/package_release.py'),str(out)],capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            with zipfile.ZipFile(out) as z:
                self.assertIsNone(z.testzip())
                for path in ('README.md','INSTALLATION.md','TEST_REPORT.md','demo-note.html',
                             'dist/summarize-to-notes-v2-skill.zip','dist/summarize-to-notes-v2-plugin.zip'):
                    self.assertIn(NAME+'/'+path,z.namelist())


if __name__=='__main__': unittest.main()
