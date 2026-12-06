import json,unittest
from copy import deepcopy
from unittest.mock import patch
from . import plan,review,report,scorecard
from companions.category_answers_v1.test_panel import fixture_reply as old_reply
from companions.broader_multistage_v1.test_review import fixture_answers

def fixture_reply(r,level=4):
 v=old_reply(r,level)
 for x in v['source_and_boundary_review'].values():
  x.update(state='usable_as_draft',rationale='Software fixture only; no clinical validation.',facets={f:{'state':'usable_as_draft','rationale':'Authored software assertion, not independent validation.'} for f in ('source_support','audience_fit','five_level_resolution')})
 return v
class Panel(unittest.TestCase):
 def setUp(self):self.p=plan.build();self.answers=fixture_answers(self.p)
 def analysis(self):
  records=[]
  for slot in self.p['review_slots']:
   r=review.prepare(self.p,slot,self.answers);v=fixture_reply(r);a=review.validate(r,review.wire.encoded(v))
   records.append({'slot':slot,'assessment':a,'host_map':r['host_map'],'request_id':r['identity_sha256']})
  return report.analyze(self.p,{'planned_criterion_judgments':96,'historical_scores_changed':False,'records':records,'test_only':True})
 def test_full_denominator_and_provisional_only(self):
  a=self.analysis();self.assertEqual(a['summary']['numeric'],96);self.assertEqual(a['component_summary']['planned'],384);self.assertEqual(a['critical_error_summary']['planned'],88)
  c=scorecard.build(self.p,a);self.assertEqual(c['fitness_withheld_family_count'],0)
  for m in c['models']:self.assertEqual(m['eligible_overall']['score'],100);self.assertIsNone(m['official_overall']);self.assertFalse(m['operational_adoption'])
 def test_single_negative_fitness_withholds_whole_family_both_models_languages(self):
  a=self.analysis();r=a['rows'][0];r['source_and_boundary_review']['state']='needs_revision'
  c=scorecard.build(self.p,a);self.assertEqual(c['fitness_withheld_family_count'],1)
  for m in c['models']:
   self.assertEqual(m['raw_overall']['score'],100);self.assertIsNone(m['provisional_eligible_groups']['triage']['score']);self.assertIsNone(m['eligible_overall']['score']);self.assertEqual(m['provisional_eligible_groups']['medication_safety']['score'],100)
  self.assertEqual(len(a['rows']),96)
 def test_missing_packet_keeps_two_observations_missing(self):
  c={'planned_criterion_judgments':96,'historical_scores_changed':False,'records':[],'test_only':True}
  a=report.analyze(self.p,c);self.assertEqual(a['summary']['missing_review'],96)
  self.assertEqual(scorecard.build(self.p,a)['fitness_withheld_family_count'],12)
 def test_gap_and_safety_never_zero(self):
  a=self.analysis();a['rows'][0]['level']=2;c=scorecard.build(self.p,a)
  self.assertIsNone(c['models'][0]['groups']['triage']['score'])
  a=self.analysis();a['critical_error_observations'][0]['state']='missing_review';m=scorecard.build(self.p,a)['models'][0]
  self.assertEqual(m['raw_overall']['score'],100);self.assertIsNone(m['eligible_overall']['score'])
 def test_negative_fitness_valid_but_aggregate_cannot_hide_it(self):
  r=review.prepare(self.p,self.p['review_slots'][0],self.answers);v=fixture_reply(r)
  row=next(iter(v['source_and_boundary_review'].values()));row['facets']['five_level_resolution']['state']='needs_revision'
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
  row['state']='needs_revision';review.validate(r,review.wire.encoded(v))
 def test_evidence_alias_and_instruction_identity(self):
  r=review.prepare(self.p,self.p['review_slots'][0],self.answers);v=fixture_reply(r,3)
  next(iter(next(iter(v['examples']['e0']['criteria'].values()))['component_observations'].values()))['evidence_ids']=['e1.s0']
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
  with patch.object(review,'INSTRUCTION',review.INSTRUCTION+' Changed.'):
   rr=review.prepare(self.p,self.p['review_slots'][0],self.answers)
  self.assertNotEqual(r['identity_sha256'],rr['identity_sha256'])
 def test_blinded_review_candidate_separation_and_prior_gates_intact(self):
  for slot in self.p['review_slots']:
   r=review.prepare(self.p,slot,self.answers);body=review.wire.encoded(r['packet']).decode()
   for model in self.p['models']:self.assertNotIn(model,body)
  for slot in self.p['candidate_slots']:
   body=plan.candidate_body(self.p,slot,{})
   for forbidden in ('source_claims','proposed_levels','source_audit_context','five_level_resolution'):self.assertNotIn(forbidden,body['input'])
  self.assertEqual(json.load(open('work/common-category-answers-v1/CLOSED_GATE_PLAN.json'))['maximum_new_calls'],0)
 def test_revision_facts_and_arithmetic(self):
  m=plan.package.read_material();cs={c['id']:c for c in m['cases']};self.assertIn('1000people in each clinic',cs['HC-COMMON-KNOW-102']['prompt']['en'])
  self.assertIn('partial',cs['HC-COMMON-COMMS-102']['criterion']['levels']['3']['en'])
  a=plan.package.arithmetic_checks();self.assertEqual(a['methotrexate_mg'],'45');self.assertEqual(a['diagnostic']['A']['false_positive'],98)
  for c in m['cases']:self.assertEqual(set(c['criterion']['levels']),set(map(str,range(5))));self.assertFalse(c['criterion']['operational_adoption'])
if __name__=='__main__':unittest.main()
