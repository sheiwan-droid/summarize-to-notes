#!/usr/bin/env python3
"""Extract locatable text for review; never assert completeness automatically."""
import argparse
import json
import sys
import zipfile
from html.parser import HTMLParser
from pathlib import Path


class HTMLText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.text = []
        self.media = False

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'noscript', 'template'):
            self.hidden += 1
        if tag in ('img', 'svg', 'canvas', 'iframe', 'video'):
            self.media = True
        if not self.hidden and tag in ('p', 'div', 'br', 'li', 'tr', 'h1', 'h2', 'h3', 'h4', 'section', 'article'):
            self.text.append('\n')

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript', 'template') and self.hidden:
            self.hidden -= 1
        if not self.hidden and tag in ('p', 'li', 'tr', 'h1', 'h2', 'h3', 'h4'):
            self.text.append('\n')

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)


def html_segments(raw, warnings):
    parser = HTMLText()
    parser.feed(raw)
    if parser.media:
        warnings.append('網頁含圖片或嵌入內容，文字擷取無法確認其內容。')
    warnings.append('需人工確認正文、動態內容、截斷、登入或付費狀態；不得僅憑頁面文字宣稱完整。')
    return [{'location': 'HTML 文字', 'text': ''.join(parser.text)}]


def extract(path):
    suffix = path.suffix.lower()
    warnings = ['擷取結果須由代理人核對完整性；此工具不會自行認證完整。']
    segments = []
    if suffix in ('.txt', '.md'):
        content = path.read_text(encoding='utf-8-sig')
        segments = [{'location': '全文', 'text': content}]
    elif suffix in ('.html', '.htm'):
        segments = html_segments(path.read_text(encoding='utf-8-sig'), warnings)
    elif suffix == '.pdf':
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise ValueError('缺少 pypdf，無法讀取 PDF；請先安裝必要套件。') from exc
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            raise ValueError('PDF 已加密，無法確認完整內容。')
        for index, page in enumerate(reader.pages, 1):
            segments.append({'location': f'第 {index} 頁', 'text': page.extract_text() or ''})
            if not segments[-1]['text'].strip():
                warnings.append(f'第 {index} 頁未擷取到文字，可能需要 OCR 或目視檢查。')
            if page.images:
                warnings.append(f'第 {index} 頁包含圖片，須核對圖片與圖表內容。')
        warnings.append('PDF 需逐頁確認文字、表格、圖片與閱讀順序，空白頁亦須辨認。')
    elif suffix == '.docx':
        try:
            from docx import Document
            from docx.oxml.ns import qn
            from docx.table import Table
            from docx.text.paragraph import Paragraph
        except ImportError as exc:
            raise ValueError('缺少 python-docx，無法讀取 Word；請先安裝必要套件。') from exc
        doc = Document(str(path))
        for child in doc.element.body.iterchildren():
            if child.tag == qn('w:p'):
                value = Paragraph(child, doc).text
                if value.strip():
                    segments.append({'location': f'段落 {len(segments)+1}', 'text': value})
            elif child.tag == qn('w:tbl'):
                table = Table(child, doc)
                value = '\n'.join('\t'.join(cell.text for cell in row.cells) for row in table.rows)
                segments.append({'location': f'表格 {len(segments)+1}', 'text': value})
        with zipfile.ZipFile(path) as archive:
            if any(name.startswith('word/media/') for name in archive.namelist()):
                warnings.append('Word 含圖片，須核對圖片內容。')
        warnings.append('須核對頁首、頁尾、註腳、文字方塊、修訂及表格等內容。')
    elif suffix == '.xlsx':
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise ValueError('缺少 openpyxl，無法讀取 Excel；請先安裝必要套件。') from exc
        book = load_workbook(path, read_only=True, data_only=False)
        try:
            for sheet in book.worksheets:
                rows = []
                for row in sheet.iter_rows():
                    cells = [f'{cell.coordinate}={cell.value}' for cell in row if cell.value is not None]
                    if cells:
                        rows.append(' | '.join(cells))
                segments.append({'location': f'工作表 {sheet.title}', 'text': '\n'.join(rows)})
        finally:
            book.close()
        with zipfile.ZipFile(path) as archive:
            if any(name.startswith(('xl/media/', 'xl/charts/')) for name in archive.namelist()):
                warnings.append('Excel 含圖像或圖表，須核對其內容。')
        warnings.append('公式以公式文字呈現，須核對計算值、隱藏資料、合併儲存格與圖表。')
    else:
        raise ValueError('不支援的格式；支援 TXT、Markdown、HTML、PDF、DOCX、XLSX。')
    if not segments or not any(x['text'].strip() for x in segments):
        raise ValueError('沒有可讀文字；無法確認來源完整，請提供可讀內容。')
    return {'source': path.name, 'format': suffix[1:], 'status': 'review_required', 'segments': segments, 'warnings': warnings}


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input_file')
    parser.add_argument('--stdin-html', action='store_true', help='Read UTF-8 HTML from stdin instead of a local file.')
    parser.add_argument('--text-output', help='Write extracted text only when the caller is allowed to save it; never overwrites an existing file.')
    args = parser.parse_args()
    try:
        if args.stdin_html:
            if args.input_file != '-':
                raise ValueError('使用 --stdin-html 時，輸入檔必須為 -。')
            warnings = ['擷取結果須由代理人核對完整性；此工具不會自行認證完整。']
            segments = html_segments(sys.stdin.buffer.read().decode('utf-8-sig'), warnings)
            if not segments[0]['text'].strip():
                raise ValueError('沒有可讀文字；無法確認來源完整，請提供可讀內容。')
            data = {'source': 'stdin', 'format': 'html', 'status': 'review_required', 'segments': segments, 'warnings': warnings}
        else:
            data = extract(Path(args.input_file))
        if args.text_output:
            output = Path(args.text_output)
            if output.resolve() == Path(args.input_file).resolve():
                raise ValueError('輸出不得覆蓋來源。')
            with output.open('x', encoding='utf-8', newline='') as stream:
                stream.write('\n\n'.join(segment['text'] for segment in data['segments']))
        print(json.dumps(data, ensure_ascii=False))
        return 0
    except Exception as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
