"""Explicit native lane: real transactions on marked disposable copies ONLY.

All response content and usage are synthetic fixtures; never model evidence.
"""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime,timezone,timedelta
from pathlib import Path
import json,sqlite3,tempfile,time,unittest
from unittest.mock import patch
from benchmark.partner_beta import broader_unsent_runtime as r
from benchmark.partner_beta.broader_unsent_transport import Transport
from scripts.run_broader_unsent import launch_gate
from tests.test_broader_response import fixture


def documents(now):
    iso=lambda t:datetime.fromtimestamp(t,timezone.utc).isoformat()
    prices={'observed_at':iso(now-60),'expires_at':iso(now+85000),
            'rates':{'google':['0.75','3.75'],'minimax':['0.45','1.80']},
            'source_urls':['https://aistudio.google.com/docs/pricing#gemini-3.8-flash','https://platform.minimax.io/docs/pricing/overview']}
    approval={'unit':r.UNIT,'panel_sha256':r.prep.SOURCE_SHA,'proposal_sha256':r.PROPOSAL_SHA,'parent_closed_sha256':r.BASE_LOGICAL_SHA,'maximum_calls':23,'envelope_micro':4700000,'cap_micro':50000000,
              'no_retry_or_resume':True,'allow_public_materials':True,'accepted_uncertain_delivery':True,
              'simulation_only':True,'approved_at':iso(now-10),'expires_at':iso(now+85000),
              'owner_message_reference':'SYNTHETIC TEST ONLY — NOT PAID AUTHORIZATION'}
    return prices,approval


class ProcessLoss(BaseException):pass


class BroaderUnsentNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.original=r.file_sha(r.CANONICAL);cls.legacy=r.file_sha(r.LEGACY)
    @classmethod
    def tearDownClass(cls):
        assert r.file_sha(r.CANONICAL)==cls.original and r.file_sha(r.LEGACY)==cls.legacy
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch('socket.socket',side_effect=AssertionError('No network in native rehearsal')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credential reads')))
        self.path=r.disposable_copy(Path(self.temp.name)/'copy');self.now=time.time();prices,approval=documents(self.now)
        self.manifest=r.make_manifest(self.now,prices,approval,simulation=True);self.store=r.Store(self.path,self.manifest)
        self.calls=[]
    def fake(self,request):self.calls.append(request['id']);return 200,fixture(request['row']),True
    def run_unit(self,transport=None,clock=None,hook=lambda e,r:None):
        return r.execute(self.store,transport or self.fake,clock or (lambda:self.now),hook,admit=True)
    def base_unchanged(self):
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:self.assertEqual(r.base_identity(db),r.BASE_LOGICAL_SHA)

    def test_monotonic_cutoff_survives_backward_wall_clock(self):
        ticks=iter([100.,7301.]);wall=iter([self.now,self.now,self.now-3600])
        out=r.execute(self.store,self.fake,lambda:next(wall),admit=True,monotonic=lambda:next(ticks))
        self.assertEqual(out['stop_reason'],'time_or_evidence_cutoff');self.assertEqual(self.calls,[])
        self.assertEqual(out['counts']['unsent'],23);self.base_unchanged()

    def test_full23_end_to_end_same_database_and_readonly_replay(self):
        out=self.run_unit();self.assertEqual(out['counts']['accepted'],23);self.assertEqual(len(self.calls),23)
        self.assertEqual(len(set(self.calls)),23);self.assertEqual(out['state'],'closed');self.assertTrue(out['result_equality']);self.assertTrue(out['simulation_only'])
        self.assertEqual(out['total_retained_usd'],'17.92');self.assertEqual(out['remaining_usd'],'32.08');self.base_unchanged()
        before=r.file_sha(self.path);self.assertEqual(r.replay(self.path),out);self.assertEqual(r.file_sha(self.path),before)
        with self.assertRaises(ValueError):self.store.admit(self.now)
        with self.assertRaises(ValueError):self.store.start(self.now)

    def test_atomic_admission_rolls_back_schema_and_hold_on_exception(self):
        with patch.object(self.store,'event',side_effect=RuntimeError('synthetic admission fault')):
            with self.assertRaises(RuntimeError):self.store.admit(self.now)
        with sqlite3.connect(self.path.as_uri()+'?mode=ro',uri=True) as db:
            self.assertEqual({x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")},set(r.BASE_TABLES))
        self.base_unchanged();self.assertEqual(self.calls,[])

    def test_duplicate_inherited_exclusion_and_altered_scope_rejected(self):
        original=self.store.schedule[0]['id'];self.store.schedule[0]['id']=self.store.schedule[1]['id']
        with self.assertRaises(ValueError):self.store.admit(self.now)
        self.store.schedule[0]['id']=original
        with self.assertRaises(ValueError):
            r.Store(r.CANONICAL,self.manifest,simulation=True)
        bad=deepcopy(self.manifest);bad['maximum_calls']=25
        with self.assertRaises(ValueError):r.Store(self.path,bad)

    def test_lock_contention_does_not_admit_or_send(self):
        with r.lease(self.path),self.assertRaises(BlockingIOError):self.run_unit()
        self.assertFalse(self.calls);self.base_unchanged()

    def test_expired_approval_prices_and_budget_scope_are_rejected(self):
        prices,approval=documents(self.now)
        approval['envelope_micro']=50000000
        with self.assertRaises(ValueError):r.make_manifest(self.now,prices,approval,simulation=True)
        prices,approval=documents(self.now);prices['expires_at']=datetime.fromtimestamp(self.now+7199,timezone.utc).isoformat()
        with self.assertRaises(ValueError):r.make_manifest(self.now,prices,approval,simulation=True)
        prices,approval=documents(self.now);approval['expires_at']=datetime.fromtimestamp(self.now+7199,timezone.utc).isoformat()
        with self.assertRaises(ValueError):r.make_manifest(self.now,prices,approval,simulation=True)

    def test_http_rejection_stops_one_call_with_remaining_unsent(self):
        def fail(request):self.calls.append(request['id']);return 403,b'{}',True
        out=self.run_unit(fail);self.assertEqual(out['counts']['rejected'],1);self.assertEqual(out['counts']['unsent'],22);self.assertEqual(len(self.calls),1)
        self.assertEqual(out['unit_retained_usd'],'4.7');self.assertEqual(out['unclassified_charge_requests'],1)

    def test_transport_timeout_is_unknown_and_cannot_resume(self):
        def fail(request):self.calls.append(request['id']);raise TimeoutError('fixture timeout')
        out=self.run_unit(fail);self.assertEqual(out['counts']['unknown'],1);self.assertEqual(len(self.calls),1)
        with self.assertRaises(ValueError):r.execute(self.store,self.fake,lambda:self.now)
        self.assertEqual(len(self.calls),1)

    def test_valid_review_bad_usage_stops_and_preserves_review(self):
        def fail(request):self.calls.append(request['id']);return 200,fixture(request['row'],lambda d:d['usage'].update(total_tokens=1)),True
        out=self.run_unit(fail);self.assertEqual(out['counts']['accepted'],1);self.assertEqual(out['unclassified_charge_requests'],1)
        self.assertEqual(out['counts']['unsent'],22);self.assertEqual(out['total_retained_usd'],'17.92')

    def test_consistent_exposure_overrun_is_recorded_not_capped_or_double_counted(self):
        def fail(request):
            self.calls.append(request['id'])
            def transform(d):d['usage'].update(prompt_tokens=100000000,total_tokens=100000150)
            return 200,fixture(request['row'],transform),True
        out=self.run_unit(fail);self.assertTrue(out['allowance_at_risk']);self.assertEqual(len(self.calls),1)
        self.assertLess(float(out['remaining_usd']),0);self.assertGreater(float(out['unit_retained_usd']),4.7)

    def test_crash_after_intent_dispatch_capture_or_settlement_never_resumes(self):
        for event in ('after_intent','after_dispatch','after_capture','after_settle'):
            with self.subTest(event=event):
                if event!='after_intent':
                    self.path=r.disposable_copy(Path(self.temp.name)/event);self.store=r.Store(self.path,self.manifest)
                def crash(e,request):
                    if e==event:raise ProcessLoss()
                with self.assertRaises(ProcessLoss):self.run_unit(hook=crash)
                out=r.replay(self.path);self.assertFalse(out['final_verification']);self.assertEqual(out['state'],'running')
                with self.assertRaises(ValueError):self.store.start(self.now)
                with self.assertRaises(ValueError):self.store.admit(self.now)
                self.assertEqual(out['total_retained_usd'],'17.92');self.base_unchanged()

    def test_time_cutoff_before_intent_makes_no_transport_call(self):
        times=iter([self.now,self.now,self.now+7201]) # admission, start, first intent
        out=self.run_unit(clock=lambda:next(times));self.assertEqual(len(self.calls),0);self.assertEqual(out['counts']['unsent'],23)
        self.assertEqual(out['stop_reason'],'time_or_evidence_cutoff')

    def test_time_cutoff_after_intent_is_proven_not_dispatched(self):
        times=iter([self.now,self.now,self.now,self.now+7201])
        out=self.run_unit(clock=lambda:next(times));self.assertEqual(len(self.calls),0);self.assertEqual(out['counts']['not_dispatched'],1)
        self.assertEqual(out['counts']['unknown'],0)

    def test_incomplete_capture_and_wrong_model_stop(self):
        out=self.run_unit(lambda req:(200,fixture(req['row']),False));self.assertEqual(out['counts']['rejected'],1);self.assertEqual(out['counts']['unsent'],22)

    def test_resetting_a_consumed_row_is_detected_by_audit(self):
        out=self.run_unit();self.assertEqual(out['counts']['accepted'],23)
        with sqlite3.connect(self.path) as db:db.execute("UPDATE cr_broader_unsent_requests SET state='unsent' WHERE slot=0")
        with self.assertRaisesRegex(ValueError,'audit state'):r.replay(self.path)

    def test_forged_simulation_approval_cannot_pass_live_gate(self):
        prices,approval=documents(self.now)
        ready={'offline_end_to_end_passed':True,'native_fault_tests_passed':True,'source_sha256':r.source_pins(),'panel_sha256':r.prep.SOURCE_SHA,'proposal_sha256':r.PROPOSAL_SHA,'parent_closed_sha256':r.BASE_LOGICAL_SHA,'real_admissions':0}
        approval['ready_sha256']=r.sha(ready)
        with self.assertRaisesRegex(ValueError,'owner paid approval'):launch_gate(approval,prices,self.now,ready)

    def test_actual_transport_adapter_injected_http_uses_exact_payload_once(self):
        records=[]
        class Connection:
            def __init__(self,host,timeout):self.host=host;self.body=None;records.append(self)
            def request(self,method,path,body,headers):self.body=body;self.method=method;self.path=path;self.header_keys=set(headers)
            def getresponse(self):
                value=json.loads(self.body);row=next(x['row'] for x in r.rows() if x['payload']==value);raw=fixture(row)
                class Response:
                    status=200
                    def read(self,n):return raw
                    def getheader(self,n):return str(len(raw))
                return Response()
            def close(self):self.closed=True
        out=self.run_unit(Transport(Connection,lambda provider:'synthetic-placeholder'))
        self.assertEqual(out['counts']['accepted'],23);self.assertEqual(len(records),23)
        self.assertTrue(all(c.method=='POST' and c.closed for c in records));self.base_unchanged()


    def test_only_exact_unsent_exception_and_rejected_zero_excluded(self):
        old=r.parent.rows();self.assertEqual([x['original_slot'] for x in self.store.schedule],list(range(1,24)))
        self.assertNotIn(old[0]['id'],[x['id'] for x in self.store.schedule])
        with sqlite3.connect(self.path) as db:
            db.row_factory=sqlite3.Row;self.store.exclusions(db)
            db.execute("UPDATE cr_broader_requests SET state='dispatched' WHERE slot=1")
            with self.assertRaisesRegex(ValueError,'already claimed or consumed'):self.store.exclusions(db)
        with self.assertRaisesRegex(ValueError,'Inherited closed state changed'):self.store.admit(self.now)
        self.assertEqual(self.calls,[])

    def test_zero_or_other_parent_substitution_never_gets_exception(self):
        self.store.schedule[0]=deepcopy(r.parent.rows()[0]);self.store.schedule[0]['original_slot']=0
        with sqlite3.connect(self.path) as db:
            db.row_factory=sqlite3.Row
            with self.assertRaisesRegex(ValueError,'Exact continuation order'):self.store.exclusions(db)
        with self.assertRaises(ValueError):self.store.admit(self.now)
        self.assertEqual(self.calls,[])

    def test_format_clarification_cannot_change_context_or_settings(self):
        original=r.proposal();bad=deepcopy(original)
        bad['positions'][0]['prospective_payload']['max_completion_tokens']=30000
        with patch.object(r,'proposal',return_value=bad),self.assertRaisesRegex(ValueError,'Only prepared format clarification'):r.rows()
        bad=deepcopy(original);bad['positions'][1]['prospective_payload']['input']='substituted context'
        with patch.object(r,'proposal',return_value=bad),self.assertRaisesRegex(ValueError,'Only prepared format clarification'):r.rows()


if __name__=='__main__':unittest.main()
