"""W8-only guard tests. Synthetic requests only; real sockets and keys blocked."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

from scripts import broad_envelope_s94r3 as r
from scripts import broad_launch_s94r3 as launch

s=r.s
ROOT=Path(__file__).resolve().parents[1]


class Window8AdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with s.base.prior.offline_only():
            cls.f=r.checked_freeze(ROOT)
            cls.parent=r.previous.checked_freeze(ROOT)
            cls.source=r.seed(ROOT,cls.f)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='s94r3-test-',dir='/private/tmp')
        self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)/'journal'
        guard=s.base.fixture_only();guard.__enter__();self.addCleanup(guard.__exit__,None,None,None)
        self.at='2026-11-03T04:30:00Z'
        for obj,name,value in ((r,'checked_freeze',self.f),(r,'now',self.at),(s,'now',self.at)):
            p=patch.object(obj,name,return_value=value);p.start();self.addCleanup(p.stop)
        self.a=s.fixture_consent(self.f,8,self.source,self.f['admission']['previous'],self.at)

    def session(self,approval=None,source=None,directory=None):
        return r.Session(ROOT,directory or self.d,mode='offline_fixture',approval=approval or self.a,source=source or self.source)

    def replay(self):
        return s._replay_one(ROOT,self.d,self.source,self.a['previous'],self.f)[0]

    def test_shared_dispatcher_and_exact_source_bank(self):
        self.assertIs(r.Session.step,s.Session.step)
        self.assertIs(r.Session.finish,s.Session.finish)
        self.assertEqual(self.f['plan'],self.parent['plan'])
        self.assertEqual(s.state_hash(self.source),self.f['admission']['starting_state_sha256'])
        self.assertEqual(1116+self.source.attempts,2246)
        self.assertEqual(s.usd(self.source.monitored),'27.566561')
        self.assertEqual(s.usd(self.source.known),'22.566561')
        self.assertEqual(s.usd(self.source.reserve),'5.000000')
        self.assertEqual(sum(x['status']=='rejected' for x in self.source.outcomes.values()),27)
        self.assertEqual(sum(x['status']=='skipped' for x in self.source.outcomes.values()),4)
        self.assertEqual(sum(x['status']=='excluded' for x in self.source.outcomes.values()),1)

    def test_wrong_and_future_window_default_deny(self):
        r.validate(self.f,self.a,'offline_fixture',self.at)
        for n in (1,6,7,9):
            chain=(self.a['previous']+[self.a['previous'][-1]]*3)[:n-1]
            a=s.fixture_consent(self.f,n,self.source,chain,self.at)
            with self.subTest(n=n),self.assertRaisesRegex(ValueError,'Only original window8'):
                r.validate(self.f,a,'offline_fixture',self.at)

    def test_missing_wrong_scope_and_flags_refused(self):
        for value in (None,{},self.a|{'extra':True}):
            with self.assertRaises(ValueError):r.validate(self.f,value,'offline_fixture',self.at)
        changes={'scope_sha256':'0'*64,'protocol_sha256':'0'*64,'source_binding_sha256':'0'*64,
            'starting_state_sha256':'0'*64,'starting_monitoring_usd':'27.566562',
            'maximum_new_attempts':61,'maximum_cumulative_attempts':2307,'maximum_elapsed_seconds':3601,
            'stop_threshold_usd':'36','previous':[]}
        changes.update({k:False for k in s.FLAGS})
        for k,v in changes.items():
            with self.subTest(k=k),self.assertRaises(ValueError):r.validate(self.f,self.a|{k:v},'offline_fixture',self.at)

    def test_expired_future_dated_or_extended_consent_refused(self):
        for change in ({'expires_at':self.at},{'approved_at':'2026-11-03T05:30:00Z'},
                       {'expires_at':'2026-11-03T18:48:20Z'},{'expires_at':'2026-11-02T16:07:23Z'}):
            with self.subTest(change=change),self.assertRaises(ValueError):r.validate(self.f,self.a|change,'offline_fixture',self.at)
        with self.assertRaises(ValueError):r.validate(self.f,self.a,'offline_fixture',r.DEADLINE)

    def test_no_live_authority_or_injected_live_seed(self):
        with self.assertRaises(ValueError):r.Session(ROOT,self.d,mode='live',approval=self.a)
        with self.assertRaisesRegex(ValueError,'injected'):
            r.Session(ROOT,self.d,mode='live',approval=self.a,source=self.source)
        self.assertFalse(self.d.exists())
        s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()

    def test_source_chain_and_state_tamper_refused(self):
        f=deepcopy(self.f);f['admission']['previous'][0]['tree_sha256']='0'*64
        with patch.object(r.previous,'checked_freeze',return_value=self.parent),self.assertRaisesRegex(ValueError,'mixed-protocol'):
            r.seed(ROOT,f)
        changed=deepcopy(self.source);changed.monitored+=1
        with self.assertRaisesRegex(ValueError,'accounting'):self.session(source=changed)
        self.assertFalse(self.d.exists())

    def test_source_file_pin_tamper_stops_before_credentials(self):
        q=self.session();q.pins['data/audit/s94_window7_closed_readout.json']='0'*64
        with self.assertRaisesRegex(ValueError,'Frozen'):q.step(s.base.fixture_for(q.core))
        self.assertEqual(q.core.new_attempts,0)
        s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()

    def test_cross_adapter_and_new_run_id_cannot_duplicate_scope(self):
        other=self.a|{'approval_id':str(uuid4()),'run_id':str(uuid4()),'protocol_sha256':s.sha(self.parent)}
        paths=s.claim_paths(ROOT,self.d,self.a,'offline_fixture')
        self.assertEqual(paths[0],s.claim_paths(ROOT,self.d,other,'offline_fixture')[0])
        paths[0].parent.mkdir();s.write(paths[0],{'synthetic_claim':True})
        with self.assertRaisesRegex(ValueError,'already claimed'):self.session()
        self.assertFalse(self.d.exists())

    def test_consumed_session_and_fresh_claim_refusal(self):
        self.session()
        with self.assertRaisesRegex(ValueError,'no resume'):self.session()
        a=self.a|{'approval_id':str(uuid4()),'run_id':str(uuid4())}
        with self.assertRaisesRegex(ValueError,'already claimed'):self.session(approval=a,directory=self.d.parent/'other')

    def test_unknown_delivery_reserves_and_stops_without_retry(self):
        q=self.session();q.step(s.old.Fixture(fault='response_timeout'))
        self.assertEqual(q.core.new_attempts,1)
        self.assertEqual(q.core.reserve,6*s.old.engine.TICKS)
        self.assertIsNone(q.step(s.old.Fixture()))
        self.assertEqual(q.core.new_attempts,1)
        self.assertTrue(self.replay()['report_verified'])

    def test_inflight_interruption_not_final_or_resumable(self):
        q=self.session()
        def interrupt(phase):
            if phase=='after_send_no_response':raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):q.step(s.base.fixture_for(q.core),checkpoint=interrupt)
        with self.assertRaisesRegex(ValueError,'Interrupted'):q.step(s.old.Fixture())
        value=self.replay()
        self.assertFalse(value['report_verified']);self.assertTrue(value['journal_open_or_incomplete'])
        # Raw replay may already classify the capture as unknown delivery;
        # count its reserve once, whether settled as unknown or still pending.
        reserve=Decimal(value['additional_pending_reserve_usd'])+Decimal(value['report']['unknown_charge_reserves_usd'])
        self.assertEqual(reserve,Decimal('6'))

    def test_one_hour_between_request_boundary(self):
        q=self.session();q.step(s.base.fixture_for(q.core),elapsed=3599)
        q.step(s.old.Fixture(),elapsed=3601)
        self.assertEqual(q.core.new_attempts,1)
        self.assertEqual(q.core.terminal,'one_hour_between_request_boundary')
        self.assertTrue(self.replay()['report_verified'])

    def test_evidence_expiry_prevents_next_request(self):
        q=self.session();q.step(s.old.Fixture(),at=r.DEADLINE)
        self.assertEqual(q.core.new_attempts,0);self.assertEqual(q.core.terminal,'authority_or_evidence_expired')
        self.assertTrue(self.replay()['report_verified'])

    def test_threshold_and_final_request_overrun(self):
        q=self.session();q.core.known=30*s.old.engine.TICKS-1;q.core.monitored=q.core.known+q.core.reserve
        q.step(s.base.fixture_for(q.core))
        self.assertGreater(q.core.monitored,35*s.old.engine.TICKS)
        self.assertEqual(q.core.terminal,'cumulative_monitoring_stop');self.assertIsNone(q.step(s.old.Fixture()))

    def test_threshold_prevents_any_request(self):
        q=self.session();q.core.monitored=35*s.old.engine.TICKS;q.step(s.old.Fixture())
        self.assertEqual(q.core.new_attempts,0)

    def test_http_funding_permission_stops(self):
        for code in (401,402,403,429):
            with self.subTest(code=code),tempfile.TemporaryDirectory(prefix='s94r3-http-',dir='/private/tmp') as td:
                q=self.session(directory=Path(td)/'journal')
                q.step(s.old.Fixture(b'{"error":"synthetic"}',status=code))
                self.assertEqual(q.core.terminal,'authentication_funding_permission_or_rate_limit')
                self.assertIsNone(q.step(s.old.Fixture()))

    def test_lifecycle_saved_for_inflight_and_settlement(self):
        q=self.session();q.step(s.base.fixture_for(q.core));q.pulse.emit('heartbeat_observation_not_completion')
        phases=[s.read(p)['phase'] for p in sorted((self.d/'lifecycle').iterdir())]
        self.assertIn('admitted_before_credentials',phases);self.assertIn('reserved_before_credentials_or_transport',phases)
        self.assertIn('settled',phases);self.assertIn('heartbeat_observation_not_completion',phases)
        self.assertFalse((self.d/'report.json').exists())

    def test_worker_exception_never_restarts(self):
        self.d.mkdir()
        q=MagicMock();q.core.pending=None;q.core.new_attempts=1;q.core.accounts=[];q.core.origin_accounts=0
        q.step.side_effect=RuntimeError('synthetic worker failure')
        with patch.object(s,'approval_file',return_value={'synthetic_test_only':True}),patch.object(r,'Session',return_value=q) as factory:
            self.assertEqual(launch.worker(ROOT,self.d,Path(self.tmp.name)/'not-a-live-approval'),1)
        factory.assert_called_once();q.step.assert_called_once();q.pulse.close.assert_called_once()
        self.assertFalse(s.read(self.d/'abnormal.json')['resume_allowed'])
        s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()

    def test_launcher_refuses_missing_consent_before_child(self):
        with patch.object(s,'approval_file',return_value=None),patch.object(launch.subprocess,'Popen') as child:
            with self.assertRaises(ValueError):launch.supervise(ROOT,Path(self.tmp.name)/'not-a-live-approval')
        child.assert_not_called()

    def test_retained_exact_w8_rehearsal_and_conservation(self):
        e=s.read(ROOT/r.READY)
        self.assertEqual(e['protocol_sha256'],s.sha(self.f))
        self.assertTrue(e['simulation_only']);self.assertEqual(e['live_calls'],0);self.assertFalse(e['paid_authority'])
        self.assertEqual(e['summary']['new_settled_attempts'],54)
        self.assertEqual(e['summary']['cumulative_reserved_attempts'],2300)
        self.assertEqual(e['summary']['terminal'],'declared_window_complete')
        self.assertTrue(e['known_no_call_skips_verified']);self.assertEqual(len(e['skipped_ids']),6)
        self.assertEqual(len(e['source_repeat_payload_sha256']),54)
        self.assertTrue(e['all54_repeat_payloads_match_source']);self.assertTrue(e['prior_results_and_missingness_preserved'])

    def test_exact_original_slots_known_skips_and_no_refill(self):
        spec=self.f['plan']['windows'][7]
        self.assertEqual(len(spec['job_ids']),60)
        self.assertEqual(spec['maximum_new_attempts'],60)
        self.assertEqual(spec['maximum_cumulative_attempts'],2306)
        self.assertEqual(len(self.f['admission']['eligible_job_ids']),54)
        self.assertEqual(len(self.f['admission']['known_no_call_skip_ids']),6)
        self.assertEqual(set(spec['job_ids']),set(self.f['admission']['eligible_job_ids'])|set(self.f['admission']['known_no_call_skip_ids']))
        eligible,_,_=s.eligible(self.source.rows,self.source.outcomes)
        ids={x['id'] for x in eligible}
        self.assertEqual(self.f['admission']['eligible_job_ids'],[x for x in spec['job_ids'] if x in ids])
        with self.assertRaises(ValueError):
            r.validate(self.f,self.a|{'maximum_new_attempts':54,'maximum_cumulative_attempts':2300},'offline_fixture',self.at)

    def test_window9_and_previous_window_approvals_do_not_create_session(self):
        for n in (7,9):
            chain=(self.a['previous']+[self.a['previous'][-1]])[:n-1]
            approval=s.fixture_consent(self.f,n,self.source,chain,self.at)
            with self.subTest(n=n),self.assertRaises(ValueError):
                self.session(approval=approval)
            self.assertFalse(self.d.exists())
        s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()


if __name__=='__main__':unittest.main()

