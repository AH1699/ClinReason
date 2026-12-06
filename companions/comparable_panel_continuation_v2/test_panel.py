import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from . import native as n,report,review
from companions.comparable_panel_v1 import protocol as cp
from companions.comparable_panel_v1.authority import Bootstrap

class TestBaseline(Bootstrap):
 def state(self,db):
  result=super().state(db)
  for row in result['epoch']:row['authority']=n.sha(json.loads(row['authority']))
  return result

class PanelTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.book=self.root/'book.sqlite';self.run=self.root/'run';self.sent=[]
  self.prices=n.read(n.WORK/'PRICE_EVIDENCE.json');self.now=self.prices['observed_at']+100;self.mono=100.
  source=self.root/'protected';source.write_text('History');locks=[self.root/'a.lock',self.root/'b.lock']
  for p in locks:p.touch()
  a={'simulation_only':True,'fresh_cap_micro':100000000,'prior_retained_micro':158420000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(source):n.old.binding.digest(source)},'shared_lock_paths':[str(p) for p in locks],'blocked':{f:[] for f in n.FIELDS}}
  b=TestBaseline(self.book,a,clock=lambda:self.now)
  with b.lease():
   b.create();r={f:n.sha('protected-parent-'+f) for f in n.FIELDS}|{'quote_micro':286890};spec={'unit':'closed-parent','hold_micro':25000000,'maximum_calls':1,'deadline':self.now+60,'evidence_expires_at':self.now+100,'window_seconds':60,'plan_sha256':n.sha('parent'),'requests_sha256':n.sha([r])};b.admit(spec,[r]);b.claim('closed-parent');b.settle(r['id'],'unknown',None,n.sha('uncertain-parent'),usage_consistent=False)
  self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True);self.store=n.Store(self.book,self.m,clock=lambda:self.now)
 def tearDown(self):self.tmp.cleanup()
 def fake(self,r):
  self.sent.append(r['id']);self.now+=.01;self.mono+=.01
  return 200,n.bridge.encoded(n.collection.software_envelope(r,level=3)),True
 def run_unit(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('No network')),self.store.lease():n.execute(self.store,send or self.fake,self.run,monotonic=lambda:self.mono)
  return n.replay(self.run,self.book)
 def test_full75_original_history_and_report(self):
  c=self.run_unit();self.assertEqual(c['request_outcomes'],{'accepted':75});self.assertEqual(len(set(self.sent)),75);self.assertEqual(c['fresh_retained_micro'],45000000);self.assertEqual(c['inherited_candidates_preserved'],52);self.assertEqual(c['accepted_new_candidates'],8)
  r=report.build(c);self.assertEqual(len(r['rows']),120);self.assertEqual(r['missing_reviews'],4);self.assertEqual(r['accepted_new_reviews'],67);self.assertEqual(len(r['cohorts']['predeclared_common7']['families']),7)
  old=[x for x in r['rows'] if x['origin'].startswith('inherited')];self.assertEqual(len(old),52)
  pair=next(x for x in r['cells'] if x['model']=='MiniMax-M3' and x['family']=='HC-COMMON-KNOW-101' and x['language']=='en')
  self.assertEqual(pair['levels'],[3,4]);self.assertEqual(pair['score'],87.5)
  import copy
  modified=copy.deepcopy(c);q=next(x for x in modified['records'] if x['slot']['judge']=='google' and x['slot']['family']=='HC-COMMON-KNOW-101' and x['slot']['language']=='en' and x['slot']['answer_slots'][0].startswith('natural-category-transfer'))
  q['assessment']['level']=2
  cell=next(x for x in report.build(modified)['cells'] if x['model']=='MiniMax-M3' and x['family']=='HC-COMMON-KNOW-101' and x['language']=='en');self.assertTrue(cell['material_disagreement']);self.assertIsNone(cell['score'])
  with self.store.lease(),self.assertRaises(ValueError):self.store.admit(self.m['spec'],self.m['requests'])
 def test_compatibility_failure_stops_no_replacement(self):
  def send(r):
   v=n.collection.software_envelope(r);v['steps'][0]['content'][0]['text']='{}';self.sent.append(r['id']);return 200,n.bridge.encoded(v),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'rejected':1,'not_dispatched':74});self.assertEqual(c['stop_reason'],'compatibility_check_failed')
 def test_uncertain_no_retry(self):
  def send(r):self.sent.append(r['id']);raise TimeoutError()
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':74});self.assertEqual(len(self.sent),1)
 def test_usage_mismatch_stops(self):
  def send(r):
   v=n.collection.software_envelope(r);v['usage']['total_tokens']+=1;return 200,n.bridge.encoded(v),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':74})
 def test_bad_new_candidate_skips_two_without_refill(self):
  first=self.m['templates'][1]['slot_id']
  def send(r):
   if r['slot_id']!=first:return self.fake(r)
   v=n.collection.software_envelope(r);v['choices'][0]['message']['content']='';self.sent.append(r['id']);return 200,n.bridge.encoded(v),True
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':72,'rejected':1,'not_dispatched':2})
 def test_rollback_cap_and_owner(self):
  before=n.old.binding.digest(self.book)
  with self.store.lease():
   def fail():raise RuntimeError('rollback')
   with self.assertRaises(RuntimeError):self.store.admit(self.m['spec'],self.m['requests'],before_commit=fail)
  self.assertEqual(n.old.binding.digest(self.book),before)
  with self.store.lease(),self.assertRaises(BlockingIOError):
   with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
  m=json.loads(json.dumps(self.m))
  with patch.object(n,'HOLD',101000000):
   m['spec']['hold_micro']=n.HOLD;m['spec']['runtime_contract_sha256']=n.contract(m);m.pop('manifest_sha256');m['manifest_sha256']=n.sha(m);s=n.Store(self.book,m,clock=lambda:self.now)
   with s.lease(),self.assertRaises(ValueError):s.admit(m['spec'],m['requests'])
 def test_duplicate_identity_refused(self):
  accepted=n.FIXED_PLAN['inherited_answers']
  with self.store.lease():
   self.store.admit(self.m['spec'],self.m['requests']);r=n.collection.request(n.FIXED_PLAN,self.m['templates'][0],accepted,self.prices,self.now);self.store.claim_bound(0,r);self.store.settle(r['id'],'accepted',100,n.sha('result'),usage_consistent=True)
   q=n.collection.request(n.FIXED_PLAN,self.m['templates'][1],accepted,self.prices,self.now);q.update({f:r[f] for f in n.FIELDS})
   with self.assertRaises(ValueError):self.store.claim_bound(1,q)
 def test_lossless_id_only_evidence_and_ordinary_gap(self):
  p=n.FIXED_PLAN;s=p['review_slots'][0];compiled=review.prepare(p,s,p['inherited_answers']);packet=compiled['compact_packet'];answer=packet['host']['answer'];entries=packet['host']['catalog']['entries']
  self.assertEqual(''.join(e['text'] for e in entries),answer)
  v=review.fixture(compiled,3);r=review.validate(compiled,n.bridge.encoded(v));self.assertEqual(r['level'],3)
  ref=cp.references(packet,v['observations'][0]['support'])[0];self.assertEqual(answer[ref['start']:ref['end']],ref['quote'])
  v['observations'][0]['support'][0]['quote']='untrusted paraphrase'
  with self.assertRaises(ValueError):review.validate(compiled,n.bridge.encoded(v))
  v=review.fixture(compiled,3);v['observations'][0]['support']=[{'id':'foreign.s99'}]
  with self.assertRaises(ValueError):review.validate(compiled,n.bridge.encoded(v))
 def test_deadline_no_successor(self):
  def send(r):v=self.fake(r);self.now+=n.WINDOW;self.mono+=n.WINDOW;return v
  c=self.run_unit(send);self.assertEqual(c['request_outcomes'],{'accepted':1,'not_dispatched':74});self.assertEqual(c['stop_reason'],'time_limit')
 def test_exact_transport_and_single_use(self):
  accepted=dict(n.FIXED_PLAN['inherited_answers'])
  for t in self.m['templates']:
   r=n.collection.request(n.FIXED_PLAN,t,accepted,self.prices,self.now);raw=n.bridge.encoded(n.collection.software_envelope(r,level=3));seen=[]
   class Response:
    status=200
    def read(self,limit):return raw
    def getheader(self,name):return str(len(raw))
   class Connection:
    def __init__(self,host,timeout):pass
    def request(self,method,path,body,headers):seen.append(body)
    def getresponse(self):return Response()
    def close(self):pass
   transport=n.Transport(Connection,lambda provider:'not-a-key');transport.authorize(r,{k:r[k] for k in n.FIELDS});self.assertEqual(transport(r),(200,raw,True));self.assertEqual(seen,[n.bridge.encoded(r['body'])])
   with self.assertRaises(ValueError):transport(r)
   e=n.collection.capture(r,200,raw,True)['evaluation']
   if r['kind']=='candidate':accepted[r['slot_id']]=e['answer']
if __name__=='__main__':unittest.main()
