"""Isolated saved-input copies, in-process mock transport; no paid permissions."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import forward_mock as f, capture_import as c, runner
from scripts import partner_beta_forward_mock as cli
from tests import test_partner_beta_import as import_fixtures


class ForwardMockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import_fixtures.CaptureImportTests.setUpClass.__func__(cls)
        for name in (*f.CODE, *f.CACHED):
            dest = Path(cls.bank.name) / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(runner.ROOT / name, dest)
        shutil.copytree(runner.ROOT / c.OVERLAY, Path(cls.bank.name) / c.OVERLAY)

    def setUp(self):
        import_fixtures.CaptureImportTests.setUp(self)
        self.directory = self.root / 'forward'
        self.ledger_before = c.accounting(self.root)

    def tearDown(self):
        import_fixtures.CaptureImportTests.tearDown(self)
        self.assertEqual(c.accounting(self.root), self.ledger_before)

    tree = import_fixtures.CaptureImportTests.tree
    change = import_fixtures.CaptureImportTests.change

    def init(self, fault=None, index=0):
        rows = f.source(self.root)[3]
        return f.initialize(self.directory, root=self.root, faults={rows[index]['id']: fault} if fault else {})

    def run_mock(self, **kwargs):
        return f.run(self.directory, root=self.root, **kwargs)

    def result(self):
        return f.report(self.directory, root=self.root)

    def test_full_five_jobs_mock_only_preserves_real_history_and_ledger(self):
        before = {p: self.tree(p) for p in (c.REFERENCE, c.OVERLAY, c.CAPTURE)}
        manifest = self.init()
        out = self.run_mock()
        self.assertEqual(out['status'], 'complete_mock_traversal')
        self.assertEqual(out['visited_jobs'], 5)
        report = self.result()
        self.assertEqual(report['mock_outcomes'], {'accepted': 5})
        self.assertIsNone(report['measured_model_scores'])
        self.assertIsNone(report['actual_conversation_scores'])
        self.assertEqual(report['actual_judgments'], 0)
        self.assertEqual(report['actual_imported_initial_answers'], 1)
        self.assertEqual(report['real_reference_missing_score_points_unchanged'], 136)
        self.assertEqual(len(report['fixture_arithmetic_only']), 2)
        self.assertTrue(all(x['conversation']['eligible'] for x in report['fixture_arithmetic_only']))
        entries = f.Ledger(self.directory / 'simulation-budget.sqlite').snapshot()['requests']
        self.assertEqual({x['id'] for x in entries}, {f.identity(row) for row in manifest['rows']})
        self.assertNotIn(c.REQUEST, {x['id'] for x in entries})
        self.assertEqual(before, {p: self.tree(p) for p in before})

    def test_explicit_bounded_continuation_visits_only_unattempted(self):
        self.init()
        first = self.run_mock(max_jobs=2)
        self.assertEqual(first['status'], 'job_limit')
        journal = self.tree('forward/jobs')
        second = self.run_mock(max_jobs=3)
        self.assertEqual(second['visited_jobs'], 3)
        self.assertEqual(second['status'], 'complete_mock_traversal')
        for path, value in journal.items(): self.assertEqual(runner.digest(self.root / path), value)
        again = self.run_mock()
        self.assertEqual(again['visited_jobs'], 0)

    def test_timeout_and_interrupt_are_terminal_no_retry(self):
        for fault in ('timeout', 'interrupt'):
            self.directory = self.root / fault
            self.init(fault, index=1)
            out = self.run_mock()
            self.assertEqual(out['status'], 'reconciliation_required_no_retry')
            entries = f.Ledger(self.directory / 'simulation-budget.sqlite').snapshot()
            self.assertEqual(len(entries['requests']), 2)
            again = self.run_mock()
            self.assertEqual(again['visited_jobs'], 0)
            self.assertEqual(entries, f.Ledger(self.directory / 'simulation-budget.sqlite').snapshot())
            self.assertEqual(self.result()['mock_outcomes'], {'accepted': 1, 'unknown': 1})

    def test_rejected_candidate_update_skips_two_dependent_judgments(self):
        self.init('malformed', index=2)
        self.run_mock()
        report = self.result()
        self.assertEqual(report['mock_outcomes'], {'accepted': 2, 'rejected': 1, 'skipped': 2})
        self.assertEqual(len(f.Ledger(self.directory / 'simulation-budget.sqlite').snapshot()['requests']), 3)
        self.assertTrue(all(x['conversation']['score'] is None for x in report['fixture_arithmetic_only']))

    def test_rejected_initial_judge_does_not_block_independent_update(self):
        self.init('malformed', index=0)
        self.run_mock()
        report = self.result()
        self.assertEqual(report['mock_outcomes'], {'accepted': 4, 'rejected': 1})
        self.assertEqual(sum(x['conversation']['eligible'] for x in report['fixture_arithmetic_only']), 1)

    def test_mock_rate_limit_stops_no_fallback(self):
        self.init('rate_limit')
        self.assertEqual(self.run_mock()['status'], 'mock_provider_stop_no_retry')
        self.assertEqual(self.run_mock()['visited_jobs'], 0)
        self.assertEqual(self.result()['mock_outcomes'], {'rejected': 1})

    def test_partial_job_before_transport_prevents_duplicate(self):
        self.init()
        job = self.directory / 'jobs/0001'
        job.mkdir()
        runner.write(job / 'request.json', {'partial_fixture': True})
        out = self.run_mock()
        self.assertEqual(out['visited_jobs'], 0)
        self.assertEqual(out['status'], 'reconciliation_required_no_retry')
        self.assertEqual(f.Ledger(self.directory / 'simulation-budget.sqlite').snapshot()['requests'], [])

    def test_interruption_after_capture_before_outcome_retains_attempt(self):
        self.init()
        write = runner.write
        def interrupt(path, value):
            if path.name == 'outcome.json': raise KeyboardInterrupt()
            return write(path, value)
        with patch.object(runner, 'write', side_effect=interrupt): out = self.run_mock()
        self.assertEqual(out['status'], 'interrupted_or_invalid_mock_journal')
        before = f.Ledger(self.directory / 'simulation-budget.sqlite').snapshot()
        self.assertEqual(len(before['requests']), 1)
        report = self.result()
        self.assertEqual(report['mock_reserved_request_identities'], 1)
        self.assertEqual(report['mock_attempts_without_committed_outcome'], 1)
        self.assertIsNone(report['measured_model_scores'])
        self.assertEqual(self.run_mock()['status'], 'interrupted_mock_invocation_no_resume')
        self.assertEqual(f.Ledger(self.directory / 'simulation-budget.sqlite').snapshot(), before)

    def test_unclean_invocation_does_not_resume_even_without_job(self):
        self.init()
        folder = self.directory / 'invocations/0001'
        folder.mkdir()
        runner.write(folder / 'intent.json', {'partial': True})
        self.assertEqual(self.run_mock()['status'], 'unclean_mock_invocation_no_resume')
        self.assertEqual(f.Ledger(self.directory / 'simulation-budget.sqlite').snapshot()['requests'], [])

    def test_payload_and_raw_tamper_detected_before_reuse(self):
        self.init()
        self.run_mock(max_jobs=1)
        for name in ('request.json', 'transport/raw.bin', 'transport/capture.json', 'outcome.json'):
            path = self.directory / 'jobs/0001' / name
            old = path.read_bytes()
            if name.endswith('raw.bin'): path.write_bytes(old + b' ')
            else:
                val = json.loads(old)
                if name == 'request.json': val['context']['payload']['model'] = 'altered'
                elif name.endswith('capture.json'): val['request_id'] = c.REQUEST
                else: val['result'] = {'wrong': 'result'}
                path.write_text(json.dumps(val))
            with self.assertRaises(ValueError): f.replay(self.directory, root=self.root)
            path.write_bytes(old)

    def test_manifest_or_source_changes_block(self):
        self.init()
        self.change(str((self.directory / 'manifest.json').relative_to(self.root)), lambda x: x.update(paid_dispatch_enabled=True))
        with self.assertRaises(ValueError): self.run_mock()

    def test_import_or_forward_source_change_blocks_existing_rehearsal(self):
        self.init()
        for name in (c.OVERLAY + '/candidate-history.json', f.CODE[0]):
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(original + b' ')
            with self.assertRaises(ValueError): self.run_mock()
            path.write_bytes(original)

    def test_no_fresh_run_replacement_or_scope_expansion(self):
        self.init()
        with self.assertRaises(ValueError): self.init()
        for value in (0, 6, True):
            with self.assertRaises(ValueError): self.run_mock(max_jobs=value)
        with self.assertRaises(ValueError): self.run_mock(max_seconds=61)
        with self.assertRaises(ValueError): f.identity(f.source(self.root)[0]['rows'][0])

    def test_simulation_budget_cannot_be_replaced_with_actual_ledger(self):
        self.init()
        shutil.copyfile(self.root / 'work/partner-beta-v1/budget.sqlite', self.directory / 'simulation-budget.sqlite')
        with self.assertRaisesRegex(ValueError, 'real ledger'): self.run_mock()

    def test_unknown_out_of_scope_or_noncontiguous_job_is_rejected(self):
        self.init()
        (self.directory / 'jobs/0006').mkdir()
        with self.assertRaisesRegex(ValueError, 'scope'): self.run_mock()
        (self.directory / 'jobs/0006').rmdir()
        (self.directory / 'jobs/0002').mkdir()
        with self.assertRaisesRegex(ValueError, 'Non-contiguous'): self.run_mock()

    def test_mock_hidden_reasoning_not_forwarded(self):
        self.init()
        self.run_mock()
        for ix in (4, 5):
            saved = runner.read(self.directory / f'jobs/{ix:04d}/request.json')
            text = runner.encoded(saved)
            self.assertNotIn('DO_NOT_FORWARD_FIXTURE_THINKING', text)
            self.assertIn('Offline HTTP fixture', text)

    def test_deadline_stops_between_mock_requests(self):
        self.init()
        ticks = iter([0, 61])
        result = self.run_mock(clock=lambda: next(ticks))
        self.assertEqual(result['status'], 'time_limit')
        self.assertEqual(result['visited_jobs'], 0)

    def test_real_plan_has_exact_three_hashes_and_two_unfilled_future_entries(self):
        plan = f.plan(self.root)
        self.assertEqual(plan['real_prepared_payloads'], 3)
        self.assertEqual(plan['future_live_payloads_missing'], 2)
        self.assertIsNone(plan['five_job_all_in_estimate_usd'])
        for i, item in enumerate(plan['jobs'], 1):
            self.assertFalse(item['paid_authorized'])
            self.assertFalse(item['admitted_quote'])
            self.assertIsNone(item['reservation_usd'])
            if i <= 3:
                ctx = c.context_for(i, self.root)['context']
                self.assertEqual(item['live_payload_sha256'], c.sha(ctx['payload']))
                self.assertEqual(item['data_classification']['heuristic_flags'], [])
                self.assertEqual(item['data_classification']['contains_reference_labels'], i != 3)
                self.assertIsNone(item['conditional_cost']['all_in_cost_usd'])
            else:
                self.assertIsNone(item['live_payload_sha256'])
                self.assertIsNone(item['conditional_cost'])
                self.assertIsNone(item['data_classification'])

    def test_cached_rate_arithmetic_and_unverified_components(self):
        jobs = f.plan(self.root)['jobs']
        expected = [('0.909312', '1.032192'), ('0.678644', '3.116583'), ('0.169661', '0.779146')]
        for item, pair in zip(jobs, expected):
            cost = item['conditional_cost']
            self.assertEqual((cost['requested_limit_if_combined_thinking_output_usd'], cost['expanded_envelope_scenario_usd']), pair)
            self.assertIsNone(cost['actual_input_tokens'])
            self.assertIsNone(cost['taxes_fees_rounding_usd'])
            self.assertIsNone(cost['planning_uncertainty_reserve_usd'])
            self.assertFalse(cost['verified_enforced_maximum'])

    def test_mock_update_cannot_fill_missing_live_payloads_or_cost(self):
        before = f.plan(self.root)
        self.init()
        self.run_mock()
        self.assertEqual(before, f.plan(self.root))
        self.assertIsNone(before['jobs'][3]['live_payload_sha256'])

    def test_classification_flags_do_not_claim_full_privacy_proof(self):
        ctx = {'payload': {'text': 'fixture@example.invalid /Users/fixture 123-45-6789'}}
        result = f.classification(ctx, candidate=True)
        self.assertEqual(set(result['heuristic_flags']), {'email', 'local_home_path', 'ssn_like'})
        self.assertTrue(result['automated_scan_is_not_privacy_proof'])
        self.assertFalse(result['egress_authorized'])

    def test_cli_has_no_paid_credential_or_send_mode(self):
        for args in (['send'], ['start-live'], ['rehearse', '--credential', 'fake'], ['rehearse', '--live']):
            with patch('sys.argv', ['partner_beta_forward_mock', *args]), patch('sys.stderr', io.StringIO()), redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit): cli.main()


if __name__ == '__main__': unittest.main()
