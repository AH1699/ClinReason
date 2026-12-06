"""S93 exact-tail scope, no-spend, journal and failure tests."""
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import broad_tail_s93 as s
from scripts import broad_launch_s93 as launch

ROOT=Path(__file__).resolve().parents[1]

class TailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with s.base.prior.offline_only():
            cls.source=s.initial_seed(ROOT);cls.f=s.checked_freeze(ROOT)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='clinreason-s93-',dir='/private/tmp')
        self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)/'journal'
        guard=s.base.fixture_only();guard.__enter__();self.addCleanup(guard.__exit__,None,None,None)
        self.at=(s.old.stamp(self.f['plan']['price_evidence']['verified_at'])+timedelta(minutes=1)).isoformat().replace('+00:00','Z')
        for obj,name,value in ((s,'now',self.at),(s,'checked_freeze',self.f)):
            p=patch.object(obj,name,return_value=value);p.start();self.addCleanup(p.stop)
        self.a=s.fixture_consent(self.f,1,self.source,[],self.at)

    def session(self,a=None,**kw):
        return s.Session(ROOT,self.d,mode='offline_fixture',approval=a or self.a,source=self.source,**kw)

    def replay(self):return s._replay_one(ROOT,self.d,self.source,[],self.f)[0]

    def test_exact_tail_and_current_bank(self):
        p=self.f['plan'];self.assertEqual((p['maximum_new_attempts'],p['maximum_cumulative_attempts']),(22,1826))
        self.assertEqual(p['by_kind'],{'candidate':10,'judge_first':12})
        self.assertEqual(p['tail_ids_sha256'],'00055771895555e59cc1330e3164c933cc757cf699d48f938d69fd51a1031c4f')
        self.assertEqual(p['immediately_eligible'],14);self.assertEqual(len(p['windows']),1)
        self.assertEqual(p['source_monitoring_usd'],'22.403213')
        self.assertEqual(p['monitoring_headroom_usd'],'12.596787')
        self.assertFalse(set(p['windows'][0]['job_ids'])&set(self.source.outcomes))
        self.assertFalse(p['paid_authority']);self.assertFalse(p['old_s92_approval_reusable'])
        for v in p['cost_scenarios'].values():
            self.assertEqual(Decimal(v['cumulative_monitored_scenario_usd']),Decimal('22.403213')+Decimal(v['incremental_estimated_usd']))

    def test_exact_authority_limits_required(self):
        changes={'window_number':2,'maximum_new_attempts':23,'maximum_cumulative_attempts':1827,
            'maximum_elapsed_seconds':3601,'stop_threshold_usd':'36','starting_monitoring_usd':'22',
            'scope_sha256':'0'*64,'protocol_sha256':'0'*64,'source_binding_sha256':'0'*64,'previous':[{}]}
        changes.update({flag:False for flag in s.FLAGS})
        for k,v in changes.items():
            a=deepcopy(self.a);a[k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):s.validate(self.f,a,'offline_fixture',self.at)
        for n in (0,2,True):
            a=deepcopy(self.a);a['window_number']=n
            with self.assertRaises(ValueError):s.validate(self.f,a,'offline_fixture',self.at)

    def test_live_rejects_fixture_and_injected_seed(self):
        with self.assertRaises(ValueError):s.Session(ROOT,self.d,mode='live',approval=self.a)
        with self.assertRaisesRegex(ValueError,'injected'):s.Session(ROOT,self.d,mode='live',approval=self.a,source=self.source)
        s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()
        self.assertFalse(self.d.exists())

    def test_old_approval_cannot_be_reused(self):
        a=s.read(ROOT/s.audit92.DIRECTORY/'manifest.json')['approval']
        with self.assertRaises(ValueError):s.validate(self.f,a,'live',a['approved_at'])

    def test_expiry_and_state_binding(self):
        with self.assertRaises(ValueError):s.validate(self.f,self.a,'offline_fixture',self.a['expires_at'])
        a=deepcopy(self.a);a['starting_state_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'seed/chain'):self.session(a)

    def test_each_exclusive_claim_and_no_resume(self):
        self.session()
        with self.assertRaisesRegex(ValueError,'no resume'):self.session()
        with self.assertRaisesRegex(ValueError,'already claimed'):
            s.Session(ROOT,self.d.parent/'another',mode='offline_fixture',approval=s.fixture_consent(self.f,1,self.source,[],self.at),source=self.source)
        for i in range(4):
            with tempfile.TemporaryDirectory(prefix='s93-claim-',dir='/private/tmp') as td:
                d=Path(td)/'j';ps=s.claim_paths(ROOT,d,self.a,'offline_fixture');ps[i].parent.mkdir();s.write(ps[i],{})
                with self.assertRaisesRegex(ValueError,'already claimed'):s.consume(ROOT,d,self.a,'offline_fixture')

    def test_full_exact_tail_roundtrip_and_stop(self):
        q=self.session()
        while q.step(s.base.fixture_for(q.core)) is not None:pass
        v=self.replay();r=v['report']
        self.assertTrue(v['report_verified']);self.assertIsNone(v['incomplete_tail'])
        self.assertEqual(q.core.sent,self.f['plan']['windows'][0]['job_ids'])
        self.assertEqual((r['new_reserved_attempts'],r['new_settled_attempts'],r['cumulative_reserved_attempts']),(22,22,1826))
        self.assertEqual(r['terminal'],'declared_window_complete');self.assertEqual(r['live_calls'],0)
        self.assertEqual((r['original_source_accepted'],r['original_source_rejected']),(670,17))
        self.assertIsNone(q.step(s.old.Fixture()));q.core.preserved()
        s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()

    def test_failed_candidate_dependency_skipped_without_refill(self):
        q=self.session();failed=None
        while not q.closed:
            f=s.base.fixture_for(q.core)
            nextrow=q.core.rows[q.core.index] if q.core.index<q.core.stop_index else None
            if failed is None and nextrow and nextrow['kind']=='candidate':
                raw=json.loads(f.body)
                if 'steps' in raw:raw['steps'][0]['content'][0]['text']=''
                else:raw['choices'][0]['message']['content']=''
                f=s.old.Fixture(s.old.guard._json_bytes(raw));failed=nextrow['id']
            q.step(f)
        self.assertIsNotNone(failed);self.assertEqual(q.core.outcomes[failed]['status'],'rejected')
        self.assertLess(q.core.new_attempts,22)
        self.assertTrue(any(v['status']=='skipped' for k,v in q.core.outcomes.items() if k not in self.source.outcomes))
        self.assertTrue(set(q.core.sent)<=set(q.core.allowed));self.assertTrue(self.replay()['report_verified'])

    def test_time_boundary_and_inflight_overrun(self):
        q=self.session();q.step(s.base.fixture_for(q.core),elapsed=3599)
        q.step(s.old.Fixture(),elapsed=3601)
        self.assertEqual(q.core.new_attempts,1);self.assertEqual(q.core.terminal,'one_hour_between_request_boundary')
        self.assertTrue(self.replay()['report_verified'])

    def test_expiry_before_first_request(self):
        q=self.session();q.step(s.old.Fixture(),at=self.a['expires_at'])
        self.assertEqual(q.core.new_attempts,0);self.assertTrue(self.replay()['report_verified'])

    def test_threshold_and_possible_overrun(self):
        q=self.session();q.core.known=30*s.old.engine.TICKS-1;q.core.monitored=q.core.known+q.core.reserve
        q.step(s.base.fixture_for(q.core));self.assertGreater(q.core.monitored,35*s.old.engine.TICKS)
        self.assertEqual(q.core.terminal,'cumulative_monitoring_stop');self.assertIsNone(q.step(s.old.Fixture()))

    def test_unknown_charge_and_no_retry(self):
        q=self.session();q.step(s.old.Fixture(fault='response_timeout'))
        self.assertEqual(q.core.reserve,6*s.old.engine.TICKS);self.assertIsNone(q.step(s.old.Fixture()))
        self.assertTrue(self.replay()['report_verified']);self.assertEqual(q.core.unknown,1)

    def test_funding_permission_and_rate_stop(self):
        for code in (401,402,403,429):
            with tempfile.TemporaryDirectory(prefix='s93-http-',dir='/private/tmp') as td:
                q=s.Session(ROOT,Path(td)/'j',mode='offline_fixture',approval=self.a,source=self.source)
                q.step(s.old.Fixture(b'{"error":"synthetic"}',status=code))
                self.assertEqual(q.core.terminal,'authentication_funding_permission_or_rate_limit')

    def test_identity_and_usage_guards(self):
        for fault in ('missing_usage','input_guard','identity'):
            with tempfile.TemporaryDirectory(prefix='s93-usage-',dir='/private/tmp') as td:
                q=s.Session(ROOT,Path(td)/'j',mode='offline_fixture',approval=self.a,source=self.source)
                raw=json.loads(s.base.fixture_for(q.core).body)
                if fault=='missing_usage':raw.pop('usage')
                elif fault=='input_guard':raw['usage'].update(total_input_tokens=16001,total_tokens=16401)
                else:raw['model']='different'
                q.step(s.old.Fixture(s.old.guard._json_bytes(raw)));self.assertIsNotNone(q.core.terminal)
                self.assertIsNone(q.step(s.old.Fixture()))

    def test_all_interruption_points_remain_incomplete(self):
        for phase in launch.PHASES:
            with tempfile.TemporaryDirectory(prefix='s93-interrupt-',dir='/private/tmp') as td:
                d=Path(td)/'j';q=s.Session(ROOT,d,mode='offline_fixture',approval=self.a,source=self.source)
                def interrupt(name):
                    if name==phase:raise KeyboardInterrupt()
                with self.assertRaises(KeyboardInterrupt):q.step(s.base.fixture_for(q.core),checkpoint=interrupt)
                with self.assertRaisesRegex(ValueError,'Interrupted'):q.step(s.old.Fixture())
                v,_=s._replay_one(ROOT,d,self.source,[],self.f)
                self.assertFalse(v['report_verified']);self.assertTrue(v['journal_open_or_incomplete'])

    def test_tampering_stops_before_dispatch(self):
        q=self.session();q.pins['scripts/broad_tail_s93.py']='0'*64
        with self.assertRaisesRegex(ValueError,'Frozen'):q.step(s.base.fixture_for(q.core))
        self.assertEqual(q.core.new_attempts,0)
        with self.assertRaisesRegex(ValueError,'Interrupted'):q.step(s.old.Fixture())

    def test_payload_tampering_refused(self):
        q=self.session();q.step(s.base.fixture_for(q.core));p=self.d/'events/0001/payload.json'
        p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'Payload'):self.replay()

    def test_successor_chain_forbidden(self):
        with self.assertRaisesRegex(ValueError,'standalone'):s.seed_chain(ROOT,[{}],'offline_fixture',self.f)
        # The original policy stays intact: closed early-stop is not a complete S92 window.
        f=s.parent.read(ROOT/s.parent.FREEZE)
        v=s.parent.read(ROOT/s.audit92.DIRECTORY/'report.json')
        self.assertFalse(v['declared_window_traversed']);self.assertEqual(len(f['plan']['windows']),6)

if __name__=='__main__':unittest.main()
