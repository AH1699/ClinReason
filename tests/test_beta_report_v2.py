from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import beta_report_v2 as r


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = r.saved.status(); cls.budget = r.allowance.status()
        cls.demo = r.pair.demo('en')

    def setUp(self):
        self.budget_patch = patch.object(r.allowance, 'status', return_value=deepcopy(self.budget))
        self.budget_patch.start(); self.addCleanup(self.budget_patch.stop)

    def test_default_preserves_exact_historical_domain_and_missing_denominators(self):
        value = r.build()
        self.assertEqual(value['historical']['original_saved_domain'], self.saved['domains']['saved_measured'])
        self.assertEqual(value['missing_scores']['conversation_denominator'], 18)
        self.assertEqual(value['missing_scores']['criterion_denominator'], 108)
        self.assertEqual(value['missing_scores']['missing_criteria'], 3)
        cards = {x['category']: x for x in value['historical']['score_cards']}
        self.assertIsNone(cards['overall']['gemini']['point']); self.assertIsNone(cards['triage']['gemini']['point'])
        self.assertEqual(cards['medication_safety']['gemini']['point'], 88.89)
        self.assertFalse(any(c['comparison_eligible'] for c in cards.values()))
        self.assertEqual(value['experimental']['observation_count'], 0)

    def test_demo_does_not_fill_missing_or_relabel_provider_results(self):
        value = r.build(demo_language='en')
        self.assertEqual(value['historical']['original_saved_domain'], self.saved['domains']['saved_measured'])
        self.assertEqual(value['experimental']['observation_count'], 3)
        self.assertFalse(value['experimental']['authored_scenarios_are_independent_cases'])
        for row in value['experimental']['observations']:
            self.assertEqual(row['origin'], 'authored_wiring_example_not_model_result')
            self.assertFalse(row['family_in_historical_panel'])
            self.assertFalse(row['can_feed_historical_score'])
        last = value['experimental']['observations'][-1]['comparison']
        self.assertEqual(last['review_coverage']['planned'], 2)
        self.assertEqual(last['review_coverage']['unresolved_or_missing'], 1)
        self.assertIsNone(last['ordinal_comparison']['adjudicated_level'])

    def test_supplied_annotations_have_no_provider_execution_authority(self):
        d = self.demo
        source = {'item': d['input'], 'planned_reviewers': d['planned_reviewers'], 'slots': d['scenarios']['matching_annotations']['slots']}
        before = deepcopy(source); value = r.build(supplied=[source])
        self.assertEqual(source, before)
        self.assertFalse(value['experimental']['observations'][0]['provider_execution_authenticated_by_this_report'])
        with self.assertRaisesRegex(ValueError, 'Duplicate'): r.build(supplied=[source, source])

    def test_mixed_answer_or_nonaccepted_annotations_rejected(self):
        d = self.demo; source = deepcopy({'item': d['input'], 'planned_reviewers': d['planned_reviewers'], 'slots': d['scenarios']['matching_annotations']['slots']})
        source['slots']['review_google']['item']['answer']['text'] += ' drift'
        with self.assertRaises(ValueError): r.build(supplied=[source])
        source['slots']['review_google']['state'] = 'unknown'
        with self.assertRaises(ValueError): r.build(supplied=[source])

    def test_english_and_chinese_render_clear_domain_and_missing_labels(self):
        for lang in ('en', 'zh-Hans'):
            value = r.build(demo_language=lang); text = r.render(value, lang)
            self.assertIn('95.83', text); self.assertIn('17/18', text); self.assertIn('105/108', text)
            self.assertIn('50.000000', text); self.assertIn('41.923258', text)
            self.assertIn('Withheld' if lang == 'en' else '暂不显示', text)
            self.assertIn('not a matched comparison' if lang == 'en' else '不是同一批次对照', text)
            self.assertIn('not model performance' if lang == 'en' else '不是模型测试结果', text)

    def test_report_no_network_or_credentials(self):
        with patch('socket.socket', side_effect=AssertionError('No network')), \
             patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No credentials')):
            value = r.build(demo_language='en')
        self.assertEqual(value['paid_calls'], 0); self.assertFalse(value['automatic_successor'])


if __name__ == '__main__': unittest.main()
