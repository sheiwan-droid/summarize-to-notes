import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from reportlab.pdfgen import canvas

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'extract_document.py'


class DocumentExtractionTests(unittest.TestCase):
    def call(self, path):
        return subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True, encoding='utf-8')

    def test_html_can_be_processed_from_stdin_without_a_source_file(self):
        result = subprocess.run([sys.executable, str(SCRIPT), '-', '--stdin-html'], input='<article><h1>標題</h1><p>正文</p></article>', capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertIn('正文', data['segments'][0]['text'])
        self.assertEqual(data['status'], 'review_required')

    def test_text_and_html_require_review_and_ignore_script(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for name, value in [('a.txt', '完整文字'), ('a.html', '<h1>標題</h1><script>不應當成來源內容</script><p>正文</p><img src="x">')]:
                with self.subTest(name=name):
                    path = root / name
                    path.write_text(value, encoding='utf-8')
                    result = self.call(path)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    data = json.loads(result.stdout)
                    self.assertEqual(data['status'], 'review_required')
                    self.assertNotIn('不應當成來源內容', data['segments'][0]['text'])
                    if name.endswith('.html'):
                        self.assertTrue(any('圖片' in x for x in data['warnings']))

    def test_pdf_empty_page_warns_and_page_locations_remain(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'pages.pdf'
            pdf = canvas.Canvas(str(path))
            pdf.drawString(60, 700, 'First page')
            pdf.showPage()
            pdf.showPage()
            pdf.save()
            result = self.call(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual([s['location'] for s in data['segments']], ['第 1 頁', '第 2 頁'])
            self.assertTrue(any('第 2 頁未擷取' in x for x in data['warnings']))
            self.assertEqual(data['status'], 'review_required')

    def test_docx_and_xlsx_preserve_tables_and_cell_addresses(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            doc = Document()
            doc.add_paragraph('主題')
            table = doc.add_table(rows=1, cols=2)
            table.cell(0, 0).text = '項目'
            table.cell(0, 1).text = '內容'
            word = root / 'test.docx'
            doc.save(word)
            data = json.loads(self.call(word).stdout)
            self.assertTrue(any('項目\t內容' in s['text'] for s in data['segments']))
            workbook = Workbook()
            workbook.active.title = '資料'
            workbook.active['B3'] = '金額'
            workbook.active['C3'] = '=1+2'
            excel = root / 'test.xlsx'
            workbook.save(excel)
            data = json.loads(self.call(excel).stdout)
            self.assertIn('工作表 資料', data['segments'][0]['location'])
            self.assertIn('B3=金額', data['segments'][0]['text'])
            self.assertIn('C3==1+2', data['segments'][0]['text'])
            self.assertTrue(any('公式' in x for x in data['warnings']))

    def test_invalid_input_reports_clean_error(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'broken.pdf'
            path.write_bytes(b'not a pdf')
            result = self.call(path)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)

    def test_text_output_never_overwrites_existing_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'input.txt'
            output = root / 'output.txt'
            source.write_text('原始來源', encoding='utf-8')
            output.write_text('既有資料', encoding='utf-8')
            result = subprocess.run([sys.executable, str(SCRIPT), str(source), '--text-output', str(output)], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 2)
            self.assertEqual(output.read_text(encoding='utf-8'), '既有資料')


if __name__ == '__main__':
    unittest.main()
