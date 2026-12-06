"""Offline tests of the actual S91 admission/dispatch class. No real consent."""
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import broad_window_s91 as w
from scripts import broad_launch_s91 as launch

ROOT=Path(__file__).resolve().parents[1]


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with w.base.prior.offline_only():
            cls.source,cls.saved=w.base.seed(ROOT)
            cls.freeze=w.checked_freeze(ROOT)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="clinreason-s91-",dir="/private/tmp")
        self.addCleanup(self.tmp.cleanup);self.directory=Path(self.tmp.name)/"journal"
        self.guard=w.base.fixture_only();self.guard.__enter__();self.addCleanup(self.guard.__exit__,None,None,None)
        self.approval=w.synthetic_consent(self.freeze)

    def session(self,approval=None,**kw):
        return w.Session(ROOT,self.directory,mode="offline_fixture",approval=self.approval if approval is None else approval,
            source=self.source,saved=self.saved,**kw)

    def replay(self):return w.replay(ROOT,self.directory,source=self.source,saved=self.saved)

    def test_no_approval_rejected_before_credentials(self):
        with self.assertRaisesRegex(ValueError,"consent"):
            w.Session(ROOT,self.directory,mode="live",approval=None)
        w.old.prior.read_setting.assert_not_called();w.old.prior.tls.assert_not_called()
        self.assertFalse(self.directory.exists())

    def test_synthetic_approval_cannot_enable_live(self):
        with self.assertRaisesRegex(ValueError,"Synthetic"):
            w.Session(ROOT,self.directory,mode="live",approval=self.approval)
        self.assertFalse(self.directory.exists());w.old.prior.read_setting.assert_not_called()

    def test_all_exact_scope_fields_checked(self):
        changes={"protocol_sha256":"0"*64,"scope_sha256":"0"*64,"source_tree_sha256":"0"*64,
            "maximum_new_attempts":121,"maximum_cumulative_attempts":1707,"maximum_elapsed_seconds":3601,
            "starting_monitoring_usd":"0","stop_threshold_usd":"36","run_id":"bad"}
        for k,v in changes.items():
            a=deepcopy(self.approval);a[k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):w.validate(self.freeze,a,"offline_fixture",w.base.now())

    def test_every_confirmation_required(self):
        for flag in w.FLAGS:
            a=deepcopy(self.approval);a[flag]=False
            with self.subTest(flag=flag),self.assertRaises(ValueError):w.validate(self.freeze,a,"offline_fixture",w.base.now())

    def test_extra_fields_refused(self):
        a=deepcopy(self.approval);a["override"]=True
        with self.assertRaises(ValueError):self.session(a)

    def test_expired_and_stale_and_future_consent(self):
        for at in (self.approval["expires_at"],(w.old.stamp(self.approval['approved_at'])-timedelta(seconds=1)).isoformat().replace('+00:00','Z')):
            with self.assertRaises(ValueError):w.validate(self.freeze,self.approval,"offline_fixture",at)
        a=deepcopy(self.approval);a['expires_at']=(w.old.stamp(a['expires_at'])+timedelta(seconds=1)).isoformat().replace('+00:00','Z')
        with self.assertRaises(ValueError):self.session(a)

    def test_live_cannot_inject_source_or_time(self):
        with self.assertRaisesRegex(ValueError,"cannot be injected"):
            w.Session(ROOT,self.directory,mode="live",approval=self.approval,source=self.source)

    def test_source_bank_and_results_preserved(self):
        s=self.session();s.core.preserved()
        self.assertEqual(Decimal(s.core.monitored)/w.old.engine.TICKS,Decimal('20.040325'))
        self.assertEqual(s.core.reserve,5*w.old.engine.TICKS)
        self.assertEqual(s.core.allowed,self.freeze['window']['job_ids'])

    def test_fresh_path_and_single_use_protocol_source_claim(self):
        self.session()
        with self.assertRaisesRegex(ValueError,'no resume'):self.session()
        other=self.directory.parent/'another'
        with self.assertRaisesRegex(ValueError,'already claimed'):
            w.Session(ROOT,other,mode='offline_fixture',approval=w.synthetic_consent(self.freeze),source=self.source,saved=self.saved)
        w.old.prior.read_setting.assert_not_called()

    def test_each_duplicate_claim_blocks_and_partial_claim_never_rolls_back(self):
        paths=w.claim_paths(ROOT,self.directory,self.approval,'offline_fixture')
        for target in paths:
            with tempfile.TemporaryDirectory(prefix='clinreason-s91-claims-',dir='/private/tmp') as td:
                d=Path(td)/'journal';ps=w.claim_paths(ROOT,d,self.approval,'offline_fixture')
                target=ps[paths.index(target)];target.parent.mkdir();w.write(target,{'synthetic':True})
                with self.assertRaisesRegex(ValueError,'already claimed'):
                    w.consume(ROOT,d,self.approval,'offline_fixture',self.freeze,w.base.now())
                self.assertEqual(len(list(target.parent.iterdir())),1)

    def test_claim_tampering_stops_before_reservation(self):
        s=self.session();path=w.claim_paths(ROOT,self.directory,self.approval,'offline_fixture')[0]
        value=w.read(path);value['resume_allowed']=True
        path.write_bytes(w.old.guard._json_bytes(value))
        with self.assertRaisesRegex(ValueError,'claim missing/changed'):s.step(w.base.fixture_for(s.core))
        self.assertEqual(s.core.new_attempts,0)

    def test_retained_rehearsal_gate(self):
        r=w.require_rehearsal(ROOT,self.freeze)
        self.assertEqual(r['new_reserved_attempts'],120);self.assertEqual(r['live_calls'],0)

    def test_missing_rehearsal_refused(self):
        with patch.object(w,'READINESS','data/audit/does-not-exist-s91.json'),self.assertRaises(FileNotFoundError):
            w.require_rehearsal(ROOT,self.freeze)

    def test_readiness_tamper_refused(self):
        original=w.read
        def changed(path):
            value=original(path)
            if str(path).endswith(w.READINESS):value['summary_sha256']='0'*64
            return value
        with patch.object(w,'read',side_effect=changed),self.assertRaisesRegex(ValueError,'rehearsal required'):
            w.require_rehearsal(ROOT,self.freeze)

    def test_reservation_capture_and_settlement_order(self):
        s=self.session();seen=[]
        def check(phase):
            e=self.directory/'events/0001';seen.append(phase)
            self.assertTrue((e/'reservation.json').exists());self.assertTrue((e/'payload.json').exists())
            if phase=='reserved_before_connection':self.assertTrue((e/'transport/0001.attempt.json').exists())
            if phase=='after_capture':self.assertTrue((e/'transport/0001.raw.bin').exists());self.assertFalse((e/'result.json').exists())
        s.step(w.base.fixture_for(s.core),checkpoint=check)
        self.assertIn('after_settlement',seen);self.assertEqual(s.core.new_attempts,1)
        w.old.prior.read_setting.assert_not_called();w.old.prior.tls.assert_not_called()
        self.assertFalse(self.replay()['report_verified'])

    def test_full_120_dispatch_order_no_successor(self):
        s=self.session()
        while s.step(w.base.fixture_for(s.core)) is not None:pass
        r=self.replay();self.assertTrue(r['report_verified'])
        self.assertEqual(s.core.sent,self.freeze['window']['job_ids']);self.assertEqual(s.core.new_attempts,120)
        self.assertEqual(r['report']['cumulative_reserved_attempts'],1706)
        self.assertTrue(all(x['score'] is None for x in r['report']['pairs']))
        self.assertIsNone(s.step(w.old.Fixture()))

    def test_one_hour_stop_before_request(self):
        s=self.session();self.assertIsNone(s.step(w.old.Fixture(),elapsed=3600))
        self.assertEqual(s.core.new_attempts,0);self.assertTrue(self.replay()['report_verified'])

    def test_wall_clock_boundary_also_stops(self):
        s=self.session();at=(w.old.stamp(s.started_at)+timedelta(hours=1)).isoformat().replace('+00:00','Z')
        s.step(w.old.Fixture(),at=at,elapsed=1)
        self.assertEqual(s.core.new_attempts,0);self.assertTrue(self.replay()['report_verified'])

    def test_inflight_can_cross_hour_then_next_request_stops(self):
        s=self.session();s.step(w.base.fixture_for(s.core),elapsed=3599)
        self.assertEqual(len(s.core.accounts)-469,1)
        s.step(w.old.Fixture(),elapsed=3601)
        self.assertEqual(s.core.new_attempts,1);self.assertTrue(self.replay()['report_verified'])

    def test_expiry_closes_without_dispatch(self):
        s=self.session();s.step(w.old.Fixture(),at=s.approval['expires_at'])
        self.assertEqual(s.core.new_attempts,0);self.assertTrue(self.replay()['report_verified'])

    def test_spending_stop_and_last_request_overrun(self):
        s=self.session();s.core.known=30*w.old.engine.TICKS-1;s.core.monitored=s.core.known+s.core.reserve
        s.step(w.base.fixture_for(s.core))
        self.assertGreater(s.core.monitored,35*w.old.engine.TICKS)
        self.assertEqual(s.core.terminal,'cumulative_monitoring_stop');self.assertIsNone(s.step(w.old.Fixture()))

    def test_threshold_prevents_new_reservation(self):
        s=self.session();s.core.monitored=35*w.old.engine.TICKS;s.step(w.old.Fixture())
        self.assertEqual(s.core.new_attempts,0)

    def test_unknown_delivery_reserve_and_no_retry(self):
        s=self.session();s.step(w.old.Fixture(fault='response_timeout'))
        self.assertEqual(s.core.reserve,6*w.old.engine.TICKS);self.assertEqual(s.core.unknown,1)
        self.assertIsNone(s.step(w.old.Fixture()));self.assertTrue(self.replay()['report_verified'])

    def test_missing_usage_stops(self):
        s=self.session();raw=json.loads(w.base.fixture_for(s.core).body);raw.pop('usage')
        s.step(w.old.Fixture(w.old.guard._json_bytes(raw)))
        self.assertEqual(s.core.reserve,6*w.old.engine.TICKS);self.assertIsNotNone(s.core.terminal)
        self.assertTrue(self.replay()['report_verified'])

    def test_input_scope_stops(self):
        s=self.session();raw=json.loads(w.base.fixture_for(s.core).body)
        raw['usage'].update(total_input_tokens=16001,total_tokens=16401)
        s.step(w.old.Fixture(w.old.guard._json_bytes(raw)));self.assertEqual(s.core.unknown,1)

    def test_model_identity_stops(self):
        s=self.session();raw=json.loads(w.base.fixture_for(s.core).body);raw['model']='different-model'
        s.step(w.old.Fixture(w.old.guard._json_bytes(raw)))
        self.assertEqual(s.core.terminal,'unexpected_model_identity')

    def test_http_funding_permission_rate_stops(self):
        for status in (401,402,403,429):
            with self.subTest(status=status),tempfile.TemporaryDirectory(prefix='clinreason-s91-http-',dir='/private/tmp') as td:
                s=w.Session(ROOT,Path(td)/'j',mode='offline_fixture',approval=w.synthetic_consent(self.freeze),source=self.source,saved=self.saved)
                s.step(w.old.Fixture(b'{"error":"synthetic"}',status=status))
                self.assertEqual(s.core.terminal,'authentication_funding_permission_or_rate_limit')

    def test_known_cost_malformed_reply_rejected_without_repair(self):
        s=self.session();raw=json.loads(w.base.fixture_for(s.core).body);raw['steps'][0]['content'][0]['text']='not JSON'
        s.step(w.old.Fixture(w.old.guard._json_bytes(raw)))
        self.assertEqual(s.core.outcomes[s.core.sent[0]]['status'],'rejected');self.assertEqual(s.core.unknown,0)
        self.assertIsNone(s.core.terminal)

    def test_frozen_changed_before_dispatch(self):
        s=self.session();s.pins['scripts/broad_window_s91.py']='0'*64
        with self.assertRaisesRegex(ValueError,'Frozen bytes'):s.step(w.base.fixture_for(s.core))
        self.assertEqual(s.core.new_attempts,0)

    def test_callback_not_a_transport(self):
        s=self.session()
        with self.assertRaises(ValueError):s.step(lambda:None)

    def test_interruption_poison_and_honest_replay(self):
        s=self.session()
        def interrupt(phase):
            if phase=='after_capture':raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):s.step(w.base.fixture_for(s.core),checkpoint=interrupt)
        with self.assertRaisesRegex(ValueError,'Interrupted'):s.step(w.old.Fixture())
        r=self.replay();self.assertFalse(r['report_verified']);self.assertEqual(r['incomplete_tail'],'capture_replayed_without_settlement')

    def test_payload_tamper_refused(self):
        s=self.session();s.step(w.base.fixture_for(s.core));p=self.directory/'events/0001/payload.json'
        p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'Payload changed'):self.replay()

    def test_status_never_certifies_liveness_or_completion(self):
        s=self.session();s.step(w.base.fixture_for(s.core));v=w.status(ROOT,self.directory)
        self.assertEqual(v['settlement_records'],1);self.assertFalse(v['final_verification'])
        self.assertEqual(v['process_liveness'],'not_established_by_saved_metadata')

    def test_status_partial_metadata_is_not_failure_or_completion(self):
        self.session();p=self.directory/'lifecycle/000001.json';p.write_bytes(b'{')
        v=w.status(ROOT,self.directory)
        self.assertTrue(v['metadata_write_in_progress_possible']);self.assertFalse(v['final_verification'])

    def test_status_rejects_linked_metadata(self):
        self.session();p=self.directory/'lifecycle/000002.json'
        p.symlink_to(self.directory/'manifest.json')
        with self.assertRaisesRegex(ValueError,'Unsafe status metadata'):w.status(ROOT,self.directory)

    def test_live_supervisor_without_consent_never_spawns(self):
        with patch.object(launch.subprocess,'Popen') as popen,self.assertRaisesRegex(ValueError,'No live launch'):
            launch.supervise(ROOT,self.directory,mode='live')
        popen.assert_not_called()

    def test_fixture_supervisor_cannot_accept_paid_path(self):
        with patch.object(launch.subprocess,'Popen') as popen,self.assertRaisesRegex(ValueError,'cannot carry'):
            launch.supervise(ROOT,self.directory,mode='offline_fixture',approval_path=Path('unused'))
        popen.assert_not_called()


if __name__=='__main__':unittest.main()
