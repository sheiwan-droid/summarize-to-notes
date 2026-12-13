#!/usr/bin/env python3
"""Check a supplied YouTube transcript before the study-note workflow."""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

VIDEO_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')
TIMESTAMP = re.compile(r'^\[(?:(\d+):)?(\d{1,2}):(\d{2})\]\s*\S', re.M)


def video_id(url):
    u = urlsplit(url)
    if u.scheme != 'https' or u.username or u.password or u.port not in (None, 443):
        raise ValueError('請提供有效的 HTTPS YouTube 影片網址。')
    host = (u.hostname or '').lower()
    if host in ('youtube.com', 'www.youtube.com', 'm.youtube.com') and u.path == '/watch':
        values = parse_qs(u.query).get('v', [])
        value = values[0] if len(values) == 1 else ''
    elif host == 'youtu.be':
        value = u.path.strip('/')
    else:
        value = ''
    if not VIDEO_ID.fullmatch(value):
        raise ValueError('無法辨識單一 YouTube 影片，請提供有效影片連結。')
    return value


def inspect(url, path, info):
    vid = video_id(url)
    if not isinstance(info, dict):
        raise ValueError('影片檢查資料必須是物件。')
    duration = info.get('duration_seconds')
    if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not 0 < duration < 86400:
        raise ValueError('缺少有效影片時長，無法確認完整性。')
    if info.get('coverage_confirmed') is not True or not isinstance(info.get('coverage_evidence'), str) or not info['coverage_evidence'].strip():
        raise ValueError('逐字稿完整性未確認，停止製作。')
    if info.get('visual_required') not in (True, False) or not isinstance(info.get('visual_required'), bool):
        raise ValueError('尚未判斷影片畫面是否為理解內容所必需。')
    if not isinstance(info.get('visual_assessment_evidence'), str) or not info['visual_assessment_evidence'].strip():
        raise ValueError('須提供畫面是否必要的判斷依據。')
    if info['visual_required'] and (info.get('visuals_confirmed') is not True or not isinstance(info.get('visual_evidence'), str) or not info['visual_evidence'].strip()):
        raise ValueError('必要畫面未完整確認，停止製作。')
    if info.get('save_permission') not in ('allowed', 'denied', 'unknown'):
        raise ValueError('必須記錄逐字稿保存權限。')
    with path.open(encoding='utf-8-sig', newline='') as f:
        transcript = f.read()
    header = re.search(r'^Video ID:\s*(\S+)\s*$', transcript, re.M)
    if not header or header.group(1) != vid:
        raise ValueError('逐字稿影片 ID 與網址不符或無法確認。')
    stamps = []
    for match in TIMESTAMP.finditer(transcript):
        hours, minutes, seconds = match.groups()
        if int(seconds) >= 60 or (hours is not None and int(minutes) >= 60):
            raise ValueError('逐字稿時間戳格式無效。')
        stamps.append(int(hours or 0)*3600 + int(minutes)*60 + int(seconds))
    if not stamps or stamps != sorted(stamps) or stamps[-1] > duration:
        raise ValueError('逐字稿時間戳缺失、次序錯誤或超出影片時長。')
    if stamps[0] > 15 or duration - stamps[-1] > 15:
        raise ValueError('逐字稿開頭或結尾與影片時長相差超過 15 秒，無法確認完整性。')
    language = re.search(r'^Language:\s*(\S+)\s*$', transcript, re.M)
    caption_type = re.search(r'^Captions:\s*(.+?)\s*$', transcript, re.M)
    return {'status':'complete', 'source_file':str(path.resolve()), 'save_permission':info['save_permission'],
            'evidence':info['coverage_evidence'], 'youtube_url':f'https://www.youtube.com/watch?v={vid}',
            'video_id':vid, 'duration_seconds':duration, 'last_caption_seconds':stamps[-1],
            'caption_timestamps': sorted(set(stamps)), 'transcript_language':language.group(1) if language else 'unknown',
            'caption_type':caption_type.group(1) if caption_type else 'unknown',
            'visual_required':info['visual_required'], 'visuals_confirmed':info.get('visuals_confirmed') is True}


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('url'); p.add_argument('transcript'); p.add_argument('verification_json')
    args = p.parse_args()
    try:
        info = json.loads(Path(args.verification_json).read_text(encoding='utf-8'))
        print(json.dumps(inspect(args.url, Path(args.transcript), info), ensure_ascii=False))
        return 0
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, OverflowError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
