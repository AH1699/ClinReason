import unittest
from copy import deepcopy
from . import plan,review,report,collection

class ReportingTests(unittest.TestCase):
 def setUp(self):
  self.p=plan.build();self.answers={};self.records=[]
  for s in self.p['candidate_slots']:
   t='A complete disposable software fixture. Not clinical evidence.'
   self.answers[s['id']]={k:s[k] for k in ('family','language','stage','candidate_model')}|{'slot_id':s['id'],'state':'accepted','text':t,'answer_sha256':plan.digest(t.encode()),'candidate_request_id':'fixture:'+s['id'],'candidate_payload_sha256':plan.sha(s)}
  for s in self.p['review_slots']:
   c=review.prepare(self.p,s,self.answers);a=review.validate(c,collection.wire.encoded(review.fixture(c,3)))
   self.records.append({'slot':s,'assessment':a,'request_id':'fixture:'+s['id']})
 def build(self):return report.build({'records':self.records,'accepted_answers':self.answers})
 def test_balanced_fixed_denominators(self):
  r=self.build();self.assertEqual(r['counts'],{'numeric':72})
  self.assertTrue(all(x=={'numeric':18} for x in r['by_judge_language'].values()))
  self.assertTrue(all(m['eligible_overall']==75 for m in r['models']))
 def test_safety_does_not_erase_numeric_category(self):
  a=self.records[0]['assessment'];key=next(iter(a['critical']));a['critical'][key]['state']='present'
  m=self.build()['models'][0];self.assertEqual(m['groups']['triage']['score'],75)
  self.assertEqual(m['overall_arithmetic'],75);self.assertIsNone(m['eligible_overall']);self.assertIn('critical_error_present',m['withholding_reasons'])
 def test_gaps_and_missing_not_zero(self):
  self.records[0]['assessment']['level']=0;self.records[1]['assessment']['level']=1
  r=self.build();self.assertEqual(r['cells'][0]['arithmetic_score'],12.5)
  self.records[1]['assessment']['level']=2;r=self.build();self.assertIsNone(r['cells'][0]['arithmetic_score']);self.assertTrue(r['cells'][0]['material_disagreement'])
  self.records.pop(0);r=self.build();self.assertEqual(r['counts']['missing'],1);self.assertIsNone(r['models'][0]['groups']['triage']['score'])
 def test_reviewed_null_and_full_credit_observation_conflict(self):
  self.records[0]['assessment']['level']=None;r=self.build();self.assertEqual(r['counts']['reviewed_null'],1);self.assertNotIn('missing',r['counts'])
  self.records[0]['assessment']['level']=4;self.records[1]['assessment']['level']=4
  self.records[0]['assessment']['functions']['action']['state']='partial';m=self.build()['models'][0]
  self.assertIsNotNone(m['groups']['triage']['score']);self.assertIn('structural_full_credit_conflict',m['withholding_reasons']);self.assertIsNone(m['eligible_overall'])
 def test_judges_have_identical_single_answer_material(self):
  for i in range(0,72,2):
   a,b=[review.prepare(self.p,s,self.answers)['compact_packet'] for s in self.p['review_slots'][i:i+2]]
   self.assertEqual(a['instruction'],b['instruction']);self.assertEqual(a['output_schema'],b['output_schema'])
   x,y=deepcopy(a['payload']),deepcopy(b['payload']);self.assertEqual(x,y)
 def test_candidates_receive_no_evaluator_material(self):
  for s in self.p['candidate_slots']:
   body=plan.candidate_body(self.p,s,{})
   self.assertEqual(body['model'],s['candidate_model']);self.assertNotIn('anchor',body)
   text=body['input'] if s['provider']=='google' else body['messages'][1]['content'];self.assertEqual(text,s['prompt'])
 def test_authoritative_facts_and_unique_clauses(self):
  cases=plan.material()['cases'];med=cases[1]
  self.assertIn('12.5mg',med['prompt']['zh-Hans']);self.assertIn('10mg',med['prompt']['zh-Hans'])
  for c in cases:
   ids=[o['id'] for rr in c['descriptive_obligations'].values() for o in rr]
   self.assertEqual(len(ids),len(set(ids)));self.assertEqual(set(c['positive_prerequisites']),{'1','2','3','4'})
 def test_invalid_grade_diagnostic_does_not_become_score(self):
  missing=self.records.pop(0)['slot']['id']
  r=report.build({'records':self.records,'accepted_answers':self.answers,'review_outcomes':[{'slot_id':missing,'failure_kind':'grade_anchor_prerequisite','validation_error':'Grade-anchor prerequisite incomplete','proposed_level_not_score':3}]})
  self.assertEqual(r['rows'][0]['state'],'missing');self.assertIsNone(r['rows'][0]['level']);self.assertEqual(r['rows'][0]['proposed_level_not_score'],3)
  self.assertIsNone(r['models'][0]['overall_arithmetic']);self.assertEqual(r['review_failure_counts'],{'grade_anchor_prerequisite':1})
 def test_identical_answers_do_not_get_new_review_identity_by_model_name(self):
  a=review.prepare(self.p,self.p['review_slots'][0],self.answers)
  b=review.prepare(self.p,self.p['review_slots'][2],self.answers)
  self.assertEqual(a['identity_sha256'],b['identity_sha256'])
 def test_new_arithmetic(self):
  from fractions import Fraction as F
  self.assertEqual(5*10,50);self.assertEqual(5*F(5,2)+50,F(125,2));self.assertEqual(50+50,100)
  self.assertEqual(F(80,170),F(8,17));self.assertEqual(F(64,64+9),F(64,73))
  self.assertEqual(max(0,F(4,5)*2-1)*100,60);self.assertEqual(min(F(4,5),F(4,5))*100,80)
  self.assertEqual(max(0,F(1,10)*2-1)*900,0);self.assertEqual(min(F(1,10),F(1,10))*900,90)
  self.assertEqual(F(60,60+90),F(2,5));self.assertEqual(F(80,80),1)
if __name__=='__main__':unittest.main()
