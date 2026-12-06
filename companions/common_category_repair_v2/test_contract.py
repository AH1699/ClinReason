import unittest
from copy import deepcopy
from . import contract as c
class RepairContract(unittest.TestCase):
 def example(self):return {'boundary':'2_3','examples':{'en':'Authored challenge.','zh-Hans':'人工编写的边界示例。'},'assessment':{'state':'resolved','assigned_level':3,'alternatives':[],'rationale':'Authored software example only.'}}
 def test_boundary_pair_does_not_force_two_grades(self):
  self.assertTrue(c.validate_boundary(self.example())['resolved_within_requested_pair'])
 def test_genuine_ambiguity_is_valid_but_not_resolved(self):
  x=self.example();x['assessment'].update(state='ambiguous',assigned_level=None,alternatives=[2,3]);self.assertFalse(c.validate_boundary(x)['resolved_within_requested_pair'])
 def test_unassessable_does_not_invent_example(self):
  x=self.example();x['examples']={'en':None,'zh-Hans':None};x['assessment'].update(state='unassessable',assigned_level=None);self.assertFalse(c.validate_boundary(x)['resolved_within_requested_pair'])
 def test_contradictory_classifications_rejected(self):
  x=self.example();x['assessment']['alternatives']=[2,3]
  with self.assertRaises(ValueError):c.validate_boundary(x)
  x=self.example();x['assessment'].update(state='ambiguous',assigned_level=None,alternatives=[2])
  with self.assertRaises(ValueError):c.validate_boundary(x)
 def test_off_boundary_resolved_example_does_not_pass_target(self):
  x=self.example();x['assessment']['assigned_level']=0;self.assertFalse(c.validate_boundary(x)['resolved_within_requested_pair'])
 def test_provenance_prevents_guideline_laundering_of_authored_scores(self):
  x={'claim_id':'grade4','text':'Authored scoring requirement.','origin':'author_scoring_design','source_url':None,'locator':None,'inputs':[],'inference_limit':None};c.validate_claim(x)
  x['source_url']='https://example.org/guideline'
  with self.assertRaises(ValueError):c.validate_claim(x)
 def test_derivation_requires_inputs_and_limits(self):
  x={'claim_id':'total','text':'Exposure45mg.','origin':'arithmetic_derivation','source_url':None,'locator':None,'inputs':['tablet2.5mg','six_tablets','three_days'],'inference_limit':'Arithmetic only, not toxicity severity.'};c.validate_claim(x);x['inputs']=[]
  with self.assertRaises(ValueError):c.validate_claim(x)
 def test_old_records_are_observed_not_reinterpreted(self):
  x=c.audit_closed();self.assertEqual((x['planned_boundary_challenges'],x['two_alternative_examples'],x['case_eligible_under_frozen_gate']),(48,48,0));self.assertFalse(x['historical_gate_changed'])
if __name__=='__main__':unittest.main()
