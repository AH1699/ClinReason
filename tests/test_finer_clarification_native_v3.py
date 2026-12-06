"""Finite prospective-delta tests, disposable copies; network/keys blocked."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime,timezone
from pathlib import Path
import json,sqlite3,tempfile,time,unittest
from unittest.mock import patch
from benchmark.partner_beta import finer_clarification_runtime_v3 as r
from benchmark.partner_beta.finer_clarification_transport_v3 import Transport
from tests.test_finer_clarification_v3 import fixture
from benchmark.partner_beta import generalization_runtime as old_generalization


def documents(now):
    iso=lambda t:datetime.fromtimestamp(t,timezone.utc).isoformat()
    prices={'observed_at':iso(now-60),'expires_at':iso(now+85000),
        'rates':{'google':['0.75','3.75'],'minimax':['0.45','1.80']},
        'source_urls':['https://aistudio.google.com/docs/pricing#gemini-3.8-flash','https://platform.minimax.io/docs/pricing/overview']}
    approval={'unit':r.UNIT,'panel_sha256':r.prep.SOURCE_SHA,'proposal_sha256':r.PROPOSAL_SHA,
        'parent_closed_sha256':r.BASE_LOGICAL_SHA,'maximum_calls':32,'policy':r.POLICY,
        'envelope_micro':5000000,'cap_micro':50000000,'no_retry_or_resume':True,
        'allow_public_materials':True,'accepted_uncertain_delivery':True,'simulation_only':True,
        'approved_at':iso(now-10),'expires_at':iso(now+85000),
        'owner_message_reference':'SYNTHETIC TEST ONLY; NOT AUTHORIZATION'}
    return prices,approval


class ProcessLoss(BaseException):pass


class FinerClarificationNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.before=r.file_sha(r.CANONICAL);cls.legacy=r.file_sha(r.LEGACY)
    @classmethod
    def tearDownClass(cls):
        assert r.file_sha(r.CANONICAL)==cls.before and r.file_sha(r.LEGACY)==cls.legacy
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch('socket.socket',side_effect=AssertionError('No sockets')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')))
        self.now=time.time();self.prices,self.approval=documents(self.now)
        self.m=r.make_manifest(self.now,self.prices,self.approval,simulation=True)
        self.reset('first');self.calls=[]
    def reset(self,name):
        self.path=r.disposable_copy(Path(self.tmp.name)/name);self.store=r.Store(self.path,self.m)
    def fake(self,request):self.calls.append(request['id']);return 200,fixture(request['row']),True
    def run_unit(self,transport=None,hook=lambda e,v:None):
        return r.execute(self.store,transport or self.fake,lambda:self.now,hook,admit=True)
    def unchanged(self):
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as d:self.assertEqual(r.base_identity(d),r.BASE_LOGICAL_SHA)

    def test_two_provider_calls_rejection_then_cutoff_and_replay(self):
        records=[];schedule=r.rows()
        class Connection:
            def __init__(self,host,timeout):self.host=host;self.timeout=timeout;records.append(self)
            def request(self,method,path,body,headers):self.body=json.loads(body);self.method=method
            def getresponse(self):
                row=next(x['row'] for x in schedule if x['payload']==self.body)
                def bad(d):d['steps'][-1]['content'][0]['text']='{"invalid_review":true}'
                raw=fixture(row,bad if len(records)==1 else None)
                class Response:
                    status=200
                    def read(self,n):return raw
                    def getheader(self,k):return str(len(raw))
                return Response()
            def close(self):self.closed=True
        out=r.execute(self.store,Transport(Connection,lambda _: 'synthetic-placeholder'),
            lambda:self.now if len(records)<2 else self.now+7201,admit=True)
        self.assertEqual((out['counts']['accepted'],out['counts']['rejected'],out['counts']['unknown']),(1,1,0))
        self.assertEqual([x.timeout for x in records],[240,600])
        self.assertEqual([x.body for x in records],[x['payload'] for x in schedule[:2]])
        self.assertEqual([x['original_slot'] for x in out['results']],list(range(32)))
        self.assertEqual((out['total_retained_usd'],out['remaining_usd']),('49.82','0.18'))
        self.assertEqual(out['counts']['unsent'],30);self.assertEqual(out['stop_reason'],'time_or_evidence_cutoff');self.assertIsNone(out['results'][0]['level']);self.assertTrue(out['final_verification']);self.unchanged()
        before=r.file_sha(self.path);self.assertEqual(r.replay(self.path),out);self.assertEqual(before,r.file_sha(self.path))
        with self.assertRaises(ValueError):self.store.admit(self.now)
        with self.assertRaises(ValueError):self.store.start(self.now)
        with sqlite3.connect(self.path) as d:d.execute("UPDATE cr_finer_v3_requests SET state='unsent' WHERE slot=1")
        with self.assertRaises(ValueError):r.replay(self.path)

    def test_only_complete_accounted_review_rejection_may_continue(self):
        row=r.rows()[0]['row']
        def bad(d):d['steps'][-1]['content'][0]['text']='{"invalid_review":true}'
        raw=fixture(row,bad);value=r.response.evaluate(row,200,raw)
        self.assertEqual(value['state'],'rejected');self.assertTrue(value['stop'])
        self.assertTrue(r.permits_next(value,row,200,raw,True))
        self.assertFalse(r.permits_next(value,row,200,raw,False))
        for status,change in [(403,None),(200,lambda d:d.update(status='incomplete')),
            (200,lambda d:d.update(model='wrong')),(200,lambda d:d['usage'].update(total_tokens=1)),
            (200,lambda d:d.update(fees_uncertain=True))]:
            raw=fixture(row,change);v=r.response.evaluate(row,status,raw)
            self.assertFalse(r.permits_next(v,row,status,raw,True))

    def test_new_uncertainty_and_bad_usage_stop_without_resend(self):
        def timeout(req):self.calls.append(req['id']);raise TimeoutError('synthetic')
        out=self.run_unit(timeout);self.assertEqual((out['counts']['unknown'],out['counts']['unsent']),(1,31))
        with self.assertRaises(ValueError):r.execute(self.store,self.fake,lambda:self.now)
        self.assertEqual(len(self.calls),1);self.unchanged();self.reset('bad-usage')
        out=self.run_unit(lambda req:(200,fixture(req['row'],lambda d:d['usage'].update(total_tokens=1)),True))
        self.assertEqual((out['counts']['accepted'],out['counts']['unsent']),(1,31))
        self.assertEqual(out['unclassified_charge_requests'],1)

    def test_admission_rollback_budget_expiry_and_scope(self):
        with patch.object(self.store,'event',side_effect=RuntimeError('fault')):
            with self.assertRaises(RuntimeError):self.store.admit(self.now)
        with sqlite3.connect(self.path) as d:self.assertEqual(len(d.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()),22)
        for field,value in [('envelope_micro',50000000),('maximum_calls',25),('policy',{})]:
            a=deepcopy(self.approval);a[field]=value
            with self.assertRaises(ValueError):r.make_manifest(self.now,self.prices,a,simulation=True)
        prices=deepcopy(self.prices);prices['expires_at']=datetime.fromtimestamp(self.now+7199,timezone.utc).isoformat()
        with self.assertRaises(ValueError):r.make_manifest(self.now,prices,self.approval,simulation=True)
        with self.assertRaises(ValueError):r.Store(r.CANONICAL,self.m,simulation=True)
        self.unchanged()

    def test_all_old_targets_and_new_payload_substitution_excluded(self):
        self.assertEqual({x['original_slot'] for x in self.store.schedule},set(range(32)))
        self.assertFalse({x['id'] for x in self.store.schedule}&{x['id'] for x in old_generalization.rows()})
        with sqlite3.connect(self.path) as d:
            d.row_factory=sqlite3.Row;self.store.exclusions(d)
            original=self.store.schedule[0];self.store.schedule[0]=old_generalization.rows()[0]
            with self.assertRaises(ValueError):self.store.exclusions(d)
            self.store.schedule[0]=original
            d.execute("UPDATE cr_broader_remaining_units SET held_micro=0")
            with self.assertRaises(ValueError):self.store.exclusions(d)
        with self.assertRaises(ValueError):self.store.admit(self.now)
        self.reset('changed-payload');self.store.schedule[0]['payload']['input']='substituted'
        with self.assertRaises(ValueError):self.store.admit(self.now)

    def test_process_loss_and_lock_do_not_create_resumption(self):
        with r.lease(self.path),self.assertRaises(BlockingIOError):self.run_unit()
        for event in ('after_dispatch','after_capture'):
            self.reset(event)
            def crash(e,req):
                if e==event:raise ProcessLoss()
            with self.assertRaises(ProcessLoss):self.run_unit(hook=crash)
            self.assertFalse(r.replay(self.path)['final_verification'])
            with self.assertRaises(ValueError):self.store.start(self.now)
            self.unchanged()

    def test_cutoff_and_actual_overrun_preserve_full_estimate(self):
        ticks=iter([0.,7201.]);wall=iter([self.now,self.now,self.now-3600])
        out=r.execute(self.store,self.fake,lambda:next(wall),admit=True,monotonic=lambda:next(ticks))
        self.assertEqual(out['counts']['unsent'],32);self.assertFalse(self.calls)
        self.reset('overrun')
        def over(d):
            d['usage'].update(total_input_tokens=100000000,total_tokens=100000150,input_tokens_by_modality=[{'modality':'text','tokens':100000000}])
        out=self.run_unit(lambda req:(200,fixture(req['row'],over),True))
        self.assertTrue(out['allowance_at_risk']);self.assertLess(float(out['remaining_usd']),0)
        self.assertEqual(out['counts']['unsent'],31)

    def test_all_32_complete_once_and_no_successor(self):
        out=self.run_unit()
        self.assertEqual(out['counts']['accepted'],32)
        self.assertEqual(len(set(self.calls)),32)
        self.assertEqual(out['stop_reason'],'planned_scope_complete')
        self.assertEqual(out['remaining_usd'],'0.18')
        self.assertTrue(out['final_verification'])
        self.unchanged()
        with self.assertRaises(ValueError):self.store.admit(self.now)
