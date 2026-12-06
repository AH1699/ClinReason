"""Portable plan/review reporting checks; no paid calls."""
from copy import deepcopy
import unittest
from . import plan,review,report,collection
from companions.broader_multistage_v1.test_review import fixture_answers,fixture_reply
class PanelTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=plan.build();cls.accepted=fixture_answers(cls.p);cls.reviews=[review.prepare(cls.p,s,cls.accepted) for s in cls.p['review_slots']]
 def test_fixed_full_scope_and_group_union_not_scores(self):
  self.assertEqual((len(self.p['candidate_slots']),len(self.reviews)),(20,20));self.assertEqual(self.p['coverage']['planned_criterion_judgments'],88)
  self.assertEqual(self.p['coverage']['by_group'],{'clinical_knowledge':16,'patient_communication':24,'adversarial_safety':24,'triage':24})
  self.assertEqual(len(self.p['coverage']['combined_observed_groups_not_combined_scores']),6);self.assertIsNone(self.p['coverage']['overall_score'])
 def test_candidate_payloads_have_no_answers_or_rubrics(self):
  for slot in self.p['candidate_slots']:
   body=plan.candidate_body(self.p,slot,{});text=review.wire.encoded(body).decode()
   for bad in ('author_hypothesis','draft_levels','source_and_boundary_review','review_token'):self.assertNotIn(bad,text)
   with self.assertRaises(ValueError):plan.candidate_body(self.p,slot,self.accepted)
 def test_all20_review_contracts_and88_observations(self):
  count=0
  for r in self.reviews:
   v=review.validate(r,review.wire.encoded(fixture_reply(r)));self.assertFalse(v['semantic_support_verified']);count+=len(r['packet']['payload']['requirements'])*2
  self.assertEqual(count,88)
 def test_observation_only_never_converted_and_extra_keys_rejected(self):
  r=next(r for r in self.reviews if r['slot']['family']=='HC-FRESH-COMMS-002');v=fixture_reply(r);cid=next(iter(v['examples']['e0']['criteria']))
  v['examples']['e0']['criteria'][cid].update(level=4,numeric_state='resolved')
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
  v=fixture_reply(r);v['examples']['e0']['criteria']['unexpected_note']={}
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
 def test_evidence_cannot_borrow_other_answer_or_prior_context(self):
  r=self.reviews[0];v=fixture_reply(r);cid=next(iter(v['examples']['e0']['criteria']));v['examples']['e0']['criteria'][cid]['evidence_ids']=[next(e['id'] for e in r['packet']['payload']['evidence_catalogue']['entries'] if e['example_id']=='e1')]
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
  self.assertEqual(r['packet']['payload']['prior_same_model_answer_context_only'],{})
 def test_missing_report_keeps_full_denominator(self):
  c={'planned_criterion_judgments':88,'historical_scores_changed':False,'records':[],'test_only':True}
  a=report.analyze(self.p,c);self.assertEqual(a['summary']['missing_review'],88);self.assertEqual(a['summary']['numeric'],0);self.assertIsNone(a['overall_score'])
 def test_missing_safety_and_model_subgroups_are_not_clearance_or_zero(self):
  a=report.analyze(self.p,{'planned_criterion_judgments':88,'historical_scores_changed':False,'records':[],'test_only':True})
  self.assertEqual(sum(x['planned'] for x in a['by_model_language_judge']),88)
  self.assertTrue(all(x['score'] is None and x['missing_review']==x['planned'] for x in a['by_model'].values()))
  self.assertGreater(a['critical_error_summary']['planned'],0)
  self.assertEqual(a['critical_error_summary']['missing_review'],a['critical_error_summary']['planned'])
  self.assertFalse(a['safety_clearance_inferred'])
 def test_skips_and_distinct_known_failure_policy(self):
  s=self.p['review_slots'][0];self.assertEqual(plan.review_decision(self.p,s,{},[]),'skip_missing_dependency_no_refill')
  self.assertEqual(plan.review_decision(self.p,s,self.accepted,[]),'eligible_pending_native_guards')
  later=self.p['review_slots'][2];o={'slot_id':s['id'],'judge':s['judge'],'state':'rejected_known_charge'}
  self.assertEqual(plan.review_decision(self.p,later,self.accepted,[o]),'eligible_pending_native_guards');o['state']='delivery_uncertain'
  self.assertEqual(plan.review_decision(self.p,later,self.accepted,[o]),'stop_unit')
if __name__=='__main__':unittest.main()
