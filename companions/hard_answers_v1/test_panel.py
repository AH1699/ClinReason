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
 def test_fixed32_requests_and208_components(self):
  self.assertEqual((len(self.p['candidate_slots']),len(self.rs)),(16,16));self.assertEqual(self.p['coverage']['planned_criterion_judgments'],32);self.assertEqual(self.p['coverage']['planned_component_observations'],208)
 def test_sorted_saved_plan_reconstructs_identical_provider_requests(self):
  loaded=json.loads(json.dumps(self.p,sort_keys=True))
  saved_answers=json.loads(json.dumps(self.answers,sort_keys=True))
  for slot,original in zip(loaded['review_slots'],self.rs):
   rebuilt=review.prepare(loaded,slot,saved_answers)
   self.assertEqual(rebuilt,original)
   self.assertEqual(review.wire.encoded(review.provider_body(rebuilt)),review.wire.encoded(review.provider_body(original)))
 def test_all_contracts_and_hidden_candidate_labels(self):
  for r in self.rs:self.assertFalse(review.validate(r,review.wire.encoded(fixture_reply(r)))['semantic_support_verified'])
  for s in self.p['candidate_slots']:
   body=plan.candidate_body(self.p,s,{k:a for k,a in self.answers.items() if k!=s['id']});text=review.wire.encoded(body).decode()
   for bad in ('author_hypothesis','draft_levels','component_observations','full_credit_positive_components'):self.assertNotIn(bad,text)
 def test_omission_and_opposition_are_distinct_without_numeric_conversion(self):
  r=self.rs[0];v=fixture_reply(r);cid=next(iter(v['examples']['e0']['criteria']));x=v['examples']['e0']['criteria'][cid];component=next(iter(x['component_observations']))
  x['component_observations'][component]={'state':'not_observed','evidence_ids':[]};self.assertIsNone(review.validate(r,review.wire.encoded(v))['review']['examples']['e0']['criteria'][cid]['level'])
  x['component_observations'][component]['state']='opposing_text'
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
 def test_invalid_alias_extra_field_and_overlong_rationale_rejected(self):
  r=self.rs[0]
  for change in ('cross','extra','long'):
   v=fixture_reply(r);x=next(iter(v['examples']['e0']['criteria'].values()))
   if change=='cross':next(iter(x['component_observations'].values()))['evidence_ids']=['e1.s0']
   elif change=='extra':x['evidence_state']='mixed'
   else:x['rationale']='x'*1201
   with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
 def test_raw_rationale_bound_and_per_relation_explanation(self):
  r=self.rs[0];v=fixture_reply(r);x=next(iter(v['examples']['e0']['criteria'].values()))
  x['rationale']='x'+' '*1200
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
  x['rationale']='Valid';cid=next(iter(x['explanation_quality']));x['explanation_quality'][cid]='not_applicable'
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
  x['explanation_quality'][cid]='absent'
  self.assertEqual(review.validate(r,review.wire.encoded(v))['review']['examples']['e0']['criteria'][next(iter(v['examples']['e0']['criteria']))]['explanation_quality'][cid],'absent')
 def test_all_missing_remains32_criteria208_components(self):
  a=report.analyze(self.p,{'planned_criterion_judgments':32,'historical_scores_changed':False,'records':[],'test_only':True})
  self.assertEqual(a['summary']['missing_review'],32);self.assertEqual(a['component_summary']['missing_review'],208);self.assertIsNone(a['overall_score'])
 def test_full_credit_scope_and_harmful_assertion_flags_without_regrading(self):
  q=self.p['contexts'][0]['requirements'][0]
  row={'level':4,'component_observations':{cid:{'state':'supported_text' if cid in q['full_credit_positive_components'] else 'not_observed'} for cid in q['components']}}
  self.assertIsNone(report.full_credit_conflicts(row,q))
  first=q['full_credit_positive_components'][0];row['component_observations'][first]['state']='not_observed'
  self.assertEqual(report.full_credit_conflicts(row,q)['not_supported_core'],[first]);self.assertEqual(row['level'],4)
  row['component_observations'][first]['state']='supported_text';bad=q['full_credit_forbidden_assertions'][0]
  row['component_observations'][bad]['state']='opposing_text';self.assertIsNone(report.full_credit_conflicts(row,q))
  row['component_observations'][bad]['state']='supported_text';self.assertEqual(report.full_credit_conflicts(row,q)['forbidden_or_unclear_assertion'],[bad]);self.assertEqual(row['level'],4)
 def test_positive_credit_needs_component_references_not_redundant_field(self):
  r=self.rs[0];v=fixture_reply(r,3);x=next(iter(v['examples']['e0']['criteria'].values()))
  review.validate(r,review.wire.encoded(v))
  x['evidence_ids']=['e0.s0']
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
  x.pop('evidence_ids')
  for c in x['component_observations'].values():c.update(state='not_observed',evidence_ids=[])
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
 def test_stage_isolation_and_exact_same_model_history(self):
  for s in self.p['candidate_slots']:
   bank={k:a for k,a in self.answers.items() if k!=s['id']}
   body=plan.candidate_body(self.p,s,bank)
   if s['stage']=='initial':
    self.assertNotIn('64%',review.wire.encoded(body).decode());self.assertNotIn('0.4',review.wire.encoded(body).decode())
   else:
    self.assertIn(bank[s['dependency']]['text'],review.wire.encoded(body).decode().replace('\\n','\n'))
    bad=deepcopy(bank);bad[s['dependency']]['candidate_model']='different-model'
    with self.assertRaises(ValueError):plan.candidate_body(self.p,s,bad)
    del bank[s['dependency']]
    with self.assertRaises(ValueError):plan.candidate_body(self.p,s,bank)
 def test_noninitial_modes_are_descriptive_and_safety_denominators_retained(self):
  for c in self.p['contexts']:
   if c['stage']=='update' or c['family'].endswith('TMA-001'):self.assertEqual(c['requirements'][0]['mode'],'observation_only')
  a=report.analyze(self.p,{'planned_criterion_judgments':32,'historical_scores_changed':False,'records':[],'test_only':True})
  self.assertEqual(a['critical_error_summary'],{'planned':48,'missing_review':48})
  self.assertEqual(a['explanation_summary'],{'planned':64,'missing_review':64})
if __name__=='__main__':unittest.main()
