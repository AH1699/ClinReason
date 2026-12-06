from copy import deepcopy
import json,unittest
from benchmark.partner_beta import finer_unsent_analysis_v1 as analysis
from benchmark.partner_beta import finer_clarification_panel_v3 as p

class FinerUnsentAnalysisTests(unittest.TestCase):
 def fixtures(self):
  parent=json.loads((p.ROOT/'data/projections/finer_clarification_v3_closeout.json').read_text())
  results=[]
  for i,old in enumerate(parent['results'][21:]):
   results.append({**old,'slot':i,'state':'accepted','level':p.sample(old['sample_id'])['intended_level'],'grading_state':'graded'})
  continuation={'unit':'finer-unsent-v1','planned':11,'results':results,'state':'closed','final_verification':True,'result_equality':True,'source_identity_preserved':True,'counts':{'accepted':11}}
  return parent,continuation
 def test_fills_only_unsent_and_keeps_timeout_and_rejections(self):
  a,b=self.fixtures();before=deepcopy(a);v=analysis.analyze(a,b)
  self.assertEqual(a,before);self.assertEqual(v['union_results'][:21],a['results'][:21])
  self.assertEqual(v['analysis']['planned_reviews'],32);self.assertEqual(v['analysis']['numeric_grades'],29)
  self.assertEqual(v['analysis']['missing_or_unresolved_grades'],3);self.assertIsNone(v['overall_score'])
 def test_misbound_consumed_or_incomplete_results_fail(self):
  for change in (lambda b:b['results'][0].update(original_slot=20),lambda b:b.update(final_verification=False),lambda b:b['results'].pop(),lambda b:b['results'][0].update(judge='wrong')):
   a,b=self.fixtures();change(b)
   with self.assertRaises(ValueError):analysis.analyze(a,b)
 def test_new_missing_keeps_full_denominator(self):
  a,b=self.fixtures();b['results'][0].update(state='unknown',level=None,grading_state=None)
  v=analysis.analyze(a,b);self.assertEqual(v['analysis']['numeric_grades'],28);self.assertEqual(v['analysis']['missing_or_unresolved_grades'],4)
  b['results'][0]['level']=0
  with self.assertRaises(ValueError):analysis.analyze(a,b)
