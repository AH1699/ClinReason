from copy import deepcopy
import unittest
from unittest.mock import patch
from benchmark.partner_beta import unified_five_level_reporting_v1 as r


class UnifiedFiveLevelReportingTests(unittest.TestCase):
    def test_offline_closed_projection_preserves_original_missing_denominator(self):
        with patch('socket.socket', side_effect=AssertionError('No network')), patch('sqlite3.connect', side_effect=AssertionError('No ledger')):
            v = r.build()
        a = v['analysis']
        self.assertEqual((a['planned_observations'], a['reviewable_observations'], a['unreviewable_observations']), (84,36,48))
        self.assertEqual(a['numeric_observations'] + a['total_missing_observations'], 84)
        self.assertEqual(sum(s['planned_observations'] for s in a['slices']), 84)
        self.assertEqual(len(a['judge_pairs']) + a['unreviewable_judge_pairs'], 42)
        self.assertEqual(len(a['boundary_contrasts']), 24)
        for group in a['category_scores']:
            for score in group.values(): self.assertIsNone(score['score'])
        for score in a['raw_overall_scores']: self.assertIsNone(score['score'])
        self.assertFalse(a['clinical_validation'] or a['candidate_model_performance'] or a['missing_as_zero'])

    def test_missing_boundary_never_turns_into_zero_or_ordered(self):
        self.assertEqual(r.contrast(None, 4), 'unavailable')
        self.assertEqual(r.contrast(0, None), 'unavailable')
        self.assertEqual(r.contrast(0, 1), 'ordered')
        self.assertEqual(r.contrast(3, 3), 'tied')
        self.assertEqual(r.contrast(4, 2), 'reversed')

    def test_cost_inside_full_hold_no_double_count_and_historical_exposure_preserved(self):
        v = r.build(); b = v['analysis']['budget']
        self.assertEqual(b['new_retained_micro'] + b['fresh_available_micro'], b['fresh_cap_micro'])
        self.assertLessEqual(b['known_conservative_estimate_micro'], b['new_retained_micro'])
        self.assertEqual(b['prior_retained_micro'], 67420000)
        self.assertEqual(b['older_separate_liabilities_usd'], '81.253258')
        self.assertTrue(b['actual_charges_unknown'])
        for lang in ('en','zh-Hans'): self.assertIn('84', r.render(v, lang))

    def test_changed_projection_or_derived_record_refused(self):
        with patch.object(r, 'SOURCE_SHA', '0'*64), self.assertRaises(ValueError): r.build()
        v = deepcopy(r.build()['closeout']); v['planned_requests'] = 23
        with self.assertRaises(ValueError): r.analyze(v)
