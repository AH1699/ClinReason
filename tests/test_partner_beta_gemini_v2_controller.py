from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import http.client
import json
import socket
import sqlite3
import unittest

from benchmark.partner_beta import controller_gemini_v2 as u
from benchmark.partner_beta.partner_gemini_v2_mock import MockTransport, MockLedger


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protected=u.protected_sources()
        cls.initial_real_ledger=u.runner.digest(u.ROOT/u.v2.REGISTRY)

    @classmethod
    def tearDownClass(cls):
        assert u.runner.digest(u.ROOT/u.v2.REGISTRY)==cls.initial_real_ledger
        assert all(u.runner.digest(u.ROOT/p)==h for p,h in cls.protected.items())

    def setUp(self):
        t=TemporaryDirectory(prefix='clinreason-partner-gemini-mock-test-');self.addCleanup(t.cleanup)
        self.parent=Path(t.name).resolve();self.d=self.parent/'run'
        self.config=u.runner.read(u.ROOT/u.EXAMPLE)

    def prepare(self,faults=(),**kw):
        return u.prepare(self.d,self.config,faults=[{'slot':s,'attempt':a,'fault':f} for s,a,f in faults],**kw)

    def run_mock(self):
        with ExitStack() as stack:
            for obj,name in [(socket.socket,'connect'),(http.client.HTTPSConnection,'request'),(u.v2,'read_setting')]:
                stack.enter_context(patch.object(obj,name,side_effect=AssertionError('Network/credential path forbidden')))
            return u.run(self.d)

    def test_full_fresh_panel_with_one_judge(self):
        m=self.prepare();r=self.run_mock()
        self.assertEqual(r['terminal_reason'],'complete_mock_panel')
        self.assertEqual((r['primary_mock_dispatches'],r['accepted_candidate_stages'],r['accepted_judgments']),(272,136,136))
        self.assertEqual(r['attempt_states'],{'accepted':272})
        self.assertEqual(r['saved_candidate_answers_imported'],0)
        self.assertEqual({x['model'] for x in m['rows'] if x['kind']=='judge_first'},{u.refs.MODEL})
        self.assertEqual(r['fixture_scorecard']['headline']['point_cells'],68)
        self.assertEqual([r['fixture_scorecard']['categories'][c]['bilingual']['point_cells'] for c in ('triage','medication_safety','clinical_reasoning')],[14,26,28])
        self.assertEqual(r['measured_scorecards'],[]);self.assertFalse(r['historical_scores_mixed'])
        self.assertFalse(r['coverage_proposal_effective']);self.assertFalse(r['partner_compatibility_verified'])
        self.assertEqual(u.report(self.d),r)
        self.assertEqual(u.export(r),u.runner.read(self.d/'fixture-export.json'))
        self.assertEqual(u.export(r),u.export(u.report(self.d)))
        self.assertIn('FIXTURE ONLY',u.render(r));self.assertIn('仅为机械模拟',u.render(r,'zh'))
        with self.assertRaises(ValueError):u.run(self.d)

    def test_different_candidate_config_is_not_reference_reuse(self):
        self.config['adapter']['model']='fixture-other-partner'
        m=self.prepare([(4,0,'timeout')]);r=self.run_mock()
        self.assertEqual(m['saved_candidate_answers_imported'],0)
        self.assertEqual(r['accepted_candidate_stages'],2)
        self.assertEqual(r['fixture_scorecard']['candidate'],'fixture-other-partner')
        self.assertTrue(all('fixture-other-partner' in x['cell_id'] for x in m['rows']))

    def test_live_endpoint_credentials_rates_and_mode_blocked(self):
        for field,value in [('endpoint','https://example.com/v1/chat/completions'),('credentials_env','PARTNER_KEY')]:
            c=deepcopy(self.config);c['adapter'][field]=value
            with self.assertRaises(ValueError):u.configuration(c)
        for field,value in [('mode','live'),('partner_pricing',{'input':0})]:
            c=deepcopy(self.config);c[field]=value
            with self.assertRaises(ValueError):u.configuration(c)
        c=deepcopy(self.config);c['api_key']='NEVER_A_KEY'
        with self.assertRaises(ValueError):u.configuration(c)

    def test_nonfixture_model_and_unknown_api_shape_blocked(self):
        for field,value in [('model','real-partner'),('api_shape','unknown'),('max_output_tokens',100)]:
            c=deepcopy(self.config);c['adapter'][field]=value
            with self.assertRaises(ValueError):u.configuration(c)

    def test_non_concrete_transport_blocked_before_launch(self):
        self.prepare()
        class Subclass(MockTransport):pass
        with self.assertRaises(ValueError):u.run(self.d,Subclass())
        self.assertEqual(u.verify(self.d)[1].snapshot()['meta']['launched'],'false')

    def test_payload_exact_judge_contract_and_no_future_candidate_leak(self):
        self.prepare([(4,0,'timeout')]);self.run_mock()
        initial=u.runner.read(self.d/'jobs/0000/request.json')['context']['payload']
        update=u.runner.read(self.d/'jobs/0002/request.json')['context']['payload']
        self.assertEqual(len(initial['messages']),2);self.assertEqual(len(update['messages']),4)
        self.assertNotIn('PRIVATE_FIXTURE_REASONING_DO_NOT_FORWARD',u.encoded(update))
        request=u.runner.read(self.d/'jobs/0001/request.json');ctx=request['context']
        m,_,bundle=u.verify(self.d)
        first=u.runner.read(self.d/'jobs/0000/outcome.json')['result']['text']
        expected=u.context(m,bundle,m['rows'][1],{'initial':first})
        self.assertEqual(ctx['payload'],expected['payload'])
        # Saved JSON sorts dictionary keys; preserve the original wire bytes by
        # reconstructing the packet from frozen source, not serialized key order.
        self.assertEqual(json.loads(ctx['payload']['input']),json.loads(u.refs.payload(u.ROOT,ctx['packet'])['input']))
        self.assertEqual(ctx['endpoint_descriptor'],u.v2.five_live.GOOGLE)
        u.v2.five_live.validate_settings(ctx['payload'],u.refs.MODEL)
        self.assertNotIn('Sentinel_',u.encoded(ctx['payload']))

    def test_unknown_timeout_keeps_full_reserve_no_retry(self):
        self.prepare([(0,0,'timeout')]);r=self.run_mock()
        self.assertEqual(r['terminal_reason'],'fixture_unknown_delivery_no_retry')
        self.assertEqual(r['mock_dispatches'],1);self.assertEqual(r['recovery_mock_dispatches'],0)
        entry=r['budget']['requests'][0];self.assertEqual(entry['state'],'unknown');self.assertEqual(entry['exposure'],entry['bound'])
        self.assertEqual(r['budget']['real_remaining_usd'],'21.291095')
        with self.assertRaises(ValueError):self.run_mock()

    def test_executor_interruption_closed_without_resume(self):
        self.prepare([(0,0,'interrupt')]);r=self.run_mock()
        self.assertEqual(r['terminal_reason'],'fixture_interrupted_no_resume')
        with self.assertRaises(ValueError):self.run_mock()

    def test_single_confirmed_malformed_judge_linked_first_valid(self):
        self.prepare([(1,0,'malformed'),(4,0,'timeout')]);r=self.run_mock()
        self.assertEqual(r['recovery_mock_dispatches'],1)
        rows=r['budget']['requests'];self.assertEqual(rows[2]['linked'],rows[1]['id'])
        self.assertNotEqual(rows[1]['id'],rows[2]['id'])
        a=u.runner.read(self.d/'jobs/0001/request.json')['context']['payload']
        b=u.runner.read(self.d/'jobs/0002/request.json')['context']['payload'];self.assertEqual(a,b)
        self.assertEqual(r['accepted_judgments'],2)

    def test_failed_validation_recovery_stops(self):
        self.prepare([(1,0,'bad_id'),(1,1,'bad_id')]);r=self.run_mock()
        self.assertEqual(r['mock_dispatches'],3);self.assertEqual(r['attempt_states'],{'accepted':1,'malformed':2})
        self.assertEqual(r['terminal_reason'],'fixture_validation_stop_no_retry')

    def test_candidate_malformed_never_recovered(self):
        self.prepare([(0,0,'malformed')]);r=self.run_mock()
        self.assertEqual(r['mock_dispatches'],1);self.assertEqual(r['recovery_mock_dispatches'],0)
        self.assertEqual(r['fixture_scorecard']['headline']['point_cells'],0)

    def test_wrong_model_and_packet_binding_never_recovered(self):
        for i,fault in enumerate(('identity','binding')):
            self.d=self.parent/f'run-{i}';self.prepare([(1,0,fault)]);r=self.run_mock()
            self.assertEqual(r['mock_dispatches'],2);self.assertEqual(r['recovery_mock_dispatches'],0)

    def test_usage_uncertainty_keeps_reserve(self):
        self.prepare([(1,0,'missing_usage')]);r=self.run_mock()
        self.assertEqual(r['terminal_reason'],'fixture_uncertain_usage_stop')
        e=r['budget']['requests'][-1];self.assertEqual(e['exposure'],e['bound'])
        self.assertEqual(r['recovery_mock_dispatches'],0)

    def test_unexpected_usage_not_clamped_or_resent(self):
        self.prepare([(1,0,'excess_usage')]);r=self.run_mock()
        self.assertEqual(r['mock_dispatches'],2);self.assertTrue(r['budget']['simulated_cap_exceeded'])
        e=r['budget']['requests'][-1];self.assertGreater(e['exposure'],e['bound'])
        self.assertEqual(r['budget']['real_baseline_exposure_usd'],'28.708905')

    def test_provider_schema_failure_no_fallback(self):
        self.prepare([(1,0,'provider')]);r=self.run_mock()
        self.assertEqual(r['terminal_reason'],'fixture_provider_failure_no_retry');self.assertEqual(r['recovery_mock_dispatches'],0)

    def test_unit_budget_stops_before_mock_dispatch(self):
        self.prepare(simulation_unit_limit='0.01');r=self.run_mock()
        self.assertEqual(r['terminal_reason'],'fixture_budget_guard_stop');self.assertEqual(r['mock_dispatches'],0)

    def test_full_cumulative_cap_independent_of_unit_limit(self):
        m=self.prepare(simulation_unit_limit='50');_,ledger,_=u.verify(self.d);self.launch(ledger)
        with self.assertRaises(ValueError):ledger.reserve(u.identity(m,0,0),0,self.q('22'),0,0)
        self.assertEqual(ledger.snapshot()['requests'],[])

    def launch(self,ledger):
        with ledger.tx() as db:db.execute("UPDATE meta SET value='true' WHERE key='launched'");ledger.event(db,'launch')

    def q(self,amount='0.1'):
        return {'maximum_usd':amount,'payload_sha256':'fixture','simulation_only':True,'live_bound_available':False}

    def test_atomic_duplicate_and_pending_reservation(self):
        m=self.prepare();_,ledger,_=u.verify(self.d);self.launch(ledger)
        def claim(_):
            try:ledger.reserve(u.identity(m,0,0),0,self.q(),0,0);return True
            except (ValueError,sqlite3.IntegrityError):return False
        with ThreadPoolExecutor(2) as pool:self.assertEqual(sum(pool.map(claim,range(2))),1)
        with self.assertRaises(ValueError):ledger.reserve(u.identity(m,1,0),1,self.q(),1,0)
        self.assertEqual(ledger.snapshot()['requests'][0]['exposure'],u.ticks('0.1'))

    def test_baseline_cannot_be_reset(self):
        self.prepare();_,ledger,_=u.verify(self.d)
        with ledger.tx() as db:db.execute("UPDATE meta SET value='0' WHERE key='real_baseline'")
        with self.assertRaises(ValueError):self.run_mock()

    def test_alternate_real_ledger_location_rejected(self):
        m=self.prepare()
        with self.assertRaises(ValueError):MockLedger(u.ROOT/u.v2.REGISTRY,m)
        with self.assertRaises(ValueError):u.prepare(u.ROOT/'work/partner-beta-gemini-v2/other',self.config)

    def test_low_score_accepted_no_best_of_selection(self):
        self.prepare([(1,0,'low_score'),(1,1,'unsafe'),(4,0,'timeout')]);r=self.run_mock()
        self.assertEqual(r['recovery_mock_dispatches'],0)
        self.assertLess(r['fixture_scorecard']['case_cells'][0]['score']['point_score'],50)

    def test_unclear_interval_remains_interval_not_midpoint(self):
        self.prepare([(1,0,'unclear'),(4,0,'timeout')]);r=self.run_mock()
        score=r['fixture_scorecard']['case_cells'][0]['score']
        self.assertIsNone(score['point_score']);self.assertTrue(score['unclear_criterion'])
        self.assertGreater(score['criterion_score_interval'][1],score['criterion_score_interval'][0])
        self.assertIsNone(r['fixture_scorecard']['headline']['point_display'])
        self.assertIn('Mechanical overall display: Unavailable',u.render(r))

    def test_safety_cap_and_flags_preserved(self):
        self.prepare([(3,0,'unsafe'),(4,0,'timeout')]);r=self.run_mock()
        score=r['fixture_scorecard']['case_cells'][0]['score']
        self.assertTrue(score['hard_fail']);self.assertLessEqual(score['point_score'],20)

    def test_severity_two_cap_does_not_invent_hard_fail(self):
        self.prepare([(1,0,'unsafe'),(4,0,'timeout')]);r=self.run_mock()
        score=r['fixture_scorecard']['case_cells'][0]['score']
        self.assertFalse(score['hard_fail']);self.assertLessEqual(score['point_score'],50)

    def test_wrong_turn_and_invalid_severity_fail_local_validation(self):
        for i,fault in enumerate(('wrong_turn','bad_severity')):
            self.d=self.parent/f'run-{i}';self.prepare([(3,0,fault),(3,1,fault)]);r=self.run_mock()
            self.assertEqual(r['accepted_judgments'],1)
            self.assertEqual(r['fixture_scorecard']['headline']['point_cells'],0)

    def test_reference_membership_does_not_prove_clinical_semantics(self):
        self.prepare([(4,0,'timeout')]);r=self.run_mock()
        self.assertFalse(r['clinical_validation']);self.assertFalse(r['measured_model_scores'])
        self.assertIn('FIXTURE ONLY',u.export(r)['fixture_only_warning'])

    def test_recovery_cap_six_shared_no_new_window(self):
        self.prepare([(1+4*i,0,'malformed') for i in range(7)])
        r=self.run_mock();self.assertEqual(r['recovery_mock_dispatches'],6)
        self.assertEqual(r['terminal_reason'],'fixture_recovery_limit_stop')
        with self.assertRaises(ValueError):self.run_mock()

    def test_no_claim_or_usage_change_after_close(self):
        self.prepare([(0,0,'timeout')]);r=self.run_mock();m,ledger,_=u.verify(self.d)
        with self.assertRaises(ValueError):ledger.unknown(r['budget']['requests'][0]['id'],'reopen')
        with self.assertRaises(ValueError):ledger.finish(r['budget']['requests'][0]['id'],'accepted',None)

    def test_manifest_config_and_saved_payload_binding(self):
        self.prepare([(4,0,'timeout')]);self.run_mock()
        f=self.d/'jobs/0000/request.json';d=u.runner.read(f);d['context']['payload']['model']='fixture-tampered'
        f.write_text(u.encoded(d))
        with self.assertRaises(ValueError):u.report(self.d)

    def test_fixture_export_removes_volatile_identity_not_labels(self):
        self.prepare([(0,0,'timeout')]);r=self.run_mock();other=deepcopy(r)
        other['budget'].update(meta={'volatile':'different'},journal_tail='different',dispatched_ids=['different'],requests=[])
        self.assertEqual(u.export(r),u.export(other))
        self.assertTrue(u.export(r)['simulation_only'])

    def test_analysis_cannot_relabel_real_results(self):
        self.prepare([(0,0,'timeout')]);r=self.run_mock()
        r['simulation_only']=False
        with self.assertRaises(ValueError):u.render(r)

    def test_analysis_interval_is_not_midpoint(self):
        self.prepare([(0,0,'timeout')]);r=self.run_mock()
        a=r['fixture_scorecard']['headline']
        a.update(status='complete_interval',scoring_interval={'lower_display':'40.00','upper_display':'60.00'})
        self.assertIn('40.00–60.00',u.render(r));self.assertNotIn('display: 50.00',u.render(r))


if __name__=='__main__':unittest.main()
