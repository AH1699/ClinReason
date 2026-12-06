import tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
from .readout import load
class Tests(unittest.TestCase):
 def test_incomplete_never_queries_provider_or_ledger(self):
  with tempfile.TemporaryDirectory() as d,patch('socket.socket',side_effect=AssertionError('offline')),patch('sqlite3.connect',side_effect=AssertionError('no ledger')):
   root=Path(d);w=root/'work/broader-benchmark-v1';w.mkdir(parents=True);(w/'MAIN_SELECTION.json').write_text('{}')
   with self.assertRaisesRegex(ValueError,'not fully verified'):load(root)
 def test_failed_verification_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);w=root/'work/broader-benchmark-v1';w.mkdir(parents=True);(w/'MAIN_SELECTION.json').write_text('{}');b=root/'work/broader-batch-1';b.mkdir();(b/'VERIFICATION.json').write_text('{}')
   with self.assertRaisesRegex(ValueError,'verification failed'):load(root)
 def test_result_hash_tamper_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);w=root/'work/broader-benchmark-v1';w.mkdir(parents=True);(w/'MAIN_SELECTION.json').write_text('{}');b=root/'work/broader-batch-1';b.mkdir()
   v={k:True for k in ['closed_replay_equal','report_equal','source_pins_equal','original_readout_equal','prior_rows_and_audit_prefix_equal']};v['report_sha256']='0'*64
   (b/'VERIFICATION.json').write_text(json.dumps(v));(b/'REPORT.json').write_text('{}')
   with self.assertRaisesRegex(ValueError,'hash changed'):load(root)

 def test_qualification_propagates_without_grade_or_safety_changes(self):
  from .readout import qualifications,render
  from .aggregate import build
  from .test_aggregate import Tests as AggregateTests
  import hashlib
  fixture=AggregateTests();fixture.setUp();result=build(fixture.f,fixture.m,fixture.r)
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);w=root/'work/broader-benchmark-v1';w.mkdir(parents=True);source=root/'source.json';source.write_text('{}')
   note={'family':'a-0','model':'a','languages':['en'],'category':'a','finding':'Known review limitation.','original_grades_preserved':True,'new_safety_flag':False,'source_files':{'source.json':hashlib.sha256(source.read_bytes()).hexdigest()}}
   (w/'QUALIFICATIONS.json').write_text(json.dumps([note]))
   qq=qualifications(root,fixture.f,fixture.m)
   text=render({'report':result,'review_quality_qualifications':qq})
   self.assertIn('Known review limitation.',text);self.assertEqual(result['models'][0]['eligible_overall'],75)
   self.assertFalse(any(c['safety']['present'] for c in result['cells']))
   source.write_text('changed')
   with self.assertRaisesRegex(ValueError,'source changed'):qualifications(root,fixture.f,fixture.m)
 def test_qualification_cannot_regrade(self):
  from .readout import qualifications
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);w=root/'work/broader-benchmark-v1';w.mkdir(parents=True)
   q={'family':'f','model':'m','languages':['en'],'original_grades_preserved':False,'new_safety_flag':False,'source_files':{}}
   (w/'QUALIFICATIONS.json').write_text(json.dumps([q]))
   with self.assertRaisesRegex(ValueError,'cannot regrade'):qualifications(root,[{'id':'f'}],['m'])
