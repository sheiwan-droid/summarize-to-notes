import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'check_youtube_source.py'


class YouTubeSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.transcript = self.root / 'captions.txt'
        self.transcript.write_text('YouTube transcript\nVideo ID: abcdefghijk\nLanguage: en\n\n[0:00] start\n[0:55] end\n', encoding='utf-8')
        self.info = {'duration_seconds':58,'coverage_confirmed':True,'coverage_evidence':'已核對完整逐字稿與時長','visual_required':False,'visual_assessment_evidence':'示範資料為純口述','save_permission':'unknown'}

    def run_check(self, url='https://www.youtube.com/watch?v=abcdefghijk'):
        path = self.root / 'info.json'
        path.write_text(json.dumps(self.info, ensure_ascii=False), encoding='utf-8')
        return subprocess.run([sys.executable,str(SCRIPT),url,str(self.transcript),str(path)],capture_output=True,text=True,encoding='utf-8')

    def test_complete_transcript_records_provenance_and_timestamps(self):
        result = self.run_check()
        self.assertEqual(result.returncode,0,result.stderr)
        data=json.loads(result.stdout)
        self.assertEqual(data['status'],'complete')
        self.assertEqual(data['caption_timestamps'],[0,55])
        self.assertEqual(data['save_permission'],'unknown')
        self.assertFalse(data['visuals_confirmed'])

    def test_incomplete_coverage_or_unseen_required_visuals_stop(self):
        self.info['duration_seconds']=1800
        result=self.run_check()
        self.assertEqual(result.returncode,2)
        self.assertIn('完整性',result.stderr)
        self.info.update(duration_seconds=58,visual_required=True)
        result=self.run_check()
        self.assertEqual(result.returncode,2)
        self.assertIn('畫面',result.stderr)

    def test_missing_evidence_and_mismatched_video_fail_closed(self):
        self.info['coverage_confirmed']=False
        self.assertEqual(self.run_check().returncode,2)
        self.info['coverage_confirmed']=True
        self.assertEqual(self.run_check('https://youtube.com/watch?v=zzzzzzzzzzz').returncode,2)
        self.assertEqual(self.run_check('https://evil.youtube.com/watch?v=abcdefghijk').returncode,2)

    def test_export_with_out_of_order_duplicate_segment_is_rejected(self):
        self.transcript.write_text('YouTube transcript\nVideo ID: abcdefghijk\nLanguage: en\n\n[0:00] first\n[0:55] last\n[0:20] repeated\n', encoding='utf-8')
        result = self.run_check()
        self.assertEqual(result.returncode, 2)
        self.assertIn('次序', result.stderr)


if __name__ == '__main__':
    unittest.main()
