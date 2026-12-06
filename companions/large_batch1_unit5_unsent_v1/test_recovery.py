"""Offline transactions against disposable books seeded through public transitions."""
import json, shutil, tempfile, unittest
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
from . import native as n, report
from .authority import Bootstrap
from companions.authority_cap_v1.store import AuthorityCapStore

class Seed(AuthorityCapStore, Bootstrap):
    verify=Bootstrap.verify
    def state(self,db):
        result=super().state(db)
        for row in result["epoch"]:row["authority"]=n.sha(json.loads(row["authority"]))
        return result

class RecoveryTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name);cls.seed=cls.root/'seed.sqlite'
  cls.prices=n.read(n.design.BASE/'PRICE_EVIDENCE.json');cls.start=cls.prices['observed_at']+100
  f=cls.root/'protected';f.write_text('immutable fixture');locks=[cls.root/'a.lock',cls.root/'b.lock']
  for p in locks:p.touch()
  cls.authority={'simulation_only':True,'fresh_cap_micro':300000000,'prior_retained_micro':710910000,'older_separate_liabilities_usd':'81.253258','protected_files':{str(f):n.old.binding.digest(f)},'shared_lock_paths':[str(p) for p in locks],'blocked':{key:[] for key in n.FIELDS}}
  with patch('socket.socket',side_effect=AssertionError('Offline only')):
   with Seed(cls.seed,cls.authority,clock=lambda:cls.start).lease() as s:
    s.create()
    for index,directory in [(1,'work/large-batch1-v1/unit-01'),(2,'work/large-batch1-v1/unit-02'),(20,'work/large-batch1-unit2-unsent-v1'),(3,'work/large-batch1-v1/unit-03'),(4,'work/large-batch1-v1/unit-04'),(40,'work/large-batch1-unit4-unsent-v1'),(41,'work/large-batch1-unit4-remaining-v1'),(5,'work/large-batch1-v1/unit-05')]:
     w=n.ROOT/directory;m=n.read(w/'run/MANIFEST.json');rows=[]
     for t in m['templates']:
      rp=w/'run'/f"request-{t['position']:02d}.json";r=n.read(rp) if rp.exists() else t
      rows.append({**{k:r[k] for k in n.FIELDS},'quote_micro':t['quote_micro']})
     spec={**m['spec'],'started_at':cls.start,'deadline':cls.start+n.WINDOW,'requests_sha256':n.sha(rows)}
     s.admit(spec,rows)
     sent_positions=[t['position'] for t in m['templates'] if (w/'run'/f"capture-{t['position']:02d}.json").exists()]
     for pos in sent_positions:
      r=s.claim(m['version']);c=n.read(w/'run'/f'capture-{pos:02d}.json')['capture'];e=c['evaluation'];a=e['accounting'];known=a is not None and not e['accounting_is_provisional']
      s.settle(r['id'],e['outcome'],a['estimate_micro'] if known else None,n.sha({'fixture_capture':index,'position':pos}),usage_consistent=known)
     if len(sent_positions)==len(m['templates']):assert s.claim(m['version']) is None
  cls.before=n.book_snapshot(cls.seed)
  assert sum(u['held'] for u in cls.before['tables']['units'])==102200000
  assert len(cls.before['tables']['units'])==8
 @classmethod
 def tearDownClass(cls):cls.tmp.cleanup()
 def setUp(self):
  self.tmpcase=tempfile.TemporaryDirectory(dir=self.root);self.case=Path(self.tmpcase.name);self.book=self.case/'book.sqlite';shutil.copyfile(self.seed,self.book)
  self.now=self.start;self.mono=10.;self.sent=[]
  self.m=n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.now,{},test_only=True)
  self.s=n.Store(self.book,self.m,clock=lambda:self.now)
 def tearDown(self):self.tmpcase.cleanup()
 def send(self,r):
  self.sent.append(r['id']);self.now+=.01;self.mono+=.01
  return 200,n.bridge.encoded(n.collection.software_envelope(r,level=3)),True
 def execute(self,send=None):
  with patch('socket.socket',side_effect=AssertionError('Offline only')),self.s.lease():n.execute(self.s,send or self.send,self.case/'run',monotonic=lambda:self.mono)
  return n.replay(self.case/'run',self.book)
 def test_exact69_replay_preservation_and_combined56(self):
  c=self.execute();self.assertEqual(c['request_outcomes'],{'accepted':69});self.assertEqual(c['accepted_new_candidates'],23);self.assertEqual(c['inherited_candidates_preserved'],0)
  self.assertEqual(c['fresh_retained_micro'],114540000);self.assertEqual(c['fresh_available_micro'],185460000);self.assertTrue(c['prior_rows_and_audit_prefix_equal'])
  r=report.build(c);self.assertEqual(r['counts'],{'numeric':46,'missing':10});self.assertEqual(len(r['pair_inventory']),28)
  self.assertEqual({r['slot']['id'] for r in c['records']},{s['id'] for s in n.FIXED_PLAN['review_slots']})
  with self.s.lease(),self.assertRaises(ValueError):self.s.admit(self.m['spec'],self.m['requests'])
 def test_unknown_stops_and_reserves_no_retry(self):
  def timeout(r):self.sent.append(r['id']);raise TimeoutError()
  c=self.execute(timeout);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':68});self.assertEqual(len(self.sent),1);self.assertEqual(c['unit_retained_micro'],12340000)
  self.assertEqual(report.build(c)['counts'],{'missing':56})
 def test_exact_original_wire_all69_single_use(self):
  from companions.large_batch1_v4 import collection as original
  accepted=deepcopy(n.FIXED_PLAN['inherited_answers']);origin=n.read(n.design.ORIGIN/'run/MANIFEST.json')
  for t,pos in zip(self.m['templates'],n.design.POSITIONS):
   r=n.collection.request(n.FIXED_PLAN,t,accepted,self.prices,self.now)
   source=original.request(n.design.original_plan(),origin['templates'][pos],accepted,self.prices,self.now)
   self.assertEqual(r,source)
   raw=n.bridge.encoded(n.collection.software_envelope(r,level=3));seen=[]
   class Response:
    status=200
    def read(self,limit):return raw
    def getheader(self,name):return str(len(raw))
   class Connection:
    def __init__(self,host,timeout):pass
    def request(self,method,path,body,headers):seen.append(body)
    def getresponse(self):return Response()
    def close(self):pass
   transport=n.Transport(Connection,lambda provider:'disposable-fixture')
   transport.authorize(r,{k:r[k] for k in n.FIELDS});self.assertEqual(transport(r),(200,raw,True));self.assertEqual(seen,[n.bridge.encoded(source['body'])])
   with self.assertRaises(ValueError):transport(r)
   cap=n.collection.capture(r,200,raw,True)
   saved=n.bridge.strict_json(n.bridge.encoded(r),n.bridge.LIMIT)
   self.assertEqual(n.collection.capture(saved,200,raw,True),cap)
   if t['kind']=='candidate':accepted[t['slot_id']]=cap['evaluation']['answer']
  self.assertEqual(len(accepted),23)
 def test_source_state_cost_hash_identity_tamper_rejected(self):
  origin=n.read(n.design.ORIGIN/'run/MANIFEST.json')['version']
  for change in ({'state':'unknown'},{'cost':0},{'result_hash':'a'*64},{'id':'a'*64}):
   bad=deepcopy(self.m);row=next(x for x in bad['prior']['tables']['requests'] if x['unit']==origin and x['position']==1);row.update(change)
   with self.assertRaises(ValueError):n.no_resend_proof(bad)
 def test_protected_unknown_and_consumed_edges_rejected(self):
  origin=n.read(n.design.ORIGIN/'run/MANIFEST.json')['version'];bad=deepcopy(self.m)
  next(x for x in bad['prior']['tables']['requests'] if x['unit']==origin and x['position']==0)['state']='not_dispatched'
  with self.assertRaises(ValueError):n.no_resend_proof(bad)
  bad=deepcopy(self.m);u=bad['prior']['tables']['units'][0];spec=json.loads(u['spec']);spec['recovery_origins']=bad['spec']['recovery_origins'][:1];u['spec']=json.dumps(spec)
  with self.assertRaises(ValueError):n.no_resend_proof(bad)
 def test_blocked_identity_and_altered_answer(self):
  bad=deepcopy(self.m);a=json.loads(bad['prior']['tables']['epoch'][0]['authority']);a['blocked']['id']=[bad['spec']['recovery_origins'][0]['identity']['id']];bad['prior']['tables']['epoch'][0]['authority']=json.dumps(a)
  with self.assertRaises(ValueError):n.no_resend_proof(bad)
  first=self.m['templates'][0];request=n.collection.request(n.FIXED_PLAN,first,{},self.prices,self.now)
  raw=n.bridge.encoded(n.collection.software_envelope(request,level=3))
  answer=n.collection.capture(request,200,raw,True)['evaluation']['answer']
  answers={first['slot_id']:answer};t=self.m['templates'][23]
  answers[first['slot_id']]['text']+=' modified'
  with self.assertRaises(ValueError):n.collection.request(n.FIXED_PLAN,t,answers,self.prices,self.now)

 def test_atomic_rollback_and_shared_lock(self):
  before=n.old.binding.digest(self.book)
  def fail():raise RuntimeError('rollback')
  with self.s.lease(),self.assertRaises(RuntimeError):self.s.admit(self.m['spec'],self.m['requests'],before_commit=fail)
  self.assertEqual(n.old.binding.digest(self.book),before)
  with self.s.lease(),self.assertRaises(BlockingIOError):
   with n.Store(self.book,self.m,clock=lambda:self.now).lease():pass
 def test_whole_scope_hold_guard(self):
  bad=deepcopy(self.m);bad['prior']['tables']['units'][0]['held']+=1
  bad['spec']['runtime_contract_sha256']=n.contract(bad);bad.pop('manifest_sha256');bad['manifest_sha256']=n.sha(bad)
  s=n.Store(self.book,bad,clock=lambda:self.now)
  with s.lease(),self.assertRaises(ValueError):s.admit(bad['spec'],bad['requests'])
 def test_changed_price_and_duplicate_report_rejected(self):
  bad=deepcopy(self.prices);bad['rates']['google']['output_rate_per_million_usd']='0'
  with self.assertRaises(ValueError):n.verify_price_binding(bad)
  c={'accepted_answers':n.FIXED_PLAN['inherited_answers'],'records':[{'slot':{'id':n.design.original_plan()['review_slots'][40]['id']}}]}
  with self.assertRaises(AssertionError):report.build(c)

 def test_expired_evidence_and_missing_answer_review_exclusion(self):
  with self.assertRaises(ValueError):n.assemble(n.FIXED_PLAN,self.prices,n.book_snapshot(self.book),self.prices['expires_at']-n.WINDOW+1,{},test_only=True)
  for pos in (0,6,7,20,21,28,29,40,41,42,43,68,69,70,71):self.assertNotIn(pos,n.design.POSITIONS)
  for pos in (0,6,7,20,21):
   protected=n.design.original_plan()['candidate_slots'][pos]['id']
   self.assertNotIn(protected,{s['id'] for s in n.FIXED_PLAN['candidate_slots']})
   self.assertTrue(all(protected not in s['answer_slots'] for s in n.FIXED_PLAN['review_slots']))

 def test_deferred_identity_cannot_hide_changed_edge(self):
  bad=deepcopy(self.m);bad['templates'][-1]['slot_id']='changed'
  with self.assertRaises(ValueError):n.no_resend_proof(bad)
  bad=deepcopy(self.m);origin=n.read(n.design.ORIGIN/'run/MANIFEST.json')['version']
  next(x for x in bad['prior']['tables']['requests'] if x['unit']==origin and x['position']==83)['result_hash']='a'*64
  with self.assertRaises(ValueError):n.no_resend_proof(bad)


class NetworkPreflightTests(unittest.TestCase):
 def test_dns_failure_precedes_prepare_or_admission(self):
  import socket
  from .network_preflight import network_ready_prepare
  prepared=[]
  def resolve(*args,**kwargs):raise socket.gaierror(8,'fixture DNS failure')
  with self.assertRaises(socket.gaierror):network_ready_prepare(lambda now:prepared.append(now),123.,resolve)
  self.assertEqual(prepared,[])
 def test_dns_success_calls_prepare_once_without_provider_request(self):
  from .network_preflight import network_ready_prepare,HOSTS
  prepared=[];hosts=[]
  def resolve(host,*args,**kwargs):hosts.append(host);return [('fixture',)]
  def prepare(now):prepared.append(now);return {'fixture_manifest':True}
  m,e=network_ready_prepare(prepare,123.,resolve)
  self.assertEqual(prepared,[123.]);self.assertEqual(hosts,list(HOSTS));self.assertTrue(m['fixture_manifest']);self.assertEqual(e['provider_requests'],0)
