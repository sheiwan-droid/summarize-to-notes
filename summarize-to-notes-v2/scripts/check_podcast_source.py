#!/usr/bin/env python3
"""Check Podcast coverage; audio transcription must be supplied by an available tool."""
import argparse
import json
import math
import re
import sys
import wave
from pathlib import Path


def audio_duration(path):
    if path.suffix.lower() == '.wav':
        with wave.open(str(path), 'rb') as f:
            return f.getnframes() / f.getframerate()
    try:
        import mutagen
    except ImportError as exc:
        raise ValueError('缺少 mutagen，無法檢查此音訊格式。') from exc
    try:
        audio = mutagen.File(path)
    except mutagen.MutagenError as exc:
        raise ValueError('無法讀取音訊檔案。') from exc
    if audio is None or not hasattr(audio.info, 'length'):
        raise ValueError('無法讀取音訊時長。')
    return audio.info.length


def check_timed_transcript(text, duration):
    pattern = re.compile(r'(?m)^(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})')
    def seconds(values):
        hours, minutes, secs, millis = map(int, values)
        if minutes >= 60 or secs >= 60:
            raise ValueError('字幕時間戳格式無效。')
        return hours * 3600 + minutes * 60 + secs + millis / 1000
    intervals = [(seconds(m.groups()[:4]), seconds(m.groups()[4:])) for m in pattern.finditer(text)]
    if not intervals or any(end < start for start, end in intervals):
        raise ValueError('字幕缺少有效時間範圍。')
    if any(intervals[i][0] < intervals[i-1][0] for i in range(1, len(intervals))):
        raise ValueError('字幕時間順序錯誤。')
    if intervals[0][0] > 15 or duration - intervals[-1][1] > 15 or intervals[-1][1] > duration + 2:
        raise ValueError('字幕範圍與音訊時長不符，無法確認完整性。')


def inspect(audio_arg, transcript_path, meta):
    if not isinstance(meta, dict):
        raise ValueError('Podcast 檢查資料必須是物件。')
    for key in ('duration_seconds', 'processed_seconds'):
        value = meta.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError(f'{key} 無效，無法確認完整性。')
    duration = meta['duration_seconds']
    if audio_arg == '-':
        if not isinstance(meta.get('duration_evidence'), str) or not meta['duration_evidence'].strip():
            raise ValueError('缺少單集時長的可靠依據。')
    else:
        actual = audio_duration(Path(audio_arg))
        if abs(actual - duration) > 1:
            raise ValueError('音訊實際時長與來源紀錄不一致。')
    if abs(duration - meta['processed_seconds']) > 1 or meta.get('coverage_confirmed') is not True:
        raise ValueError('音訊或逐字稿覆蓋範圍不完整或未確認。')
    if not isinstance(meta.get('coverage_evidence'), str) or not meta['coverage_evidence'].strip():
        raise ValueError('須提供完整性判定依據。')
    if meta.get('core_clear') is not True:
        raise ValueError('關鍵內容不清楚，停止製作。')
    origin = meta.get('transcript_origin')
    if origin not in ('source', 'ai'):
        raise ValueError('必須標示逐字稿是來源提供還是 AI 轉錄。')
    if meta.get('save_permission') not in ('allowed', 'denied', 'unknown'):
        raise ValueError('必須記錄保存權限。')
    for field in ('speakers', 'uncertain_segments'):
        if not isinstance(meta.get(field), list) or any(not isinstance(x, str) or not x.strip() for x in meta[field]):
            raise ValueError(f'{field} 必須是字串陣列。')
    with transcript_path.open(encoding='utf-8-sig', newline='') as f:
        transcript = f.read()
    if not transcript.strip():
        raise ValueError('逐字稿為空，無法確認內容。')
    if transcript_path.suffix.lower() in ('.srt', '.vtt'):
        check_timed_transcript(transcript, duration)
    return {'status': 'complete', 'source_file': str(transcript_path.resolve()), 'save_permission': meta['save_permission'],
            'evidence': meta['coverage_evidence'], 'source_kind': 'podcast', 'transcript_origin': origin,
            'speakers': meta['speakers'], 'uncertain_segments': meta['uncertain_segments'], 'duration_seconds': duration}


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'): stream.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('audio_file', help='local audio file, or - when using a transcript and separately verified duration')
    p.add_argument('transcript_file'); p.add_argument('verification_json')
    a = p.parse_args()
    try:
        data = json.loads(Path(a.verification_json).read_text(encoding='utf-8'))
        print(json.dumps(inspect(a.audio_file, Path(a.transcript_file), data), ensure_ascii=False))
        return 0
    except (OSError, UnicodeError, ValueError, EOFError, wave.Error) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
