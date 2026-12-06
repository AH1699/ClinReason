"""Five-unit guard tests with isolated copies and explicit in-process fixtures."""
from pathlib import Path
import shutil
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import five_live as u, capture_import as c, runner, mock_http
from tests import test_partner_beta_forward_mock as fixture_base


class FiveLiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture_base.ForwardMockTests.setUpClass.__func__(cls)
        for name in (*u.CODE, u.AUTHORITY, u.ESTIMATES):
            dst = Path(cls.bank.name) / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(runner.ROOT / name, dst)

    def setUp(self):
        fixture_base.ForwardMockTests.setUp(self)
        self.manifest = u.prepare(self.root, fixture=True)
        self.directory = self.root / u.DIRECTORY
        shutil.copyfile(self.root / 'work/partner-beta-v1/budget.sqlite', self.directory / 'simulation-budget.sqlite')
        with sqlite3.connect(self.directory / 'simulation-budget.sqlite') as db:
            db.execute("UPDATE meta SET value='true' WHERE key='simulation'")
        self.ledger = u.Ledger(self.directory / 'simulation-budget.sqlite')

    def tearDown(self): fixture_base.ForwardMockTests.tearDown(self)

    def step(self, fault=None):
        def factory(cur, manifest):
            return mock_http.factory(cur, {**manifest, 'mock_faults': {cur['row']['id']: fault} if fault else {}})
        return u.step(self.root, test_factory=factory)

    def review(self):
        out = runner.read(self.directory / 'jobs/0003/outcome.json')
        return u.inspect_update(self.root, expected_text_sha256=u.sha(out['result']['text']))

    def test_reserve_entire_unit_atomically_protect_old_commitment_partner_and_global_guard(self):
        u.admit(self.root)
        snap = self.ledger.snapshot()
        self.assertEqual(snap['committed_usd'], '23.000000')
        self.assertEqual(snap['remaining_usd'], '27.000000')
        self.assertFalse(snap['paid_admission'])
        self.assertEqual(snap['allocation_committed_usd'], {'partner': '0.000000', 'reference': '11.000000', 'calibration': '5.000000', 'contingency': '7.000000'})
        old = next(r for r in snap['requests'] if r['id'] == c.REQUEST)
        self.assertEqual((old['state'], old['bound']), ('unknown', 5000000))
        with self.assertRaises(ValueError): u.admit(self.root)
        self.assertEqual(len(self.ledger.snapshot()['requests']), 6)

    def test_full_five_call_fixture_retains_all_commitments_and_no_sixth(self):
        u.admit(self.root)
        for _ in range(3): self.assertEqual(self.step()['status'], 'accepted')
        self.assertEqual(self.step()['status'], 'awaiting_actual_update_inspection')
        self.review()
        self.assertEqual(self.step()['status'], 'accepted')
        self.assertEqual(self.step()['status'], 'complete_five_job_traversal')
        result = u.report(self.root)
        self.assertEqual(result['new_mock_requests'], 5)
        self.assertEqual(result['new_paid_requests'], 0)
        self.assertEqual(result['outcomes'], {'accepted': 5})
        self.assertEqual(result['budget']['committed_usd'], '23.000000')
        with self.assertRaisesRegex(ValueError, 'Closed unit'): self.step()

    def test_uncertain_attempt_stops_no_retry_and_releases_only_proven_unsent_slots(self):
        u.admit(self.root)
        self.assertEqual(self.step('timeout')['status'], 'uncertain_attempt_stop_no_retry')
        snap = self.ledger.snapshot()
        self.assertEqual(snap['committed_usd'], '8.000000')
        self.assertEqual(sum(r['state'] == 'settled' and r['actual'] == 0 for r in snap['requests']), 4)
        self.assertEqual(next(r for r in snap['requests'] if r['id'] == c.REQUEST)['bound'], 5000000)
        with self.assertRaises(ValueError): self.step()

    def test_missing_usage_stops_preserving_accepted_capture(self):
        u.admit(self.root)
        self.assertEqual(self.step('missing_usage')['status'], 'unexpected_or_missing_usage_stop')
        self.assertEqual(runner.read(self.directory / 'jobs/0001/outcome.json')['status'], 'accepted')
        self.assertEqual(self.ledger.snapshot()['committed_usd'], '8.000000')

    def test_invalid_candidate_skips_both_dependents_without_refill(self):
        u.admit(self.root)
        self.step(); self.step()
        self.assertEqual(self.step('malformed')['status'], 'rejected')
        self.assertEqual(self.step()['status'], 'dependency_skipped')
        self.assertEqual(self.step()['status'], 'complete_with_dependency_skips')
        out = u.report(self.root)
        self.assertEqual(out['new_mock_requests'], 3)
        self.assertEqual(out['outcomes'], {'accepted': 2, 'rejected': 1, 'skipped': 2})
        self.assertEqual(out['budget']['committed_usd'], '15.000000')

    def test_judge_rejection_keeps_independent_update_available(self):
        u.admit(self.root)
        self.assertEqual(self.step('malformed')['status'], 'rejected')
        self.step()
        self.assertEqual(self.step()['status'], 'accepted')

    def test_scope_and_payload_tampering_block_before_network(self):
        u.admit(self.root)
        p = self.directory / 'manifest.json'
        val = runner.read(p); val['rows'][0]['model'] = 'other-model'
        p.write_text(u.encoded(val))
        with self.assertRaises(ValueError): self.step()

    def test_wrong_approval_blocked(self):
        p = self.root / u.AUTHORITY
        val = runner.read(p); val['owner_message_id'] = 'previous-owner-approval'
        p.write_text(u.encoded(val))
        with self.assertRaises(ValueError): u.admit(self.root)
        self.assertEqual(len(self.ledger.snapshot()['requests']), 1)

    def test_aggregate_existing_pending_liability_blocks_whole_unit(self):
        with self.ledger.transaction() as db:
            meta = self.ledger.meta(db); meta['baseline']['ambiguous_liability_usd'] = '30'
            db.execute("UPDATE meta SET value=? WHERE key='baseline'", (u.encoded(meta['baseline']),))
        with self.assertRaises(ValueError): u.admit(self.root)
        self.assertEqual(len(self.ledger.snapshot()['requests']), 1)

    def test_expired_policy_no_admission_or_reservation(self):
        p = self.root / u.ESTIMATES
        val = runner.read(p); val['valid_until'] = '2020-01-01T00:00:00+00:00'
        p.write_text(u.encoded(val))
        with self.assertRaises(ValueError): u.policy(self.root)
        self.assertEqual(len(self.ledger.snapshot()['requests']), 1)

    def test_duplicate_dispatch_identity_and_partial_journal_stop(self):
        u.admit(self.root)
        (self.directory / 'jobs/0001').mkdir()
        out = self.step()
        self.assertEqual(out['status'], 'partial_or_consumed_no_retry')
        self.assertEqual(out['budget']['committed_usd'], '5.000000')
        self.assertEqual(u.report(self.root)['new_mock_requests'], 0)

    def test_wrong_update_review_digest_does_not_unlock_judges(self):
        u.admit(self.root)
        for _ in range(3): self.step()
        with self.assertRaises(ValueError): u.inspect_update(self.root, expected_text_sha256='wrong')
        self.assertEqual(self.step()['status'], 'awaiting_actual_update_inspection')

    def test_future_exact_payload_bound_after_real_fixture_update_not_before(self):
        u.admit(self.root)
        rid = u.forward.identity(self.manifest['rows'][3])
        with self.ledger.transaction() as db:
            before = dict(db.execute('SELECT * FROM requests WHERE id=?', (rid,)).fetchone())
        self.assertTrue(u.json.loads(before['evidence'])['payload_pending'])
        for _ in range(3): self.step()
        self.review(); self.step()
        with self.ledger.transaction() as db:
            after = dict(db.execute('SELECT * FROM requests WHERE id=?', (rid,)).fetchone())
        self.assertFalse(u.json.loads(after['evidence'])['payload_pending'])
        self.assertNotEqual(before['payload_hash'], after['payload_hash'])
        self.assertEqual(before['bound'], after['bound'])

    def test_test_factory_cannot_enter_live_manifest(self):
        u.admit(self.root)
        with self.assertRaises(ValueError): u.step(self.root)

    def test_usage_mismatch_or_overrun_is_not_silently_released(self):
        raw = {'usage': {'total_input_tokens': 10, 'total_output_tokens': 10, 'total_thought_tokens': 10, 'total_tokens': 31}}
        with self.assertRaises(ValueError): u.usage(raw, 'gemini-3.8-flash', self.root)
        raw = {'usage': {'prompt_tokens': 1000000, 'completion_tokens': 10000000, 'total_tokens': 11000000}}
        self.assertTrue(u.usage(raw, 'MiniMax-M3', self.root)['unexpected'])

    def test_tools_media_and_changed_output_settings_rejected(self):
        from copy import deepcopy
        for i in (1, 2, 3):
            original = c.context_for(i, self.root)['context']['payload']
            u.validate_settings(original, original['model'])
            for key, value in [('tools', [{}]), ('model', 'different-model')]:
                p = deepcopy(original); p[key] = value
                with self.assertRaises(ValueError): u.validate_settings(p, original['model'])
            p = deepcopy(original)
            if i == 1: p['generation_config']['max_output_tokens'] = 999
            else: p['max_completion_tokens'] = 999
            with self.assertRaises(ValueError): u.validate_settings(p, original['model'])


if __name__ == '__main__': unittest.main()
