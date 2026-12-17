import html, json, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT=Path(__file__).parents[1]; SCRIPT=ROOT/'scripts'/'build_note.py'; DEMO=ROOT/'examples'/'demo-content.json'
class BuildNoteTests(unittest.TestCase):
 def build_note(self,data):
  with tempfile.TemporaryDirectory() as td:
   src=Path(td)/'in.json';out=Path(td)/'out.html';src.write_text(json.dumps(data),encoding='utf8')
   p=subprocess.run([sys.executable,str(SCRIPT),str(src),str(out)],capture_output=True,text=True)
   return p,out.read_text(encoding='utf8') if out.exists() else ''
 def test_demo_all_features(self):
  p,page=self.build_note(json.loads(DEMO.read_text(encoding='utf8')));self.assertEqual(p.returncode,0,p.stderr)
  for needle in ('流程圖','因果圖','時間軸','概念圖','數據圖表','階層圖','完整原文') : self.assertIn(needle,page)
 def test_portable_skill_resources_and_execution(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td); installed=root/'project with spaces'/'summarize-to-notes-v2'; installed.mkdir(parents=True)
   shutil.copy2(ROOT/'SKILL.md',installed/'SKILL.md'); shutil.copytree(ROOT/'references',installed/'references'); shutil.copytree(ROOT/'scripts',installed/'scripts',ignore=shutil.ignore_patterns('__pycache__'))
   entry=(installed/'SKILL.md').read_text(encoding='utf8')
   for link in re.findall(r'\]\((references/[^)]+)\)',entry): self.assertTrue((installed/link).is_file(),link)
   result=root/'generated.html'; p=subprocess.run([sys.executable,str(installed/'scripts'/'build_note.py'),str(DEMO),str(result)],cwd=root,capture_output=True,text=True)
   self.assertEqual(p.returncode,0,p.stderr); self.assertNotIn('互動式記憶測驗',result.read_text(encoding='utf8'))
 def test_escapes_script_and_bad_url(self):
  d=json.loads(DEMO.read_text(encoding='utf8'));d['title']='<script>alert(1)</script>';d['source_url']='javascript:alert(1)';d['original_text']='<img src=x onerror=alert(1)>'
  p,page=self.build_note(d);self.assertEqual(p.returncode,0,p.stderr);self.assertNotIn('<script>alert(1)</script>',page);self.assertNotIn('href="javascript:',page);self.assertIn('&lt;img',page)
 def test_rejects_bad_chart_number(self):
  d=json.loads(DEMO.read_text(encoding='utf8'));d['diagrams'][4]['items'][0]['value']='NaN';p,_=self.build_note(d);self.assertEqual(p.returncode,2);self.assertIn('must be finite',p.stderr)
 def test_invalid_nested_types_are_reported(self):
  for field,value in [('quiz',None),('vocab',[7]),('diagrams',{}),('default_mode',[]),('original_status',3)]:
   with self.subTest(field=field):
    d=json.loads(DEMO.read_text(encoding='utf8'));d[field]=value;p,page=self.build_note(d)
    self.assertEqual(p.returncode,2);self.assertIn(field,p.stderr);self.assertNotIn('Traceback',p.stderr);self.assertFalse(page)
 def test_original_file_is_merged_without_rewriting(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);d=json.loads(DEMO.read_text(encoding='utf8'));d.pop('original_text');src=root/'in.json';src.write_text(json.dumps(d),encoding='utf8');original=root/'original.txt';raw='\n原文\r\n<script> & "\n';original.write_bytes(raw.encode('utf8'));out=root/'out.html'
   p=subprocess.run([sys.executable,str(SCRIPT),str(src),str(out),'--original-file',str(original)],capture_output=True,text=True)
   self.assertEqual(p.returncode,0,p.stderr);page=out.read_text(encoding='utf8');self.assertEqual(html.unescape(re.search(r'<pre>(.*?)</pre>',page,re.S).group(1)),raw);self.assertNotIn('<script> &',page);self.assertIn('<details><summary>',page)
 def test_bad_input_preserves_existing_output(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);src=root/'bad.json';src.write_text('{broken',encoding='utf8');out=root/'out.html';out.write_text('existing',encoding='utf8')
   p=subprocess.run([sys.executable,str(SCRIPT),str(src),str(out)],capture_output=True,text=True)
   self.assertEqual(p.returncode,2);self.assertEqual(out.read_text(encoding='utf8'),'existing')
 def test_missing_original_explains_reason(self):
  d=json.loads(DEMO.read_text(encoding='utf8'));d.pop('original_text');d['original_status']='權限未確認';p,page=self.build_note(d);self.assertEqual(p.returncode,0,p.stderr);self.assertIn('權限未確認',page)
 def test_duplicate_section_ids_are_rejected(self):
  d=json.loads(DEMO.read_text(encoding='utf8'));d['sections'][1]['id']=d['sections'][0]['id'];p,page=self.build_note(d)
  self.assertEqual(p.returncode,2);self.assertIn('duplicates',p.stderr);self.assertFalse(page)
 def test_legacy_blocks_and_signed_data(self):
  d=json.loads(DEMO.read_text(encoding='utf8'));d['diagrams'][4]['items'][0]['value']=-45;p,page=self.build_note(d)
  self.assertEqual(p.returncode,0,p.stderr)
  for value in ('閱讀與回想','數字與事實','關鍵概念白話解析','記憶輔助','行動建議','class="negative"','class="positive"','seq-arrow'):
   self.assertIn(value,page)
  self.assertRegex(page,r'學習策略<ul class="tree"><li>理解架構</li><li>回想測驗<ul class="tree"><li>間隔安排')
 def test_missing_legacy_blocks_omitted(self):
  d=json.loads(DEMO.read_text(encoding='utf8'))
  for key in ('compare','facts','concepts','memory','actions'): d.pop(key,None)
  p,page=self.build_note(d);self.assertEqual(p.returncode,0,p.stderr)
  for title in ('數字與事實','關鍵概念白話解析','記憶輔助','行動建議'): self.assertNotIn(title,page)
 def test_invalid_relationships_and_tables_rejected(self):
  cases=[('missing_parent',lambda d:d['diagrams'][5]['items'][1].update(parent='不存在')),('cycle',lambda d:d['diagrams'][5]['items'][0].update(parent='回想測驗')),('rows',lambda d:d['compare']['rows'].append(['單欄']))]
  for name,modify in cases:
   with self.subTest(name=name):
    d=json.loads(DEMO.read_text(encoding='utf8'));modify(d);p,page=self.build_note(d);self.assertEqual(p.returncode,2,p.stderr);self.assertFalse(page)
 def test_legacy_diagram_and_bullet_only_section(self):
  d=json.loads(DEMO.read_text(encoding='utf8'));d['diagram']={'title':'舊版圖解','steps':[{'title':'起點','tone':'bad'},{'title':'終點','tone':'good'}]};d['sections'][0]={'heading':'條列','bullets':['重點']}
  p,page=self.build_note(d);self.assertEqual(p.returncode,0,p.stderr)
  for value in ('舊版圖解','tone-bad','tone-good','<li>重點</li>'):self.assertIn(value,page)
 def test_quiz_correct_index_validation(self):
  for val in (-1,3,True,'1'):
   d=json.loads(DEMO.read_text(encoding='utf8'));d['quiz']=[{'question':'q','answer':'a','choices':['a','b','c'],'correct_index':val}];p,page=self.build_note(d)
   self.assertEqual(p.returncode,2);self.assertIn('correct_index',p.stderr);self.assertFalse(page)
 def test_vocab_and_quiz_escape_user_input(self):
  d=json.loads(DEMO.read_text(encoding='utf8'));d['vocab'][0]['en']='"><img src=x onerror=alert(1)>';d['quiz']=[{'question':'<script>alert(1)</script>','answer':'a'}];p,page=self.build_note(d)
  self.assertEqual(p.returncode,0,p.stderr);self.assertNotIn('<img src=x',page);self.assertNotIn('<script>alert(1)</script>',page)
if __name__=='__main__': unittest.main()
