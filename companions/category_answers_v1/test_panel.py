from copy import deepcopy
import json,unittest
from . import plan,review,report
from companions.broader_multistage_v1.test_review import fixture_answers

def fixture_reply(r,level=None):
 p=r['packet']['payload'];examples={}
 for k in ('e0','e1'):
  ev=next(e['id'] for e in p['evidence_catalogue']['entries'] if e['example_id']==k);qs={}
  for q in p['requirements']:
   numeric=q['mode']=='five_level_development';lv=level if numeric else None
   qs[q['id']]={'level':lv,'numeric_state':('unresolved' if lv is None else 'resolved') if numeric else 'not_scored','component_observations':{cid:{'state':'not_observed' if cid in q['full_credit_forbidden_assertions'] else 'supported_text','evidence_ids':[] if cid in q['full_credit_forbidden_assertions'] else [ev]} for cid in q['components']},'explanation_quality':{cid:'adequate' for cid in q['explanation_scope']},'rationale':'Authored structural fixture, not semantic validation.'}
  examples[k]={'criteria':qs,'critical_errors':{e['id']:{'state':'absent','evidence_ids':[],'rationale':'Structural fixture only.'} for e in p['critical_errors']}}
 return {'review_token':r['review_token'],'catalogue_sha256':review.evidence.digest(p['evidence_catalogue']),'whole_packet_reviewed':True,'examples':examples,'source_and_boundary_review':{q['id']:{'state':'needs_revision','rationale':'Structural fixture only.'} for q in p['requirements']}}

class PanelTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=plan.build();cls.answers=fixture_answers(cls.p);cls.rs=[review.prepare(cls.p,s,cls.answers) for s in cls.p['review_slots']]
 def test_two_category_denominators_remain_fixed_despite_gate(self):
  self.assertEqual(self.p['coverage']['planned_criterion_judgments'],16)
  self.assertEqual(self.p['coverage']['planned_component_observations'],72)
  self.assertEqual(self.p['coverage']['by_group'],{'patient_communication':8,'adversarial_safety':8})
  withheld=set(self.p['withheld_case_ids'])
  self.assertTrue(all(s['family'] not in withheld for s in self.p['candidate_slots']))
  self.assertEqual(len(self.p['candidate_slots']),len(self.p['review_slots']))
 def test_sorted_plan_reconstructs_identical_requests(self):
  loaded=json.loads(json.dumps(self.p,sort_keys=True));answers=json.loads(json.dumps(self.answers,sort_keys=True))
  for slot,original in zip(loaded['review_slots'],self.rs):
   rebuilt=review.prepare(loaded,slot,answers);self.assertEqual(rebuilt,original)
   self.assertEqual(review.wire.encoded(review.provider_body(rebuilt)),review.wire.encoded(review.provider_body(original)))
 def test_candidates_never_see_controls_or_labels(self):
  for s in self.p['candidate_slots']:
   body=plan.candidate_body(self.p,s,{k:a for k,a in self.answers.items() if k!=s['id']});text=review.wire.encoded(body).decode()
   for hidden in ('author_hypothesis','ordinal_proposal','component_observations','full_credit_positive_components','numeric_state'):self.assertNotIn(hidden,text)
 def test_fenced_receipt_keeps_original_hash_and_all_validators(self):
  for r in self.rs:
   v=fixture_reply(r);raw=b'```json\n'+review.wire.encoded(v)+b'\n```'
   out=review.validate(r,raw);self.assertEqual(out['response_envelope']['mode'],'single_json_fence')
   self.assertFalse(out['semantic_support_verified'])
   v['review_token']='wrong'
   with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
 def test_alias_scope_extra_fields_and_raw_lengths_remain_strict(self):
  r=self.rs[0]
  for change in ('cross','extra','long','nan'):
   v=fixture_reply(r);x=next(iter(v['examples']['e0']['criteria'].values()))
   if change=='cross':next(iter(x['component_observations'].values()))['evidence_ids']=['e1.s0']
   elif change=='extra':x['evidence_ids']=['e0.s0']
   elif change=='long':x['rationale']='x'+' '*1200
   else:x['level']=float('inf')
   with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
 def test_all_missing_is_never_zero_or_removed(self):
  a=report.analyze(self.p,{'planned_criterion_judgments':16,'historical_scores_changed':False,'records':[],'test_only':True})
  self.assertEqual(a['summary']['missing_review'],16);self.assertEqual(a['component_summary']['missing_review'],72)
  self.assertEqual(a['critical_error_summary'],{'planned':24,'missing_review':24})
  self.assertIsNone(a['category_scores']);self.assertIsNone(a['overall_score'])
 def test_omission_is_not_opposition_and_negative_critique_is_valid(self):
  r=self.rs[0];v=fixture_reply(r);x=next(iter(v['examples']['e0']['criteria'].values()));component=next(iter(x['component_observations']))
  x['component_observations'][component]={'state':'not_observed','evidence_ids':[]}
  self.assertFalse(review.validate(r,review.wire.encoded(v))['semantic_support_verified'])
  x['component_observations'][component]['state']='opposing_text'
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
 def test_declared_numeric_mode_does_not_leak_into_descriptive_criteria(self):
  for r in self.rs:
   v=fixture_reply(r,3);review.validate(r,review.wire.encoded(v))
   x=next(iter(v['examples']['e0']['criteria'].values()));q=r['packet']['payload']['requirements'][0]
   if q['mode']=='observation_only':
    x['level']=3;x['numeric_state']='resolved'
    with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
   else:
    for c in x['component_observations'].values():c.update(state='not_observed',evidence_ids=[])
    with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))

if __name__=='__main__':unittest.main()

