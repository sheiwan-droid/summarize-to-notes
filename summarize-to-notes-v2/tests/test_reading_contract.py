import importlib.util
import re
import unittest
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_note', ROOT / 'scripts/build_note.py')
build_note = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_note)


class ReadingContractTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'examples/demo-content.json').read_text(encoding='utf-8'))
        self.page = build_note.build(self.data)

    def test_magazine_and_dark_preferences_are_in_generated_output(self):
        self.assertIn('main{max-width:820px}', self.page)
        self.assertIn("prefs.theme==='light'?'':'dark'", self.page)
        self.assertIn('localStorage.setItem(key', self.page)
        self.assertIn('catch(e){}', self.page)

    def test_single_print_control_and_original_collapsed(self):
        nav = re.search(r'<nav\b.*?</nav>', self.page, re.S).group()
        self.assertEqual(nav.count('data-print='), 1)
        self.assertIn('列印筆記', nav)
        self.assertIn('<details><summary>完整原文', self.page)
        self.assertIn('main>section:not(.original):not(.toc)', self.page)
        self.assertIn("window.addEventListener('afterprint',restorePrint)", self.page)

    def test_scroll_tracking_and_viewport_present(self):
        self.assertIn("window.addEventListener('scroll',queue,{passive:true})", self.page)
        self.assertIn("root.classList.contains('mode-source')", self.page)
        self.assertIn('name="viewport"', self.page)
        self.assertIn('@media(max-width:700px)', self.page)


if __name__ == '__main__':
    unittest.main()
