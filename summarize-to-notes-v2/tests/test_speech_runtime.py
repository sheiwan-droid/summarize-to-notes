import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SpeechRuntimeTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node.js is required')
    def test_delayed_voice_missing_voice_and_local_preference(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'note.html'
            result = subprocess.run([sys.executable, str(ROOT/'scripts/build_note.py'), str(ROOT/'examples/demo-content.json'), str(output)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            check = subprocess.run(['node', str(ROOT/'tests/test_speech_runtime.js'), str(output)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(check.returncode, 0, check.stderr)


if __name__ == '__main__':
    unittest.main()
