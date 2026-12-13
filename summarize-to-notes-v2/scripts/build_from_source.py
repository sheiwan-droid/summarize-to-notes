#!/usr/bin/env python3
"""Build a note only after the caller records source coverage and save permission."""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

import build_note


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_manifest')
    parser.add_argument('content_json')
    parser.add_argument('output_html')
    args = parser.parse_args()
    temporary = None
    try:
        manifest_path = Path(args.source_manifest).resolve()
        content_path = Path(args.content_json).resolve()
        output = Path(args.output_html).resolve()
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
        if not isinstance(manifest, dict) or manifest.get('status') != 'complete':
            raise ValueError('來源完整性未確認或來源不完整，停止製作')
        evidence = manifest.get('evidence')
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError('來源完整性須提供判定依據')
        path_value = manifest.get('source_file')
        if not isinstance(path_value, str) or not path_value.strip():
            raise ValueError('必須提供完整來源文字檔')
        permission = manifest.get('save_permission')
        if permission not in ('allowed', 'denied', 'unknown'):
            raise ValueError('必須明確記錄原文保存權限')
        source = None if path_value == '-' else Path(path_value)
        if source is not None:
            if not source.is_absolute():
                source = manifest_path.parent / source
            source = source.resolve()
        if output in (manifest_path, content_path, source):
            raise ValueError('輸出路徑不得覆蓋來源或輸入')
        if source is None:
            original = sys.stdin.buffer.read().decode('utf-8')
        else:
            with source.open(encoding='utf-8', newline='') as stream:
                original = stream.read()
        if not original.strip():
            raise ValueError('來源文字為空')
        data = json.loads(content_path.read_text(encoding='utf-8'), parse_constant=lambda v: build_note.fail(f'invalid JSON constant: {v}'))
        if not isinstance(data, dict) or 'original_text' in data:
            raise ValueError('筆記資料不可提供 original_text；原文必須直接從來源讀取')
        if not isinstance(data.get('source_name'), str) or not data['source_name'].strip():
            raise ValueError('必須提供來源名稱')
        build_note.validate(data)
        if manifest.get('source_kind') == 'podcast':
            origin = manifest.get('transcript_origin')
            if origin not in ('source', 'ai'):
                raise ValueError('Podcast 必須標示逐字稿來源')
            speakers = manifest.get('speakers')
            uncertain = manifest.get('uncertain_segments')
            for field, value in (('speakers', speakers), ('uncertain_segments', uncertain)):
                if not isinstance(value, list) or any(not isinstance(item, str) or not item.strip() for item in value):
                    raise ValueError(f'{field} 必須是字串陣列')
            data['original_label'] = 'AI 轉錄（可能有辨識錯誤，預設收合）' if origin == 'ai' else '來源逐字稿（預設收合）'
            details = 'Podcast 逐字稿類型：' + ('AI 轉錄，可能有辨識錯誤。' if origin == 'ai' else '來源逐字稿。')
            details += ' 講者：' + ('、'.join(speakers) if speakers else '未確認') + '。'
            if uncertain:
                details += ' 不確定內容：' + '；'.join(uncertain) + '。'
            data['notice'] = (data.get('notice', '') + ' ' + details).strip()
        if permission == 'allowed':
            data['original_text'] = original
        else:
            data['original_status'] = '原文保存權限未確認。' if permission == 'unknown' else '來源原文不允許保存。'
        data['notice'] = (data.get('notice', '') + ' 來源完整性判定依據：' + evidence).strip()
        build_note.validate(data)
        page = build_note.build(data)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='', dir=output.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(page)
        os.replace(temporary, output)
        print(f'wrote {output}')
        return 0
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, OverflowError) as error:
        print(f'error: {error}', file=sys.stderr)
        return 2
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


if __name__ == '__main__':
    raise SystemExit(main())
