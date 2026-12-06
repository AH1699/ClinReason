import copy,unittest
from companions.broader_wave_b_v1 import test_native as fixtures
from companions.broader_wave_b_v1 import report
class Reporting(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  x=fixtures.PanelTests();x.setUp()
  try:cls.c=x.execute()
  finally:x.tearDown()
 def test_planned_critical_and_pair_counts(self):
  r=report.build(self.c);self.assertEqual(r['counts'],{'numeric':48});self.assertEqual(len(r['planned_critical_inventory']),48);self.assertEqual(r['critical_counts_by_domain']['clinical'],{'absent':48});self.assertEqual(len(r['pair_inventory']),24)
 def test_missing_null_separate_no_zero_and_all_flags_retained(self):
  c=copy.deepcopy(self.c);first=c['records'].pop(0);c['records'][0]['assessment']['level']=None;r=report.build(c)
  self.assertEqual(r['counts'],{'numeric':46,'missing':1,'reviewed_null':1});self.assertEqual(len(r['planned_critical_inventory']),48);self.assertEqual(r['critical_counts_by_domain']['clinical']['unassessed'],1)
  p=next(p for p in r['pair_inventory'] if p['candidate_slot']==first['slot']['answer_slots'][0]);self.assertIsNone(p['available_judge_mean']);self.assertIsNone(p['numeric_pair_mean'])
  for model in r['models'].values():self.assertIsNone(model['eligible_overall'])
 def test_large_gap_mean_and_single_judge_sensitivity(self):
  c=copy.deepcopy(self.c);c['records'][0]['assessment']['level']=2;c['records'][1]['assessment']['level']=4;r=report.build(c);self.assertEqual(r['pair_inventory'][0]['numeric_pair_mean'],3)
  c['records'].pop(1);r=report.build(c);p=r['pair_inventory'][0];self.assertEqual(p['available_judge_mean'],2);self.assertIsNone(p['numeric_pair_mean']);self.assertEqual(p['numeric_review_count'],1)
if __name__=='__main__':unittest.main()
