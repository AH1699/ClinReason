import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from . import native as n
from companions.judge_revision_check_v1.authority import Bootstrap
class PanelTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');self.now=self.prices['observed_at']+100;self.mono=10.;self.sent=[]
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
 def test_all48_saved_no_generation_replay_and_no_repeat(self):
  c=self.execute();self.assertEqual(c['request_outcomes'],{'accepted':48});self.assertEqual(len(c['records']),48);self.assertEqual(c['fresh_retained_micro'],10000000);self.assertEqual(c['fresh_available_micro'],190000000);self.assertEqual(len(set(self.sent)),48)
  with self.s.lease(),self.assertRaises(ValueError):self.s.admit(self.m['spec'],self.m['requests'])
 def test_unknown_stops_without_retry(self):
  def send(r):self.sent.append(r['id']);raise TimeoutError()
  c=self.execute(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':47});self.assertEqual(len(self.sent),1)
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
  for t in self.m['templates']:
   r=n.collection.request(n.FIXED_PLAN,t,n.FIXED_PLAN['inherited_answers'],self.prices,self.now);raw=n.bridge.encoded(n.collection.software_envelope(r,level=3));seen=[]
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

 def test_predecessor_is_closed_distinct_unit(self):
  self.assertNotEqual(n.preceding.UNIT,n.UNIT)
  v=n.read(n.preceding.WORK/'VERIFICATION.json');self.assertTrue(v['closed_replay_equal'] and v['report_equal'])
