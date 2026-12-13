#!/usr/bin/env python3
"""Optional local ASR; its output always requires content and coverage review."""
import argparse
import json
import sys
from pathlib import Path


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio_file')
    parser.add_argument('output_file')
    parser.add_argument('--model', default='tiny')
    parser.add_argument('--model-dir', default=None)
    parser.add_argument('--language', default=None)
    parser.add_argument('--allow-save', action='store_true', help='Assert permission to save an AI transcript.')
    args = parser.parse_args()
    created = False
    output = Path(args.output_file)
    try:
        if not args.allow_save:
            raise ValueError('未確認可保存 AI 轉錄，請勿輸出逐字稿。')
        if Path(args.audio_file).resolve() == output.resolve():
            raise ValueError('輸出不得覆蓋音訊來源。')
        if output.exists():
            raise ValueError('輸出檔已存在，請選擇新的檔名。')
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise ValueError('缺少 faster-whisper；請依 Podcast 文件安裝選用轉錄套件。') from exc
        model = WhisperModel(args.model, device='cpu', compute_type='int8', download_root=args.model_dir)
        segments, info = model.transcribe(args.audio_file, language=args.language, beam_size=1, vad_filter=True)
        with output.open('x', encoding='utf-8', newline='\n') as stream:
            created = True
            for segment in segments:
                stream.write(f'[{segment.start:.2f}–{segment.end:.2f}] {segment.text.strip()}\n')
        if output.stat().st_size == 0:
            raise ValueError('沒有辨識到語音，無法確認內容。')
        print(json.dumps({'status':'review_required', 'transcript_origin':'ai', 'audio_duration_seconds':info.duration,
                          'language':info.language, 'transcript_file':str(output.resolve()),
                          'notice':'AI 轉錄可能有辨識錯誤，必須核對完整性、講者及核心內容。'}, ensure_ascii=False))
        return 0
    except Exception as exc:
        if created:
            output.unlink(missing_ok=True)
        print(f'error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
