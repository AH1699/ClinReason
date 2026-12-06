import json,unittest
from copy import deepcopy
from . import plan as p
class ConditionalPlan(unittest.TestCase):
 def setUp(self):
  self.m=p.package.read_material();self.measure=json.loads(p.MEASUREMENT.read_bytes());self.ds=[{'case':c['id'],'case_eligible_for_separate_exploration':True,'initial_criterion_mode':'five_level_development'} for c in self.m['cases']]
 def build(self):return p.compose(self.m,self.ds,self.measure)
 def test_all_fixed_positions_and_order(self):
  x=self.build();self.assertEqual((len(x['candidate_slots']),len(x['review_slots']),len(x['coverage']['rows'])),(48,48,96));self.assertEqual(x['proposed_hold_micro'],18000000)
  for r,m in zip(x['review_slots'],self.measure['review_slots']):self.assertEqual(r['answer_slots'],m['answer_order'])
 def test_negative_case_keeps_denominator_without_refill(self):
  self.ds[0]['case_eligible_for_separate_exploration']=False;x=self.build();self.assertEqual(x['maximum_new_calls'],88);self.assertEqual(len(x['coverage']['rows']),96);self.assertEqual(x['coverage']['case_not_admitted_judgments'],8)
 def test_ordinal_failure_stays_descriptive_without_numeric_labels(self):
  self.ds[0]['initial_criterion_mode']='observation_only';x=self.build();self.assertEqual(x['maximum_new_calls'],96);self.assertEqual(x['coverage']['new_observation_only_judgments'],8)
  for c in x['contexts'][:2]:self.assertIsNone(c['requirements'][0]['levels'])
 def test_all_unadmitted_retains96_missing(self):
  for d in self.ds:d['case_eligible_for_separate_exploration']=False
  x=self.build();self.assertEqual(x['maximum_new_calls'],0);self.assertEqual(x['coverage']['case_not_admitted_judgments'],96);self.assertIsNone(x['coverage']['overall_score'])
 def test_duplicate_decision_or_bad_order_rejected(self):
  self.ds[1]=deepcopy(self.ds[0])
  with self.assertRaises(ValueError):self.build()
 def test_candidate_payload_has_no_labels(self):
  x=self.build()
  for s in x['candidate_slots']:
   self.assertNotIn('levels',s);self.assertNotIn('requirements',s);self.assertNotIn('reference_answer',s)
if __name__=='__main__':unittest.main()
