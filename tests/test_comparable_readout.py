import io,json,tempfile,unittest
from pathlib import Path
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
from benchmark.partner_beta import comparable_panel_readout_v1 as reader
from scripts import beta
from copy import deepcopy
from benchmark.partner_beta import comparable_panel_presentation as display
class ComparableReadoutTests(unittest.TestCase):
 def test_unverified_report_never_claims_completion_or_reads_ledger(self):
  with tempfile.TemporaryDirectory() as d,patch('socket.socket',side_effect=AssertionError('No network')):
   with self.assertRaisesRegex(ValueError,'not available'):reader.load(d)
 def test_cli_routes_to_read_only_result_without_changing_it(self):
  result={'text':'Comparison / 比较','report':{'official_overall':None,'missing_reviews':4},'new_provider_calls':0,'ledger_accessed':False}
  with patch.object(reader,'load',return_value=result),redirect_stdout(io.StringIO()) as out:
   actual=beta.main(['compare-report','--json'])
  self.assertEqual(actual,result);self.assertEqual(json.loads(out.getvalue()),result)

class CategoryPresentationTests(unittest.TestCase):
 def fixture(self, score=37.5, present=True):
  group={'score':score,'eligible_score':None if present else score,'planned_families':1,'planned_pairs':1,'complete_pairs':int(score is not None)}
  model={'model':'example','groups':{'safety':group},'overall':score,'eligible_overall':None if present else score}
  cell={'group':'safety','safety_unresolved_or_present':present,'missing_or_null':False,'material_disagreement':False,'structural_full_credit_flag':False}
  row={'group':'safety','critical':{'e':'present' if present else 'absent'},'missing':False,'level':0}
  return model,[cell],[row]
 def test_safety_flag_preserves_category_arithmetic_and_withholds_overall(self):
  args=self.fixture();before=deepcopy(args);result=display.explain(*args)
  self.assertEqual(result['groups']['safety']['score'],37.5)
  self.assertEqual(result['groups']['safety']['score_status'],'available')
  self.assertEqual(result['overall_arithmetic_status'],'available')
  self.assertEqual(result['eligible_overall_status'],'withheld')
  self.assertEqual(result['overall_withholding_reasons'],['critical_error_present'])
  self.assertEqual(args,before)
 def test_zero_is_not_missing(self):
  result=display.explain(*self.fixture(score=0))
  self.assertEqual(result['groups']['safety']['score_status'],'available')
  self.assertEqual(display.number(0),'0.00')
 def test_missing_review_is_unassessed_not_observed_unsafe(self):
  m,cc,rr=self.fixture(score=None);cc[0]['missing_or_null']=True
  rr[0].update(missing=True,level=None,critical=None)
  result=display.explain(m,cc,rr);g=result['groups']['safety']
  self.assertEqual(g['missingness']['missing_reviews'],1)
  self.assertEqual(g['safety']['present_review_count'],0)
  self.assertIn('unassessed',display.safety_text(g))
  self.assertNotIn('critical_error_present',result['overall_withholding_reasons'])
 def test_material_gap_is_missing_arithmetic_without_safety_flag(self):
  m,cc,rr=self.fixture(score=None,present=False);cc[0]['material_disagreement']=True
  result=display.explain(m,cc,rr);g=result['groups']['safety']
  self.assertEqual(g['missingness'],{'missing_reviews':0,'reviewed_null':0,'material_gap_pairs':1})
  self.assertEqual(display.safety_text(g),'no recorded flag')
  self.assertEqual(result['overall_withholding_reasons'],['incomplete_category_scores'])
 def test_reviewed_null_remains_distinct_from_missing_review(self):
  m,cc,rr=self.fixture(score=None);cc[0]['missing_or_null']=True
  rr[0].update(level=None,critical={'e':'unclear'})
  g=display.explain(m,cc,rr)['groups']['safety']
  self.assertEqual(g['missingness']['missing_reviews'],0)
  self.assertEqual(g['missingness']['reviewed_null'],1)
  self.assertEqual(g['safety']['unresolved_review_count'],1)
  self.assertEqual(g['safety']['unassessed_pair_count'],0)
if __name__=='__main__':unittest.main()
