"""Disposable native lane for the fixed fresh panel; no provider or real-book mutation."""
from pathlib import Path
import json,tempfile,unittest
from unittest.mock import patch
from . import native as n,report
from companions.broader_multistage_v1.test_native import Baseline
from .test_panel import fixture_reply
from benchmark.partner_beta.unified_epoch_store_v1 import FIELDS

def envelope(r):
 text='Software fixture only, not a model result.' if r['kind']=='candidate' else n.bridge.encoded(fixture_reply(r['compiled_review'])).decode()
 d={'model':r['model'],'service_tier':'standard'}
 if r['provider']=='google':d.update(status='completed',steps=[{'type':'model_output','content':[{'type':'text','text':text}]}],usage={'total_tokens':140,'total_input_tokens':100,'total_output_tokens':30,'total_thought_tokens':10,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':100}]})
 else:d.update(object='chat.completion',choices=[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],usage={'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':10}})
 return d
class NativeTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.sent=[]
  self.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');self.now=self.prices['observed_at']+100;self.mono=100.
  source=self.root/'protected';source.write_text('Protected historical source');locks=[self.root/'a.lock',self.root/'b.lock']
  for p in locks:p.touch()
  auth={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(source):n.old.binding.digest(source)},'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in FIELDS}}
  baseline=Baseline(self.book,auth,clock=lambda:self.now);row={f:n.sha('prior-uncertain-'+f) for f in FIELDS}|{'quote_micro':100000}
  spec={'unit':'prior','hold_micro':62000000,'maximum_calls':1,'deadline':self.now+60,'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('old'),'requests_sha256':n.sha([row])}
  with baseline.lease():baseline.create();baseline.admit(spec,[row]);baseline.claim('prior');baseline.settle(row['id'],'unknown',None,n.sha('uncertain-receipt'),usage_consistent=False)
  self.before=n.book_snapshot(self.book);self.m=n.assemble(n.FIXED_PLAN,self.prices,self.before,self.now,{},True);self.store=n.Store(self.book,self.m,clock=lambda:self.now)
 def tearDown(self):self.tmp.cleanup()
 def fake(self,r):self.sent.append(r['id']);self.now+=.01;self.mono+=.01;return 200,n.bridge.encoded(envelope(r)),True
 def run_unit(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('No network')),self.store.lease():n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
  return n.replay(self.run,self.book)
 def test_full_scope_carries_prior_unknown_without_double_count_or_veto(self):
  c=self.run_unit();self.assertEqual(c['request_outcomes'],{'accepted':n.CALLS});self.assertEqual((c['accepted_new_candidates'],c['accepted_review_packets']),(n.FIXED_PLAN['maximum_new_candidate_calls'],n.FIXED_PLAN['maximum_new_review_calls']));self.assertEqual(c['fresh_retained_micro'],62000000+n.HOLD);self.assertEqual(c['fresh_available_micro'],38000000-n.HOLD);self.assertEqual(len(set(self.sent)),n.CALLS)
  old=next(u for u in c['retained_exposure']['units'] if u['unit']=='prior');self.assertEqual(old['unresolved_reserve_inside_hold_micro'],100000);self.assertFalse(c['retained_exposure']['double_counted_estimates'])
  a=report.analyze(n.FIXED_PLAN,c);self.assertEqual(a['summary']['missing_review'],n.FIXED_PLAN['coverage']['case_not_admitted_judgments']);self.assertEqual(a['summary']['planned'],96);self.assertIsNone(a['overall_score'])
  with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
 def test_invalid_candidate_skips_two_dependent_reviews_without_refill(self):
  first=self.m['templates'][0]['slot_id']
  def send(r):
   if r['slot_id']!=first:return self.fake(r)
   self.sent.append(r['id']);d=envelope(r);d['steps'][0]['content'][0]['text']='';return 200,n.bridge.encoded(d),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':n.CALLS-3,'rejected':1,'not_dispatched':2});self.assertEqual(len(self.sent),n.CALLS-2);self.assertEqual(len(c['skips']),2)
 def test_complete_invalid_review_proceeds_only_to_distinct_next(self):
  first=next(t['slot_id'] for t in self.m['templates'] if t['kind']=='judge')
  def send(r):
   if r['slot_id']!=first:return self.fake(r)
   self.sent.append(r['id']);d=envelope(r);d['steps'][0]['content'][0]['text']='{}';return 200,n.bridge.encoded(d),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':n.CALLS-1,'rejected':1});self.assertEqual(len(set(self.sent)),n.CALLS);self.assertGreater(report.analyze(n.FIXED_PLAN,c)['summary']['missing_review'],0)
 def test_two_overloads_skip_only_remaining_minimax_and_keep_google(self):
  def send(r):
   if r['provider']=='google':return self.fake(r)
   self.sent.append(r['id']);return 529,n.bridge.encoded({'type':'error','error':{'type':'overloaded_error','message':'Overloaded','http_code':'529'},'request_id':'fixture-'+r['id'][:12]}),True
  c=self.run_unit(send);mm=sum(t['provider']=='minimax' for t in self.m['templates']);expected={'accepted':n.CALLS-mm,'unknown':2}
  if mm>2:expected['not_dispatched']=mm-2
  self.assertEqual(c['request_outcomes'],expected);self.assertEqual(len(self.sent),n.CALLS-max(0,mm-2));self.assertEqual(c['fresh_retained_micro'],62000000+n.HOLD)
 def test_timeout_stops_and_preserves_all_holds(self):
  def send(r):self.sent.append(r['id']);raise TimeoutError('private message')
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':n.CALLS-1});self.assertEqual(c['fresh_retained_micro'],62000000+n.HOLD)
 def test_usage_inconsistent_is_not_accepted(self):
  def send(r):self.sent.append(r['id']);d=envelope(r);d['usage']['total_tokens']+=1;return 200,n.bridge.encoded(d),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':n.CALLS-1});self.assertEqual(c['accepted_new_candidates'],0)
 def test_admission_rollback_and_deadline(self):
  before=n.old.binding.digest(self.book)
  with self.store.lease():
   def fail():raise RuntimeError('rollback')
   with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
   self.assertEqual(n.old.binding.digest(self.book),before)
  def send(r):
   value=self.fake(r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return value
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':1,'not_dispatched':n.CALLS-1});self.assertEqual(c['stop_reason'],'time_limit')
 def test_cap_breach_refuses_before_admission(self):
  before=n.old.binding.digest(self.book);m=json.loads(json.dumps(self.m))
  with patch.object(n,'HOLD',39000000):
   m['spec']['hold_micro']=n.HOLD;m['spec']['runtime_contract_sha256']=n.contract(m);m.pop('manifest_sha256');m['manifest_sha256']=n.sha(m)
   blocked=n.Store(self.book,m,clock=lambda:self.now)
   with blocked.lease(),self.assertRaises(ValueError):blocked.admit(m['spec'],m['requests'])
  self.assertEqual(n.old.binding.digest(self.book),before)
 def test_consumed_identity_and_concurrent_owner_refused(self):
  with self.store.lease():
   self.store.admit(self.m['spec'],self.m['requests'])
   with self.assertRaises(BlockingIOError):
    with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
   r=n.collection.request(n.FIXED_PLAN,self.m['templates'][0],{},self.prices,self.now);self.store.claim_bound(0,r)
   self.store.settle(r['id'],'accepted',100,n.sha('complete-fixture'),usage_consistent=True)
   duplicate=dict(r,slot_id=self.m['templates'][1]['slot_id'])
   with self.assertRaises(ValueError):self.store.claim_bound(1,duplicate)
   self.store.stop('fixture_stop')
if __name__=='__main__':unittest.main()
