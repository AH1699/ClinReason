import json,tempfile,unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from . import native as n,report
from companions.corrected_original_batch_5_unsent_v1.test_panel import TestBaseline
class RecoveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.sent=[]
  self.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');self.now=self.prices['observed_at']+100;self.mono=100.
  protected=self.root/'protected';protected.write_text('History');locks=[self.root/'a.lock',self.root/'b.lock']
  for p in locks:p.touch()
  a={'simulation_only':True,'fresh_cap_micro':200000000,'prior_retained_micro':414720000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(protected):n.old.binding.digest(protected)},'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in n.FIELDS}}
  b=TestBaseline(self.book,a,clock=lambda:self.now)
  original=n.read(n.preceding.RUN/'MANIFEST.json');rows=[]
  for pos,t in enumerate(original['templates']):
   r=n.read(n.preceding.RUN/f'request-{pos:02d}.json') if pos<59 else t
   rows.append({k:r[k] for k in n.FIELDS}|{'quote_micro':r['quote_micro']})
  with b.lease():
   b.create()
   q={f:n.sha('diagnostics-'+f) for f in n.FIELDS}|{'quote_micro':1000}
   spec={'unit':'diagnostic-fixture','hold_micro':116200000,'maximum_calls':1,'deadline':self.now+60,'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('fixture'),'requests_sha256':n.sha([q])}
   b.admit(spec,[q]);b.claim(spec['unit']);b.settle(q['id'],'accepted',100,n.sha('receipt'));b.claim(spec['unit'])
   spec={**spec,'hold_micro':17600000,'unit':n.preceding.UNIT,'maximum_calls':108,'requests_sha256':n.sha(rows)};b.admit(spec,rows)
   for i in range(58):
    r=b.claim(n.preceding.UNIT);b.settle(r['id'],'accepted',100,n.sha('receipt'+str(i)))
   r=b.claim(n.preceding.UNIT);b.settle(r['id'],'unknown',None,n.sha('unknown58'),usage_consistent=False)
  self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True)
  self.store=n.Store(self.book,self.m,clock=lambda:self.now)
 def tearDown(self):self.tmp.cleanup()
 def fake(self,r):
  self.sent.append(r['id']);self.now+=.01;self.mono+=.01
  d=n.collection.software_envelope(r,level=3)
  if r['provider']=='google':
   d['usage']['total_cached_tokens']=25;d['usage']['cached_tokens_by_modality']=[{'modality':'text','tokens':25}]
  return 200,n.bridge.encoded(d),True
 def run_unit(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('No network')),self.store.lease():n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
  return n.replay(self.run,self.book)
 def test_full49_no_generation_exact_original_identity_and_prior_preserved(self):
  c=self.run_unit();self.assertEqual(c['request_outcomes'],{'accepted':49});self.assertEqual(c['accepted_new_candidates'],0);self.assertEqual(c['inherited_candidates_preserved'],36)
  self.assertEqual(c['fresh_retained_micro'],143800000);self.assertEqual(c['fresh_available_micro'],56200000);self.assertEqual(len(set(self.sent)),49)
  self.assertTrue(c['prior_rows_and_audit_prefix_equal']);r=report.build(c);self.assertEqual(r['counts'],{'numeric':69,'reviewed_null':1,'missing':2})
  self.assertEqual([e['origin_position'] for e in self.m['spec']['recovery_origins']],list(range(59,108)))
  with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
 def test_consumed_uncertain_or_unclosed_origins_refused(self):
  for state in ('accepted','rejected','unknown','intent','pending'):
   m=deepcopy(self.m);row=next(r for r in m['prior']['tables']['requests'] if r['unit']==n.preceding.UNIT and r['position']==59);row['state']=state
   with self.assertRaises(ValueError):n.origin_proof(m)
  m=deepcopy(self.m);m['prior']['tables']['units'].append({'state':'closed','spec':json.dumps({'recovery_origins':[self.m['spec']['recovery_origins'][0]]})})
  with self.assertRaises(ValueError):n.origin_proof(m)
 def test_timeout_single_call_full_hold(self):
  def send(r):self.sent.append(r['id']);raise TimeoutError()
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':48});self.assertEqual(len(self.sent),1);self.assertEqual(c['unit_retained_micro'],10000000)
 def test_inconsistent_usage_stops(self):
  def send(r):
   d=n.collection.software_envelope(r);d['usage']['total_tokens']+=1;self.sent.append(r['id']);return 200,n.bridge.encoded(d),True
  self.assertEqual(self.run_unit(send)['request_outcomes'],{'unknown':1,'not_dispatched':48})
 def test_rejection_consumed_no_retry_followed_by_distinct_reviews(self):
  first=self.m['templates'][0]['slot_id']
  def send(r):
   if r['slot_id']!=first:return self.fake(r)
   d=n.collection.software_envelope(r);d['choices'][0]['message']['content']='{}';self.sent.append(r['id']);return 200,n.bridge.encoded(d),True
  self.assertEqual(self.run_unit(send)['request_outcomes'],{'rejected':1,'accepted':48});self.assertEqual(len(set(self.sent)),49)
 def test_deadline_no_refill(self):
  def send(r):v=self.fake(r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return v
  self.assertEqual(self.run_unit(send)['request_outcomes'],{'accepted':1,'not_dispatched':48})
 def test_atomic_rollback_exclusive_lease_and_cap(self):
  h=n.old.binding.digest(self.book)
  def fail():raise RuntimeError('rollback')
  with self.store.lease():
   with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
   with self.assertRaises(BlockingIOError):
    with n.Store(self.book,self.m).lease():pass
  self.assertEqual(n.old.binding.digest(self.book),h)
  with patch.object(n,'HOLD',185000000):
   m=deepcopy(self.m);m['spec']['hold_micro']=n.HOLD;m['spec']['runtime_contract_sha256']=n.contract(m);m.pop('manifest_sha256');m['manifest_sha256']=n.sha(m);s=n.Store(self.book,m,clock=lambda:self.now)
   with s.lease(),self.assertRaises(ValueError):s.admit(m['spec'],m['requests'])
  self.assertEqual(n.old.binding.digest(self.book),h)
 def test_duplicate_bound_identity_refused(self):
  with self.store.lease():
   self.store.admit(self.m['spec'],self.m['requests']);r=n.collection.request(n.FIXED_PLAN,self.m['templates'][0],n.FIXED_PLAN['inherited_answers'],self.prices,self.now)
   self.store.claim_bound(0,r);self.store.settle(r['id'],'accepted',100,n.sha('result'))
   q=n.collection.request(n.FIXED_PLAN,self.m['templates'][1],n.FIXED_PLAN['inherited_answers'],self.prices,self.now);q.update({k:r[k] for k in n.FIELDS})
   with self.assertRaises(ValueError):self.store.claim_bound(1,q)
 def test_exact_native_transport_once(self):
  for t in self.m['templates']:
   r=n.collection.request(n.FIXED_PLAN,t,n.FIXED_PLAN['inherited_answers'],self.prices,self.now);raw=n.bridge.encoded(n.collection.software_envelope(r,level=3));seen=[]
   class Response:
    status=200
    def read(self,limit):return raw
    def getheader(self,name):return str(len(raw))
   class Connection:
    def __init__(self,host,timeout):pass
    def request(self,method,path,body,headers):seen.append(body)
    def getresponse(self):return Response()
    def close(self):pass
   transport=n.Transport(Connection,lambda p:'fixture');transport.authorize(r,{k:r[k] for k in n.FIELDS});self.assertEqual(transport(r),(200,raw,True));self.assertEqual(seen,[n.bridge.encoded(r['body'])])
   with self.assertRaises(ValueError):transport(r)
 def test_price_binding(self):
  n.verify_price_binding(self.prices);p=deepcopy(self.prices);p['observed_at']+=1
  with self.assertRaises(ValueError):n.verify_price_binding(p)
if __name__=='__main__':unittest.main()
