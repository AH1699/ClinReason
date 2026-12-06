"""Bounded CLI/controller tests: isolated ledgers, deterministic HTTP, no network."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

from benchmark.partner_beta import budget,controller,live,mock_http,proofs,runner
from scripts import partner_beta as cli
from tests import test_partner_beta_live as fixtures


class ProofTests(unittest.TestCase):
    def setUp(self):
        self.payload={'model':'MiniMax-M3','messages':[{'role':'user','content':'fixture'}],'max_completion_tokens':32768}
        self.ctx={'provider':'minimax','model':'MiniMax-M3','payload':self.payload}
        self.profile=fixtures.profile_for(self.payload)

    def exact(self):return {'version':'partner-beta-proof-bundle-v1','exact_payload_profiles':{budget.sha(self.payload):self.profile}}

    def global_bundle(self):
        p=deepcopy(self.profile);p['input_envelope']['payload_sha256']=None
        p['global_binding_review']={'review_status':'verified_complete','scope':'all_permitted_plaintext_requests_including_overhead',
                                   'proof_sha256':'a'*64,'max_request_bytes':65536}
        return {'version':'partner-beta-proof-bundle-v1','global_envelopes':[p]}

    def test_exact_proof_only_matches_exact_payload(self):
        self.assertEqual(proofs.select(self.exact(),self.ctx),self.profile)
        ctx=deepcopy(self.ctx);ctx['payload']['messages'][0]['content']='different'
        with self.assertRaises(ValueError):proofs.select(self.exact(),ctx)

    def test_audited_global_proof_binds_without_changing_evidence(self):
        bundle=self.global_bundle();old=deepcopy(bundle);p=proofs.select(bundle,self.ctx)
        self.assertEqual(bundle,old);self.assertEqual(p['input_envelope']['payload_sha256'],budget.sha(self.payload))
        self.assertEqual(p['input_envelope']['proof_sha256'],self.profile['input_envelope']['proof_sha256'])

    def test_exact_count_evidence_cannot_be_retargeted(self):
        for method in ('provider_verified_total_token_count','audited_tokenizer_plus_documented_overhead'):
            b=self.global_bundle();b['global_envelopes'][0]['input_envelope']['method']=method
            with self.assertRaisesRegex(ValueError,'cannot be retargeted'):proofs.select(b,self.ctx)

    def test_global_bound_previously_bound_or_unreviewed_refused(self):
        b=self.global_bundle();b['global_envelopes'][0]['input_envelope']['payload_sha256']=budget.sha(self.payload)
        with self.assertRaises(ValueError):proofs.select(b,self.ctx)
        b=self.global_bundle();b['global_envelopes'][0]['global_binding_review']['review_status']='pending'
        with self.assertRaises(ValueError):proofs.select(b,self.ctx)

    def test_extra_media_tools_and_unknown_features_refused(self):
        for extra in ({'tools':[{}]},{'previous_interaction_id':'x'},{'new_billing_feature':True}):
            with self.assertRaises(ValueError):proofs.select(self.global_bundle(),{**self.ctx,'payload':{**self.payload,**extra}})
        payload=deepcopy(self.payload);payload['messages'][0]['content']=[{'type':'image'}]
        with self.assertRaises(ValueError):proofs.select(self.global_bundle(),{**self.ctx,'payload':payload})

    def test_ambiguous_or_fixture_global_proofs_refused(self):
        b=self.global_bundle();b['global_envelopes']*=2
        with self.assertRaises(ValueError):proofs.select(b,self.ctx)
        b=self.global_bundle();b['global_envelopes'][0]['fixture_only']=True
        with self.assertRaisesRegex(ValueError,'Fixture evidence'):proofs.select(b,self.ctx)


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name).resolve();self.directory=self.path/'run'
        self.candidate={'provider':'minimax','model':'MiniMax-M3.1-Flash'}
        self.key=Mock(side_effect=AssertionError('No real credential lookup in fixtures'))

    def initialize(self,fault=None):
        faults={}
        if fault:faults[runner.schedule(runner.panel(),self.candidate['model'])[1][0]['id']]=fault
        return live.initialize(self.directory,self.candidate,simulation=True,mock_faults=faults)

    def run_window(self,jobs=6,**kwargs):
        return controller.run(self.directory,{},max_jobs=jobs,max_seconds=120,fixture=True,credential_supplier=self.key,**kwargs)

    def test_bounded_continuation_only_unattempted(self):
        self.initialize()
        with patch('http.client.HTTPSConnection') as socket:
            a=self.run_window(6);b=self.run_window(6)
        self.assertEqual(a['disposition'],'job_limit');self.assertEqual(b['new_simulated_requests'],6)
        self.assertEqual(a['new_paid_requests'],0);self.assertEqual(live.report(self.directory)['status']['recorded_jobs'],12)
        self.assertEqual(len(budget.Ledger(self.directory/'simulation-budget.sqlite').snapshot()['requests']),12)
        socket.assert_not_called();self.key.assert_not_called()

    def test_no_unbounded_or_wrong_mode_execution(self):
        self.initialize()
        for value in (0,409,True):
            with self.assertRaises(ValueError):self.run_window(value)
        with self.assertRaises(ValueError):controller.run(self.directory,{},max_jobs=1,max_seconds=120,fixture=False)

    def test_dry_fixture_never_reserves_or_sends(self):
        self.initialize()
        with patch('benchmark.partner_beta.mock_http.factory') as factory:out=self.run_window(dry_run=True)
        factory.assert_not_called();self.key.assert_not_called()
        self.assertEqual(out['disposition'],'dry_prepared_no_dispatch');self.assertEqual(out['new_reservations'],0)

    def test_interruption_and_reinvoke_never_resend(self):
        self.initialize('interrupt');a=self.run_window();before=budget.Ledger(self.directory/'simulation-budget.sqlite').snapshot()
        b=self.run_window();after=budget.Ledger(self.directory/'simulation-budget.sqlite').snapshot()
        self.assertEqual(a['disposition'],'interrupted');self.assertEqual(b['disposition'],'reconciliation_required')
        self.assertEqual(before,after);self.assertEqual(b['new_simulated_requests'],0)
        self.assertEqual(before['requests'][0]['state'],'unknown')

    def test_timeout_and_rate_limit_stop_without_fallback(self):
        for fault,status in [('timeout','stopped_unknown_delivery_or_charge'),('rate_limit','stopped_provider_access_or_rate_limit')]:
            with self.subTest(fault=fault):
                self.directory=self.path/fault;self.initialize(fault);a=self.run_window();b=self.run_window()
                self.assertEqual(a['disposition'],status);self.assertEqual(a['new_simulated_requests'],1)
                self.assertEqual(b['new_simulated_requests'],0)

    def test_known_presend_budget_refusal_keeps_first_job_unconsumed(self):
        self.initialize();ledger=budget.Ledger(self.directory/'simulation-budget.sqlite')
        with ledger.transaction() as db:
            m=ledger.meta(db)['baseline'];m['ambiguous_liability_usd']='50'
            db.execute("UPDATE meta SET value=? WHERE key='baseline'",(budget.encoded(m),))
        a=self.run_window();self.assertEqual(a['disposition'],'blocked_not_sent');self.assertEqual(a['new_simulated_requests'],0)
        self.assertEqual(list((self.directory/'jobs').iterdir()),[])
        # Fixture-only authoritative reconciliation of the injected liability.
        with ledger.transaction() as db:
            m=ledger.meta(db)['baseline'];m['ambiguous_liability_usd']='0'
            db.execute("UPDATE meta SET value=? WHERE key='baseline'",(budget.encoded(m),))
        self.assertEqual(self.run_window(1)['new_simulated_requests'],1)

    def test_maximum_proven_release_unproven_retains_bound_but_valid_answer(self):
        self.initialize('release_unproven');out=self.run_window(2)
        state=budget.Ledger(self.directory/'simulation-budget.sqlite').snapshot()
        self.assertEqual(out['disposition'],'job_limit');self.assertEqual(out['new_simulated_requests'],2)
        self.assertGreater(float(out['full_open_bounds_usd']),0)
        self.assertEqual(runner.read(self.directory/'jobs/0000/outcome.json')['status'],'accepted')
        self.assertEqual(runner.read(self.directory/'jobs/0000/billing.json')['billing_status'],'full_maximum_retained')
        self.assertEqual(sum(r['state']=='unknown' for r in state['requests']),1)

    def test_unexpected_missing_usage_preserves_capture_and_stops(self):
        self.initialize('missing_usage');out=self.run_window()
        self.assertEqual(out['disposition'],'stopped_unknown_charge');self.assertEqual(out['new_simulated_requests'],1)
        self.assertEqual(runner.read(self.directory/'jobs/0000/outcome.json')['status'],'accepted')
        self.assertEqual(self.run_window()['new_simulated_requests'],0)

    def test_rejected_first_is_not_replayed_and_skips_are_not_refilled(self):
        self.initialize('malformed');out=self.run_window(6)
        self.assertEqual(out['new_simulated_requests'],1);self.assertEqual(out['visited_jobs'],6)
        self.assertEqual(out['outcomes'],{'rejected':1,'dependency_skipped':5})
        self.assertEqual(self.run_window(1)['new_simulated_requests'],1)

    def test_time_limit_between_requests(self):
        self.initialize();times=iter([0,121])
        out=self.run_window(clock=lambda:next(times))
        self.assertEqual(out['disposition'],'time_limit');self.assertEqual(out['new_simulated_requests'],0)

    def test_writer_lock_and_unclean_prior_invocation(self):
        self.initialize()
        with runner.writer_lock(self.directory):
            with self.assertRaisesRegex(ValueError,'writer'):self.run_window()
        p=self.directory/'invocations/0001';p.mkdir(parents=True)
        runner.write(p/'manifest.json',{'interrupted_before_terminal':True})
        self.assertEqual(self.run_window()['disposition'],'unclean_previous_invocation')

    def test_cli_fixture_command_and_report_labels(self):
        config=self.path/'candidate.json';config.write_text(json.dumps(self.candidate))
        argv=['partner_beta','rehearse-command','--directory',str(self.directory),'--candidate-config',str(config),
              '--max-jobs','6','--max-seconds','120']
        with patch('sys.argv',argv),patch('http.client.HTTPSConnection') as socket,redirect_stdout(io.StringIO()) as out:cli.main()
        value=json.loads(out.getvalue());self.assertTrue(value['simulation_only']);self.assertEqual(value['new_paid_requests'],0)
        socket.assert_not_called()
        with patch('sys.argv',['partner_beta','report','--directory',str(self.directory)]),redirect_stdout(io.StringIO()) as out:cli.main()
        self.assertTrue(json.loads(out.getvalue())['simulation_only'])
        report=runner.read(self.directory/'fixture-analysis.json');self.assertIsNone(report['measured_model_scores'])

    def test_missing_ledger_evidence_blocks_before_next_dispatch(self):
        self.initialize();self.run_window(1);ledger=budget.Ledger(self.directory/'simulation-budget.sqlite')
        with ledger.transaction() as db:db.execute('DELETE FROM requests')  # corruption fixture only
        with patch('benchmark.partner_beta.mock_http.factory') as factory:out=self.run_window(1)
        factory.assert_not_called();self.assertEqual(out['disposition'],'reconciliation_required')

    def test_status_is_saved_observation_not_process_liveness(self):
        self.initialize();self.run_window(1);value=controller.status(self.directory)
        self.assertTrue(value['closed']);self.assertEqual(value['recorded_progress_events'],1)
        self.assertEqual(value['process_liveness'],'not_inferred_from_saved_state')


class MissingProofTests(fixtures.AdmissionFixture):
    def setUp(self):
        super().setUp();self.directory=self.path/'run'
        live.initialize(self.directory,{'provider':'minimax','model':'MiniMax-M3'})
        self.current=live.prepare(self.directory);self.profile=fixtures.profile_for(self.current['context']['payload'])

    def run_bundle(self,bundle,**kwargs):
        return controller.run(self.directory,bundle,max_jobs=1,max_seconds=60,ledger_path=self.path/'ledger.sqlite',**kwargs)

    def test_missing_expired_mismatched_proof_precedes_key_and_reservation(self):
        for variant in ('missing','expired','mismatch'):
            p=deepcopy(self.profile)
            if variant=='expired':p['valid_until']='2020-01-01T00:00:00Z'
            if variant=='mismatch':p['model']='different'
            bundle={'version':'partner-beta-proof-bundle-v1','exact_payload_profiles':{} if variant=='missing' else {budget.sha(self.current['context']['payload']):p}}
            key=Mock()
            with patch('http.client.HTTPSConnection') as socket:out=self.run_bundle(bundle,credential_supplier=key)
            self.assertEqual(out['disposition'],'billing_proof_required');self.assertEqual(out['new_reservations'],0)
            key.assert_not_called();socket.assert_not_called()
        self.assertFalse(self.ledger.snapshot()['paid_admission']);self.assertEqual(list((self.directory/'jobs').iterdir()),[])

    def test_valid_dry_proof_does_not_admit_or_read_key(self):
        key=Mock();bundle={'version':'partner-beta-proof-bundle-v1','exact_payload_profiles':{budget.sha(self.current['context']['payload']):self.profile}}
        out=self.run_bundle(bundle,credential_supplier=key,dry_run=True)
        self.assertEqual(out['disposition'],'dry_prepared_no_dispatch');self.assertFalse(self.ledger.snapshot()['paid_admission']);key.assert_not_called()

    def test_unattempted_preflight_quote_can_be_renewed_without_replay(self):
        q=self.ledger.admit_quote('a',self.payload,fixtures.profile_for(self.payload),self.authority)
        p=fixtures.profile_for(self.payload);p['other_fees_usd_upper']='0.02'
        new=self.ledger.admit_quote('a',self.payload,p,self.authority)
        self.assertNotEqual(q,new);self.assertEqual(self.ledger.snapshot()['requests'],[])


if __name__=='__main__':unittest.main()
