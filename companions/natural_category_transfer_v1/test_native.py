import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from . import native as n,report
from companions.broader_multistage_v1.test_native import Baseline
from benchmark.partner_beta.unified_epoch_store_v1 import FIELDS

class NativeTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.sent=[]
  self.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');self.now=self.prices['observed_at']+100;self.mono=100.
  source=self.root/'protected';source.write_text('Historical fixture');locks=[self.root/'a.lock',self.root/'b.lock']
  for p in locks:p.touch()
  auth={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(source):n.old.binding.digest(source)},'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in FIELDS}}
  baseline=Baseline(self.book,auth,clock=lambda:self.now);row={f:n.sha('old-'+f) for f in FIELDS}|{'quote_micro':100000}
  spec={'unit':'prior','hold_micro':86000000,'maximum_calls':1,'deadline':self.now+60,'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('prior'),'requests_sha256':n.sha([row])}
  with baseline.lease():baseline.create();baseline.admit(spec,[row]);baseline.claim('prior');baseline.settle(row['id'],'unknown',None,n.sha('old-unknown'),usage_consistent=False)
  self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True);self.store=n.Store(self.book,self.m,clock=lambda:self.now)
 def tearDown(self):self.tmp.cleanup()
 def fake(self,r):
  self.sent.append(r['id']);self.now+=.01;self.mono+=.01
  return 200,n.bridge.encoded(n.collection.software_envelope(r,level=3)),True
 def run_unit(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('No network')),self.store.lease():n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
  return n.replay(self.run,self.book)
 def test_full36_and_saved_replay_exact(self):
  c=self.run_unit();self.assertEqual(c['request_outcomes'],{'accepted':36});self.assertEqual(len(set(self.sent)),36);self.assertEqual(c['fresh_retained_micro'],91000000);self.assertTrue(c['prior_rows_and_audit_prefix_equal'])
  r=report.build(c);self.assertEqual(r['summary']['accepted_reviews'],24);self.assertEqual(r['display_eligible_overall'],75);self.assertIsNone(r['official_overall'])
  self.assertEqual(sum(x['planned_judgments'] for x in r['study_arithmetic']['audit']['slices']),24)
  with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
 def test_bad_candidate_skips_its_two_reviews_without_refill(self):
  first=self.m['templates'][0]['slot_id']
  def send(r):
   if r['slot_id']!=first:return self.fake(r)
   self.sent.append(r['id']);v=n.collection.software_envelope(r);v['choices'][0]['message']['content']='';return 200,n.bridge.encoded(v),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':33,'rejected':1,'not_dispatched':2});self.assertEqual(len(self.sent),34)
  r=report.build(c);self.assertEqual(r['summary']['missing_reviews'],2);self.assertIsNone(r['display_eligible_overall'])
 def test_accounted_bad_review_missing_not_zero(self):
  first=self.m['templates'][12]['slot_id']
  def send(r):
   if r['slot_id']!=first:return self.fake(r)
   self.sent.append(r['id']);v=n.collection.software_envelope(r);v['steps'][0]['content'][0]['text']='{}';return 200,n.bridge.encoded(v),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':35,'rejected':1});r=report.build(c);self.assertEqual(r['summary']['missing_reviews'],1);self.assertIsNone(r['display_eligible_overall'])
 def test_review_overloads_skip_only_remaining_mm(self):
  def send(r):
   if r['kind']=='candidate' or r['provider']=='google':return self.fake(r)
   self.sent.append(r['id']);return 529,n.bridge.encoded({'type':'error','error':{'type':'overloaded_error','message':'Overloaded','http_code':'529'},'request_id':'test-'+r['id'][:12]}),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':24,'unknown':2,'not_dispatched':10});self.assertEqual(c['fresh_retained_micro'],91000000)
 def test_timeout_never_resends(self):
  def send(r):self.sent.append(r['id']);raise TimeoutError('not logged')
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':35});self.assertEqual(len(self.sent),1)
 def test_inconsistent_usage_stops(self):
  def send(r):
   self.sent.append(r['id']);v=n.collection.software_envelope(r);v['usage']['total_tokens']+=1;return 200,n.bridge.encoded(v),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':35});self.assertEqual(c['accepted_new_candidates'],0)
 def test_rollback_and_cutoff(self):
  before=n.old.binding.digest(self.book)
  with self.store.lease():
   def fail():raise RuntimeError('rollback')
   with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
  self.assertEqual(n.old.binding.digest(self.book),before)
  def send(r):
   v=self.fake(r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return v
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':1,'not_dispatched':35});self.assertEqual(c['stop_reason'],'time_limit')
 def test_cap_and_competing_owner(self):
  before=n.old.binding.digest(self.book);m=json.loads(json.dumps(self.m))
  with patch.object(n,'HOLD',15000000):
   m['spec']['hold_micro']=n.HOLD;m['spec']['runtime_contract_sha256']=n.contract(m);m.pop('manifest_sha256');m['manifest_sha256']=n.sha(m);store=n.Store(self.book,m,clock=lambda:self.now)
   with store.lease(),self.assertRaises(ValueError):store.admit(m['spec'],m['requests'])
  self.assertEqual(n.old.binding.digest(self.book),before)
  with self.store.lease(),self.assertRaises(BlockingIOError):
   with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
 def test_duplicate_payload_refused_before_dispatch(self):
  with self.store.lease():
   self.store.admit(self.m['spec'],self.m['requests']);r=n.collection.request(n.FIXED_PLAN,self.m['templates'][0],{},self.prices,self.now);self.store.claim_bound(0,r);self.store.settle(r['id'],'accepted',100,n.sha('test-result'),usage_consistent=True)
   d=dict(r,slot_id=self.m['templates'][1]['slot_id'])
   with self.assertRaises(ValueError):self.store.claim_bound(1,d)
if __name__=='__main__':unittest.main()
