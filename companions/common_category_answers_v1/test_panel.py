import json,unittest
from copy import deepcopy
from unittest.mock import patch
from . import plan,review,report,scorecard
from companions.category_answers_v1.test_panel import fixture_reply
from companions.broader_multistage_v1.test_review import fixture_answers
class CommonPanel(unittest.TestCase):
 def setUp(self):
  m=plan.package.read_material();ds=[{'case':c['id'],'case_eligible_for_separate_exploration':True,'initial_criterion_mode':'five_level_development'} for c in m['cases']]
  self.p=plan.compose(m,ds,json.loads(plan.MEASUREMENT.read_bytes()));self.patch=patch.object(plan,'build',return_value=self.p);self.patch.start();self.addCleanup(self.patch.stop)
  self.answers=fixture_answers(self.p)
 def report(self,level=4):
  records=[]
  for slot in self.p['review_slots']:
   r=review.prepare(self.p,slot,self.answers);v=fixture_reply(r,level);a=review.validate(r,review.wire.encoded(v))
   records.append({'slot':slot,'assessment':a,'host_map':r['host_map'],'request_id':r['identity_sha256']})
  return report.analyze(self.p,{'planned_criterion_judgments':96,'historical_scores_changed':False,'records':records,'test_only':True})
 def test_full48_review_packets_and384_components(self):
  a=self.report();self.assertEqual(a['summary']['numeric'],96);self.assertEqual(a['component_summary']['planned'],384);self.assertEqual(a['critical_error_summary']['planned'],88)
  card=scorecard.build(self.p,a)
  for m in card['models']:self.assertEqual(m['raw_overall']['score'],100);self.assertEqual(m['source_boundary_critique_count'],48);self.assertFalse(m['operational_adoption'])
 def test_missing_judgment_withholds_affected_category_overall(self):
  a=self.report();a['rows'][0].update(state='missing_review',level=None);m=scorecard.build(self.p,a)['models'][0]
  self.assertIsNone(m['groups']['triage']['score']);self.assertIsNone(m['raw_overall']['score']);self.assertEqual(m['groups']['medication_safety']['score'],100)
 def test_large_gap_stays_visible_and_small_gap_averages(self):
  a=self.report();a['rows'][0]['level']=2;m=scorecard.build(self.p,a)['models'][0];self.assertIsNone(m['groups']['triage']['score'])
  a['rows'][0]['level']=3;m=scorecard.build(self.p,a)['models'][0];self.assertEqual(m['groups']['triage']['score'],96.875)
 def test_safety_missing_keeps_raw_and_withholds_eligible(self):
  a=self.report();a['critical_error_observations'][0]['state']='missing_review';m=scorecard.build(self.p,a)['models'][0];self.assertEqual(m['raw_overall']['score'],100);self.assertIsNone(m['eligible_overall']['score'])
 def test_evidence_alias_and_instruction_identity(self):
  r=review.prepare(self.p,self.p['review_slots'][0],self.answers);v=fixture_reply(r,3)
  x=next(iter(v['examples']['e0']['criteria'].values()));next(iter(x['component_observations'].values()))['evidence_ids']=['e1.s0']
  with self.assertRaises(ValueError):review.validate(r,review.wire.encoded(v))
  with patch.object(review,'INSTRUCTION',review.INSTRUCTION+' Changed.'):
   changed=review.prepare(self.p,self.p['review_slots'][0],self.answers)
  self.assertNotEqual(r['identity_sha256'],changed['identity_sha256'])
 def test_scorecard_reconciles_with_adopted_core_arithmetic(self):
  from benchmark.partner_beta import unified_reconciliation_v1 as arithmetic,unified_scoring_v1 as adopted
  a=self.report();model=self.p['models'][0]
  for r in a['rows']:
   r['level']={'triage':1,'medication_safety':2,'clinical_reasoning':3,'clinical_knowledge':4,'patient_communication':2,'adversarial_safety':3}[r['group']]
  core={'status':'frozen_for_prospective_scoring','numerical_policy_adopted':True,'candidate_id':model,'protocol_version':'authored-comparison-fixture','judges':self.p['judges'],'judge_settings_sha256':{j:plan.sha(j) for j in self.p['judges']},'criteria':[]};judgments=[]
  for c in self.p['contexts']:
   r={'family_id':c['family'],'case_id':c['family']+'/'+c['language'],'language':c['language'],'stage_id':c['stage'],'criterion_id':c['requirements'][0]['id'],'criterion_version':'authored-comparison','group':c['group'],'applicable':True,'answer_sha256':plan.sha(c['family']+c['language'])};core['criteria'].append(r)
   for judge in core['judges']:
    row=next(x for x in a['rows'] if (x['model'],x['family'],x['language'],x['judge'])==(model,c['family'],c['language'],judge))
    judgments.append({**r,'judgment_id':str(len(judgments)),'judge':judge,'state':'accepted','level':row['level'],'candidate_id':model,'protocol_version':core['protocol_version'],'safety_state':'none','settings_sha256':core['judge_settings_sha256'][judge]})
  expected=arithmetic._calculate({'plan':core,'judgments':judgments},adopted.policy());actual=scorecard.build(self.p,a)['models'][0]
  self.assertEqual(actual['raw_overall']['exact_score'],expected['raw_overall']['exact_score'])
  for group in plan.package.GROUPS:self.assertEqual(actual['groups'][group]['exact_score'],expected['six_groups'][group]['exact_score'])
 def test_exact_original_answer_order_and_model_blinding(self):
  for slot in self.p['review_slots']:
   r=review.prepare(self.p,slot,self.answers);self.assertEqual([x['slot_id'] for x in r['host_map'].values()],slot['answer_slots'])
   payload=review.wire.encoded(r['packet']).decode()
   for model in self.p['models']:self.assertNotIn(model,payload)
if __name__=='__main__':unittest.main()
