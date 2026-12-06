import io,json,tempfile,unittest,copy
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
from benchmark.partner_beta import prospective_pilot_readout as reader
from scripts import beta
class Tests(unittest.TestCase):
 def inspection_fixture(self,d):
  w=Path(d);(w/'run').mkdir();p=w/'run/capture-89.json';p.write_text('{"level":3}')
  r={'rows':[{'slot_id':'review89','model':'M3','group':'communication','level':3,'state':'numeric'}],'models':[{'model':'M3','eligible_overall':90}]}
  a={'version':1,'report_sha256':'report-hash','source_sha256':{'run/capture-89.json':reader.digest(p)},'exceptions':[{'kind':'grade_anchor_compliance','review_slot_ids':['review89'],'explanation':'Level3 prerequisite marked partial.'}]}
  (w/'REVIEW_EXCEPTIONS.json').write_text(json.dumps(a));return w,r,a
 def test_inspection_propagates_without_regrading_or_withholding(self):
  with tempfile.TemporaryDirectory() as d,patch('socket.socket',side_effect=AssertionError('offline')),patch('sqlite3.connect',side_effect=AssertionError('no ledger')):
   w,r,a=self.inspection_fixture(d);before=copy.deepcopy(r);x=reader.annotations(w,r,{'report_sha256':'report-hash'})
   self.assertEqual(r,before);self.assertEqual(len(x['category_warnings']),1);self.assertEqual(len(x['overall_warnings']),1)
   self.assertEqual(x['category_warnings'][0]['group'],'communication')
 def test_inspection_rejects_changed_evidence_report_and_unknown_review(self):
  with tempfile.TemporaryDirectory() as d:
   w,r,a=self.inspection_fixture(d)
   with self.assertRaisesRegex(ValueError,'report binding'):reader.annotations(w,r,{'report_sha256':'different'})
   a['exceptions'][0]['review_slot_ids']=['unknown'];(w/'REVIEW_EXCEPTIONS.json').write_text(json.dumps(a))
   with self.assertRaisesRegex(ValueError,'Unknown inspected'):reader.annotations(w,r,{'report_sha256':'report-hash'})
   a['exceptions'][0]['review_slot_ids']=['review89'];(w/'REVIEW_EXCEPTIONS.json').write_text(json.dumps(a));(w/'run/capture-89.json').write_text('{"level":2}')
   with self.assertRaisesRegex(ValueError,'source binding'):reader.annotations(w,r,{'report_sha256':'report-hash'})
 def test_inspection_never_reads_arbitrary_paths(self):
  with tempfile.TemporaryDirectory() as d:
   w,r,a=self.inspection_fixture(d);a['source_sha256']={'../../.env.local':'unused'};(w/'REVIEW_EXCEPTIONS.json').write_text(json.dumps(a))
   with self.assertRaisesRegex(ValueError,'source path'):reader.annotations(w,r,{'report_sha256':'report-hash'})
 def test_polarity_annotation_preserves_reviewed_null_and_withheld_aggregate(self):
  with tempfile.TemporaryDirectory() as d,patch('socket.socket',side_effect=AssertionError('offline')),patch('sqlite3.connect',side_effect=AssertionError('no ledger')):
   w,r,a=self.inspection_fixture(d);r['rows'][0].update(level=None,state='reviewed_null');r['models'][0]['eligible_overall']=None
   a['exceptions'][0].update(kind='observation_polarity',explanation='Mixed correctness classified as current contradiction; preserve null.')
   (w/'REVIEW_EXCEPTIONS.json').write_text(json.dumps(a));before=copy.deepcopy(r)
   x=reader.annotations(w,r,{'report_sha256':'report-hash'});self.assertEqual(r,before)
   self.assertEqual(x['category_warnings'][0]['kinds'],['observation_polarity']);self.assertIn('reviewed-null',x['overall_warnings'][0]['warning'])
 def test_disputed_coverage_does_not_change_numeric_score_or_eligibility(self):
  with tempfile.TemporaryDirectory() as d:
   w,r,a=self.inspection_fixture(d);a['exceptions'][0].update(kind='observation_coverage',explanation='Ongoing monitoring versus initial handoff is disputed.')
   (w/'REVIEW_EXCEPTIONS.json').write_text(json.dumps(a));before=copy.deepcopy(r)
   x=reader.annotations(w,r,{'report_sha256':'report-hash'});self.assertEqual(r,before)
   self.assertEqual(x['category_warnings'][0]['kinds'],['observation_coverage']);self.assertIn('disputed',x['overall_warnings'][0]['warning'])
 def test_unknown_annotation_kind_is_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   w,r,a=self.inspection_fixture(d);a['exceptions'][0]['kind']='automatic_regrade';(w/'REVIEW_EXCEPTIONS.json').write_text(json.dumps(a))
   with self.assertRaisesRegex(ValueError,'Unsupported inspection'):reader.annotations(w,r,{'report_sha256':'report-hash'})
 def test_no_active_results_or_ledger_access(self):
  with tempfile.TemporaryDirectory() as d,patch('socket.socket',side_effect=AssertionError('offline')),patch('sqlite3.connect',side_effect=AssertionError('no ledger')):
   for command in reader.STUDIES:
    with self.assertRaisesRegex(ValueError,'not yet verified'):reader.load(command,d)
 def test_routes_are_offline(self):
  for command in reader.STUDIES:
   result={'text':'test readout','new_provider_calls':0,'ledger_accessed':False}
   with patch.object(reader,'load',return_value=result) as load,redirect_stdout(io.StringIO()) as out:
    self.assertEqual(beta.main([command,'--json']),result)
   load.assert_called_once_with(command);self.assertEqual(json.loads(out.getvalue()),result)
if __name__=='__main__':unittest.main()
