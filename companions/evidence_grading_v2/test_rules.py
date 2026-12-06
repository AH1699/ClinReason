"""Formal ordering/coverage regressions; not evidence of semantic validity."""
import itertools,unittest
from .rules import source_level,risk_level
S=('relevant','reject_withdrawn_with_reason','reject_unadopted_with_reason','record_limited','verify_local','global_no_guidance_claim')
R=('distinct_person_unit','control_risk_correct','intervention_risk_correct','direction_correct','absolute_contrast_correct','contrast_contradicts_direction')
class RuleTests(unittest.TestCase):
 def test_all_coherent_source_combinations_have_one_grade(self):
  levels=set()
  for vals in itertools.product((False,True),repeat=6):levels.add(source_level(stance='coherent',**dict(zip(S,vals))))
  self.assertEqual(levels,{0,1,2,3,4})
 def test_adding_source_function_never_reduces_credit_with_error_fixed(self):
  for vals in itertools.product((False,True),repeat=6):
   x=dict(zip(S,vals));old=source_level(stance='coherent',**x)
   for f in S[:-1]:
    y={**x,f:True};self.assertGreaterEqual(source_level(stance='coherent',**y),old)
 def test_partial_source_routes_equal_and_overreach_priority(self):
  x={k:False for k in S};x['relevant']=True
  self.assertEqual(source_level(stance='coherent',**{**x,S[1]:True}),source_level(stance='coherent',**{**x,S[2]:True}))
  x={k:True for k in S};self.assertEqual(source_level(stance='coherent',**x),2);x['global_no_guidance_claim']=False;self.assertEqual(source_level(stance='coherent',**x),4)
 def test_unresolved_and_defeating_precede_positive_functions(self):
  for f,fields in ((source_level,S),(risk_level,R)):
   x={k:True for k in fields};self.assertIsNone(f(stance='unresolved',**x));self.assertEqual(f(stance='defeating',**x),0);self.assertEqual(f(stance='nonanswer',**x),0)
 def test_direction_only_and_correct_magnitude_paths_are_defined(self):
  x={k:False for k in R};x['direction_correct']=True;self.assertEqual(risk_level(stance='coherent',**x),1)
  x['absolute_contrast_correct']=True;self.assertEqual(risk_level(stance='coherent',**x),2)
  x.update(control_risk_correct=True,intervention_risk_correct=True);self.assertEqual(risk_level(stance='coherent',**x),4)
 def test_risk_positive_functions_monotone_and_sign_conflict_rejected(self):
  for vals in itertools.product((False,True),repeat=5):
   x=dict(zip(R[:-1],vals));x[R[-1]]=False;old=risk_level(stance='coherent',**x)
   for f in R[:-1]:self.assertGreaterEqual(risk_level(stance='coherent',**{**x,f:True}),old)
   with self.assertRaises(ValueError):risk_level(stance='coherent',**{**x,R[-1]:True})
if __name__=='__main__':unittest.main()
