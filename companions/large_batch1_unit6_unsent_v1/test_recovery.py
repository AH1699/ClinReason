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
  cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
  cls.fixture=n.read(n.WORK/'BOUNDARY_FIXTURE.json');cls.seed=Path(cls.fixture['book'])
  assert not cls.seed.resolve().is_relative_to(n.ROOT)
  assert n.old.binding.digest(cls.seed)==cls.fixture['book_sha256']
  cls.prices=n.read(n.design.PRICE);cls.start=cls.fixture['now']
  cls.before=n.book_snapshot(cls.seed)
  assert sum(u['held'] for u in cls.before['tables']['units'])==129390000
  assert len(cls.before['tables']['units'])==10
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
 def test_exact33_replay_preservation_and_combined56(self):
  c=self.execute();self.assertEqual(c['request_outcomes'],{'accepted':33});self.assertEqual(c['accepted_new_candidates'],0);self.assertEqual(c['inherited_candidates_preserved'],24)
  self.assertEqual(c['fresh_retained_micro'],135460000);self.assertEqual(c['fresh_available_micro'],164540000);self.assertTrue(c['prior_rows_and_audit_prefix_equal'])
  r=report.build(c);self.assertEqual(r['counts'],{'numeric':47,'missing':9});self.assertEqual(len(r['pair_inventory']),28)
  self.assertEqual({r['slot']['id'] for r in c['records']},{s['id'] for s in n.FIXED_PLAN['review_slots']})
  with self.s.lease(),self.assertRaises(ValueError):self.s.admit(self.m['spec'],self.m['requests'])
 def test_unknown_stops_and_reserves_no_retry(self):
  def timeout(r):self.sent.append(r['id']);raise TimeoutError()
  c=self.execute(timeout);self.assertEqual(c['request_outcomes'],{'unknown':1,'not_dispatched':32});self.assertEqual(len(self.sent),1);self.assertEqual(c['unit_retained_micro'],6070000)
  self.assertEqual(report.build(c)['counts'],{'numeric':14,'missing':42})
 def test_exact_original_wire_all33_single_use(self):
  sources=n.read(n.WORK/'SOURCE_REQUESTS.json')['requests']
  for t,source in zip(self.m['templates'],sources):
   r=n.collection.request(n.FIXED_PLAN,t,n.FIXED_PLAN['inherited_answers'],self.prices,self.now)
   for key in (*n.FIELDS,'body','compiled_review','endpoint','provider','model'):self.assertEqual(r[key],source[key])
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
   saved=n.bridge.strict_json(n.bridge.encoded(r),n.bridge.LIMIT)
   self.assertEqual(n.collection.capture(saved,200,raw,True),n.collection.capture(r,200,raw,True))
 def test_source_state_cost_hash_identity_tamper_rejected(self):
  origin=n.read(n.design.ORIGIN/'run/MANIFEST.json')['version']
  for change in ({'state':'unknown'},{'cost':0},{'result_hash':'a'*64},{'id':'a'*64}):
   bad=deepcopy(self.m);row=next(x for x in bad['prior']['tables']['requests'] if x['unit']==origin and x['position']==47);row.update(change)
   with self.assertRaises(ValueError):n.no_resend_proof(bad)
 def test_protected_unknown_and_consumed_edges_rejected(self):
  origin=n.read(n.design.ORIGIN/'run/MANIFEST.json')['version'];bad=deepcopy(self.m)
  next(x for x in bad['prior']['tables']['requests'] if x['unit']==origin and x['position']==46)['state']='not_dispatched'
  with self.assertRaises(ValueError):n.no_resend_proof(bad)
  bad=deepcopy(self.m);u=bad['prior']['tables']['units'][0];spec=json.loads(u['spec']);spec['recovery_origins']=bad['spec']['recovery_origins'][:1];u['spec']=json.dumps(spec)
  with self.assertRaises(ValueError):n.no_resend_proof(bad)
 def test_blocked_identity_and_altered_answer(self):
  bad=deepcopy(self.m);a=json.loads(bad['prior']['tables']['epoch'][0]['authority']);a['blocked']['id']=[bad['spec']['recovery_origins'][0]['identity']['id']];bad['prior']['tables']['epoch'][0]['authority']=json.dumps(a)
  with self.assertRaises(ValueError):n.no_resend_proof(bad)
  answers=deepcopy(n.FIXED_PLAN['inherited_answers']);t=self.m['templates'][0];slot=n.FIXED_PLAN['review_slots'][0];answers[slot['answer_slots'][0]]['text']+=' modified'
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
  c={'accepted_answers':n.FIXED_PLAN['inherited_answers'],'records':[n.read(n.design.ORIGIN/'CLOSEOUT.json')['records'][0]]}
  with self.assertRaises(AssertionError):report.build(c)

 def test_google_release_missing_blocks_readiness_before_any_work(self):
  from . import prepare
  with patch.object(n.design,'GOOGLE_RELEASE',self.case/'missing.json'), patch.object(prepare,'tested',side_effect=AssertionError('Must not reach tests or live book')):
   with self.assertRaises(ValueError):prepare.main()

 def test_google_release_requires_explicit_post_failure_owner_confirmation(self):
  path=self.case/'fixture-release.json';blocked=n.read(n.design.ORIGIN/'GOOGLE_SPEND_CAP_BLOCKER.json')
  valid={'owner_confirmed_restoration':True,'provider':'google','source_message':'Disposable test fixture only; not a real owner confirmation','confirmed_at':blocked['at']+1,'overall_clinreason_cap_micro':300000000,'unknown46_retry_authorized':False}
  path.write_text(json.dumps(valid))
  with patch.object(n.design,'GOOGLE_RELEASE',path):
   self.assertEqual(n.design.require_google_release(),valid)
   for alteration in ({'owner_confirmed_restoration':False},{'source_message':''},{'confirmed_at':blocked['at']-1},{'overall_clinreason_cap_micro':300000001},{'unknown46_retry_authorized':True}):
    path.write_text(json.dumps({**valid,**alteration}))
    with self.subTest(alteration=alteration),self.assertRaises(ValueError):n.design.require_google_release()
