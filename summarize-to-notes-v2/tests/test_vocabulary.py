import copy
import html
import importlib.util
import json
import re
import unittest
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_note', ROOT / 'scripts/build_note.py')
build_note = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_note)


class VocabularyTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'examples/demo-content.json').read_text(encoding='utf-8'))

    def page(self, data):
        build_note.validate(data)
        return build_note.build(data)

    def test_language_defaults_and_explicit_override(self):
        for language, expected in [('en', True), ('en-US', True), ('ja', True), ('zh', False), ('fr', False), ('', False)]:
            with self.subTest(language=language):
                data = copy.deepcopy(self.data); data['source_lang'] = language
                self.assertEqual('英日中單字與例句' in self.page(data), expected)
        self.data['source_lang'] = 'zh'; self.data['include_vocab'] = True
        self.assertIn('英日中單字與例句', self.page(self.data))
        self.data['source_lang'] = 'en'; self.data['include_vocab'] = False
        self.assertNotIn('英日中單字與例句', self.page(self.data))

    def test_safe_encoded_dictionary_links_and_chinese_no_speech(self):
        self.data['vocab'][0].update(en='ice cream & tea', ja='学習 / 日本語', zh='測試')
        page = self.page(self.data)
        links = [html.unescape(x) for x in re.findall(r'<a class="dictionary" href="([^"]+)"', page)]
        self.assertEqual(parse_qs(urlsplit(links[0]).query)['q'], ['ice cream & tea'])
        self.assertEqual(unquote(urlsplit(links[1]).path), '/search/学習 / 日本語')
        self.assertEqual(urlsplit(links[0]).hostname, 'dictionary.cambridge.org')
        self.assertEqual(urlsplit(links[1]).hostname, 'jisho.org')
        self.assertNotIn('data-lang="zh"', page)
        self.assertIn('rel="noopener noreferrer"', page)
        self.assertIn('此裝置目前沒有可用的', page)
        self.assertNotRegex(page, r'<(?:iframe|img|link|script)[^>]+(?:jisho\.org|dictionary\.cambridge\.org)')

    def test_example_provenance_and_escaping(self):
        for origin, label in [('source', '來源例句'), ('learning', '學習例句'), ('unknown', '例句（來源未標明）')]:
            self.data['vocab'][0].update(example='<script>demo</script>', example_origin=origin)
            page=self.page(self.data)
            self.assertIn(label, page)
            self.assertIn('&lt;script&gt;demo&lt;/script&gt;', page)
            self.assertNotIn('<script>demo</script>', page)
        del self.data['vocab'][0]['example_origin']
        self.assertIn('例句（來源未標明）', self.page(self.data))

    def test_invalid_fields_fail(self):
        self.data['include_vocab'] = 'yes'
        with self.assertRaises(ValueError): build_note.validate(self.data)
        del self.data['include_vocab']
        self.data['vocab'][0]['example_origin'] = 'made_up'
        with self.assertRaises(ValueError): build_note.validate(self.data)


if __name__ == '__main__':
    unittest.main()
