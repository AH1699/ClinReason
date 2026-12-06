from copy import deepcopy
from contextlib import ExitStack
import http.client
import socket
import sqlite3
import unittest
from unittest.mock import patch
from benchmark.partner_beta import matched_comparison_v1 as c

p = c.p


class MatchedComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.left = p.fixture(model='fixture-A'); cls.right = p.fixture(model='fixture-B')
        cls.left_view = p.report(cls.left); cls.right_view = p.report(cls.right)
        with ExitStack() as stack:
            for obj, name in ((socket, 'socket'), (http.client, 'HTTPSConnection'), (sqlite3, 'connect')):
                stack.enter_context(patch.object(obj, name, side_effect=AssertionError('No network/ledger')))
            stack.enter_context(patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')))
            cls.complete = c.compare(cls.left, cls.right)

    def test_different_candidate_names_are_subjects_not_protocol_mismatch(self):
        v = self.complete
        self.assertFalse(v['same_subject']); self.assertTrue(v['protocol_comparison']['protocol_compatible'])
        self.assertEqual(v['protocol_comparison']['matched_complete'], 68)
        self.assertEqual(v['mode'], 'mechanical_fixture_comparison_not_model_performance')

    def test_reuses_existing_comparison_exactly(self):
        expected = p.missing.compare(self.left_view['planned'], self.left_view['comparison_records'],
            self.right_view['comparison_records'], self.left_view['protocol'], self.right_view['protocol'],
            p.unselected_policy(), fixture_only=True)
        self.assertEqual(self.complete['protocol_comparison'], expected)

    def test_complete_common_mapping_equals_original(self):
        for side in ('left', 'right'):
            self.assertEqual(self.complete[side+'_common']['mapping_diagnostic'], self.complete[side+'_original']['mapping_diagnostic'])

    def test_distinct_missing_cells_keep_original_and_common_denominators(self):
        lr = [r for r in self.left['rows'] if r['kind'] == 'judge_first' and r['stage'] == 'update']
        rr = [r for r in self.right['rows'] if r['kind'] == 'judge_first' and r['stage'] == 'initial']
        left = p.fixture(model='fixture-A', states={lr[0]['id']: 'unknown'})
        right = p.fixture(model='fixture-B', states={rr[1]['id']: 'rejected'})
        v = c.compare(left, right); x = v['protocol_comparison']
        self.assertEqual((x['planned'], x['left_complete'], x['right_complete'], x['matched_complete']), (68, 67, 67, 66))
        self.assertEqual(v['coverage']['all/all']['excluded_from_common'], 2)
        for side in ('left', 'right'):
            d = v[side+'_common']['mapping_diagnostic']
            self.assertEqual(d['coverage']['planned'], 446)
            self.assertGreater(d['coverage']['missing_judgments'], 0)
            self.assertEqual(len(v[side+'_common']['stage_safety']), 132)
            self.assertIsNone(x[side+'_common_subset']['overall'])
            self.assertEqual(x[side+'_common_subset']['planned'], 68)

    def test_common_exclusion_not_misrepresented_as_delivery_failure(self):
        row = next(r for r in self.right['rows'] if r['kind'] == 'judge_first')
        v = c.compare(self.left, p.fixture(model='fixture-B', states={row['id']: 'unknown'}))
        excluded = [x for x in v['left_common']['mapping_diagnostic']['units'] if x['judgment_state'] == 'missing']
        self.assertTrue(excluded)
        self.assertTrue(all(x['saved_provenance']['original_judgment_state'] == 'valid' for x in excluded))
        self.assertEqual(v['left_original']['mapping_diagnostic']['coverage']['valid'], 446)
        self.assertEqual(v['right_original']['mapping_diagnostic']['coverage']['missing_reasons'], {'unknown': 3})

    def test_no_common_results_no_zero_or_ranking(self):
        states = {r['id']: 'not_dispatched' for r in self.right['rows'] if r['kind'] == 'candidate' and r['stage'] == 'initial'}
        v = c.compare(self.left, p.fixture(model='fixture-B', states=states))
        self.assertEqual(v['protocol_comparison']['matched_complete'], 0)
        self.assertEqual(v['left_common']['mapping_diagnostic']['coverage']['valid'], 0)
        self.assertTrue(all(x['observed_credit_ratio'] is None for x in v['left_common']['mapping_diagnostic']['dimensions'].values()))
        self.assertIsNone(v['ranking']); self.assertIsNone(v['overall_difference'])

    def test_all_coverage_slices_keep_plan(self):
        v = self.complete
        for lang in p.missing.LANGUAGES:
            self.assertEqual(v['coverage']['all/'+lang]['original_planned'], 34)
            self.assertEqual(sum(v['coverage'][cat+'/'+lang]['original_planned'] for cat in p.missing.CATEGORIES), 34)

    def test_unselected_comparison_and_dimensions(self):
        v = self.complete
        self.assertFalse(v['comparison_numeric_eligible']); self.assertFalse(v['policy_adopted'])
        self.assertIsNone(v['dimension_differences']); self.assertIsNone(v['overall_difference']); self.assertIsNone(v['ranking'])
        self.assertFalse(v['protocol_comparison']['comparison_numeric_eligible'])
        self.assertEqual(p.missing.ADOPTED_POLICIES, {})

    def test_intervals_retained_in_common_subset(self):
        v = c.compare(p.fixture(model='fixture-A', unclear=True), self.right)
        self.assertEqual(v['protocol_comparison']['matched_complete'], 68)
        self.assertEqual(v['left_common']['mapping_diagnostic']['coverage']['interval_only'], 136)
        self.assertIsNone(v['left_original']['canonical_scorecard']['headline']['point'])

    def test_same_subject_is_only_consistency_check(self):
        v = c.compare(self.left, self.left)
        self.assertTrue(v['same_subject']); self.assertEqual(v['mode'], 'same_subject_consistency_check')
        self.assertIsNone(v['ranking'])

    def test_no_fixture_measured_mixing(self):
        right = deepcopy(self.right_view); right['fixture_only'] = False
        with self.assertRaisesRegex(ValueError, 'fixture populations'):
            c._compare_reports(self.left_view, right)

    def test_exact_protocol_fields_except_candidate(self):
        for key in set(self.right_view['protocol'])-{'candidate_model'}:
            with self.subTest(field=key):
                right = deepcopy(self.right_view); right['protocol'][key] = 'different'
                with self.assertRaisesRegex(ValueError, 'Exact judge'):
                    c._compare_reports(self.left_view, right)

    def test_case_source_and_mapping_mismatch_rejected(self):
        for key in ('planned', 'measurement_sources_sha256', 'mapping_sha256'):
            with self.subTest(field=key):
                right = deepcopy(self.right_view)
                if key == 'planned': right[key][0]['case_hash'] = 'different'
                else: right[key] = 'different'
                with self.assertRaisesRegex(ValueError, 'source/case/mapping mismatch'):
                    c._compare_reports(self.left_view, right)

    def test_public_route_rejects_injected_accepted_grade(self):
        right = deepcopy(self.right)
        right['records'][1]['material']['result']['criterion_assessments'][0]['status'] = 'met'
        with self.assertRaises(ValueError): c.compare(self.left, right)

    def test_public_route_rejects_duplicate_request(self):
        right = deepcopy(self.right); right['records'][1] = deepcopy(right['records'][0])
        with self.assertRaises(ValueError): c.compare(self.left, right)

    def test_both_inputs_are_authenticated_through_public_route(self):
        with patch.object(p, 'report', wraps=p.report) as call:
            c.compare(self.left, self.right)
            self.assertEqual(call.call_count, 2)

    def test_inputs_unchanged(self):
        before = [p.r.sha(self.left), p.r.sha(self.right)]
        c.compare(self.left, self.right)
        self.assertEqual(before, [p.r.sha(self.left), p.r.sha(self.right)])

    def test_actual_only_one_measured_model_not_invented(self):
        view = c.saved_status()
        self.assertEqual(view['mode'], 'no_second_same_protocol_measured_model')
        self.assertEqual(view['complete_conversations'], 68)
        self.assertEqual(view['available_model'], 'MiniMax-M3.1-Flash')
        self.assertIsNone(view['ranking']); self.assertFalse(view['comparison_numeric_eligible'])


if __name__ == '__main__':
    unittest.main()
