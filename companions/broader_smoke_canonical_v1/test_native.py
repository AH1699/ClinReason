import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from . import native as n
from companions.judge_revision_check_v1.authority import Bootstrap
class PanelTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');self.now=max([self.prices['observed_at']]+[p['observed_at'] for p in n.design.profiles() if 'observed_at' in p])+100;self.mono=10.;self.sent=[]
  f=self.root/'protected';f.write_text('old');locks=[self.root/'a.lock',self.root/'b.lock'];[p.touch() for p in locks]
  a={'simulation_only':True,'fresh_cap_micro':200000000,'prior_retained_micro':598520000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(f):n.old.binding.digest(f)},'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in n.FIELDS}}
  b=Bootstrap(self.book,a,clock=lambda:self.now)
  with b.lease():b.create()
  self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True);self.s=n.Store(self.book,self.m,clock=lambda:self.now)
 def tearDown(self):self.tmp.cleanup()
 def send(self,r):
  self.sent.append(r['id']);self.now+=.01;self.mono+=.01
  v=n.collection.software_envelope(r,level=3)
  if r['provider']=='google':v['usage']['total_cached_tokens']=25;v['usage']['cached_tokens_by_modality']=[{'modality':'text','tokens':25}]
  return 200,n.bridge.encoded(v),True
 def execute(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('No network')),self.s.lease():n.execute(self.s,send or self.send,self.run,monotonic=lambda:self.mono)
  return n.replay(self.run,self.book)
 def test_all25_new_candidates_and_reviews_replay_and_no_repeat(self):
  c=self.execute();self.assertEqual(c['request_outcomes'],{'accepted':25});self.assertEqual(len(c['records']),20);self.assertEqual(c['fresh_retained_micro'],5000000);self.assertEqual(c['fresh_available_micro'],195000000);self.assertEqual(len(set(self.sent)),25)
  with self.s.lease(),self.assertRaises(ValueError):self.s.admit(self.m['spec'],self.m['requests'])
 def test_unknown_stops_without_retry(self):
  def send(r):self.sent.append(r['id']);raise TimeoutError()
  c=self.execute(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':24});self.assertEqual(len(self.sent),1)
 def test_price_and_identity_guards(self):
  n.verify_price_binding(self.prices);bad=json.loads(json.dumps(self.prices));bad['rates']['google']['output_rate_per_million_usd']='0'
  with self.assertRaises(ValueError):n.verify_price_binding(bad)
  proof=n.no_resend_proof(self.m);self.assertTrue(proof)
 def test_admission_rollback_and_shared_lock(self):
  before=n.old.binding.digest(self.book)
  def fail():raise RuntimeError('rollback')
  with self.s.lease(),self.assertRaises(RuntimeError):self.s.admit(self.m['spec'],self.m['requests'],before_commit=fail)
  self.assertEqual(n.old.binding.digest(self.book),before)
  with self.s.lease(),self.assertRaises(BlockingIOError):
   with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
 def test_no_resend_blocked_and_duplicate(self):
  r=n.collection.request(n.FIXED_PLAN,self.m['templates'][0],n.FIXED_PLAN['inherited_answers'],self.prices,self.now)
  with self.s.lease():
   self.s.admit(self.m['spec'],self.m['requests']);self.s.claim_bound(0,r);self.s.settle(r['id'],'accepted',100,n.sha('result'),usage_consistent=True)
   q=n.collection.request(n.FIXED_PLAN,self.m['templates'][1],n.FIXED_PLAN['inherited_answers'],self.prices,self.now);q.update({f:r[f] for f in n.FIELDS})
   with self.assertRaises(ValueError):self.s.claim_bound(1,q)

 def test_exact_one_use_transport(self):
  accepted=json.loads(json.dumps(n.FIXED_PLAN['inherited_answers']))
  for t in self.m['templates']:
   r=n.collection.request(n.FIXED_PLAN,t,accepted,self.prices,self.now);raw=n.bridge.encoded(n.collection.software_envelope(r,level=3));seen=[]
   captured=n.collection.capture(r,200,raw,True)
   if r['kind']=='candidate':accepted[r['slot_id']]=captured['evaluation']['answer']
   saved=n.bridge.strict_json(n.bridge.encoded(r),n.bridge.LIMIT)
   self.assertEqual(n.collection.capture(r,200,raw,True),n.collection.capture(saved,200,raw,True))
   class Response:
    status=200
    def read(self,limit):return raw
    def getheader(self,name):return str(len(raw))
   class Connection:
    def __init__(self,host,timeout):pass
    def request(self,method,path,body,headers):seen.append(body)
    def getresponse(self):return Response()
    def close(self):pass
   transport=n.Transport(Connection,lambda provider:'disposable-not-a-key');transport.authorize(r,{k:r[k] for k in n.FIELDS})
   self.assertEqual(transport(r),(200,raw,True));self.assertEqual(seen,[n.bridge.encoded(r['body'])])
   with self.assertRaises(ValueError):transport(r)

 # Real predecessor closure/acceptance is enforced by prepare(), not a fixture test.
 def test_router_usage_error_stops_and_keeps_later_requests_unsent(self):
  def send(r):
   self.sent.append(r['id']);v=n.collection.software_envelope(r,level=3)
   if r['provider']=='openrouter':v['usage']['total_tokens']=999
   return 200,n.bridge.encoded(v),True
  c=self.execute(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':24});self.assertEqual(len(self.sent),1)
 def test_router_endpoint_attempt_and_model_mismatch_rejected(self):
  t=next(t for t in self.m['templates'] if t['provider']=='openrouter');r=n.collection.request(n.FIXED_PLAN,t,{},self.prices,self.now)
  for mutate in (lambda v:v['openrouter_metadata'].update(attempt=2),lambda v:v['openrouter_metadata']['endpoints']['available'][0].update(provider='Other'),lambda v:v.update(model='wrong-model'),lambda v:v['openrouter_metadata'].update(is_byok=True)):
   v=n.collection.software_envelope(r);mutate(v);c=n.collection.capture(r,200,n.bridge.encoded(v),True)
   self.assertFalse(c['evaluation']['can_continue']);self.assertIsNone(c['evaluation']['answer'])
 def test_router_fee_reasoning_and_raw_receipt_preserved(self):
  t=next(t for t in self.m['templates'] if t['provider']=='openrouter');r=n.collection.request(n.FIXED_PLAN,t,{},self.prices,self.now);v=n.collection.software_envelope(r)
  v['usage']['prompt_tokens_details']={'cached_tokens':20};v['usage']['cost_details']={'upstream_inference_cost':0.001}
  raw=n.bridge.encoded(v);c=n.collection.capture(r,200,raw,True);a=c['evaluation']['accounting']
  self.assertTrue(c['evaluation']['can_continue']);self.assertEqual(a['completion_tokens_including_reasoning'],40);self.assertEqual(a['reasoning_tokens_subset'],10);self.assertEqual(a['cached_tokens_subset'],20)
  self.assertEqual(c['raw_sha256'],n.bridge.digest(raw));self.assertEqual(a['upstream_cost_details_saved_not_added'],v['usage']['cost_details'])
 def test_router_incomplete_receipt_is_never_accepted(self):
  t=next(t for t in self.m['templates'] if t['provider']=='openrouter');r=n.collection.request(n.FIXED_PLAN,t,{},self.prices,self.now);raw=n.bridge.encoded(n.collection.software_envelope(r))
  c=n.collection.capture(r,200,raw,False);state,proceed,known=n.outcome_state(r,c)
  self.assertFalse(proceed);self.assertEqual(state,'delivery_uncertain');self.assertIsNone(c['evaluation']['answer'])

 def test_inherited_google_material_and_new_router_task_are_separate(self):
  plan=n.FIXED_PLAN;self.assertEqual(len(plan['inherited_answers']),5)
  self.assertTrue(all(x['provider']=='openrouter' for x in plan['candidate_slots']))
  old=n.read(n.ROOT/'work/broader-smoke-v1/run/request-04.json')
  new=n.collection.request(plan,self.m['templates'][0],plan['inherited_answers'],self.prices,self.now)
  self.assertEqual(new['profile']['provider_slug'],'deepseek')
  self.assertTrue(all(new[f]!=old[f] for f in n.FIELDS))
  original=n.read(n.ROOT/'work/broader-smoke-v1/MATERIAL.json')
  for slot in plan['review_slots'][:8]:
   compiled=n.review.prepare(plan,slot,plan['inherited_answers']);host=compiled['compact_packet']['parent']['host']
   self.assertEqual(host['context'],original['prompts'][slot['language']])
   self.assertEqual({k:host['anchor'][k] for k in original['rubrics'][slot['language']]['anchor']},original['rubrics'][slot['language']]['anchor'])
  self.assertEqual(n.design.material()['reference']['usable_kits'],24)
  self.assertEqual(n.design.material()['reference']['full_boxes'],8)
 def test_prior_unknown_and_hold_survive_new_unit_unchanged(self):
  authority=json.loads(self.m['prior']['tables']['epoch'][0]['authority'])
  class Prior(Bootstrap):
   def state(self,db):
    result=super().state(db)
    for row in result['epoch']:row['authority']=n.sha(json.loads(row['authority']))
    return result
  b=Prior(self.book,authority,clock=lambda:self.now)
  req={f:n.sha('old-policy-block-'+f) for f in n.FIELDS};req['quote_micro']=122460
  spec={'unit':'old-policy-block','hold_micro':6000000,'maximum_calls':1,'deadline':self.now+100,'evidence_expires_at':self.now+200,'window_seconds':100,'plan_sha256':n.sha('old-plan'),'requests_sha256':n.sha([req])}
  with b.lease():
   b.admit(spec,[req]);b.claim('old-policy-block');b.settle(req['id'],'unknown',None,n.sha('404'),usage_consistent=False)
  before=n.book_snapshot(self.book)
  self.m=n.assemble(n.FIXED_PLAN,self.prices,before,self.now,{},test_only=True);self.s=n.Store(self.book,self.m,clock=lambda:self.now)
  c=self.execute();self.assertEqual(c['fresh_retained_micro'],11000000)
  self.assertTrue(c['prior_rows_and_audit_prefix_equal'])
  prior=next(u for u in c['retained_exposure']['units'] if u['unit']=='old-policy-block')
  self.assertEqual(prior['retained_micro'],6000000);self.assertEqual(prior['unresolved_attempts'],1);self.assertEqual(prior['unresolved_reserve_inside_hold_micro'],122460)

 def test_exact_original_unsent_mapping_and_saved_answer_reconciliation(self):
  proof=n.no_resend_proof(self.m)
  self.assertEqual([r['original_position'] for r in proof['unsent_mapping']],list(range(1,26)))
  origin=n.design.origin.build();prices=self.prices
  for slot in n.FIXED_PLAN['candidate_slots']:
   original_slot=next(s for s in origin['candidate_slots'] if s['id']==slot['id'])
   old=n.design.origin.candidate_request(origin,original_slot,prices['native_observation'],self.now)
   new=n.design.candidate_request(n.FIXED_PLAN,slot,prices['native_observation'],self.now)
   self.assertEqual({k:new[k] for k in n.FIELDS},{k:old[k] for k in n.FIELDS});self.assertEqual(new['body'],old['body'])
  self.assertNotIn(origin['candidate_slots'][0]['id'],[s['id'] for s in n.FIXED_PLAN['candidate_slots']])
  self.assertIn(origin['candidate_slots'][0]['id'],n.FIXED_PLAN['inherited_answers'])
 def test_exact_canonical_metadata_accepted_without_relaxing_provider(self):
  r=n.collection.request(n.FIXED_PLAN,self.m['templates'][0],n.FIXED_PLAN['inherited_answers'],self.prices,self.now)
  v=n.collection.software_envelope(r);v['openrouter_metadata']['endpoints']['available'][0]['model']=r['profile']['canonical_model']
  self.assertTrue(n.collection.capture(r,200,n.bridge.encoded(v),True)['evaluation']['can_continue'])
  v['openrouter_metadata']['endpoints']['available'][0]['model']='unrelated-canonical-model'
  self.assertFalse(n.collection.capture(r,200,n.bridge.encoded(v),True)['evaluation']['can_continue'])

 def test_all_review_payloads_match_original_never_dispatched_design(self):
  from companions.broader_smoke_policy_v1 import collection as origin_collection,native as origin_native
  accepted=json.loads(json.dumps(n.FIXED_PLAN['inherited_answers']));origin=n.design.origin.build()
  for t in self.m['templates']:
   r=n.collection.request(n.FIXED_PLAN,t,accepted,self.prices,self.now)
   ot=origin_native.templates(origin,self.prices,self.now)[t['position']+1]
   prior_request=origin_collection.request(origin,ot,accepted,self.prices,self.now)
   self.assertEqual(r['body'],prior_request['body']);self.assertEqual({k:r[k] for k in n.FIELDS},{k:prior_request[k] for k in n.FIELDS})
   if r['kind']=='candidate':accepted[r['slot_id']]=n.collection.capture(r,200,n.bridge.encoded(n.collection.software_envelope(r)),True)['evaluation']['answer']
