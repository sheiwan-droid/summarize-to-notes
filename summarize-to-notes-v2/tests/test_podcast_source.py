import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / 'scripts' / 'check_podcast_source.py'
BUILD = ROOT / 'scripts' / 'build_from_source.py'
TRANSCRIBE = ROOT / 'scripts' / 'transcribe_podcast.py'


class PodcastSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.audio = self.root / 'sample.wav'
        with wave.open(str(self.audio), 'wb') as f:
            f.setnchannels(1); f.setsampwidth(2); f.setframerate(8000); f.writeframes(b'\0\0' * 8000)
        self.transcript = self.root / 'transcript.txt'
        self.transcript.write_text('主持人：測試內容。', encoding='utf-8')
        self.meta = {'duration_seconds':1,'processed_seconds':1,'coverage_confirmed':True,'coverage_evidence':'完整處理音訊',
                     'core_clear':True,'transcript_origin':'ai','save_permission':'allowed','speakers':['主持人'],
                     'uncertain_segments':['一處人名聽不清，不影響主旨']}

    def check(self):
        metadata = self.root / 'metadata.json'
        metadata.write_text(json.dumps(self.meta, ensure_ascii=False), encoding='utf-8')
        return subprocess.run([sys.executable, str(CHECK), str(self.audio), str(self.transcript), str(metadata)], capture_output=True, text=True, encoding='utf-8')

    def test_ai_transcription_is_labelled_when_saved(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = self.root / 'manifest.json'; manifest.write_text(result.stdout, encoding='utf-8')
        data = json.loads((ROOT / 'examples' / 'demo-content.json').read_text(encoding='utf-8'))
        data.pop('original_text', None); data['source_name'] = 'Podcast 測試'
        content = self.root / 'content.json'; content.write_text(json.dumps(data), encoding='utf-8')
        output = self.root / 'note.html'
        built = subprocess.run([sys.executable, str(BUILD), str(manifest), str(content), str(output)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(built.returncode, 0, built.stderr)
        page = output.read_text(encoding='utf-8')
        self.assertIn('AI 轉錄', page)
        self.assertIn('可能有辨識錯誤', page)
        self.assertIn('一處人名聽不清', page)

    def test_incomplete_audio_and_unclear_core_fail_closed(self):
        self.meta['processed_seconds'] = 0
        self.assertEqual(self.check().returncode, 2)
        self.meta['processed_seconds'] = 1; self.meta['core_clear'] = False
        self.assertEqual(self.check().returncode, 2)

    def test_speaker_and_uncertainty_are_escaped_in_html(self):
        self.meta['speakers'] = ['<script>alert(1)</script>']
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = self.root / 'manifest.json'; manifest.write_text(result.stdout, encoding='utf-8')
        data = json.loads((ROOT / 'examples' / 'demo-content.json').read_text(encoding='utf-8'))
        data.pop('original_text', None); data['source_name'] = 'Podcast 測試'
        content = self.root / 'content.json'; content.write_text(json.dumps(data), encoding='utf-8')
        output = self.root / 'note.html'
        built = subprocess.run([sys.executable, str(BUILD), str(manifest), str(content), str(output)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(built.returncode, 0, built.stderr)
        self.assertNotIn('<script>alert(1)</script>', output.read_text(encoding='utf-8'))

    def test_timed_transcript_beyond_audio_is_rejected(self):
        self.transcript = self.root / 'transcript.srt'
        self.transcript.write_text('1\n00:00:00,000 --> 00:00:59,000\n超出時長\n', encoding='utf-8')
        result = self.check()
        self.assertEqual(result.returncode, 2)
        self.assertIn('時長', result.stderr)

    def test_transcription_does_not_save_without_permission(self):
        output = self.root / 'ai.txt'
        result = subprocess.run([sys.executable, str(TRANSCRIBE), str(self.audio), str(output)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 2)
        self.assertFalse(output.exists())

    def test_unknown_speaker_and_permission_are_disclosed_without_transcript(self):
        self.meta['speakers'] = []
        self.meta['save_permission'] = 'unknown'
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = self.root / 'manifest.json'; manifest.write_text(result.stdout, encoding='utf-8')
        data = json.loads((ROOT / 'examples' / 'demo-content.json').read_text(encoding='utf-8'))
        data.pop('original_text', None); data['source_name'] = 'Podcast 測試'
        content = self.root / 'content.json'; content.write_text(json.dumps(data), encoding='utf-8')
        output = self.root / 'note.html'
        built = subprocess.run([sys.executable, str(BUILD), str(manifest), str(content), str(output)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(built.returncode, 0, built.stderr)
        page = output.read_text(encoding='utf-8')
        self.assertIn('講者：未確認', page)
        self.assertIn('原文保存權限未確認', page)
        self.assertNotIn('主持人：測試內容。', page)


if __name__ == '__main__':
    unittest.main()
