"""Offline reporting behavior; no native archive or paid-readiness claim."""
from contextlib import ExitStack
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import action_observation_binding as b
from tests.test_action_observation_batch import fixtures, envelope


class ActionSummaryTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack(); self.addCleanup(stack.close)
        for target in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                       'benchmark.local_settings.read_setting'):
            stack.enter_context(patch(target, side_effect=AssertionError('Offline projection only')))

    def claim(self, content):
        raw = b.batch.wire.encoded(envelope(content))
        decoded = b.batch.decode(b.batch.compose(), 200, raw)
        return {'slot': 0, 'state': 'accepted' if decoded['machine_checkable'] else 'rejected',
            'outcome': {'http_status': 200, 'raw_hex': raw.hex()},
            'value': {'observation_decode': decoded, 'adopted': False}
                     if decoded['machine_checkable'] else None}

    def missing(self, result):
        self.assertEqual(result['planned_requests'], 1)
        self.assertEqual(result['observations']['coverage']['planned_records'], 8)
        self.assertEqual(result['observations']['coverage']['unavailable_records'], 8)
        self.assertEqual(result['observations']['coverage']['valid_records'], 0)
        self.assertTrue(all(r['verification_indicator'] is None for r in result['observations']['records']))
        self.assertIsNone(result['overall_score']); self.assertIsNone(result['category_scores'])

    def test_received_ambiguity_is_not_missing_or_a_category_score(self):
        result = b.observation_summary([self.claim(fixtures())])
        self.assertEqual(result['accepted'], 1)
        coverage = result['observations']['coverage']
        self.assertEqual((coverage['valid_records'], coverage['unavailable_records']), (8, 0))
        self.assertEqual(coverage['unclear_verification_records'], 1)
        self.assertIsNone(result['overall_score']); self.assertIsNone(result['category_scores'])
        self.assertNotIn('closed_verified', result)

    def test_rejected_batch_keeps_all_eight_positions_missing(self):
        result = b.observation_summary([self.claim('```json\n{}\n```')])
        self.missing(result)
        self.assertEqual((result['rejected'], result['unknown'], result['not_dispatched']), (1, 0, 0))
        self.assertIsNotNone(result['observations']['usage'])

    def test_unknown_cannot_be_promoted_by_plausible_capture(self):
        claim = self.claim(fixtures()); claim['state'] = 'unknown'
        with patch.object(b.batch, 'decode', side_effect=AssertionError('Unknown is not scoreable')):
            result = b.observation_summary([claim])
        self.missing(result)
        self.assertEqual((result['accepted'], result['unknown'], result['not_dispatched']), (0, 1, 0))

    def test_unsent_is_separate_from_received_rejection(self):
        result = b.observation_summary([])
        self.missing(result)
        self.assertEqual((result['accepted'], result['rejected'], result['unknown'], result['not_dispatched']),
                         (0, 0, 0, 1))

    def test_changed_values_wrong_slots_duplicate_and_active_rows_are_refused(self):
        valid = self.claim(fixtures())
        changed = deepcopy(valid); changed['value']['adopted'] = True
        active = deepcopy(valid); active['state'] = 'sent'
        wrong_slot = deepcopy(valid); wrong_slot['slot'] = 1
        mislabeled = deepcopy(valid); mislabeled['state'] = 'rejected'
        for claims in ([changed], [active], [wrong_slot], [mislabeled], [valid, valid]):
            with self.subTest(states=[r['state'] for r in claims]):
                with self.assertRaises(ValueError): b.observation_summary(claims)


if __name__ == '__main__':
    unittest.main()
