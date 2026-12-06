"""Finite adapter tests: mock transport only, no owner approval or paid calls."""
from copy import deepcopy
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import broad_envelope_s94 as s
from scripts import broad_launch_s94 as launch

ROOT=Path(__file__).resolve().parents[1]


class EnvelopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with s.base.prior.offline_only():
            cls.source=s.initial_seed(ROOT);cls.f=s.checked_freeze(ROOT)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='clinreason-s94-',dir='/private/tmp')
        self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)/'journal'
        guard=s.base.fixture_only();guard.__enter__();self.addCleanup(guard.__exit__,None,None,None)
        self.at=(s.old.stamp(self.f['plan']['price_evidence']['verified_at'])+timedelta(minutes=1)).isoformat().replace('+00:00','Z')
        for obj,name,value in ((s,'now',self.at),(s,'checked_freeze',self.f)):
            p=patch.object(obj,name,return_value=value);p.start();self.addCleanup(p.stop)
        self.a=s.fixture_consent(self.f,1,self.source,[],self.at)

    def session(self,a=None,**kw):
        return s.Session(ROOT,self.d,mode='offline_fixture',approval=a or self.a,source=self.source,**kw)

    def replay(self):return s._replay_one(ROOT,self.d,self.source,[],self.f)[0]

    def test_closed_s93_start_and_historical_preservation(self):
        self.assertEqual(self.source.attempts,710)
        self.assertEqual(len(self.source.accounts),709)
        self.assertIsNone(self.source.pending)
        self.assertEqual(s.usd(self.source.known),'17.591073')
        self.assertEqual(s.usd(self.source.reserve),'5.000000')
        self.assertEqual(s.state_hash(self.source),'ab509d982e838b0bb8a32a043526071993490dea39ebbaedd148616acec684a3')
        self.assertEqual(self.f['plan']['sources']['s93_tree_sha256'],s.SOURCE_TREE)
        self.assertEqual(self.f['plan']['sources']['s93_file_count'],285)
        self.assertEqual(self.f['plan']['by_kind'],{'candidate':90,'judge_first':192,'control_first':32,
            'control_repeat':32,'judge_repeat':156,'sensitivity_B':20})

    def test_old_s93_consent_cannot_authorize_new_scope(self):
        a=s.read(ROOT/s.audit93.DIRECTORY/'manifest.json')['approval']
        with self.assertRaises(ValueError):s.validate(self.f,a,'live',self.at)
        s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()

    def test_later_window_needs_exact_chain_and_current_state(self):
        a=s.fixture_consent(self.f,2,self.source,[],self.at)
        with self.assertRaises(ValueError):s.validate(self.f,a,'offline_fixture',self.at)
        with patch.object(s,'initial_seed',return_value=self.source),self.assertRaises(ValueError):
            s.seed_chain(ROOT,[{'window_number':2}],'offline_fixture',self.f)
        changed=deepcopy(self.source);changed.monitored+=1
        with self.assertRaisesRegex(ValueError,'accounting'):s.bind_start(self.a,changed,[])

    def test_four_invalid_repeats_excluded_and_confirmation_locked(self):
        ids={rid for w in self.f['plan']['windows'] for rid in w['job_ids']}
        for blocked in self.f['plan']['dependency_skips']:
            self.assertNotIn(blocked['id'],ids)
            self.assertTrue(all(self.source.outcomes[d]['status']=='rejected' for d in blocked['missing']))
        for path,digest in s.read(ROOT/s.source93.FREEZE)['files'].items():
            self.assertEqual(self.f['files'][path],digest)
        a=deepcopy(self.a);a['accept_no_confirmation_tuning']=False
        with self.assertRaises(ValueError):s.validate(self.f,a,'offline_fixture',self.at)

    def test_exact_census_windows_and_no_tenth(self):
        p=self.f['plan'];self.assertEqual(p['maximum_new_attempts'],522)
        self.assertEqual(p['maximum_cumulative_attempts'],2348);self.assertEqual(len(p['dependency_skips']),4)
        self.assertEqual(p['by_split'],{'confirmation':200,'development':322})
        self.assertEqual([w['maximum_new_attempts'] for w in p['windows']],[60]*8+[42])
        self.assertEqual([w['maximum_cumulative_attempts'] for w in p['windows']],[1886,1946,2006,2066,2126,2186,2246,2306,2348])
        ids=[r for w in p['windows'] for r in w['job_ids']]
        self.assertEqual(len(set(ids)),522);self.assertFalse(set(ids)&set(self.source.outcomes))
        self.assertEqual(sorted(p['optimistic_full_scores'].values()),[36,40,142,160])
        self.assertFalse(p['paid_authority']);self.assertEqual(p['live_allowance'],0)
        for n in (0,10,True):
            a=deepcopy(self.a);a['window_number']=n
            with self.subTest(n=n),self.assertRaises(ValueError):s.validate(self.f,a,'offline_fixture',self.at)

    def test_costs_use_current_bank_not_old_helper_bank(self):
        p=self.f['plan']
        for scenario,value in p['cost_scenarios'].items():
            total=sum(Decimal(w['incremental_cost_scenarios_usd'][scenario]) for w in p['windows'])
            self.assertEqual(total,Decimal(value['incremental_estimated_usd']))
            self.assertEqual(Decimal(value['cumulative_monitored_scenario_usd']),total+Decimal('22.591073'))
        self.assertEqual(Decimal(p['monitoring_headroom_usd']),Decimal(35)-Decimal('22.591073'))

    def test_all_scope_fields_and_flags_required(self):
        changes={'protocol_sha256':'0'*64,'scope_sha256':'0'*64,'source_binding_sha256':'0'*64,
            'maximum_new_attempts':121,'maximum_cumulative_attempts':1827,'maximum_elapsed_seconds':3601,
            'starting_monitoring_usd':'NaN','stop_threshold_usd':'36','run_id':'bad','previous':[{}]}
        changes.update({flag:False for flag in s.FLAGS})
        for k,v in changes.items():
            a=deepcopy(self.a);a[k]=v
            with self.subTest(k=k),self.assertRaises(ValueError):s.validate(self.f,a,'offline_fixture',self.at)
        a=deepcopy(self.a);a['override']=True
        with self.assertRaises(ValueError):self.session(a)

    def test_no_live_authority_or_injected_seed(self):
        for a in (None,self.a):
            with self.assertRaises(ValueError):s.Session(ROOT,self.d,mode='live',approval=a)
        with self.assertRaisesRegex(ValueError,'injected'):s.Session(ROOT,self.d,mode='live',approval=self.a,source=self.source)
        s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()
        self.assertFalse(self.d.exists())

    def test_expiry_future_and_public_price_freshness(self):
        for at in (self.a['expires_at'],(s.old.stamp(self.at)-timedelta(seconds=1)).isoformat().replace('+00:00','Z')):
            with self.assertRaises(ValueError):s.validate(self.f,self.a,'offline_fixture',at)
        a=deepcopy(self.a);a['expires_at']=(s.old.stamp(a['expires_at'])+timedelta(seconds=1)).isoformat().replace('+00:00','Z')
        with self.assertRaises(ValueError):s.validate(self.f,a,'offline_fixture',self.at)
        f=deepcopy(self.f);f['plan']['price_evidence']['models'][0]['valid_through']='2020-01-01'
        a['protocol_sha256']=s.sha(f)
        with self.assertRaises(ValueError):s.validate(f,a,'offline_fixture',self.at)

    def test_seed_and_cost_binding(self):
        for k,v in (('starting_state_sha256','0'*64),('starting_monitoring_usd','23')):
            a=deepcopy(self.a);a[k]=v
            with self.assertRaisesRegex(ValueError,'seed/chain'):self.session(a)
        c=deepcopy(self.source);c.accounts=[]
        self.assertEqual(s.usd(self.source.monitored),'22.591073')
        c.answers[next(iter(c.answers))]['text']='changed'
        self.assertNotEqual(s.state_hash(c),s.state_hash(self.source))

    def test_duplicate_scope_and_fresh_path(self):
        self.session()
        with self.assertRaisesRegex(ValueError,'no resume'):self.session()
        with self.assertRaisesRegex(ValueError,'already claimed'):
            s.Session(ROOT,self.d.parent/'another',mode='offline_fixture',approval=s.fixture_consent(self.f,1,self.source,[],self.at),source=self.source)

    def test_each_duplicate_claim_blocks(self):
        for index in range(4):
            with tempfile.TemporaryDirectory(prefix='s94-claims-',dir='/private/tmp') as td:
                d=Path(td)/'j';ps=s.claim_paths(ROOT,d,self.a,'offline_fixture');p=ps[index]
                p.parent.mkdir();s.write(p,{'synthetic':True})
                with self.assertRaisesRegex(ValueError,'already claimed'):s.consume(ROOT,d,self.a,'offline_fixture')
                self.assertEqual(len(list(p.parent.iterdir())),1)

    def test_partial_claim_not_rolled_back(self):
        original=s.write;count=0
        def interrupted(path,value):
            nonlocal count
            count+=1
            if count==2:raise OSError('synthetic')
            original(path,value)
        with patch.object(s,'write',side_effect=interrupted),self.assertRaises(OSError):s.consume(ROOT,self.d,self.a,'offline_fixture')
        with self.assertRaisesRegex(ValueError,'already claimed'):s.consume(ROOT,self.d,self.a,'offline_fixture')

    def test_claim_and_frozen_tamper_stop_before_request(self):
        q=self.session();q.pins['scripts/broad_envelope_s94.py']='0'*64
        with self.assertRaisesRegex(ValueError,'Frozen'):q.step(s.base.fixture_for(q.core))
        self.assertEqual(q.core.new_attempts,0)
        with self.assertRaisesRegex(ValueError,'Interrupted'):q.step(s.old.Fixture())

    def test_claim_tamper_refused(self):
        q=self.session();p=s.claim_paths(ROOT,self.d,self.a,'offline_fixture')[0]
        p.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'Claim'):q.step(s.base.fixture_for(q.core))
        self.assertEqual(q.core.new_attempts,0)

    def test_full_first_window_raw_replay_and_no_successor(self):
        q=self.session()
        while q.step(s.base.fixture_for(q.core)) is not None:pass
        r=self.replay();self.assertTrue(r['report_verified']);self.assertIsNone(r['incomplete_tail'])
        self.assertEqual(q.core.sent,self.f['plan']['windows'][0]['job_ids'])
        self.assertEqual(r['report']['new_settled_attempts'],60);self.assertEqual(r['report']['cumulative_reserved_attempts'],1886)
        self.assertEqual(r['report']['terminal'],'declared_window_complete')
        self.assertEqual(r['report']['live_calls'],0);self.assertTrue(all(p['score'] is None for p in r['report']['pairs']))
        self.assertIsNone(q.step(s.old.Fixture()));self.assertEqual(s.sha(r),s.sha(self.replay()))
        q.core.preserved();s.old.prior.read_setting.assert_not_called();s.old.prior.tls.assert_not_called()

    def test_dynamic_invalid_dependency_skipped_not_refilled(self):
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
        skipped=[k for k,v in q.core.outcomes.items() if k not in self.source.outcomes and v['status']=='skipped']
        self.assertTrue(skipped);self.assertLess(q.core.new_attempts,60)
        self.assertTrue(set(q.core.sent)<=set(q.core.allowed));self.assertTrue(self.replay()['report_verified'])

    def test_time_boundary_and_inflight_overrun(self):
        q=self.session();q.step(s.base.fixture_for(q.core),elapsed=3599)
        q.step(s.old.Fixture(),elapsed=3601)
        self.assertEqual(q.core.new_attempts,1);self.assertTrue(self.replay()['report_verified'])
        self.assertEqual(q.core.terminal,'one_hour_between_request_boundary')

    def test_wall_clock_boundary_and_expiry(self):
        q=self.session();at=(s.old.stamp(self.at)+timedelta(hours=1)).isoformat().replace('+00:00','Z')
        q.step(s.old.Fixture(),at=at,elapsed=1)
        self.assertEqual(q.core.new_attempts,0);self.assertTrue(self.replay()['report_verified'])

    def test_expiry_before_new_request(self):
        q=self.session();q.step(s.old.Fixture(),at=self.a['expires_at'])
        self.assertEqual(q.core.new_attempts,0);self.assertTrue(self.replay()['report_verified'])

    def test_threshold_stop_and_final_request_overrun(self):
        q=self.session();q.core.known=30*s.old.engine.TICKS-1;q.core.monitored=q.core.known+q.core.reserve
        q.step(s.base.fixture_for(q.core));self.assertGreater(q.core.monitored,35*s.old.engine.TICKS)
        self.assertEqual(q.core.terminal,'cumulative_monitoring_stop');self.assertIsNone(q.step(s.old.Fixture()))

    def test_threshold_prevents_first_reservation(self):
        q=self.session();q.core.monitored=35*s.old.engine.TICKS;q.step(s.old.Fixture())
        self.assertEqual(q.core.new_attempts,0)

    def test_unknown_delivery_preserved_reserve_no_retry(self):
        q=self.session();q.step(s.old.Fixture(fault='response_timeout'))
        self.assertEqual(q.core.reserve,6*s.old.engine.TICKS);self.assertIsNone(q.step(s.old.Fixture()))
        self.assertTrue(self.replay()['report_verified']);self.assertEqual(q.core.unknown,1)

    def test_usage_input_and_model_fail_closed(self):
        for fault in ('missing_usage','input_guard','identity'):
            with self.subTest(fault=fault),tempfile.TemporaryDirectory(prefix='s94-fault-',dir='/private/tmp') as td:
                q=s.Session(ROOT,Path(td)/'j',mode='offline_fixture',approval=self.a,source=self.source)
                raw=json.loads(s.base.fixture_for(q.core).body)
                if fault=='missing_usage':raw.pop('usage')
                elif fault=='input_guard':raw['usage'].update(total_input_tokens=16001,total_tokens=16401)
                else:raw['model']='different'
                q.step(s.old.Fixture(s.old.guard._json_bytes(raw)));self.assertIsNotNone(q.core.terminal)
                self.assertIsNone(q.step(s.old.Fixture()))

    def test_http_funding_permission_and_rate_stops(self):
        for status in (401,402,403,429):
            with self.subTest(status=status),tempfile.TemporaryDirectory(prefix='s94-http-',dir='/private/tmp') as td:
                q=s.Session(ROOT,Path(td)/'j',mode='offline_fixture',approval=self.a,source=self.source)
                q.step(s.old.Fixture(b'{"error":"synthetic"}',status=status))
                self.assertEqual(q.core.terminal,'authentication_funding_permission_or_rate_limit')

    def test_validation_rejection_not_clinical_zero(self):
        q=self.session();raw=json.loads(s.base.fixture_for(q.core).body);raw['steps'][0]['content'][0]['text']='not JSON'
        q.step(s.old.Fixture(s.old.guard._json_bytes(raw)));o=q.core.outcomes[q.core.sent[0]]
        self.assertEqual(o['status'],'rejected');self.assertIsNone(o['numeric_score'])
        self.assertIsNone(q.core.terminal);self.assertEqual(q.core.unknown,0)

    def test_early_predecessor_blocks_next_window(self):
        q=self.session();q.step(s.old.Fixture(),elapsed=3600);v=self.replay()
        entry=s.chain_entry(ROOT,self.d,v)
        with patch.object(s,'initial_seed',return_value=self.source),self.assertRaisesRegex(ValueError,'Early/incomplete'):
            s.seed_chain(ROOT,[entry],'offline_fixture',self.f)

    def test_all_five_interruption_points_honest_replay(self):
        for phase in launch.PHASES:
            with self.subTest(phase=phase),tempfile.TemporaryDirectory(prefix='s94-interrupt-',dir='/private/tmp') as td:
                d=Path(td)/'j';q=s.Session(ROOT,d,mode='offline_fixture',approval=self.a,source=self.source)
                def interrupt(name):
                    if name==phase:raise KeyboardInterrupt()
                with self.assertRaises(KeyboardInterrupt):q.step(s.base.fixture_for(q.core),checkpoint=interrupt)
                with self.assertRaisesRegex(ValueError,'Interrupted'):q.step(s.old.Fixture())
                r,_=s._replay_one(ROOT,d,self.source,[],self.f)
                self.assertFalse(r['report_verified']);self.assertTrue(r['journal_open_or_incomplete'])
                if phase in launch.PHASES[:3]:
                    # Handled BaseException may durably record an unknown result;
                    # SIGKILL (separate launcher rehearsal) leaves a pending tail.
                    reserved=Decimal(r['additional_pending_reserve_usd'])+Decimal(r['report']['unknown_charge_reserves_usd'])-5
                    self.assertEqual(reserved,1)
                elif phase=='after_capture':self.assertEqual(r['incomplete_tail'],'capture_replayed_without_settlement')
                else:self.assertIsNone(r['incomplete_tail'])
                entry=s.chain_entry(ROOT,d,r)
                with patch.object(s,'initial_seed',return_value=self.source),self.assertRaisesRegex(ValueError,'Early/incomplete'):
                    s.seed_chain(ROOT,[entry],'offline_fixture',self.f)

    def test_payload_tampering_refused(self):
        q=self.session();q.step(s.base.fixture_for(q.core));p=self.d/'events/0001/payload.json'
        p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'Payload'):self.replay()

    def test_settlement_tampering_refused(self):
        q=self.session();q.step(s.base.fixture_for(q.core));p=self.d/'events/0001/result.json';v=s.read(p)
        v['known_ticks']+=1;p.write_bytes(s.old.guard._json_bytes(v))
        with self.assertRaisesRegex(ValueError,'Settlement'):self.replay()

    def test_future_pulses_label_actual_mode(self):
        q=self.session();self.assertTrue(s.read(self.d/'lifecycle/000001.json')['simulation_only'])
        # Observer-only fixture: no live writer, credential, consent or request.
        pulse=s.Pulse(self.d.parent/'observer-label-only',q.core,'live');pulse.emit('label_test')
        self.assertFalse(s.read(pulse.directory/'000001.json')['simulation_only'])

    def test_status_is_observation_not_final_or_liveness(self):
        q=self.session();q.step(s.base.fixture_for(q.core));v=s.status(ROOT,self.d)
        self.assertEqual(v['settlement_records'],1);self.assertFalse(v['final_verification'])
        self.assertEqual(v['process_liveness'],'not_proven_by_saved_metadata')
        last=sorted((self.d/'lifecycle').iterdir())[-1];last.write_bytes(b'{')
        self.assertTrue(s.status(ROOT,self.d)['metadata_write_in_progress_possible'])

    def test_live_launcher_without_authority_never_spawns(self):
        with patch.object(launch.subprocess,'Popen') as p,self.assertRaises(ValueError):launch.supervise(ROOT,self.d,mode='live')
        p.assert_not_called()

    def test_offline_launcher_rejects_paid_path_and_tenth_window(self):
        for kw in ({'approval_path':Path('unused'),'number':1},{'number':10}):
            with patch.object(launch.subprocess,'Popen') as p,self.assertRaises(ValueError):launch.supervise(ROOT,self.d,mode='offline_fixture',**kw)
            p.assert_not_called()

    def test_missing_readiness_and_malformed_chain_refused(self):
        with patch.object(s,'READY','data/audit/nonexistent-s94.json'),self.assertRaises(FileNotFoundError):s.require_readiness(ROOT,self.f)
        with self.assertRaises(ValueError):s.seed_chain(ROOT,[{}]*9,'offline_fixture',self.f)
        with patch.object(s,'initial_seed',return_value=self.source),self.assertRaises(ValueError):s.seed_chain(ROOT,[{}],'offline_fixture',self.f)

    def test_wrong_readiness_metadata_refused_before_replay(self):
        evidence={'version':s.VERSION,'protocol_sha256':s.sha(self.f),'windows':[{}]*9,
            'simulation_only':False,'live_calls':0,'paid_authority':False,'total_simulated_requests':522}
        with patch.object(s,'read',return_value=evidence),patch.object(s,'initial_seed') as seed,self.assertRaises(ValueError):
            s.require_readiness(ROOT,self.f)
        seed.assert_not_called()


if __name__=='__main__':unittest.main()
