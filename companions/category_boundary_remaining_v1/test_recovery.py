from copy import deepcopy
from pathlib import Path
import json,tempfile,unittest
from unittest.mock import patch
from . import native as n,bridge as b
from companions.broader_multistage_v1.test_native import Baseline

class RecoveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.sent=[]
  self.original=n.read(n.preceding.RUN/'MANIFEST.json')['bundles'][0];self.prices=self.original['prices'];self.now=self.prices['observed_at']+100;self.mono=100.
  p=self.root/'protected';p.write_text('immutable');locks=[self.root/'a.lock',self.root/'b.lock']
  for x in locks:x.touch()
  auth={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':67420000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(p):n.old.binding.digest(p)},'shared_lock_paths':[str(x) for x in locks],'blocked':{k:[] for k in n.FIELDS}}
  base=Baseline(self.book,auth,clock=lambda:self.now);rows=[{k:r[k] for k in n.FIELDS}|{'quote_micro':r['quote_micro']} for r in self.original['requests']]
  spec={'unit':n.preceding.UNIT,'hold_micro':57000000,'maximum_calls':4,'deadline':self.now+60,'evidence_expires_at':self.now+60,'window_seconds':60,'plan_sha256':n.sha('prior'),'requests_sha256':n.sha(rows)}
  with base.lease():base.create();base.admit(spec,rows);base.claim(n.preceding.UNIT);base.settle(rows[0]['id'],'unknown',None,n.sha('unknown-origin'),usage_consistent=False)
  self.before=n.prior.book_snapshot(self.book);self.bundle=b.prepare(self.original,self.before,self.prices,self.prices['observed_at']);req=[{k:r[k] for k in n.FIELDS}|{'quote_micro':r['quote_micro']} for r in self.bundle['requests']]
  self.m={'version':n.UNIT,'bundles':[self.bundle],'prior':self.before,'proof':{'never_dispatched_verified':True,'history_matches':[],'old_rejection_excluded':True,'selected':[{k:r[k] for k in n.FIELDS} for r in self.original['requests'][1:]]},'source_pins':{},'test_only':True,'requests':req,'spec':{'unit':n.UNIT,'maximum_calls':3,'hold_micro':n.HOLD,'started_at':self.now,'deadline':self.now+n.WINDOW,'evidence_expires_at':self.prices['expires_at'],'window_seconds':n.WINDOW,'charge_carry_policy_sha256':n.POLICY_SHA,'recovery_origins':n.recovery_origins(self.bundle),'plan_sha256':n.sha('test'),'requests_sha256':n.sha(req)}}
  self.rehash();self.store=n.Store(self.book,self.m,clock=lambda:self.now)
 def rehash(self):
  self.m.pop('manifest_sha256',None);self.m['spec']['runtime_contract_sha256']=n.contract(self.m);self.m['manifest_sha256']=n.sha(self.m)
 def tearDown(self):self.tmp.cleanup()
 def fake(self,r):
  self.sent.append(r['id']);self.now+=.01;self.mono+=.01;return 200,b.encoded(b.software_envelope(r)),True
 def run_unit(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('Offline')),self.store.lease():n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
  return n.replay(self.run,self.book)
 def test_full3_preserves_unknown_and_holds_no_resume(self):
  c=self.run_unit();self.assertEqual(c['request_outcomes'],{'accepted':3});self.assertTrue(c['prior_rows_and_audit_prefix_equal']);self.assertEqual(c['fresh_retained_micro'],57500000)
  self.assertEqual([r['origin_position'] for r in self.bundle['requests']],[1,2,3]);self.assertEqual(len(set(self.sent)),3)
  with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
 def test_combined_view_keeps_unknown_original_observations_missing(self):
  from .analysis import analyze
  a=analyze(self.run_unit())
  self.assertEqual(a['summary'],{'numeric':62,'reviewed_null':0,'missing_review':22})
  self.assertEqual(a['planned_example_judgments'],84)
  self.assertFalse(a['prospective_decisions'][0]['case_eligible_for_separate_exploration'])
  self.assertTrue(a['parent_report_unchanged'])
 def test_body_changes_only_receipt_token_and_bound_schema(self):
  for r in self.bundle['requests']:
   old=self.original['requests'][r['origin_position']];a=deepcopy(r['body']);z=deepcopy(old['body'])
   self.assertEqual(json.dumps(a,sort_keys=True).replace(r['review_token'],'TOKEN'),json.dumps(z,sort_keys=True).replace(old['review_token'],'TOKEN'))
   self.assertEqual(r['canonical_semantic'],old['semantic']);self.assertNotEqual(r['semantic'],r['canonical_semantic'])
  with self.assertRaises(ValueError):b.capture(self.bundle,self.original['requests'][0]['id'],200,b'{}')
 def test_consumed_or_uncertain_origin_and_prior_recovery_rejected(self):
  for state in ('accepted','rejected','unknown','intent','pending'):
   before=deepcopy(self.before);row=next(r for r in before['tables']['requests'] if r['id']==self.original['requests'][1]['id']);row['state']=state
   with self.assertRaises(ValueError):b.prepare(self.original,before,self.prices,self.prices['observed_at'])
  before=deepcopy(self.before);before['tables']['units'].append({'id':'earlier','spec':json.dumps({'recovery_origins':[{'canonical_semantic':self.original['requests'][1]['semantic']}]}),'state':'closed'})
  with self.assertRaises(ValueError):b.prepare(self.original,before,self.prices,self.prices['observed_at'])
 def test_atomic_origin_mutation_rolls_back_and_competing_owner_fails(self):
  h=n.old.binding.digest(self.book);ident=self.original['requests'][1]['id']
  with self.store.lease():
   with self.assertRaises(ValueError):
    with self.store.transaction() as db:db.execute("UPDATE requests SET state='intent' WHERE id=?",(ident,))
   with self.assertRaises(BlockingIOError):
    with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
  self.assertEqual(n.old.binding.digest(self.book),h)
 def test_cap_refusal_is_atomic(self):
  h=n.old.binding.digest(self.book)
  with patch.object(n,'HOLD',44000000):
   self.m['spec']['hold_micro']=n.HOLD;self.rehash();store=n.Store(self.book,self.m,clock=lambda:self.now)
   with store.lease(),self.assertRaises(ValueError):store.admit(self.m['spec'],self.m['requests'])
  self.assertEqual(n.old.binding.digest(self.book),h)
 def test_timeout_stops_and_preserves_full_hold(self):
  def fail(r):self.sent.append(r['id']);raise TimeoutError('not exposed')
  c=self.run_unit(fail);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':2});self.assertEqual(c['fresh_retained_micro'],57500000)
 def test_accounted_rejection_continues_only_distinct_positions(self):
  first=self.bundle['requests'][0]['id']
  def send(r):
   d=b.software_envelope(r);self.sent.append(r['id'])
   if r['id']==first:d['choices'][0]['message']['content']='{}'
   return 200,b.encoded(d),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'rejected':1,'accepted':2});self.assertEqual(len(self.sent),3)
 def test_unknown_usage_stops_without_retry(self):
  def send(r):
   d=b.software_envelope(r);d['usage']['total_tokens']+=1;self.sent.append(r['id']);return 200,b.encoded(d),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':2});self.assertEqual(len(self.sent),1)
 def test_two_complete_overloads_keep_reserves(self):
  def send(r):
   if r['provider']=='google':return self.fake(r)
   self.sent.append(r['id']);return 529,b.encoded({'type':'error','error':{'type':'overloaded_error','message':'Overloaded','http_code':'529'},'request_id':'fixture'}),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':2,'accepted':1});self.assertEqual(c['fresh_retained_micro'],57500000)
 def test_time_cutoff_keeps_remaining_unsent(self):
  def send(r):v=self.fake(r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return v
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':1,'not_dispatched':2})
 def test_exact_http_bodies_and_duplicate_dispatch_refused(self):
  for r in self.bundle['requests']:
   raw=b.encoded(b.software_envelope(r));seen=[]
   class Reply:
    status=200
    def read(self,limit):return raw
    def getheader(self,name):return str(len(raw))
   class Connection:
    def __init__(self,host,timeout):pass
    def request(self,method,path,body,headers):seen.append(body)
    def getresponse(self):return Reply()
    def close(self):pass
   t=n.Transport(Connection,lambda p:'fixture-only');t.authorize(r,{k:r[k] for k in n.FIELDS});self.assertEqual(t(r),(200,raw,True));self.assertEqual(seen,[b.encoded(r['body'])])
   with self.assertRaises(ValueError):t(r)

if __name__=='__main__':unittest.main()
