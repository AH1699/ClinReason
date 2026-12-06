"""Native dependency/admission tests on marked disposable authorities only."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime,timezone
import json,sqlite3,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import measured_category_runtime_v2 as r
from benchmark.partner_beta.measured_category_transport_v2 import Transport
from tests.test_measured_category_v2 import wire

def documents(now):
    iso=lambda t:datetime.fromtimestamp(t,timezone.utc).isoformat()
    prices={'observed_at':iso(now-10),'expires_at':iso(now+80000),'rates':{'google':['0.75','3.75'],'minimax':['0.45','1.80']}}
    authority={'unit':r.UNIT,'source_sha256':r.p.SOURCE_SHA,'maximum_calls':48,'hold_micro':r.HOLD,'cap_micro':r.CAP,'prior_holds_micro':r.BASE_HOLD,
        'no_resend':True,'allow_public_materials':True,'simulation_only':True,'owner_message_reference':'SYNTHETIC TEST ONLY','approved_at':iso(now-10),'expires_at':iso(now+80000)}
    return prices,authority
class Crash(BaseException):pass
class MeasuredCategoryNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.before=r.file_sha(r.CANONICAL)
    @classmethod
    def tearDownClass(cls):assert r.file_sha(r.CANONICAL)==cls.before
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);stack=ExitStack();self.addCleanup(stack.close)
        stack.enter_context(patch('socket.socket',side_effect=AssertionError('No network')));stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')))
        self.now=time.time();prices,a=documents(self.now);self.m=r.make_manifest(self.now,prices,a,True);self.reset('first');self.calls=[]
    def reset(self,name):self.path=r.disposable_copy(Path(self.tmp.name)/name);self.store=r.Store(self.path,self.m)
    def fake(self,req):self.calls.append(req);return 200,wire(req),True
    def cutoff_clock(self,n):return self.now if len(self.calls)<n else self.now+r.WINDOW+1
    def test_candidate_two_judges_binding_budget_replay_and_no_resume(self):
        out=r.execute(self.store,self.fake,lambda:self.cutoff_clock(3))
        self.assertEqual(out['counts']['accepted'],3);self.assertEqual(out['counts']['unsent'],45)
        self.assertEqual(out['budget']['total_retained_usd'],'44.82');self.assertEqual(out['budget']['available_usd'],'5.18')
        self.assertEqual(self.calls[1]['answer'],out['records'][24]['result']['data']['answer']);self.assertEqual(self.calls[2]['answer'],self.calls[1]['answer'])
        before=r.file_sha(self.path);self.assertEqual(r.replay(self.path),out);self.assertEqual(before,r.file_sha(self.path))
        with self.assertRaises(ValueError):self.store.start(self.now)
        with self.assertRaises(ValueError):r.execute(self.store,self.fake,lambda:self.now)
        with sqlite3.connect(self.path) as db:db.execute("UPDATE cr_category_v2_requests SET state='unsent' WHERE slot=0")
        with self.assertRaises(ValueError):r.replay(self.path)
    def test_dependency_skips_and_exact_duplicate_answer_reviews(self):
        # Empty final text is a provider-envelope stop in the preserved adapter.
        # A complete, oversized answer reaches candidate-contract rejection.
        def bad(req):self.calls.append(req);return 200,wire(req,text='x'*12001 if len(self.calls)==1 else None),True
        out=r.execute(self.store,bad,lambda:self.cutoff_clock(2));self.assertEqual(out['counts']['skipped'],26);self.assertEqual([x['row']['slot'] for x in self.calls],[24,27])
        self.reset('duplicates');self.calls=[]
        def same(req):self.calls.append(req);return 200,wire(req,text='same synthetic answer' if req['row']['kind']=='candidate' else None),True
        out=r.execute(self.store,same,lambda:self.cutoff_clock(5))
        self.assertEqual(out['counts']['skipped'],26);self.assertEqual([x['row']['slot'] for x in self.calls],[24,25,26,27,30])
        self.assertEqual(out['records'][28]['error'],'duplicate_identity_protected')
    def test_atomic_hold_expiry_scope_and_old_holds(self):
        with patch.object(self.store,'event',side_effect=RuntimeError('injected')):
            with self.assertRaises(RuntimeError):self.store.admit(self.now)
        with sqlite3.connect(self.path) as db:self.assertEqual(len(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()),19)
        for field,value in [('hold_micro',14180001),('prior_holds_micro',0),('maximum_calls',73)]:
            a=deepcopy(self.m['authority']);a[field]=value
            with self.assertRaises(ValueError):r.make_manifest(self.now,self.m['prices'],a,True)
        with self.assertRaises(ValueError):r.Store(r.CANONICAL,self.m)
        with self.assertRaises(ValueError):self.store.admit(self.now+90000)
        with sqlite3.connect(self.path) as db:db.execute('UPDATE cr_generalization_units SET held_micro=0')
        with self.assertRaises(ValueError):self.store.admit(self.now)
    def test_uncertain_delivery_usage_stop_and_no_repair(self):
        def timeout(req):self.calls.append(req);raise TimeoutError('synthetic')
        out=r.execute(self.store,timeout,lambda:self.now);self.assertEqual((out['counts']['unknown'],out['counts']['unsent']),(1,47));self.assertEqual(out['budget']['unclassified_charge_requests'],1)
        with self.assertRaises(ValueError):r.execute(self.store,self.fake,lambda:self.now)
        self.reset('usage')
        out=r.execute(self.store,lambda q:(200,wire(q,lambda d:d['usage'].update(total_tokens=1)),True),lambda:self.now)
        self.assertEqual((out['counts']['accepted'],out['counts']['unsent']),(1,47));self.assertEqual(out['stop_reason'],'delivery_accounting_or_exposure_stop')
    def test_crash_lock_and_actual_exposure(self):
        with r.parent.lease(self.path),self.assertRaises(BlockingIOError):r.execute(self.store,self.fake,lambda:self.now)
        def hook(e,q):
            if e=='captured':raise Crash()
        with self.assertRaises(Crash):r.execute(self.store,self.fake,lambda:self.now,hook=hook)
        self.assertFalse(r.replay(self.path)['final_verification'])
        with self.assertRaises(ValueError):self.store.start(self.now)
        self.reset('exposure')
        def huge(d):d['usage'].update(total_input_tokens=100000000,total_tokens=100000150,input_tokens_by_modality=[{'modality':'text','tokens':100000000}])
        out=r.execute(self.store,lambda q:(200,wire(q,huge),True),lambda:self.now)
        self.assertGreater(float(out['budget']['total_retained_usd']),50);self.assertEqual(out['counts']['unsent'],47)
    def test_transport_exact_payloads_and_no_account_preflight(self):
        captured=[]
        class Connection:
            def __init__(self,host,timeout):self.timeout=timeout
            def request(self,method,path,body,headers):captured.append(json.loads(body))
            def getresponse(self):
                request=self_req[0];raw=wire(request)
                class Reply:
                    status=200
                    def read(self,n):return raw
                    def getheader(self,k):return str(len(raw))
                return Reply()
            def close(self):pass
        tr=Transport(Connection,lambda _: 'synthetic-placeholder');self_req=[]
        def send(q):self_req[:]=[q];self.calls.append(q);return tr(q)
        out=r.execute(self.store,send,lambda:self.cutoff_clock(3));self.assertEqual(out['counts']['accepted'],3)
        self.assertEqual(captured,[x['payload'] for x in self.calls]);self.assertEqual([x['row']['provider'] for x in self.calls],['google','google','minimax'])
if __name__=='__main__':unittest.main()
