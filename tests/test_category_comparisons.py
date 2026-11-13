"""Exact finite-cohort arithmetic on stored points, not new clinical judgments."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
import io
from itertools import product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import category_comparisons as compare
from scripts import beta


def fraction(value):
    return Fraction(value['numerator'], value['denominator'])


class CategoryComparisonTests(unittest.TestCase):
    def test_saved_panel_coverage_and_observed_sensitivity(self):
        value = compare.build(); s = value['summary']
        self.assertEqual((s['comparisons'], s['complete_pairs'], s['pairs_with_missing_scores']), (120, 68, 52))
        self.assertEqual(s['missing_pairs_direction_not_determined'], 38)
        self.assertEqual(s['available_vs_common_sign_changed'], 12)
        self.assertEqual(s['available_vs_common_direction_reversed'], 5)
        self.assertEqual(len(value['strata']), 12)
        self.assertFalse(value['judge_or_language_pooled']); self.assertFalse(value['candidate_settings_matched'])
        self.assertFalse(value['historical_scores_changed']); self.assertFalse(value['missing_scores_filled'])
        self.assertIsNone(value['new_overall_score']); self.assertIsNone(value['new_category_scores'])
        self.assertIsNone(value['ranking']); self.assertEqual(value['new_paid_calls'], 0)

    def test_actual_reversal_retains_original_counts_and_missing_reason(self):
        row = next(r for r in compare.build()['comparisons'] if
            (r['category'], r['language'], r['judge'], r['left_model'], r['right_model']) ==
            ('triage', 'en', 'MiniMax-M3', 'gemini-3.5-flash-lite', 'gemini-3.8-flash'))
        self.assertEqual((row['planned_families'], row['left_usable'], row['right_usable'], row['common_usable']), (5, 5, 4, 4))
        self.assertEqual(fraction(row['available_case_difference']), Fraction(713, 2000))
        self.assertEqual(fraction(row['common_case_difference']), Fraction(-499, 400))
        bounds = row['full_planned_difference_bounds']
        self.assertEqual((fraction(bounds['lower']), fraction(bounds['upper'])), (Fraction(-999, 500), Fraction(9001, 500)))
        self.assertEqual((bounds['lower']['display'], bounds['upper']['display']), ('-2.00', '18.01'))
        missing, = [c for c in row['cells'] if not c['both_usable']]
        self.assertIsNone(missing['original_right']); self.assertTrue(missing['right_source']['missing_reasons'])
        self.assertEqual(missing['right_source']['availability'], 'missing')

    def test_bounds_equal_exhaustive_missing_endpoint_assignments(self):
        for values in product((None, 0, 40, 100), repeat=4):
            left, right = dict(zip(('a', 'b'), values[:2])), dict(zip(('a', 'b'), values[2:]))
            row = compare.paired_difference(left, right)
            extreme = []
            for concrete in product(*[(0, 100) if x is None else (x,) for x in values]):
                extreme.append(Fraction(concrete[0] + concrete[1] - concrete[2] - concrete[3], 2))
            bounds = row['full_planned_difference_bounds']
            self.assertEqual(fraction(bounds['lower']), min(extreme), values)
            self.assertEqual(fraction(bounds['upper']), max(extreme), values)
            swapped = compare.paired_difference(right, left)['full_planned_difference_bounds']
            self.assertEqual(fraction(bounds['lower']), -fraction(swapped['upper']))
            self.assertEqual(fraction(bounds['upper']), -fraction(swapped['lower']))
            expected = ('positive' if min(extreme) > 0 else 'negative' if max(extreme) < 0 else
                        'exact_tie' if min(extreme) == max(extreme) == 0 else 'not_determined')
            self.assertEqual(bounds['direction'], expected)

    def test_all_missing_does_not_become_a_point_or_a_tie(self):
        row = compare.paired_difference({'a': None}, {'a': None})
        self.assertIsNone(row['available_case_difference']); self.assertIsNone(row['common_case_difference'])
        self.assertIsNone(row['available_vs_common_sign_changed'])
        self.assertEqual(row['full_planned_difference_bounds']['direction'], 'not_determined')
        self.assertEqual([fraction(row['full_planned_difference_bounds'][k]) for k in ('lower', 'upper')], [-100, 100])
        self.assertIsNone(row['cells'][0]['original_left']); self.assertIsNone(row['cells'][0]['original_right'])

    def test_disjoint_usable_cases_do_not_claim_a_common_case_difference(self):
        row = compare.paired_difference({'a': 80, 'b': None}, {'a': None, 'b': 90})
        self.assertEqual(fraction(row['available_case_difference']), -10)
        self.assertIsNone(row['common_case_difference']); self.assertEqual(row['common_usable'], 0)
        self.assertEqual(row['full_planned_difference_bounds']['direction'], 'not_determined')

    def test_ties_and_signs_use_exact_values_not_display_rounding(self):
        same = compare.paired_difference({'a': 50}, {'a': 50})
        self.assertEqual(same['full_planned_difference_bounds']['direction'], 'exact_tie')
        tiny = compare.paired_difference({'a': 50.000001}, {'a': 50})
        self.assertEqual(tiny['common_case_difference']['display'], '0.00')
        self.assertEqual(tiny['full_planned_difference_bounds']['direction'], 'positive')
        self.assertEqual(tiny['full_planned_difference_bounds']['upper']['display'], '0.01')

    def test_bounds_display_is_outward_without_intermediate_rounding(self):
        row = compare.paired_difference({'a': 1, 'b': 0, 'c': 0}, {'a': 0, 'b': 0, 'c': None})
        bounds = row['full_planned_difference_bounds']
        self.assertEqual(fraction(bounds['lower']), -33)
        self.assertEqual(fraction(bounds['upper']), Fraction(1, 3))
        for r in compare.build()['comparisons']:
            b = r['full_planned_difference_bounds']
            self.assertLessEqual(Fraction(Decimal(b['lower']['display'])), fraction(b['lower']))
            self.assertGreaterEqual(Fraction(Decimal(b['upper']['display'])), fraction(b['upper']))

    def test_invalid_points_and_denominators_are_rejected(self):
        for value in (True, '80', -1, 101, float('nan'), float('inf')):
            with self.subTest(value=value), self.assertRaises(ValueError): compare.paired_difference({'a': value}, {'a': 50})
        for left, right in (({}, {}), ({'a': 20}, {}), ({'a': 20}, {'b': 20}), ([], [])):
            with self.assertRaises(ValueError): compare.paired_difference(left, right)

    def test_source_cells_and_all_original_category_slices_are_preserved(self):
        source = json.loads((compare.ROOT / compare.diagnostic.SOURCE).read_bytes()); before = deepcopy(source)
        value = compare.analyze(source)
        self.assertEqual(source, before)
        slices = {json.dumps(r, sort_keys=True) for r in source['language_slices']}
        copied = {json.dumps(r['original_slices'][side]['saved'], sort_keys=True)
                  for r in value['comparisons'] for side in ('left', 'right')}
        self.assertEqual(slices, copied); self.assertEqual(len(copied), 60)
        for r in value['comparisons']:
            self.assertEqual(r['planned_families'], len(r['cells']))
            for cell in r['cells']:
                for side in ('left', 'right'):
                    index = int(cell[side+'_source']['portable_pointer'].split('/')[-1])
                    original = source['cells'][index]
                    self.assertEqual(cell[side+'_source']['canonical_sha256'], original['canonical_sha256'])
                    self.assertEqual(cell['original_'+side], original['canonical']['score']['point_score']
                                     if original['availability'] == 'usable_point' else None)

    def test_deleted_duplicated_changed_or_policy_drifted_cells_fail(self):
        source = json.loads((compare.ROOT / compare.diagnostic.SOURCE).read_bytes())
        deleted = deepcopy(source); deleted['cells'].pop()
        duplicate = deepcopy(source); duplicate['cells'].append(deepcopy(duplicate['cells'][0]))
        changed = deepcopy(source); changed['cells'][0]['canonical']['score']['point_score'] = 0
        policy = deepcopy(source); policy['policy']['equal_family_weights'] = False
        wrong_mean = deepcopy(source); wrong_mean['language_slices'][0]['available_case_mean_display'] = '0.00'
        for value in (deleted, duplicate, changed, policy, wrong_mean):
            with self.assertRaises(ValueError): compare.analyze(value)

    def test_changed_file_fails_source_pin(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); path = root / compare.diagnostic.SOURCE
            path.parent.mkdir(parents=True); path.write_text('{}')
            with patch.object(compare, 'ROOT', root), self.assertRaisesRegex(ValueError, 'source changed'):
                compare.build()

    def test_cli_both_languages_offline_and_no_source_writes(self):
        with patch('socket.socket', side_effect=AssertionError('No network')), \
             patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No keys')), \
             patch('sqlite3.connect', side_effect=AssertionError('No ledger')):
            output = io.StringIO()
            with redirect_stdout(output): value = beta.main(['comparisons', '--json'])
            self.assertEqual(json.loads(output.getvalue()), value)
            for language in ('en', 'zh-Hans'):
                text = compare.render(value, language)
                self.assertIn('120', text); self.assertIn('52', text); self.assertIn('38', text)
        with self.assertRaises(ValueError): compare.render(value, 'unsupported')

    def test_pair_focus_explains_actual_saved_sign_reversal_and_missing_source(self):
        value=compare.build(); before=deepcopy(value)
        text=compare.render(value,model='gemini-3.5-flash-lite',peer='gemini-3.8-flash')
        line=next(s for s in text.splitlines() if s.startswith('| triage/en/MiniMax-M3 |'))
        self.assertIn('88.58 (5/5) | 88.23 (4/5) | 4/5 | 0.36 | -1.25 | [-2.00, 18.01]',line)
        self.assertIn('HC-MT-MEDSAFE-019 · en · MiniMax-M3: initial=excluded, update=accepted',text)
        self.assertIn('source=/cells/239',text)
        self.assertIn('not authored software examples',text)
        self.assertIn('34-family beta scope are not merged',text)
        self.assertIn('Settings are not matched',text)
        self.assertIn('| gemini-3.8-flash | same provider | same model |',text)
        self.assertIn('not confidence intervals',text)
        self.assertEqual(value,before)

    def test_reverse_pair_swaps_saved_means_and_exact_outward_bounds_only(self):
        value=compare.build();before=deepcopy(value)
        for language in ('en','zh-Hans'):
            text=compare.render(value,language,model='gemini-3.8-flash',peer='gemini-3.5-flash-lite')
            line=next(s for s in text.splitlines() if s.startswith('| triage/en/MiniMax-M3 |'))
            self.assertIn('88.23 (4/5) | 88.58 (5/5) | 4/5 | -0.36 | 1.25 | [-18.01, 2.00]',line)
            self.assertIn('source=/cells/239',text)
            self.assertEqual(sum(s.startswith('| '+cat+'/') for s in text.splitlines()
                                 for cat in compare.report.CATEGORIES),12)
            self.assertIn('同型号' if language=='zh-Hans' else 'same model',text)
        self.assertEqual(value,before)

    def test_every_pair_missing_cell_is_displayed_without_zero_or_case_selection(self):
        value=compare.build()
        for model in compare.report.MODELS:
            for peer in compare.report.MODELS:
                if model==peer:continue
                text=compare.render(value,model=model,peer=peer)
                records=[r for r in value['comparisons'] if {r['left_model'],r['right_model']}=={model,peer}]
                missing=[]
                for row in records:
                    for cell in row['cells']:
                        for side in ('left','right'):
                            if cell['original_'+side] is None:
                                saved=cell[side+'_source'];missing.append(saved)
                                self.assertIn('source='+saved['portable_pointer'],text)
                                self.assertIn(f"initial={saved['stage_status']['initial']}, update={saved['stage_status']['update']}",text)
                self.assertEqual(sum('source=/cells/' in s for s in text.splitlines()),len(missing))
                self.assertEqual(len(records),12)

    def test_pair_cli_is_offline_keeps_full_json_and_refuses_invalid_selection(self):
        value=compare.build()
        with patch('socket.socket',side_effect=AssertionError('No network')), \
             patch('sqlite3.connect',side_effect=AssertionError('No ledger')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')):
            for language in ('en','zh-Hans'):
                with redirect_stdout(io.StringIO()) as out:
                    actual=beta.main(['comparisons','--model','MiniMax-M3','--peer','gemini-4-argon',
                                      '--language',language,'--json'])
                self.assertEqual(actual,value);self.assertEqual(json.loads(out.getvalue()),value)
                self.assertEqual(len(actual['comparisons']),120)
                self.assertIsNone(actual['ranking']);self.assertFalse(actual['historical_scores_changed'])
        for args in (['comparisons','--model','MiniMax-M3'],['comparisons','--peer','MiniMax-M3'],
                     ['report','--peer','MiniMax-M3'],['scores','--model','MiniMax-M3'],
                     ['comparisons','--model','MiniMax-M3','--peer','MiniMax-M3'],
                     ['comparisons','--model','unknown','--peer','MiniMax-M3']):
            with redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):beta.main(args)


if __name__ == '__main__':
    unittest.main()
