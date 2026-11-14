"""Offline multi-step loop tests. Not native admission/readiness evidence."""
from copy import deepcopy
from contextlib import nullcontext
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from benchmark.partner_beta import estimated_cost_progress as progress
from benchmark.partner_beta import gated_controller_v3 as controller
from tests import test_estimated_cost_admission as policy_fixtures


class ProgressTests(unittest.TestCase):
    def setUp(self):
        self.fixture = policy_fixtures.EstimatedCostPolicyTests()
        self.fixture.setUp(); self.addCleanup(self.fixture.doCleanups)
        self.snap = self.fixture.snap
        self.snap['tables']['units'][progress.UID] = {'id': progress.UID, 'reserve': 2660000,
            'state': 'running', 'closure': None}

    def projected(self):
        original = {'halted': True, 'owned_accounting': deepcopy(self.snap['accounting'])}
        assessment = progress.policy.classify(self.snap, progress.UID)
        return progress.project(original, self.snap, progress.UID, assessment)

    def add(self, pos, state='accepted'):
        self.snap['tables']['requests'][str(pos)] = {'id': str(pos), 'unit': progress.UID,
            'state': state, 'logical': 'l'+str(pos), 'semantic': 's'+str(pos), 'payload_sha256': 'p'+str(pos)}

    def test_named_old_risks_allow_progress_without_removing_original_flags(self):
        self.add(0); before = deepcopy(self.snap)
        value = self.projected()
        self.assertFalse(value['halted']); self.assertTrue(value['historical_projection_halted'])
        self.assertEqual(value['owned_accounting']['financial_uncertainty'], self.fixture.risk)
        self.assertFalse(value[progress.FIELD]['hold_released']); self.assertEqual(self.snap, before)

    def test_new_risk_changed_risk_cap_ack_and_duplicate_stop(self):
        self.add(0); original = deepcopy(self.snap)
        for change in ('risk', 'removed', 'ack', 'duplicate', 'cap', 'unknown', 'rejected', 'sent'):
            self.snap.clear(); self.snap.update(deepcopy(original)); self.fixture.assessment['cap_exceeded'] = False
            if change == 'risk': self.snap['accounting']['financial_uncertainty']['new'] = {'fees': 'unknown'}
            if change == 'removed': self.snap['accounting']['financial_uncertainty'].pop('one')
            if change == 'ack': self.snap['accounting']['pending_acknowledgements'] = ['unacknowledged']
            if change == 'duplicate': self.snap['tables']['requests']['0']['payload_sha256'] = 'old-p'
            if change == 'cap': self.fixture.assessment['cap_exceeded'] = True
            if change in ('unknown', 'rejected', 'sent'): self.snap['tables']['requests']['0']['state'] = change
            with self.subTest(change=change): self.assertTrue(self.projected()['halted'])

    def test_wrong_scope_or_closed_unit_cannot_use_progress(self):
        original = {'halted': True, 'owned_accounting': deepcopy(self.snap['accounting'])}
        assessment = progress.policy.classify(self.snap, progress.UID)
        with self.assertRaises(ValueError): progress.project(original, self.snap, 'closed-old', assessment)
        self.snap['tables']['units'][progress.UID]['state'] = 'closed'
        with self.assertRaises(ValueError): progress.project(original, self.snap, progress.UID, assessment)

    def loop(self, fail_at=None, use_new=True):
        # Execute the unchanged real loop using an inert exchange and a small
        # policy fixture. No actual registry/HTTP/storage installation occurs.
        test = self
        class Registry:
            runtime = SimpleNamespace(mode='production')
            count = 0
            def get_manifest(self, iid): return {'rows': [{'slot': i} for i in range(3)]}
            def start_unit(self, iid, uid): pass
            def next_slot(self, iid): return (self.count, 0) if self.count < 3 else None
            def connection(self): return nullcontext(None)
            def context(self, m, slot, db): return {'slot': slot}
            def snapshot(self): return test.projected() if use_new else {'halted': True}
            def close_unit(self, uid, reason): self.reason = reason
        reg = Registry()
        class Attempt:
            def __init__(self, *args, **kwargs): pass
            def exchange(self, iid, uid, slot, attempt, ctx):
                test.add(slot)
                if slot == fail_at:
                    test.snap['accounting']['financial_uncertainty']['fee'] = {'unexpected': True}
                reg.count += 1
                return {'state': 'accepted'}
        with patch.object(controller, 'HTTPAttempt', Attempt):
            reason = controller.execute_unit(reg, 'inert', progress.UID)
        return reg.count, reason

    def test_real_loop_reproduces_old_stop_and_new_projection_advances_multiple_slots(self):
        self.assertEqual(self.loop(use_new=False), (1, 'halted_uncertainty_or_rejection'))
        self.snap['tables']['requests'].pop('0')
        self.assertEqual(self.loop(), (3, 'complete_intent'))

    def test_real_loop_stops_after_new_fee_without_dispatching_next_slot(self):
        self.assertEqual(self.loop(fail_at=1), (2, 'halted_uncertainty_or_rejection'))
        self.assertNotIn('2', self.snap['tables']['requests'])

    def test_native_hook_requires_explicit_opt_in_and_restores_original(self):
        native = SimpleNamespace(_scope=None)
        with self.assertRaises(ValueError):
            with progress.installed(native): pass
        # binding is a descriptor only, not validation/admission authority.
        plan = {'manifest': {progress.FIELD: progress.binding()}, 'selected': True}
        record = object()
        native = SimpleNamespace(UID=progress.UID, _scope={'record': record, 'plan': plan},
                                 selected=lambda p: p.get('selected', False), carry=progress.policy)
        before = progress.operator.Registry.snapshot
        with progress.installed(native):
            self.assertIsNot(progress.operator.Registry.snapshot, before)
        self.assertIs(progress.operator.Registry.snapshot, before)

    def test_native_snapshot_routes_one_snapshot_through_real_policy_and_keeps_closed_projection(self):
        self.add(0); record = object(); runtime = object()
        plan = {'manifest': {progress.FIELD: progress.binding()}, 'selected': True,
                progress.policy.FIELD: progress.policy.binding()}
        native = SimpleNamespace(UID=progress.UID, _scope={'record': record, 'plan': plan},
            selected=lambda p: p.get('selected', False), carry=progress.policy,
            record_boundary=Mock(), journal_prefix=Mock(return_value=SimpleNamespace(check=Mock())))
        original = {'halted': True, 'owned_accounting': deepcopy(self.snap['accounting'])}
        registry = SimpleNamespace(plan=plan, uid=progress.UID, runtime=runtime, registration={},
            store=SimpleNamespace(record=record, snapshot=Mock(return_value=self.snap)),
            _requests=Mock(return_value=[]), closed=None)
        with patch.dict(progress.operator._RUNNING, {progress.UID: runtime}), \
                patch.object(progress.operator, 'projection_snapshot', return_value=original), progress.installed(native):
            out = progress.operator.Registry.snapshot(registry)
            self.assertFalse(out['halted']); registry.store.snapshot.assert_called_once_with()
            native.record_boundary.assert_called_once_with(record)
            native.journal_prefix().check.assert_called_once_with(self.snap['events'])
            registry.closed = {'sealed': True}
            self.assertIs(progress.operator.Registry.snapshot(registry), original)
            registry.closed = None; registry.store.record = object()
            with self.assertRaisesRegex(ValueError, 'Unbound'):
                progress.operator.Registry.snapshot(registry)


if __name__ == '__main__': unittest.main()
