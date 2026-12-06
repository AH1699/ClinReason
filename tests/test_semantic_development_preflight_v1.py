"""Read-only actual parent snapshot and fail-closed preparation, not admission."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_development_preflight_v1 as f


class PreflightTests(unittest.TestCase):
    def test_actual_parent_read_only_and_nonmatch_is_not_clearance(self):
        before = f.p.digest(f.p.ROOT/f.op.owned.OWNED)
        with patch('socket.socket', side_effect=AssertionError('Offline only')), \
             patch('socket.create_connection', side_effect=AssertionError('Offline only')), \
             patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No key read')):
            value = f.build()
        self.assertEqual(f.p.digest(f.p.ROOT/f.op.owned.OWNED), before)
        self.assertEqual(value['parent']['ledger_sha256'], before)
        self.assertEqual(value['planning']['estimated_reserved_before_usd'], '41.923258')
        self.assertEqual(value['planning']['remaining_before_usd'], '8.076742')
        self.assertEqual(value['planning']['three_call_conservative_scenario_usd'], '0.959582')
        self.assertTrue(value['planning']['fits_outer_and_project_cap_now'])
        self.assertFalse(value['finite_history']['scope_complete'])
        self.assertFalse(value['real_supplier_installation']); self.assertFalse(value['source_history_clearance'])
        self.assertEqual(value['new_reservations_usd'], '0.000000')
        for role in ('review_google', 'review_minimax'):
            self.assertIsNone(value['planning']['request_quotes'][role]['payload_sha256'])
        self.assertFalse(f.op._PRODUCTION_OPERATORS); self.assertFalse(f.op._PRODUCTION_TRANSPORTS)
        self.assertFalse(f.op.owned._APPLICATION_INSTALLATIONS)

    def test_different_actual_parent_refused_without_opening_write_connection(self):
        actual = f.p.ROOT/f.op.owned.OWNED; original = f.p.digest
        def digest(path): return '0'*64 if path == actual else original(path)
        with patch.object(f.p, 'digest', side_effect=digest), \
             patch.object(f.sqlite3, 'connect', side_effect=AssertionError('Must stop before DB open')):
            with self.assertRaisesRegex(ValueError, 'Actual ledger differs'): f.parent_snapshot()
        self.assertFalse(f.op._PRODUCTION_OPERATORS)

    def test_wrong_model_price_refused_before_parent_read(self):
        original = f.p.read
        def read(path):
            value = original(path)
            if path == f.p.ROOT/f.PRICES:
                value = deepcopy(value); value['quotes']['candidate']['model'] = 'wrong-model'
            return value
        with patch.object(f.p, 'read', side_effect=read), \
             patch.object(f, 'parent_snapshot', side_effect=AssertionError('Stop first')):
            with self.assertRaisesRegex(ValueError, 'Prices are not'): f.build()


if __name__ == '__main__': unittest.main()
