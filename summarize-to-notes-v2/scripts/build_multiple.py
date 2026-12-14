#!/usr/bin/env python3
"""Build independently verified source notes and an optional attributed comparison."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import build_note


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'), parse_constant=lambda x: (_ for _ in ()).throw(ValueError('invalid JSON constant: ' + x)))


def nonempty(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(label + ' 必須是非空字串')
    return value.strip()


def path_at(base, value, label):
    return (base / nonempty(value, label)).resolve()


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch_json')
    args = parser.parse_args()
    temporary = None
    try:
        batch_path = Path(args.batch_json).resolve()
        batch = read_json(batch_path)
        if not isinstance(batch, dict) or not isinstance(batch.get('sources'), list) or not batch['sources']:
            raise ValueError('sources 必須是非空陣列')
        base = batch_path.parent
        sources, ids, protected, outputs = [], set(), {batch_path}, set()
        for item in batch['sources']:
            if not isinstance(item, dict):
                raise ValueError('每個來源必須是物件')
            sid = nonempty(item.get('id'), '來源 id')
            if sid in ids:
                raise ValueError('來源 id 重複：' + sid)
            ids.add(sid)
            manifest = path_at(base, item.get('manifest'), 'manifest')
            content = path_at(base, item.get('content'), 'content')
            output = path_at(base, item.get('output'), 'output')
            if output in outputs:
                raise ValueError('輸出路徑重複')
            outputs.add(output)
            protected.update((manifest, content))
            # Protect all readable originals, including those belonging to other entries.
            try:
                m = read_json(manifest)
                raw = m.get('source_file') if isinstance(m, dict) else None
                if isinstance(raw, str) and raw.strip() and raw != '-':
                    protected.add((manifest.parent / raw).resolve())
            except (OSError, UnicodeError, ValueError):
                pass  # That source will fail independently below.
            sources.append((sid, manifest, content, output))
        comparison = batch.get('comparison')
        if comparison is not None:
            if not isinstance(comparison, dict):
                raise ValueError('comparison 必須是物件')
            comp_input = path_at(base, comparison.get('content'), 'comparison.content')
            comp_output = path_at(base, comparison.get('output'), 'comparison.output')
            if comp_output in outputs:
                raise ValueError('輸出路徑重複')
            outputs.add(comp_output)
            protected.add(comp_input)
        if outputs & protected:
            raise ValueError('輸出路徑不得覆蓋任何來源、輸入或其他輸出')
        results, labels = [], {}
        for sid, manifest, content, output in sources:
            result = subprocess.run([sys.executable, str(Path(__file__).with_name('build_from_source.py')), str(manifest), str(content), str(output)], input='', capture_output=True, text=True, encoding='utf-8', errors='replace')
            if result.returncode:
                results.append({'id': sid, 'status': 'error', 'error': result.stderr.strip() or '來源處理失敗'})
            else:
                data = read_json(content)
                labels[sid] = data['source_name']
                results.append({'id': sid, 'status': 'ok', 'output': str(output)})
        report = {'sources': results, 'comparison': {'status': 'not_requested'}}
        if comparison is not None:
            try:
                data = read_json(comp_input)
                if not isinstance(data, dict):
                    raise ValueError('比較內容必須是物件')
                required = data.get('required_source_ids')
                if not isinstance(required, list) or len(required) < 2 or any(not isinstance(x, str) or not x.strip() for x in required) or len(set(required)) != len(required) or not set(required) <= ids:
                    raise ValueError('required_source_ids 必須列出至少兩個不同且存在的來源 id')
                missing = [sid for sid in required if sid not in labels]
                if missing:
                    report['comparison'] = {'status': 'blocked', 'error': '比較所需來源未通過：' + '、'.join(missing)}
                else:
                    def claim(obj):
                        if not isinstance(obj, dict):
                            raise ValueError('每項內容必須包含 text 與 source_ids')
                        value = nonempty(obj.get('text'), '比較內容')
                        refs = obj.get('source_ids')
                        if not isinstance(refs, list) or not refs or any(not isinstance(x, str) for x in refs) or len(set(refs)) != len(refs) or not set(refs) <= set(required):
                            raise ValueError('每項比較內容都必須標示有效來源 id')
                        return value + '（來源：' + '、'.join(labels[x] + ' [' + x + ']' for x in refs) + '）'
                    points = data.get('key_points')
                    sections = data.get('sections')
                    if not isinstance(points, list) or not isinstance(sections, list) or not sections:
                        raise ValueError('比較須提供 key_points 與 sections')
                    rendered_sections = []
                    for sec in sections:
                        if not isinstance(sec, dict) or not isinstance(sec.get('claims'), list) or not sec['claims']:
                            raise ValueError('每個章節須提供 claims')
                        rendered_sections.append({'heading': nonempty(sec.get('heading'), '章節標題'), 'body': [claim(c) for c in sec['claims']]})
                    used = set(data['one_liner'].get('source_ids', [])) if isinstance(data.get('one_liner'), dict) else set()
                    for obj in points + [c for sec in sections for c in sec['claims']]:
                        if isinstance(obj, dict) and isinstance(obj.get('source_ids'), list):
                            used.update(x for x in obj['source_ids'] if isinstance(x, str))
                    if set(required) != used:
                        raise ValueError('每個比較來源都必須至少被引用一次')
                    page_data = {'title': nonempty(data.get('title'), 'title'), 'source_name': '多來源綜合比較', 'one_liner': claim(data.get('one_liner')), 'key_points': [claim(x) for x in points], 'sections': rendered_sections, 'original_status': '各來源原文請參閱各自的筆記。'}
                    build_note.validate(page_data)
                    page = build_note.build(page_data)
                    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='', dir=comp_output.parent, delete=False) as stream:
                        temporary = Path(stream.name)
                        stream.write(page)
                    os.replace(temporary, comp_output)
                    report['comparison'] = {'status': 'ok', 'output': str(comp_output)}
            except (OSError, UnicodeError, ValueError, KeyError, TypeError, OverflowError) as error:
                report['comparison'] = {'status': 'error', 'error': str(error)}
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 2 if any(x['status'] != 'ok' for x in results) or report['comparison']['status'] in ('error', 'blocked') else 0
    except (OSError, UnicodeError, ValueError, TypeError, OverflowError) as error:
        print('error: ' + str(error), file=sys.stderr)
        return 2
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


if __name__ == '__main__':
    raise SystemExit(main())
