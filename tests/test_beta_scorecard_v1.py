from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
import io
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import beta_scorecard_v1 as s
from scripts import beta_scorecard_v1 as cli


class ScorecardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = s.saved.load()
        cls.view = s.compile_view(cls.source)
        cls.demo = s.coverage_demo()

    def test_saved_scores_unchanged_all_twenty_cells(self):
        cards = self.view['cards']; src = self.source
        originals = [(src['baseline']['canonical']['headline'], {c: src['baseline']['canonical']['categories'][c]['bilingual'] for c in s.CATEGORIES})]
        for role in ('baseline', 'new'):
            originals.append((src['previous_six']['overall'][role], {c: src['previous_six']['categories'][c][role] for c in s.CATEGORIES}))
        for role in ('baseline', 'gemini'):
            originals.append((src['broader']['scope']['overall'][role], {c: src['broader']['scope']['categories'][c][role] for c in s.CATEGORIES}))
        for card, (overall, categories) in zip(cards, originals):
            self.assertEqual(card['overall']['original_aggregate'], overall)
            for category in s.CATEGORIES:
                self.assertEqual(card['categories'][category]['original_aggregate'], categories[category])
        self.assertEqual(cards[0]['overall']['display'], '96.65')
        self.assertEqual(cards[4]['categories']['clinical_reasoning']['display'], '95.28')

    def test_missing_category_withheld_without_hiding_complete_topics(self):
        gemini = self.view['cards'][4]
        self.assertEqual(gemini['overall']['coverage'], {'complete': 17, 'planned': 18, 'point': 17, 'interval': 0, 'missing': 1})
        self.assertEqual(gemini['overall']['status'], 'withheld'); self.assertIsNone(gemini['overall']['score'])
        self.assertEqual(gemini['categories']['triage']['status'], 'withheld')
        for category in ('medication_safety', 'clinical_reasoning'):
            self.assertEqual(gemini['categories'][category]['coverage']['complete'], 6)
            self.assertEqual(gemini['categories'][category]['status'], 'available_point')
        self.assertIn('post_response_time_overrun', self.view['missing_detail']['failure'])
        self.assertFalse(self.view['future_coverage_policy_retroactively_applied'])

    def test_topic_and_quality_dimensions_cannot_be_confused(self):
        self.assertEqual(self.view['category_meaning'], 'clinical_topic_not_quality_dimension')
        self.assertIsNone(self.view['quality_dimensions']['score'])
        self.assertEqual(self.view['quality_dimensions']['state'], 'not_adopted')
        self.assertFalse(self.view['component_example']['affects_scores'])
        self.assertIsNone(self.view['ranking'])

    def test_zero_interval_and_missing_are_different_display_states(self):
        cell = deepcopy(self.source['baseline']['canonical']['headline'])
        cell.update(point=0, point_display='0.00', point_exact={'numerator': '0', 'denominator': '1'})
        self.assertEqual(s.score_cell(cell)['status'], 'available_point')
        cell.update(point=None, point_display=None, point_exact=None, point_cells=67, interval_only_cells=1,
                    scoring_interval={'lower_exact': '10/1', 'upper_exact': '30/1'}, status='complete_interval')
        self.assertEqual(s.score_cell(cell)['status'], 'available_interval')
        self.assertIsNone(s.score_cell(cell)['score'])
        bad = deepcopy(self.source['broader']['scope']['overall']['gemini']); bad['point'] = 0
        with self.assertRaises(ValueError): s.score_cell(bad)
        cell['planned_cells'] -= 1
        with self.assertRaises(ValueError): s.score_cell(cell)

    def test_existing_coverage_policy_demo_preserves_denominators(self):
        demo = self.demo
        self.assertTrue(demo['fixture_only']); self.assertFalse(demo['measured_model_scores'])
        self.assertFalse(demo['registered_future_run']); self.assertEqual(len(demo['original_plan']), 18)
        values = demo['scenarios']; exact = s.coverage.m.exact
        self.assertEqual(values['complete']['overall']['point_exact'], exact(Fraction(50)))
        for name in ('rejected_update', 'unknown_update', 'absent_score', 'absent_record'):
            out = values[name]
            self.assertEqual((out['planned'], out['complete'], out['missing']), (18, 17, 1))
            self.assertIsNone(out['overall'])
            self.assertIsNone(out['categories']['triage']['value'])
            self.assertIsNotNone(out['categories']['medication_safety']['value'])
            group = out['categories']['triage']['languages']['en']
            self.assertEqual((group['planned'], group['minimum'], group['complete']), (3, 3, 2))
            self.assertTrue(group['missing_reasons'])

    def test_mechanical_zero_safety_flag_and_interval_bounds_survive(self):
        values = self.demo['scenarios']; exact = s.coverage.m.exact
        zero = values['actual_zero']
        self.assertEqual((zero['complete'], zero['missing']), (18, 0))
        self.assertEqual(zero['categories']['triage']['value']['point_exact'], exact(Fraction(25)))
        self.assertEqual(zero['categories']['triage']['languages']['en']['hard_fail_count'], 1)
        interval = values['interval']['overall']
        self.assertIsNone(interval['point_exact'])
        self.assertEqual(interval['lower_exact'], exact(Fraction(440, 9)))
        self.assertEqual(interval['upper_exact'], exact(Fraction(50)))

    def test_bilingual_render_roundtrip_and_exact_coverage(self):
        value = json.loads(json.dumps(self.view, ensure_ascii=False, sort_keys=True))
        for language in ('en', 'zh'):
            rendered = s.render(value, language)
            self.assertEqual(rendered, s.render(self.view, language))
            for token in ('17/18', '5/6', '6/6', '39.923258', '10.076742', 'HC-MT-TRIAGE-018'):
                self.assertIn(token, rendered)
            indices = [rendered.index('| '+s.LABELS[c][int(language == 'zh')]+' |') for c in s.CATEGORIES]
            self.assertEqual(indices, sorted(indices))
        self.assertIn('暂不出分', s.render(value, 'zh'))

    def test_cli_saved_and_both_offline_examples(self):
        for language in ('en', 'zh', 'json'):
            output = io.StringIO()
            with patch.object(s, 'load', return_value=self.view), redirect_stdout(output): cli.main(['--language', language])
            if language == 'json': self.assertEqual(json.loads(output.getvalue()), self.view)
            else: self.assertEqual(output.getvalue(), s.render(self.view, language))
        for mode in ('components', 'coverage-demo'):
            output = io.StringIO()
            with redirect_stdout(output): cli.main(['--mode', mode])
            value = json.loads(output.getvalue())
            self.assertEqual(value['paid_calls'], 0)

    def test_tampered_display_and_invalid_language_denied(self):
        value = deepcopy(self.view); value['cards'][0]['overall']['display'] = '80.00'
        with self.assertRaises(ValueError): s.render(value)
        with self.assertRaises(ValueError): s.render(self.view, 'invalid')


if __name__ == '__main__': unittest.main()
