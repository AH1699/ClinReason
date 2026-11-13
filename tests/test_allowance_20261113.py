"""Repeatable pure epoch arithmetic tests; synthetic inputs, no native admission."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import allowance_20261113 as a


class FreshAllowanceTests(unittest.TestCase):
    def setUp(self):
        self.parent = {'tables': {'units': {'old': {'state': 'closed_uncertain', 'reserve': 39330000}},
            'requests': {'old_unknown': {'unit': 'old', 'state': 'unknown', 'exposure': 229119}},
            'operations': {}}, 'event_count': 2, 'journal_tail': 'fixture-tail', 'combined_usd': '81.253258'}
        metadata = {'fixture_only': True}
        self.authority = {'epoch_id': 'fixture-new-epoch', 'effective_at': '2026-11-13T03:33:52Z',
            'additional_limit_usd': '50.000000', 'cutover': {'parent_sha256': a.p.sha(self.parent),
            'metadata_sha256': a.p.sha(metadata), 'prior_estimated_reserved_usd': '81.253258',
            'old_unused_headroom_not_transferred_usd': '10.670000'}}
        events = []
        for table in ('units', 'requests'):
            for key, value in self.parent['tables'][table].items():
                events.append({'hash': 'fixture-tail', 'body': a.p.encoded(
                    {'row': {'table': table, 'key': key, 'value': value}})})
        self.snap = {'metadata': metadata, 'tables': deepcopy(self.parent['tables']), 'events': events,
            'accounting': {'combined_usd': '81.253258', 'financial_uncertainty': {},
                'pending_acknowledgements': [], 'original_five_dollar_reservation_retained': True,
                'remaining_usd': '0.000000', 'cap_exceeded': True}}
        self.auth_patch = patch.object(a, 'authority', return_value=self.authority)
        self.auth_patch.start(); self.addCleanup(self.auth_patch.stop)
        self.at = a.p.timestamp('2026-11-13T05:00:00Z')

    def after(self, reserve=180000, child=0, state='accepted'):
        snap = deepcopy(self.snap)
        snap['tables']['units']['new'] = {'state': 'running', 'reserve': reserve,
            'plan': {'allowance_epoch': a.binding(), 'manifest': {'created_at': self.at.isoformat()}}}
        if child:
            snap['tables']['requests']['new_request'] = {'id': 'new_request', 'unit': 'new',
                'state': state, 'exposure': child}
        snap['accounting']['combined_usd'] = a.p.dollars(81253258 + max(reserve, child))
        return snap

    def test_fresh_fifty_without_old_headroom_transfer_or_hold_release(self):
        result = a.assess(self.snap, self.parent)
        self.assertEqual(result['new_remaining_usd'], '50.000000')
        self.assertEqual(result['old_estimated_reserved_usd'], '81.253258')
        self.assertEqual(result['prior_epoch_retained_usd'], '39.330000')
        self.assertEqual(result['older_liabilities_retained_usd'], '41.923258')
        self.assertEqual(result['old_unused_not_transferred_usd'], '10.670000')
        self.assertEqual(a.check(self.snap, self.parent, self.at, reserve=180000), result)
        self.assertFalse(result['actual_admission'])
        with self.assertRaises(ValueError):
            a.check(self.snap, self.parent, self.at, reserve=50000001)

    def test_outer_child_maximum_and_combined_accounting(self):
        result = a.assess(self.after(child=10000), self.parent)
        self.assertEqual(result['new_estimated_reserved_usd'], '0.180000')
        self.assertEqual(result['new_remaining_usd'], '49.820000')
        self.assertEqual(result['combined_monitoring_usd'], '81.433258')
        snap = self.after(child=200000)
        self.assertEqual(a.assess(snap, self.parent)['new_estimated_reserved_usd'], '0.200000')
        with self.assertRaises(ValueError):
            a.check(snap, self.parent, self.at)
        snap = self.after(); snap['accounting']['combined_usd'] = '81.253258'
        with self.assertRaisesRegex(ValueError, 'accounting differ'):
            a.assess(snap, self.parent)

    def test_new_unknown_fees_acknowledgement_and_over_cap_stop(self):
        for snap in (self.after(child=10000, state='unknown'), self.after(reserve=50000001)):
            with self.assertRaises(ValueError):
                a.check(snap, self.parent, self.at)
        for field, value in [('financial_uncertainty', {'new_request': 'unresolved'}),
                             ('pending_acknowledgements', ['unacked'])]:
            snap = self.after(); snap['accounting'][field] = value
            with self.assertRaises(ValueError):
                a.check(snap, self.parent, self.at)

    def test_old_unknown_prefix_and_reservations_cannot_change(self):
        for mutate in (
            lambda s: s['tables']['requests']['old_unknown'].update(state='accepted'),
            lambda s: s['tables']['units']['old'].update(reserve=0),
            lambda s: s['events'][-1].update(hash='changed'),
            lambda s: s['accounting'].update(original_five_dollar_reservation_retained=False),
            lambda s: s['tables']['requests'].update(extra={'unit': 'old', 'exposure': 1}),
        ):
            snap = deepcopy(self.snap); mutate(snap)
            with self.assertRaises(ValueError):
                a.assess(snap, self.parent)

    def test_new_units_require_exact_epoch_and_effective_time(self):
        for mutate in (
            lambda s: s['tables']['units']['new']['plan'].pop('allowance_epoch'),
            lambda s: s['tables']['units']['new']['plan']['allowance_epoch'].update(authority_sha256='other'),
            lambda s: s['tables']['units']['new']['plan']['manifest'].update(created_at='2026-11-12T00:00:00Z'),
        ):
            snap = self.after(); mutate(snap)
            with self.assertRaises(ValueError):
                a.assess(snap, self.parent)
        with self.assertRaises(ValueError):
            a.check(self.snap, self.parent, a.p.timestamp('2026-11-12T00:00:00Z'))


if __name__ == '__main__':
    unittest.main()
