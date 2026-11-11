"""Actual saved-source/runtime preflight; no keys, sockets or ledger writes."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import timedelta
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import canonical_runtime as r


class CanonicalRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at = r.op.policy.timestamp('2026-11-11T12:30:00Z')
        cls.plan = r.proposal(cls.at)
        cls.snapshot, cls.frozen = r.parent()

    def setUp(self):
        self.stack = ExitStack()
        self.before = r.p.digest(r.p.ROOT / r.c.OWNED)
        self.denied = [self.stack.enter_context(patch(target, side_effect=AssertionError('Forbidden live operation')))
            for target in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                           'benchmark.partner_beta.shared_operator_v1.run',
                           'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator._write')]
        connect = sqlite3.connect
        def readonly(path, *args, **kwargs):
            self.assertIn('?mode=ro&immutable=1', path)
            self.assertTrue(kwargs['uri'])
            return connect(path, *args, **kwargs)
        self.stack.enter_context(patch.object(sqlite3, 'connect', side_effect=readonly))

    def tearDown(self):
        try:
            self.assertFalse(any(m.call_count for m in self.denied))
            self.assertEqual(self.before, r.p.digest(r.p.ROOT / r.c.OWNED))
            self.assertFalse(r.op._PRODUCTION_OPERATORS or r.op._PRODUCTION_TRANSPORTS or r.op._RUNNING)
        finally:
            self.stack.close()

    def test_native_preflight_rebuilds_sources_and_original_codecs(self):
        result = r.preflight(self.at)
        self.assertEqual(result['status'], 'native_offline_preflight_passed_no_admission')
        self.assertEqual((result['closed_units_preserved'], result['requests_preserved']), (3, 4))
        self.assertEqual(result['planned_maximum_estimate_usd'], '1.414214')
        self.assertEqual(result['additional_estimated_reserved_usd'], '2.230000')
        self.assertEqual(result['remaining_additional_usd'], '47.770000')
        self.assertEqual(result['remaining_if_later_reserved_usd'], '45.770000')
        self.assertEqual(result['new_reservations_usd'], '0.000000')
        self.assertEqual(result['new_provider_calls'], 0)
        self.assertFalse(result['credentials_read'] or result['live_admission'] or result['historical_scores_changed'])
        self.assertIsNone(result['headline_score'])

    def test_archived_parent_matches_current_without_reopening_it(self):
        metadata, frozen = r.frozen_source()
        self.assertEqual(frozen, self.frozen)
        inputs = r.history.h.public_inputs()
        live, live_pins, exclusions = r.history.closed_overlay(inputs)
        archived, pins, other = r.history.closed_overlay(inputs, current=False)
        self.assertEqual((live, exclusions), (archived, other))
        self.assertNotEqual(live_pins, pins)
        self.assertIn(r.PARENT_ARCHIVE, pins)
        self.assertEqual([x['state'] for x in live].count('unknown'), 1)
        self.assertEqual(metadata, self.snapshot['metadata'])

    def test_candidate_preserves_original_instruction_and_stage_separation(self):
        plan = self.plan; rows = plan['manifest']['rows']; accepted = {}
        initial = r.context(plan, rows[0], accepted)
        self.assertEqual(initial['payload']['messages'][0], {
            'role': 'system', 'content': r.candidate_style()['instruction']})
        self.assertEqual([m['role'] for m in initial['payload']['messages']], ['system', 'user'])
        self.assertEqual(initial['payload']['thinking'], {'type': 'adaptive'})
        self.assertEqual(initial['payload']['service_tier'], 'standard')
        self.assertNotIn('reasoning_effort', initial['payload'])
        with self.assertRaisesRegex(ValueError, 'accepted initial'):
            r.context(plan, rows[1], accepted)
        accepted[rows[0]['id']] = {'value': {'text': 'AUTHORED OFFLINE INITIAL'}}
        update = r.context(plan, rows[1], accepted)
        self.assertEqual([m['role'] for m in update['payload']['messages']], ['system', 'user', 'assistant', 'user'])
        self.assertIsNone(update['packet'])
        judge = r.context(plan, rows[2], accepted)
        self.assertEqual(judge['payload']['response_format']['mime_type'], 'application/json')
        self.assertFalse(judge['payload']['store'])
        self.assertEqual(judge['packet']['scoring_stage'], 'initial')

    def test_proposal_changes_and_expiry_refuse_not_renew(self):
        # Native rebuild is tested above. Here use that exact result only to
        # isolate mutation failures, never to fake a successful admission.
        with r.active(), patch.object(r, 'proposal', return_value=self.plan):
            for field, change in (('retries', 1), ('run_id', r.UID + '-renamed'), ('fallback', True)):
                bad = deepcopy(self.plan); bad[field] = change
                if field == 'run_id':
                    with self.assertRaisesRegex(ValueError, 'already present'):
                        with r.installed_reader(bad): pass
                else:
                    with r.installed_reader(bad) as record:
                        with self.assertRaisesRegex(ValueError, 'independently rebuilt'):
                            r.validate(record, r.UID, bad, self.at)
            with r.installed_reader(self.plan) as record:
                with self.assertRaisesRegex(ValueError, 'expired'):
                    r.validate(record, r.UID, self.plan, self.at + timedelta(hours=1))
        with self.assertRaisesRegex(ValueError, 'price evidence/window expired'):
            r.proposal(r.op.policy.timestamp('2026-11-13T00:00:00Z'))

    def test_original_exclusions_and_live_duplicate_guard(self):
        with r.active(), r.installed_reader(self.plan) as record:
            blocked = r.exclusions(record, self.plan)
            for old in self.frozen['tables']['requests'].values():
                for key, field in zip(r.history.h.BLOCK_KEYS, ('logical', 'payload_sha256', 'semantic')):
                    self.assertIn(old[field], blocked[key])
            row = self.plan['manifest']['rows'][0]; ctx = r.context(self.plan, row, {})
            bad = deepcopy(self.snapshot)
            bad['tables']['requests']['already-uncertain'] = {'id': 'already-uncertain',
                'logical': 'other', 'semantic': r.identity(self.plan, row), 'payload_sha256': 'different'}
            with self.assertRaisesRegex(ValueError, 'Consumed/uncertain'):
                r.s.no_resend(record, bad, self.plan, row, ctx)

    def test_budget_guard_keeps_old_unknown_and_limits_fresh_reserve(self):
        with r.active(), r.installed_reader(self.plan) as record:
            r.s.carry_guard(self.snapshot, self.plan)
            r.epoch.guard(record, self.snapshot, self.plan, self.at, reserve=2000000)
            with self.assertRaisesRegex(ValueError, 'allowance or financial uncertainty'):
                r.epoch.guard(record, self.snapshot, self.plan, self.at, reserve=47770001)
            bad = deepcopy(self.snapshot)
            old = next(x for x in bad['tables']['requests'].values() if x['state'] == 'unknown')
            old['state'] = 'accepted'
            with self.assertRaisesRegex(ValueError, 'Immutable parent row changed'):
                r.s.carry_guard(bad, self.plan)

    def test_existing_suppliers_deny_before_credential_access(self):
        with r.installed_reader(self.plan) as record:
            for role, facts in r.supplier_sources().items():
                handle = record.handles[facts['supplier_handle']]
                self.assertIs(type(handle), r.Supplier)
                with self.assertRaisesRegex(ValueError, 'No exact real canonical runtime'):
                    handle(facts['profile'])
                wrong = dict(facts['profile'], model='wrong')
                with self.assertRaisesRegex(ValueError, 'profile mismatch'):
                    handle(wrong)

    def test_real_route_installation_is_not_admission_or_supplier_permission(self):
        # Time is fixed inside the evidence window, not a consent renewal.
        with patch.object(r.c, '_utc', return_value=self.at), r.active(), r.installed_execution(self.plan) as (entry, transport):
            self.assertIs(transport.connection_type, r.op._ORIGINAL_HTTPS)
            self.assertFalse(r.op.bound_authority(entry, transport))
            self.assertIn((r.PROJECT, r.UID), r.op._PRODUCTION_OPERATORS)
            for role, facts in r.supplier_sources().items():
                with self.assertRaisesRegex(ValueError, 'No exact real canonical runtime'):
                    transport.supplier_handles[facts['supplier_handle']](facts['profile'])
            self.assertNotIn(r.UID, self.snapshot['tables']['units'])

    def test_replay_route_is_consumed_and_does_not_renew_expired_plan(self):
        with patch.object(r.c, '_utc', return_value=self.at + timedelta(days=3)), r.active(), r.installed_replay(self.plan) as (entry, transport):
            self.assertTrue(entry.consumed)
            self.assertIs(transport.connection_type, r.op._ORIGINAL_HTTPS)
            self.assertEqual(r.c._load(entry.record.plans_json)[r.UID], self.plan)
            for role, account in self.plan['accounts'].items():
                self.assertIs(transport.supplier_handles[account['supplier_handle']], r.old_live.old.denied)
                with self.assertRaisesRegex(PermissionError, 'no credentials or dispatch'):
                    transport.supplier_handles[account['supplier_handle']]({})
            with self.assertRaisesRegex(ValueError, 'Consumed operator entry; no resume'):
                r.op._execute(entry, transport=transport)
            # A retained installation is not proof that a closed archive exists.
            with self.assertRaisesRegex(ValueError, 'Known local producer origin'):
                r.b.archive.reference(r.UID)
        with self.assertRaisesRegex(ValueError, 'No saved canonical origin'):
            r.replay()


if __name__ == '__main__': unittest.main()
