from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import allowance_epoch_v1 as a


class AllowanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.snapshot, cls.parent, cls.ledger = a.prep.parent_snapshot()

    def after(self, reserve=2000000, child=0, state='running'):
        snap = deepcopy(self.snapshot)
        snap['tables']['units']['new-test-unit'] = {'state': state, 'reserve': reserve,
            'plan': {'allowance_epoch': a.binding(), 'manifest': {'created_at': '2026-11-11T01:00:00Z'}}}
        if child:
            snap['tables']['requests']['new-test-request'] = {'unit': 'new-test-unit', 'exposure': child, 'state': 'unknown'}
        return snap

    def test_fresh_fifty_does_not_transfer_old_remainder(self):
        value = a.assess(self.snapshot, self.parent)
        self.assertEqual(value['new_remaining_usd'], '50.000000')
        self.assertEqual(value['old_estimated_reserved_usd'], '41.923258')
        self.assertEqual(value['old_unused_not_transferred_usd'], '8.076742')
        self.assertFalse(value['actual_admission']); self.assertFalse(value['new_allowance_is_reservation'])

    def test_held_unknown_child_is_not_counted_twice(self):
        value = a.assess(self.after(child=700000, state='closed_uncertain'), self.parent)
        self.assertEqual(value['new_estimated_reserved_usd'], '2.000000')
        self.assertEqual(value['new_remaining_usd'], '48.000000')
        self.assertEqual(value['combined_monitoring_usd'], '43.923258')

    def test_old_unknown_or_hold_cannot_be_reset(self):
        snap = deepcopy(self.snapshot); snap['tables']['requests'].clear()
        with self.assertRaisesRegex(ValueError, 'Old liability'): a.assess(snap, self.parent)
        snap = deepcopy(self.snapshot); snap['accounting']['original_five_dollar_reservation_retained'] = False
        with self.assertRaisesRegex(ValueError, 'Original hold'): a.assess(snap, self.parent)
        snap = deepcopy(self.snapshot)
        snap['tables']['requests']['new-under-old-unit'] = {'unit': next(iter(self.parent['tables']['units'])), 'exposure': 1000000}
        with self.assertRaisesRegex(ValueError, 'closed pre-cutover'): a.assess(snap, self.parent)

    def test_unattributed_or_pre_cutover_new_unit_stops(self):
        snap = self.after(); snap['tables']['units']['new-test-unit']['plan'].pop('allowance_epoch')
        with self.assertRaisesRegex(ValueError, 'attribution'): a.assess(snap, self.parent)
        snap = self.after(); snap['tables']['units']['new-test-unit']['plan']['manifest']['created_at'] = '2026-11-10T22:00:00Z'
        with self.assertRaisesRegex(ValueError, 'Pre-cutover'): a.assess(snap, self.parent)

    def test_cap_and_unknown_cost_stop_without_old_cap_substitution(self):
        # Assess the NEW epoch, not the prior snapshot's $8 remainder.
        value = a.check_new_reservation(self.snapshot, self.parent, '40', '2026-11-11T01:00:00Z')
        self.assertEqual(value['remaining_if_reserved_usd'], '10.000000')
        self.assertFalse(value['reservation_written'])
        with self.assertRaisesRegex(ValueError, 'limit reached'):
            a.check_new_reservation(self.snapshot, self.parent, '50.000001', '2026-11-11T01:00:00Z')
        with self.assertRaisesRegex(ValueError, 'limit reached'):
            a.check_new_reservation(self.after(child=3000000), self.parent, '1', '2026-11-11T01:00:00Z')
        self.assertTrue(a.assess(self.after(reserve=51000000), self.parent)['cap_exceeded'])

    def test_native_read_only_status_and_no_provider_balance_calls(self):
        with patch('socket.socket', side_effect=AssertionError('No network')), \
             patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')):
            result = a.status()
        self.assertEqual(result['ledger_sha256'], self.ledger)
        self.assertEqual(a.prep.p.digest(a.prep.p.ROOT/a.c.OWNED), self.ledger)


if __name__ == '__main__': unittest.main()
