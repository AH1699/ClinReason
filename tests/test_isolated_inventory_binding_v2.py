"""Fresh mechanical integration fixtures, never the closed actual study."""
from contextlib import ExitStack
from copy import deepcopy
import time
import unittest
from unittest.mock import patch

from benchmark.partner_beta import isolated_inventory_binding_v2 as binding
from tests.test_allowance_enforcement_v1 import Environment, bind_epoch

c, op, p = binding.c, binding.op, binding.p
RESULTS = {}


class IntegratedInventoryTests(unittest.TestCase):
    def setUp(self):
        self.envs = []; self.stack = ExitStack()
        self.denied = [self.stack.enter_context(patch(n, side_effect=AssertionError('Isolated integration only')))
            for n in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'benchmark.local_settings.read_setting')]
        self.before = p.digest(p.ROOT/c.OWNED)
        self.original_inventory, self.original_sources = c._inventory, op.sources

    def tearDown(self):
        try:
            self.assertEqual(p.digest(p.ROOT/c.OWNED), self.before)
            self.assertIs(c._inventory, self.original_inventory); self.assertIs(op.sources, self.original_sources)
            self.assertFalse(c._APPLICATION_INSTALLATIONS); self.assertFalse(op._PRODUCTION_OPERATORS)
            self.assertFalse(op._PRODUCTION_TRANSPORTS); self.assertFalse(op._RUNNING)
            self.assertFalse(any(m.call_count for m in self.denied))
        finally:
            for env in self.envs: env.close()
            self.stack.close()

    def env(self, name):
        env = Environment('inventory-v2-'+name); self.envs.append(env); bind_epoch(env)
        # Identical extra directory shape, no ledger or source exclusions.
        for n in range(32): (env.root/'work'/'scan-shape'/str(n)/'a'/'b').mkdir(parents=True)
        return env

    def test_maintained_three_stage_runner_with_both_source_bound_scanners(self):
        outcomes = []
        for mode in ('reference', 'scandir_v2'):
            env = self.env(mode)
            with binding.bind(env, mode) as metrics:
                begin = time.perf_counter()
                report = op._execute(env.entry, transport=env.transport)
                elapsed = time.perf_counter()-begin
                measured = deepcopy(metrics)
                snap = env.store().snapshot()
                epoch = snap['accounting']['allowance_epoch']
                self.assertEqual(report['request_states'], {'accepted':3})
                self.assertEqual(len(env.calls), 3)
                self.assertIsNone(report['overall_score']); self.assertIsNone(report['category_scores'])
                self.assertEqual(report['review_coverage']['unresolved_or_missing'], 2)
                self.assertEqual(epoch['new_remaining_usd'], '48.000000')
                self.assertEqual(epoch['new_estimated_reserved_usd'], '2.000000')
                self.assertFalse(epoch['actual_admission']); self.assertFalse(epoch['child_counted_twice'])
                for table, rows in env.before['tables'].items():
                    self.assertEqual({k:snap['tables'][table][k] for k in rows}, rows)
                first = env.plan['manifest']['rows'][0]
                context = c.request_context(env.plan, first, {})
                with self.assertRaisesRegex(ValueError, 'Consumed/uncertain'):
                    c.semantic.no_resend(env.record, snap, env.plan, first, context)
                self.assertGreater(measured['calls'], 2); self.assertEqual(measured['calls'] % 2, 0)
                self.assertEqual(measured['failures'], 0)
                # DELETE journals may exist during transactions. The original
                # baseline requires each paired before/after inventory to match.
                for i in range(0, len(measured['paths']), 2):
                    self.assertEqual(measured['paths'][i], measured['paths'][i+1])
                package, origin = op.paths(env.uid)
                artifacts = {str(f):p.digest(f) for f in (package/'registration.json', package/'manifest.json',
                    package/'execution.sqlite', package/'exchange-events.jsonl', package/'closure.json', origin/'closed.json')}
                outcomes.append({'mode':mode, 'seconds':elapsed, 'inventory_calls':measured['calls'],
                    'inventory_seconds':measured['seconds'], 'inert_exchanges':len(env.calls),
                    'accepted':3, 'unresolved_reviews':2, 'allowance_remaining_usd':epoch['new_remaining_usd'],
                    'real_calls':0, 'isolated_root':str(env.root), 'plan_source_sha256':env.plan['sources_sha256'],
                    'isolated_archive_sha256':artifacts, 'completed_identity_resend_refused':True})
                with self.assertRaisesRegex(ValueError, 'Consumed'):
                    op._execute(env.entry, transport=env.transport)
        self.assertEqual(outcomes[0]['inventory_calls'], outcomes[1]['inventory_calls'])
        RESULTS['integrated_comparison'] = outcomes

    def test_full_inventory_changed_source_and_wrong_root_refuse_before_send(self):
        env = self.env('refusals')
        with binding.bind(env, 'scandir_v2'):
            with self.assertRaisesRegex(ValueError, 'other or real'): c._inventory(p.ROOT)
            unexpected = env.root/'work'/'scan-shape'/'surprise.sqlite'; unexpected.touch()
            with self.assertRaisesRegex(ValueError, 'Unknown/missing ledger'): env.store()
            unexpected.unlink()
            linked = env.root/'work'/'linked-directory'; linked.symlink_to(env.root/'data', target_is_directory=True)
            try:
                with self.assertRaisesRegex(ValueError, 'Linked inventory'): env.store()
            finally: linked.unlink()
            source = env.root/env.plan['allowance_cutover']['path']; raw = source.read_bytes()
            source.write_bytes(b'{}')
            try:
                store = env.store()
                with self.assertRaisesRegex(ValueError, 'cutover source changed'): store.admit(env.uid, env.plan)
            finally: source.write_bytes(raw)
            self.assertFalse(env.calls)
        RESULTS['refusals'] = {'wrong_root':True, 'extra_ledger':True, 'directory_symlink':True,
                               'changed_cutover':True, 'inert_exchanges':0}

    def test_inventory_change_between_the_two_scans_is_still_detected(self):
        env = self.env('mid-check-change')
        with binding.bind(env, 'scandir_v2'):
            original = binding.scanner.inventory; calls = [0]
            extra = env.root/'work'/'scan-shape'/'new.sqlite-journal'
            def race(root):
                paths = original(root); calls[0] += 1
                if calls[0] == 1: extra.touch()
                return paths
            with patch.object(binding.scanner, 'inventory', race):
                with self.assertRaisesRegex(ValueError, 'Concurrent inventory mutation'): env.store()
            self.assertEqual(calls[0], 2); self.assertFalse(env.calls)
        RESULTS['paired_scans'] = {'change_between_scans_rejected':True, 'inert_exchanges':0}

    def test_atomic_lost_ack_and_budget_guard_remain_active(self):
        from benchmark.partner_beta import allowance_enforcement_v1 as epoch
        env = self.env('atomic')
        with binding.bind(env, 'scandir_v2'):
            store, unit = env.start()
            with self.assertRaises(c.proven.CommitUncertain):
                store.claim(unit, *env.args(store), fault='after_commit')
            snap = store.snapshot()
            self.assertEqual(len(snap['accounting']['pending_acknowledgements']), 1)
            self.assertTrue(snap['accounting']['allowance_epoch']['new_financial_uncertainty'])
            with self.assertRaises(ValueError): store.claim(unit, *env.args(store))
            self.assertFalse(env.calls)
        budget = self.env('budget')
        with binding.bind(budget, 'scandir_v2'):
            store = budget.store(); snap = store.snapshot()
            with self.assertRaisesRegex(ValueError, 'limit reached'):
                epoch.guard(budget.record, snap, budget.plan, budget.record.clock(), reserve=50000001)
            self.assertFalse(budget.calls)
        RESULTS['atomic_financial'] = {'pending_ack_blocks':True, 'over_cap_blocks':True, 'inert_exchanges':0}


if __name__ == '__main__': unittest.main()
