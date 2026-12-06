import base64,hashlib,unittest
from collections import Counter
from .common import ROOT,WORK,read,file_hash,digest
from .prepare import review,load_families,releases,REGISTRY
from .prices import bind
from companions.bank_v2_m5.admission import validate_plan,BudgetPolicy
from companions.bank_v2_round2_m2_r1 import requests as original
from companions.output_reliability_v1 import protocol as flat

class PreparationTests(unittest.TestCase):
 def test_exact_inventory_units_and_frozen_sources(self):
  p=read(WORK/'PLAN.json');required=validate_plan(p)
  self.assertEqual(len(p['slots']),1512);self.assertEqual(sum(required.values()),734664672)
  i=read(WORK/'INPUTS.json');self.assertEqual(len(i['families']),36)
  for row in i['families']:self.assertEqual(file_hash(ROOT/row['source']),row['source_sha256']);self.assertEqual(file_hash(ROOT/row['copy']),row['source_sha256'])
  for u in range(1,7):
   rs=[r for r in i['families'] if r['unit']==u];self.assertEqual(len(rs),6);self.assertEqual(len({r['category'] for r in rs}),6)
  self.assertEqual(len(read(WORK/'CANDIDATE_REQUESTS.json')),504);self.assertEqual(len(read(WORK/'JUDGE_TEMPLATES.json')),1008)
 def test_all_candidate_serialized_bytes_and_no_resend_history(self):
  plan=read(WORK/'PLAN.json');bound={r['slot_id']:r for r in read(WORK/'BOUNDS.json')['candidates']}
  for row in read(WORK/'CANDIDATE_REQUESTS.json'):
   self.assertEqual(file_hash(ROOT/row['path']),row['sha256']);r=read(ROOT/row['path']);raw=base64.b64decode(r['wire_base64']);self.assertEqual(hashlib.sha256(raw).hexdigest(),r['payload_sha256']);self.assertEqual(raw,base64.b64decode(r['request_bytes_base64']));self.assertTrue(bound[row['slot_id']]['fits'])
   for k in ('id','logical','semantic','payload_sha256'):self.assertNotIn(r[k],plan['historical_blocked_identities'][k])
 def test_flat_wire_parity_both_languages_both_judges_and_identical_E8(self):
  prices=read(WORK/'PRICES.json');f=load_families()[0][1];p=read(WORK/'PLAN.json');answer={'text':'Serialization witness only.','answer_sha256':hashlib.sha256(b'Serialization witness only.').hexdigest(),'candidate_request_id':'0'*64}
  for lang in ('en','zh-Hans'):
   for provider in ('google','minimax'):
    s=next(s for s in p['slots'] if s['kind']=='judge' and s['family_id']==f['id'] and s['language']==lang and s['provider']==provider)
    r=review(s,f,answer,prices,prices['observed_at']);old=original.review({'id':s['id'],'answer_slot':s['parent_slot'],'provider':provider,'language':lang,'output_contract':flat.VERSION},f,answer,prices,prices['observed_at'])
    for k in old:self.assertEqual(r[k],old[k])
    second=original.replacement(r,r['id']);self.assertEqual(r['wire_base64'],second['wire_base64']);self.assertEqual(r['payload_sha256'],second['payload_sha256']);self.assertNotEqual(r['id'],second['id'])
 def test_dynamic_oversize_judge_refuses_without_truncation(self):
  prices=read(WORK/'PRICES.json');f=load_families()[0][1];s=next(s for s in read(WORK/'PLAN.json')['slots'] if s['kind']=='judge' and s['family_id']==f['id'])
  text='x'*32000;answer={'text':text,'answer_sha256':hashlib.sha256(text.encode()).hexdigest(),'candidate_request_id':'0'*64}
  with self.assertRaisesRegex(ValueError,'exceeds reserved cap'):review(s,f,answer,prices,prices['observed_at'])
  self.assertEqual(len(answer['text']),32000)
 def test_fresh_public_evidence_quote_and_both_cap_scenarios(self):
  prices,profiles=bind();self.assertEqual(prices,read(WORK/'PRICES.json'));self.assertEqual(profiles,read(WORK/'PROFILES.json'))
  b=read(WORK/'BUDGET.json');self.assertEqual(b['unreleased_required_cap_micro'],1018628884);self.assertEqual(b['conditional_required_cap_after_all_proposed_releases_micro'],943475886);self.assertEqual(b['protected_base_micro'],283964212);self.assertFalse(b['cap_changed']);self.assertEqual(b['release_applied_micro'],0)
  with self.assertRaises(ValueError):BudgetPolicy().admit_offline_fixture(read(WORK/'PLAN.json'),dict(google=283964212,minimax=0,openrouter=0),dict.fromkeys(('google','minimax','openrouter'),2000000000))
 def test_proposed_release_units_keep_sent_costs_and_old_registry(self):
  r=releases();self.assertEqual(r,read(WORK/'RELEASE_PROPOSALS.json'));self.assertEqual(r['total_micro'],75152998);self.assertEqual(file_hash(REGISTRY),r['registry_sha256_before'])
  self.assertEqual([x['amount_micro'] for x in r['donors']],[68305098,3446211,3401689])
  for d in r['donors'][1:]:
   keys=[x['exclusive_unit_key'] for x in d['units']];self.assertEqual(len(keys),len(set(keys)));self.assertEqual(sum(x['retained_known_cost_micro']+x['amount_micro'] for x in d['units']),4160544)
 def test_preserved_history_and_no_go_execution_or_seal(self):
  guard=read(WORK/'HISTORY_GUARD.json')
  for p,h in guard['sha256'].items():self.assertEqual(file_hash(ROOT/p),h,p)
  for name in ('OWNER_GO.json','SEAL.json','execution'):self.assertFalse((WORK/name).exists())
if __name__=='__main__':unittest.main()
