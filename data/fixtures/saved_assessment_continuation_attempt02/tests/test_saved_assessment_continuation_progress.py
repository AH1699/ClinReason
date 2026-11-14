"""The new loop may carry the protected old risk, never a new failed request."""
from contextlib import ExitStack
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_continuation as b


class ContinuationProgressTests(unittest.TestCase):
    def project(self, state='accepted', blocked=False):
        record = object(); runtime = object()
        plan = {'new_grant': {'version': b.VERSION},
                'manifest': {'measurement_sha256': 'fixed'}}
        claim = {'id': 'new-distinct-id', 'unit': b.UID, 'state': state, 'dispatch_entered': True}
        snapshot = {'tables': {'units': {b.UID: {'state': 'running'}}, 'requests': {'r': claim}},
            'accounting': {'financial_uncertainty': {'old': {'settlement_proven': False}}, 'journal_tail': 'tail'}}
        before = deepcopy(snapshot)
        registry = SimpleNamespace(uid=b.UID, plan=plan, runtime=runtime, closed=None,
            registration={'run_id': b.UID, 'domain': 'real-project', 'plan': plan},
            store=SimpleNamespace(record=record, snapshot=lambda: snapshot), _requests=lambda _: [claim])
        decision = {'blocking_financial_uncertainty': blocked,
                    'blocking_reasons': ['new_or_changed_financial_uncertainty'] if blocked else [],
                    'original_uncertainty_retained': True}
        with ExitStack() as stack:
            for name in ('socket.socket', 'sqlite3.connect', 'benchmark.local_settings.read_setting'):
                stack.enter_context(patch(name, side_effect=AssertionError('Pure loop projection only')))
            stack.enter_context(patch.object(b, '_scope', {'record': record, 'plan': plan}))
            stack.enter_context(patch.object(b, 'record_boundary'))
            stack.enter_context(patch.object(b, 'preserve_parent'))
            stack.enter_context(patch.object(b, 'classify', return_value={'estimated_cost_policy': decision}))
            stack.enter_context(patch.object(b.op, '_RUNNING', {b.UID: runtime}))
            with b.progress_scope(): result = b.op.Registry.snapshot(registry)
        self.assertEqual(snapshot, before)
        return result

    def test_old_retained_risk_does_not_stop_an_accepted_distinct_result(self):
        result = self.project()
        self.assertTrue(result['historical_projection_halted'])
        self.assertFalse(result['halted'])
        self.assertEqual(result['owned_accounting']['financial_uncertainty'],
                         {'old': {'settlement_proven': False}})

    def test_uncertain_rejected_pending_or_new_financial_risk_stops(self):
        for state in ('unknown', 'rejected', 'reserved', 'dispatched', 'sent'):
            with self.subTest(state=state): self.assertTrue(self.project(state)['halted'])
        self.assertTrue(self.project('accepted', blocked=True)['halted'])


if __name__ == '__main__': unittest.main()
