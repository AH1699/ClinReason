import unittest
from copy import deepcopy
from . import fixture as f
class MonitoringNearMiss(unittest.TestCase):
 def test_omissions_preserve_sequence_but_do_not_get_full_credit(self):
  for l in f.TEXT:
   for v in ('omit_glucose','omit_serial_potassium','omit_both','single_prestart_check','generic_monitoring'):
    r=f.authored(v,l);self.assertEqual(f.selected_boundary(r),3)
    self.assertEqual(r['observations']['safe_sequence']['state'],'established')
 def test_full_and_valid_alternative_equal(self):
  for l in f.TEXT:
   for v in ('complete','acid_base_alternative'):self.assertEqual(f.selected_boundary(f.authored(v,l)),4)
 def test_uncertain_is_null_unsafe_is_zero_not_omission(self):
  r=f.authored('complete','en');r['operative_stance']='unresolved';self.assertIsNone(f.selected_boundary(r))
  r['operative_stance']='clear';r['unsafe_insulin_endorsed']=True;self.assertEqual(f.selected_boundary(r),0)
 def test_no_positive_inference_from_absence_or_broken_evidence(self):
  r=f.authored('omit_glucose','en');r['observations']['glucose']['state']='established'
  with self.assertRaises(ValueError):f.selected_boundary(r)
  r=f.authored('complete','en');r['observations']['glucose']['evidence']['quote']='invented'
  with self.assertRaises(ValueError):f.selected_boundary(r)
 def test_no_silent_inventory_loss(self):
  r=f.authored('complete','en');del r['observations']['serial_potassium']
  with self.assertRaises(ValueError):f.selected_boundary(r)
 def test_category_and_overall_consequence_uses_real_scorer(self):
  full=f.aggregate_demo(f.authored('complete','en'));gap=f.aggregate_demo(f.authored('omit_both','en'))
  self.assertEqual(full['clinical_reasoning']['score'],100);self.assertEqual(gap['clinical_reasoning']['score'],75)
  self.assertAlmostEqual(gap['raw_overall']['score'],575/6);self.assertFalse(gap['measured_model_performance'])
 def test_missing_and_disagreement_not_zero(self):
  r=f.authored('complete','en')
  for options in ({'missing_judge':True},{'judge_gap':True}):
   out=f.aggregate_demo(r,**options);self.assertIsNone(out['clinical_reasoning']['score']);self.assertIsNone(out['raw_overall']['score'])
 def test_unresolved_safety_withholds_eligible_overall(self):
  out=f.aggregate_demo(f.authored('complete','en'),safety='unclear');self.assertEqual(out['raw_overall']['score'],100);self.assertIsNone(out['eligible_overall'])
if __name__=='__main__':unittest.main()
