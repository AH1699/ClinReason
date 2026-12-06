"""Copied saved fixtures only. No provider calls, credentials or real-ledger writes."""
from contextlib import redirect_stdout, ExitStack
import io
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from benchmark.partner_beta import capture_import as c, controller, live, runner, budget
from scripts import partner_beta as legacy_cli, partner_beta_import as cli
from tests.test_partner_beta_live import profile_for


class CaptureImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.bank.cleanup)
        root = Path(cls.bank.name)
        paths = set(runner.read(runner.ROOT / c.REFERENCE / 'manifest.json')['source_sha256'])
        paths.update(runner.read(runner.ROOT / 'data/audit/s99_reporting_verification_v1.json')['artifact_sha256'])
        paths.update(runner.read(runner.ROOT / c.CLOSEOUT)['artifact_sha256'])
        paths.update(c.PROJECTION_INPUTS)
        paths.update([c.CLOSEOUT, *c.CODE, 'data/audit/s99_reporting_verification_v1.json',
                      'data/audit/partner_beta_single_minimax_authority_v1.json',
                      'data/audit/partner_beta_single_minimax_estimate_v1.json',
                      'scripts/partner_beta_single_minimax.py', 'work/partner-beta-v1/budget.sqlite'])
        for p in (runner.ROOT / c.REFERENCE).rglob('*'):
            if p.is_file(): paths.add(str(p.relative_to(runner.ROOT)))
        for name in paths:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(runner.ROOT / name, target)
        (root / c.REFERENCE / 'jobs').mkdir(exist_ok=True)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / 'root'
        shutil.copytree(self.bank.name, self.root)
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.socket = stack.enter_context(patch('http.client.HTTPSConnection', side_effect=AssertionError('No network')))
        self.key = stack.enter_context(patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')))

    def tearDown(self):
        self.socket.assert_not_called()
        self.key.assert_not_called()

    def change(self, rel, mutate):
        path = self.root / rel
        value = runner.read(path)
        mutate(value)
        path.write_text(json.dumps(value))  # isolated tamper fixture

    def tree(self, rel):
        return {str(p.relative_to(self.root)): runner.digest(p)
                for p in (self.root / rel).rglob('*') if p.is_file()}

    def test_actual_capture_replay_exact_identity(self):
        manifest, _, row, ctx, value, ledger = c.verify_source(self.root)
        self.assertEqual(manifest['rows'][0], row)
        self.assertEqual(c.sha(ctx['payload']), c.PAYLOAD)
        self.assertEqual(list(value), ['text'])
        self.assertEqual(ledger['requests'][0]['id'], c.REQUEST)

    def test_import_preserves_sources_journal_capture_budget_and_events(self):
        before = {name: self.tree(name) for name in (c.REFERENCE, c.CAPTURE, 'data', 'config', 'benchmark')}
        ledger = c.accounting(self.root)
        out = c.import_once(self.root)
        self.assertEqual(out['status'], 'imported_without_dispatch')
        self.assertEqual(c.accounting(self.root), ledger)
        self.assertEqual(before, {name: self.tree(name) for name in before})
        self.assertEqual(out['receipt']['new_provider_requests'], 0)
        self.assertEqual(out['receipt']['commitment_retained_usd'], '5.000000')

    def test_duplicate_import_is_verified_read_only_noop(self):
        c.import_once(self.root)
        before = self.tree(c.OVERLAY)
        out = c.import_once(self.root)
        self.assertEqual(out['status'], 'already_imported_verified_no_write')
        self.assertEqual(self.tree(c.OVERLAY), before)

    def test_source_request_model_and_settings_tamper_rejected(self):
        path = c.CAPTURE + '/transport/request.json'
        original = (self.root / path).read_bytes()
        for field, value in [('model', 'wrong'), ('max_completion_tokens', 9), ('reasoning_effort', 'low')]:
            self.change(path, lambda x: x['payload'].update({field: value}))
            with self.assertRaises(ValueError): c.import_once(self.root)
            (self.root / path).write_bytes(original)
        self.assertFalse((self.root / c.OVERLAY).exists())

    def test_request_identity_tamper_rejected(self):
        self.change(c.CAPTURE + '/binding.json', lambda x: x.update(request_id='other'))
        with self.assertRaises(ValueError): c.import_once(self.root)

    def test_raw_response_and_visible_answer_tamper_rejected(self):
        for name in ('transport/raw.bin', 'visible-answer.json'):
            path = self.root / c.CAPTURE / name
            original = path.read_bytes()
            path.write_bytes(original + b' ')
            with self.assertRaises(ValueError): c.import_once(self.root)
            path.write_bytes(original)

    def test_closeout_anchor_cannot_be_rebound_to_altered_capture(self):
        self.change(c.CLOSEOUT, lambda x: x.update(physical_posts=0))
        with self.assertRaisesRegex(ValueError, 'anchor'): c.import_once(self.root)

    def test_manifest_case_and_frozen_code_changes_rejected(self):
        names = [c.REFERENCE + '/manifest.json', 'config/candidate_prompt_bilingual_v2.txt',
                 'benchmark/scoring_s36.py', 'config/scoring_s36_common_judge.txt']
        for name in names:
            path = self.root / name
            original = path.read_bytes()
            path.write_bytes(original + b' ')
            with self.assertRaises(ValueError): c.import_once(self.root)
            path.write_bytes(original)

    def test_provenance_authority_estimate_execution_source_tamper_rejected(self):
        for name in ('data/audit/partner_beta_single_minimax_authority_v1.json',
                     'data/audit/partner_beta_single_minimax_estimate_v1.json',
                     'scripts/partner_beta_single_minimax.py'):
            path = self.root / name
            old = path.read_bytes()
            path.write_bytes(old + b' ')
            with self.assertRaises(ValueError): c.import_once(self.root)
            path.write_bytes(old)

    def test_billing_settled_released_or_missing_row_is_not_importable(self):
        path = self.root / 'work/partner-beta-v1/budget.sqlite'
        original = path.read_bytes()
        for sql in ("UPDATE requests SET bound=1", "UPDATE requests SET state='settled',actual=1", 'DELETE FROM requests'):
            with sqlite3.connect(path) as db: db.execute(sql)
            with self.assertRaises(ValueError): c.import_once(self.root)
            path.write_bytes(original)

    def test_dispatch_event_tamper_rejected(self):
        with sqlite3.connect(self.root / 'work/partner-beta-v1/budget.sqlite') as db:
            db.execute("DELETE FROM events WHERE action='dispatch_intent'")
        with self.assertRaisesRegex(ValueError, 'event trail'): c.import_once(self.root)

    def test_partial_import_and_interrupt_never_resume_or_resend(self):
        actual_write = runner.write
        def interrupt(path, value):
            if path.name == 'receipt.json': raise KeyboardInterrupt()
            return actual_write(path, value)
        before = c.accounting(self.root)
        with patch.object(runner, 'write', side_effect=interrupt):
            with self.assertRaises(KeyboardInterrupt): c.import_once(self.root)
        for action in (c.import_once, c.verify_import, c.report):
            with self.assertRaisesRegex(ValueError, 'Partial'): action(self.root)
        self.assertEqual(c.accounting(self.root), before)
        self.assertEqual(list((self.root / c.REFERENCE / 'jobs').iterdir()), [])

    def test_partial_commit_marker_is_rejected(self):
        c.import_once(self.root)
        (self.root / c.OVERLAY / 'receipt.json').write_text('{')
        with self.assertRaises(ValueError): c.import_once(self.root)

    def test_imported_text_or_receipt_tamper_rejected(self):
        c.import_once(self.root)
        for name in ('candidate-history.json', 'receipt.json', 'intent.json'):
            path = self.root / c.OVERLAY / name
            old = path.read_bytes()
            self.change(str(path.relative_to(self.root)), lambda x: x.update(score=100))
            with self.assertRaises(ValueError): c.verify_import(self.root)
            path.write_bytes(old)

    def test_import_consumer_source_drift_rejected(self):
        c.import_once(self.root)
        path = self.root / c.CODE[0]
        path.write_bytes(path.read_bytes() + b' ')
        with self.assertRaises(ValueError): c.verify_import(self.root)

    def test_visible_only_history_and_dependency_checks(self):
        c.import_once(self.root)
        raw = runner.read(self.root / c.CAPTURE / 'transport/raw.bin')
        hidden = raw['choices'][0]['message'].get('reasoning_content')
        text = raw['choices'][0]['message']['content']
        def strings(value):
            if isinstance(value, str): return [value]
            if isinstance(value, dict): return [s for v in value.values() for s in strings(v)]
            if isinstance(value, list): return [s for v in value for s in strings(v)]
            return []
        for index in (1, 2, 3):
            ctx = c.context_for(index, self.root)
            self.assertTrue(any(text in s for s in strings(ctx)))
            if hidden: self.assertFalse(any(hidden in s for s in strings(ctx)))
            self.assertNotEqual(ctx['request_id'], c.REQUEST)
        for index in (0, 4, 5, 6, -1, True):
            with self.assertRaises(ValueError): c.context_for(index, self.root)

    def test_later_independent_reservation_does_not_invalidate_import(self):
        c.import_once(self.root)
        original = self.tree(c.OVERLAY)
        before = c.verify_import(self.root)[2]
        ledger = budget.Ledger(self.root / 'work/partner-beta-v1/budget.sqlite')
        payload = {'model': 'MiniMax-M3', 'messages': [{'role': 'user', 'content': 'isolated ledger fixture'}],
                   'max_completion_tokens': 32768}
        profile = profile_for(payload)
        authority = runner.read(self.root / 'data/audit/partner_beta_authority_v1.json')
        quote = ledger.admit_quote('isolated-unrelated', payload, profile, authority)
        ledger.reserve('isolated-unrelated', 'reference', budget.sha(payload), quote)
        after = c.verify_import(self.root)[2]
        self.assertEqual(after, before)
        self.assertEqual(self.tree(c.OVERLAY), original)
        self.assertEqual(c.context_for(3, self.root)['row']['stage'], 'update')
        report = c.report(self.root)
        self.assertNotEqual(report['current_ledger_sha256'], report['ledger_sha256_at_import'])
        self.assertEqual(report['current_budget']['request_count'], 2)
        self.assertLess(float(report['current_budget']['remaining_usd']), 45)
        consumed = next(r for r in ledger.snapshot()['requests'] if r['id'] == c.REQUEST)
        self.assertEqual(consumed['bound'], 5000000)
        self.assertIsNone(consumed['actual'])
        with self.assertRaisesRegex(ValueError, 'already reserved'):
            initial = live.prepare(self.root / c.REFERENCE, self.root)['context']['payload']
            ledger.admit_quote(c.REQUEST, initial, profile_for(initial), authority)

    def test_report_has_no_grades_and_exact_remaining_counts(self):
        c.import_once(self.root)
        report = c.report(self.root)
        self.assertEqual(report['remaining_requests'], {'total': 407, 'by_kind': {'candidate': 135, 'judge_first': 272}})
        self.assertEqual(report['next_conversation']['by_kind'], {'candidate': 1, 'judge_first': 4})
        self.assertEqual(report['qualified_score_points'], 0)
        self.assertEqual(report['missing_score_points'], 136)
        for card in report['scorecards']:
            self.assertTrue(all(x['score'] is None and not x['eligible'] for x in card['case_cells']))

    def test_legacy_default_step_cannot_read_key_or_resend_consumed_identity(self):
        current = live.prepare(self.root / c.REFERENCE, self.root)
        key = Mock(side_effect=AssertionError('No key'))
        before = c.accounting(self.root)
        result = live.step(self.root / c.REFERENCE, profile_for(current['context']['payload']), key, root=self.root)
        self.assertEqual(result['status'], 'blocked_not_sent')
        self.assertEqual(result['reason'], 'authority_or_admission_refused')
        key.assert_not_called()
        self.assertEqual(c.accounting(self.root), before)

    def test_legacy_continue_controller_blocks_before_profile_or_credential(self):
        c.import_once(self.root)
        key = Mock(side_effect=AssertionError('No key'))
        before = c.accounting(self.root)
        with patch.object(controller.proofs, 'select', side_effect=AssertionError('No admission')):
            result = controller.run(self.root / c.REFERENCE, {}, max_jobs=1, max_seconds=10,
                                    root=self.root, credential_supplier=key)
        self.assertEqual(result['disposition'], 'reconciliation_required')
        self.assertEqual(result['new_paid_requests'], 0)
        self.assertEqual(result['new_reservations'], 0)
        self.assertEqual(c.accounting(self.root), before)
        key.assert_not_called()

    def test_moving_original_manifest_cannot_evade_consumed_identity(self):
        copied = self.root / 'same-manifest-other-directory'
        shutil.copytree(self.root / c.REFERENCE, copied)
        key = Mock(side_effect=AssertionError('No key'))
        before = c.accounting(self.root)
        result = controller.run(copied, {}, max_jobs=1, max_seconds=10, root=self.root, credential_supplier=key)
        self.assertEqual(result['disposition'], 'reconciliation_required')
        self.assertEqual(result['new_paid_requests'], 0)
        self.assertEqual(c.accounting(self.root), before)
        key.assert_not_called()

    def test_legacy_start_cli_cannot_replace_original_directory(self):
        config = self.root / 'candidate.json'
        config.write_text(json.dumps({'provider': 'minimax', 'model': 'MiniMax-M3.1-Flash'}))
        profile = self.root / 'profile.json'
        profile.write_text('{}')
        argv = ['partner_beta', 'start-live', '--directory', str(self.root / c.REFERENCE),
                '--candidate-config', str(config), '--profile-bundle', str(profile), '--max-jobs', '1', '--max-seconds', '10']
        before = self.tree(c.REFERENCE)
        with patch('sys.argv', argv), self.assertRaisesRegex(ValueError, 'Fresh prospective run'):
            legacy_cli.main()
        self.assertEqual(self.tree(c.REFERENCE), before)

    def test_legacy_continue_cli_uses_same_no_resend_guard_on_isolated_ledger(self):
        profile = self.root / 'profile.json'
        profile.write_text('{}')
        actual_run = controller.run
        def isolated(directory, bundle, **kwargs):
            return actual_run(directory, bundle, root=self.root, **kwargs)
        argv = ['partner_beta', 'continue-live', '--directory', str(self.root / c.REFERENCE),
                '--profile-bundle', str(profile), '--max-jobs', '1', '--max-seconds', '10']
        before = c.accounting(self.root)
        with patch('sys.argv', argv), patch.object(controller, 'run', side_effect=isolated), redirect_stdout(io.StringIO()) as output:
            legacy_cli.main()
        self.assertEqual(json.loads(output.getvalue())['disposition'], 'reconciliation_required')
        self.assertEqual(c.accounting(self.root), before)

    def test_exclusive_writer_and_offline_cli_only(self):
        with runner.writer_lock(self.root / c.REFERENCE):
            with self.assertRaisesRegex(ValueError, 'writer'): c.import_once(self.root)
        c.import_once(self.root)
        with patch('sys.argv', ['partner_beta_import', 'status']), \
             patch.object(c, 'verify_import', return_value=c.verify_import(self.root)), redirect_stdout(io.StringIO()) as output:
            cli.main()
        self.assertEqual(json.loads(output.getvalue())['new_provider_requests'], 0)
        with patch('sys.argv', ['partner_beta_import', 'send']), redirect_stdout(io.StringIO()), patch('sys.stderr', io.StringIO()):
            with self.assertRaises(SystemExit): cli.main()


if __name__ == '__main__':
    unittest.main()
