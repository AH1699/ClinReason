"""Timing-only behavior checks; full native lifecycle stays a sealed witness."""
from contextlib import ExitStack, nullcontext
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from benchmark.partner_beta import record_completeness_timing as t


class TimingTests(unittest.TestCase):
    def setUp(self):
        self.at = datetime(2026, 11, 14, 8, 30, tzinfo=timezone.utc)
        self.old_end = (self.at + timedelta(hours=1)).isoformat()
        self.base = {'run_id': t.native.UID, 'retries': 0, 'fallback': False, 'resume': False,
            'sources_sha256': {'old': 'source'}, 'parent_canary': {'immutable': ['held', 'unknown']},
            'accounts': {'review_google': {'account': 'fixture-no-credential'}},
            'manifest': {'created_at': self.at.isoformat(), 'deadline': self.old_end,
                'rows': [{'id': 'same-job', 'kind': 'review_google', 'dependencies': []}],
                'operator_config': {'unit_seconds': 3600, 'unit_max_calls': 1, 'intent_max_calls': 1,
                                    'unit_cap_usd': '0.180000', 'intent_cap_usd': '0.180000'},
                'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
                'prices': {'expires_at': '2026-11-14T17:51:56.044544+00:00'},
                'payload_canary': {'unchanged': ['model', 'rubric', 'labels', 'settings']}},
            'binding': {'manifest_sha256': 'original', 'valid_until': self.old_end}}
        self.pins = {'old': 'source', 'new': 'timing'}
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(name, side_effect=AssertionError('Clock tests have no I/O authority')))

    def projected(self): return t.project(self.base, self.pins)

    def test_only_explicit_timing_and_source_fields_change(self):
        before = deepcopy(self.base); result = self.projected()
        self.assertEqual(result['manifest']['deadline'], '2026-11-14T10:30:00+00:00')
        self.assertEqual(result['manifest']['operator_config']['unit_seconds'], 7200)
        self.assertEqual(result['binding']['valid_until'], result['manifest']['deadline'])
        self.assertEqual(result['binding']['manifest_sha256'], t.p.sha(result['manifest']))
        recovered = deepcopy(result); recovered.pop('execution_timing')
        recovered['manifest']['deadline'] = self.old_end
        recovered['manifest']['operator_config']['unit_seconds'] = 3600
        recovered['sources_sha256'] = self.base['sources_sha256']; recovered['binding'] = self.base['binding']
        self.assertEqual(recovered, before); self.assertEqual(self.base, before)

    def test_projection_refuses_changed_call_cap_money_timeout_deadline_or_reprojection(self):
        for key, value in (('unit_max_calls', 2), ('intent_max_calls', 2), ('unit_cap_usd', '1'),
                           ('intent_cap_usd', '1'), ('unit_seconds', 7200)):
            original = self.base['manifest']['operator_config'][key]
            self.base['manifest']['operator_config'][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): self.projected()
            self.base['manifest']['operator_config'][key] = original
        with self.assertRaises(ValueError): t.project(self.projected(), self.pins)
        self.base['manifest']['config']['adapter']['timeout_seconds'] = 300
        with self.assertRaises(ValueError): self.projected()

    def test_two_complete_hours_must_fit_unchanged_price_expiry(self):
        self.base['manifest']['prices']['expires_at'] = '2026-11-14T10:29:59+00:00'
        with self.assertRaisesRegex(ValueError, 'price-valid'): self.projected()
        self.base['manifest']['prices']['expires_at'] = '2026-11-14T10:30:00+00:00'
        self.projected()

    def test_real_validator_accepts_elapsed_hour_but_refuses_exact_two_hour_cutoff(self):
        plan = self.projected(); record = object()
        # Source/parent scopes are independently verified by the full native
        # witness and read-only preflight; exercise its unchanged time gate here.
        with patch.object(t.native, 'selected', return_value=True), \
             patch.object(t.native, 'record_boundary'), patch.object(t.native, 'ensure'), patch.object(t.native, 'bound'):
            for seconds in (0, 3601, 7199):
                self.assertIs(t.native.validate(record, t.native.UID, plan, self.at + timedelta(seconds=seconds)), plan)
            for seconds in (-1, 7200, 7201):
                with self.subTest(seconds=seconds), self.assertRaisesRegex(ValueError, 'expired'):
                    t.native.validate(record, t.native.UID, plan, self.at + timedelta(seconds=seconds))

    def test_real_claim_requires_full_240_second_margin_and_never_writes(self):
        c = t.native.c; plan = self.projected(); token = SimpleNamespace(unit_id=t.native.UID)
        end = self.at + timedelta(hours=2); clock = Mock(return_value=end-timedelta(seconds=241))
        actor = object.__new__(c.OwnedCoordinator); actor.record = SimpleNamespace(clock=clock)
        actor._permit = Mock(); actor._ready = Mock(return_value=plan); actor._set = Mock()
        snap = {'tables': {'requests': {}, 'units': {t.native.UID: {'deadline': end.isoformat()}}}}
        actor._write = lambda key, action, apply, **kwargs: apply(None, snap)
        ctx = {'payload': {'same': 'request'}}; account = plan['accounts']['review_google']
        with patch.object(c, 'request_context', return_value=ctx), patch.object(c.semantic, 'enabled', return_value=False), \
             patch.object(c, '_history', side_effect=ValueError('passed timing gate')) as after:
            with self.assertRaisesRegex(ValueError, 'passed timing gate'):
                actor.claim(token, 0, ctx, account)
            after.reset_mock()
            for margin in (240, 239, 0):
                clock.return_value = end - timedelta(seconds=margin)
                with self.subTest(margin=margin), self.assertRaisesRegex(ValueError, 'deadline risk'):
                    actor.claim(token, 0, ctx, account)
            after.assert_not_called(); actor._set.assert_not_called()

    def test_overlay_does_not_replace_clock_or_runtime_and_restores_functions(self):
        clock = t.native.c._utc; activation = t.native._activate; original = (t.native.build, t.native.sources)
        with t.installed():
            self.assertIs(t.native.build, t.build); self.assertIs(t.native.sources, t.sources)
            self.assertIs(t.native.c._utc, clock); self.assertIs(t.native._activate, activation)
            with self.assertRaisesRegex(ValueError, 'nested'):
                with t.installed(): pass
        self.assertEqual((t.native.build, t.native.sources), original)

    def test_installed_build_still_projects_original_builder(self):
        with patch.object(t, '_BASE_BUILD', return_value=self.base) as original, patch.object(t, 'sources', return_value=self.pins):
            self.assertEqual(t.build(self.at), self.projected())
            original.assert_called_once_with(self.at)

    def test_fixed_fixture_clock_cannot_reach_real_entry(self):
        scope = {'record': SimpleNamespace(clock=lambda: self.at)}
        with patch.object(t, '_BASE_ENTRY', return_value=nullcontext('entry')) as entry:
            with self.assertRaisesRegex(ValueError, 'real clock'):
                with t.real_clock_entry(scope): pass
            entry.assert_not_called()
            scope['record'].clock = t._REAL_CLOCK
            with t.real_clock_entry(scope) as result: self.assertEqual(result, 'entry')
            entry.assert_called_once_with(scope)


if __name__ == '__main__': unittest.main()
