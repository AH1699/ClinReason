"""One-time native acceptance on disposable copies of the pre-admission baseline.
Never run this suite after the real unit is admitted; portable behavior is separate.
"""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime,timezone
import json,sqlite3,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from benchmark.partner_beta import new_category_runtime_v1 as r
from benchmark.partner_beta.new_category_transport_v1 import Transport
from tests.test_new_category_pilot_v1 import wire

def documents(now):
    iso=lambda t:datetime.fromtimestamp(t,timezone.utc).isoformat()
    prices={'observed_at':iso(now-10),'expires_at':iso(now+80000),'rates':{'google':['0.75','3.75'],'minimax':['0.45','1.80']},'source_urls':['https://aistudio.google.com/docs/pricing#gemini-3.8-flash','https://platform.minimax.io/docs/pricing/overview']}
    authority={'unit':r.UNIT,'source_sha256':r.p.SOURCE_SHA,'maximum_calls':24,'hold_micro':r.HOLD,'cap_micro':r.CAP,'prior_holds_micro':r.BASE_HOLD,'no_resend':True,'allow_public_materials':True,'simulation_only':True,'owner_message_reference':'SYNTHETIC TEST ONLY','approved_at':iso(now-10),'expires_at':iso(now+80000)}
    return prices,authority
class Crash(BaseException):pass
class NewCategoryNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.before=r.file_sha(r.CANONICAL)
    @classmethod
    def tearDownClass(cls):assert r.file_sha(r.CANONICAL)==cls.before
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);stack=ExitStack();self.addCleanup(stack.close)
        stack.enter_context(patch('socket.socket',side_effect=AssertionError('No network')));stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')))
        self.now=time.time();prices,a=documents(self.now);self.m=r.make_manifest(self.now,prices,a,True);self.reset('first');self.calls=[]
    def reset(self,name):self.path=r.disposable_copy(Path(self.tmp.name)/name);self.store=r.Store(self.path,self.m)
    def fake(self,req):self.calls.append(req);return 200,wire(req),True
    def cutoff(self,n):return self.now if len(self.calls)<n else self.now+r.WINDOW+1
    def test_complete24_preserves37_tables_and_retained_holds(self):
        out=r.execute(self.store,self.fake,lambda:self.now)
        self.assertEqual(out['counts']['accepted'],24);self.assertEqual(len({x['id'] for x in self.calls}),24)
        self.assertEqual((out['budget']['total_retained_usd'],out['budget']['available_usd']),('63.42','36.58'))
        before=r.file_sha(self.path);self.assertEqual(r.replay(self.path),out);self.assertEqual(r.file_sha(self.path),before)
        self.assertTrue(out['final_verification']);self.assertEqual(self.calls[1]['answer'],out['records'][0]['result']['data']['answer'])
        self.assertEqual(self.calls[2]['answer'],self.calls[1]['answer'])
        with self.assertRaises(ValueError):r.execute(self.store,self.fake,lambda:self.now)
    def test_contract_rejection_skips_dependents_and_duplicate_stops(self):
        def bad(req):self.calls.append(req);return 200,wire(req,text='x'*12001 if len(self.calls)==1 else None),True
        out=r.execute(self.store,bad,lambda:self.cutoff(2));self.assertEqual((out['counts']['rejected'],out['counts']['skipped'],out['counts']['unsent']),(1,2,20))
        self.reset('duplicate');self.calls=[]
        def same(req):self.calls.append(req);return 200,wire(req,text='same authored fixture' if req['row']['kind']=='candidate' else None),True
        out=r.execute(self.store,same,lambda:self.now)
        self.assertEqual(len(self.calls),4);self.assertEqual(out['stop_reason'],'duplicate_identity_protected')
        self.assertEqual(out['counts']['skipped'],1);self.assertEqual(out['counts']['unsent'],19)
    def test_atomic_rollback_scope_expiry_and_no_wrong_authority(self):
        with patch.object(self.store,'event',side_effect=RuntimeError('injected')):
            with self.assertRaises(RuntimeError):self.store.admit(self.now)
        with sqlite3.connect(self.path) as db:self.assertEqual(len(db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()),37)
        for field,value in [('hold_micro',3000001),('prior_holds_micro',0),('maximum_calls',25),('cap_micro',101000000)]:
            a=deepcopy(self.m['authority']);a[field]=value
            with self.assertRaises(ValueError):r.make_manifest(self.now,self.m['prices'],a,True)
        with self.assertRaises(ValueError):r.Store(r.CANONICAL,self.m)
        with self.assertRaises(ValueError):self.store.admit(self.now+90000)
        with sqlite3.connect(self.path) as db:db.execute('UPDATE cr_finer_v3_units SET held_micro=0')
        with self.assertRaises(ValueError):self.store.admit(self.now)
    def test_timeout_usage_uncertainty_and_unexpected_fees_keep_hold(self):
        def timeout(req):self.calls.append(req);raise TimeoutError('fixture')
        out=r.execute(self.store,timeout,lambda:self.now)
        self.assertEqual((out['counts']['unknown'],out['counts']['unsent']),(1,23));self.assertEqual(out['budget']['unit_retained_usd'],'3')
        with self.assertRaises(ValueError):self.store.start(self.now)
        for name,alter in [('usage',lambda d:d['usage'].update(total_tokens=1)),('fee',lambda d:d.update(extra_fee=1))]:
            self.reset(name);out=r.execute(self.store,lambda q:(200,wire(q,alter),True),lambda:self.now)
            self.assertEqual(out['counts']['unsent'],23);self.assertEqual(out['budget']['unclassified_charge_requests'],1)
    def test_source_old_identity_payload_and_replay_tampering_refuse(self):
        with patch.object(r,'source_pins',return_value={}):
            with self.assertRaises(ValueError):self.store.admit(self.now)
        self.store.rows[0]['case_id']='wrong'
        with self.assertRaises(ValueError):self.store.admit(self.now)
    def test_crash_lock_and_pre_dispatch_cutoff_are_not_resumable(self):
        with r.parent.lease(self.path),self.assertRaises(BlockingIOError):r.execute(self.store,self.fake,lambda:self.now)
        for phase in ('dispatched','captured'):
            self.reset(phase)
            def hook(e,q):
                if e==phase:raise Crash()
            with self.assertRaises(Crash):r.execute(self.store,self.fake,lambda:self.now,hook=hook)
            self.assertFalse(r.replay(self.path)['final_verification'])
            with self.assertRaises(ValueError):self.store.start(self.now)
        self.reset('cutoff');self.store.admit(self.now);self.store.start(self.now);self.store.next(0,self.now)
        self.assertFalse(self.store.dispatch(0,self.now+r.WINDOW));self.store.close()
        self.assertEqual(r.replay(self.path)['counts']['not_dispatched'],1)
    def test_transport_exact_payload_and_no_preflight(self):
        captured=[];current=[]
        class Connection:
            def __init__(self,host,timeout):self.timeout=timeout
            def request(self,method,path,body,headers):captured.append(json.loads(body))
            def getresponse(self):
                raw=wire(current[0])
                class Reply:
                    status=200
                    def read(self,n):return raw
                    def getheader(self,k):return str(len(raw))
                return Reply()
            def close(self):pass
        tr=Transport(Connection,lambda _: 'synthetic-placeholder')
        def send(q):current[:]=[q];self.calls.append(q);return tr(q)
        out=r.execute(self.store,send,lambda:self.cutoff(3))
        self.assertEqual(out['counts']['accepted'],3);self.assertEqual(captured,[x['payload'] for x in self.calls])
        self.assertEqual([x['row']['provider'] for x in self.calls],['google','google','minimax'])
if __name__=='__main__':unittest.main()
