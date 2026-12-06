import json,tempfile,unittest,time
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from . import native as n, report
from companions.corrected_original_batch_5_unsent_v1.test_panel import TestBaseline
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.sent=[]
  self.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');self.now=self.prices['observed_at']+100;self.mono=100.
  protected=self.root/'protected';protected.write_text('History');locks=[self.root/'a.lock',self.root/'b.lock']
  for p in locks:p.touch()
  a={'simulation_only':True,'fresh_cap_micro':200000000,'prior_retained_micro':414720000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(protected):n.old.binding.digest(protected)},'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in n.FIELDS}}
  b=TestBaseline(self.book,a,clock=lambda:self.now)
  with b.lease():
   b.create();q={f:n.sha('prior-'+f) for f in n.FIELDS}|{'quote_micro':1000}
   spec={'unit':'prior-fixture','hold_micro':143800000,'maximum_calls':1,'deadline':self.now+60,'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('fixture'),'requests_sha256':n.sha([q])}
   b.admit(spec,[q]);b.claim(spec['unit']);b.settle(q['id'],'accepted',100,n.sha('receipt'));b.claim(spec['unit'])
  self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True);self.store=n.Store(self.book,self.m,clock=lambda:self.now)
 def tearDown(self):self.tmp.cleanup()
 def fake(self,r):
  self.sent.append(r['id']);self.now+=.01;self.mono+=.01
  d=n.collection.software_envelope(r,level=3)
  if r['provider']=='google':d['usage'].update(total_cached_tokens=25,cached_tokens_by_modality=[{'modality':'text','tokens':25}])
  return 200,n.bridge.encoded(d),True
 def run_unit(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('No network')),self.store.lease():n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
  return n.replay(self.run,self.book)
 def test_full_scope(self):
  c=self.run_unit();self.assertEqual(c['request_outcomes'],{'accepted':96});self.assertEqual(c['accepted_new_candidates'],0);self.assertEqual(c['inherited_candidates_preserved'],48);self.assertTrue(c['prior_rows_and_audit_prefix_equal']);self.assertEqual(c['fresh_retained_micro'],163800000);self.assertEqual(report.build(c)['counts'],{'numeric':96})
  self.assertEqual(len(set(self.sent)),96)
  with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
 def test_timeout_no_retry(self):
  def send(r):self.sent.append(r['id']);raise TimeoutError()
  self.assertEqual(self.run_unit(send)['request_outcomes'],{'unknown':1,'not_dispatched':95});self.assertEqual(len(self.sent),1)
 def test_known_format_reject_continue(self):
  first=self.m['templates'][0]['slot_id']
  def send(r):
   if r['slot_id']!=first:return self.fake(r)
   d=n.collection.software_envelope(r);d['steps'][0]['content'][0]['text']='{}';self.sent.append(r['id']);return 200,n.bridge.encoded(d),True
  self.assertEqual(self.run_unit(send)['request_outcomes'],{'rejected':1,'accepted':95})
 def test_cap_rollback_exclusive(self):
  h=n.old.binding.digest(self.book)
  with self.store.lease():
   with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=lambda:(_ for _ in ()).throw(RuntimeError()))
   with self.assertRaises(BlockingIOError):
    with n.Store(self.book,self.m).lease():pass
  self.assertEqual(h,n.old.binding.digest(self.book))
  with patch.object(n,'HOLD',60000000):
   m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True);s=n.Store(self.book,m)
   with s.lease(),self.assertRaises(ValueError):s.admit(m['spec'],m['requests'])
 def test_collision(self):
  proof=n.no_resend_proof(self.m);self.assertEqual(len(proof['selected']),96)
  m=deepcopy(self.m);m['prior']['tables']['requests'].append(proof['selected'][0]['identity'])
  with self.assertRaises(ValueError):n.no_resend_proof(m)
 def test_contract_only_one_atom_removed(self):
  old=n.read(n.ROOT/'companions/broader_next_batch_3/material_v3.json');old=next(c for c in old['cases'] if c['id']=='NEXT-COMMS-03');new=next(c for c in n.design.material()['cases'] if c['id']=='NEXT-COMMS-03')
  expected=deepcopy(old);expected['descriptive_obligations']['support']=expected['descriptive_obligations']['support'][:1];self.assertEqual(expected,new)
  self.assertNotIn('NEXT-COMMS-01',{s['family'] for s in n.FIXED_PLAN['candidate_slots']})
  for i in (1,2,3):
   mat=n.read(n.ROOT/f'companions/broader_next_batch_{i}'/('material.json' if i==1 else 'material_v3.json'))
   for c in mat['cases']:
    new=next((x for x in n.design.material()['cases'] if x['id']==c['id']),None)
    if new and c['id']!='NEXT-COMMS-03':self.assertEqual(new,c)
 def test_answers_and_unaffected_sources(self):
  n.old.binding.verify_files(n.ROOT,n.read(n.WORK/'SAVED_INPUTS.json')['source_sha256'])
  for a in n.FIXED_PLAN['inherited_answers'].values():self.assertEqual(n.design.digest(a['text'].encode()),a['answer_sha256'])
  self.assertEqual(n.review.compact.VERSION,'source-evidence-contract-clarity-v1')
 def test_native_transport_single_use(self):
  t=self.m['templates'][0];r=n.collection.request(n.FIXED_PLAN,t,n.FIXED_PLAN['inherited_answers'],self.prices,self.now);raw=n.bridge.encoded(n.collection.software_envelope(r,3));seen=[]
  class Response:
   status=200
   def read(self,limit):return raw
   def getheader(self,name):return str(len(raw))
  class Connection:
   def __init__(self,host,timeout):pass
   def request(self,method,path,body,headers):seen.append(body)
   def getresponse(self):return Response()
   def close(self):pass
  t=n.Transport(Connection,lambda p:'fixture');t.authorize(r,{k:r[k] for k in n.FIELDS});self.assertEqual(t(r),(200,raw,True));self.assertEqual(seen,[n.bridge.encoded(r['body'])])
  with self.assertRaises(ValueError):t(r)
 def test_price_binding(self):n.verify_price_binding(self.prices)
if __name__=='__main__':unittest.main()
