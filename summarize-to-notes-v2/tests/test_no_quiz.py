import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NoQuizTests(unittest.TestCase):
    def test_legacy_quizzes_are_not_published(self):
        data=json.loads((ROOT/'examples/demo-content.json').read_text(encoding='utf-8'))
        data['quiz']=[{'question':'UNIQUE_QUIZ_QUESTION','answer':'UNIQUE_QUIZ_ANSWER'}]
        data['memory']={'analogy':'Retained analogy', 'quiz':[{'q':'UNIQUE_LEGACY_QUESTION','a':'UNIQUE_LEGACY_ANSWER'}]}
        with tempfile.TemporaryDirectory() as td:
            source=Path(td)/'source.json'; out=Path(td)/'out.html'
            source.write_text(json.dumps(data),encoding='utf-8')
            run=subprocess.run([sys.executable,str(ROOT/'scripts/build_note.py'),str(source),str(out)],capture_output=True,text=True)
            self.assertEqual(run.returncode,0,run.stderr)
            page=out.read_text(encoding='utf-8')
            for value in ('UNIQUE_QUIZ_QUESTION','UNIQUE_QUIZ_ANSWER','UNIQUE_LEGACY_QUESTION','UNIQUE_LEGACY_ANSWER','互動式記憶測驗'):
                self.assertNotIn(value,page)
            self.assertIn('Retained analogy',page)


if __name__ == '__main__':
    unittest.main()
