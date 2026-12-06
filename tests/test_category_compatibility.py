from copy import deepcopy
from unittest.mock import patch
import unittest
from benchmark.partner_beta import category_compatibility as c


class CategoryCompatibilityTests(unittest.TestCase):
    def test_all_variants_stay_in_denominator_with_eight_inert_packets(self):
        v=c.build();self.assertEqual((v['planned_variants'],v['compatible_template_count'],v['blocked_template_count']),(12,8,4))
        self.assertEqual((v['missing_answers'],v['missing_reviews']),(24,48))
        for r in v['rows']:
            self.assertFalse(r['numeric_ready']);self.assertIsNone(r['category_score'])
            if r['structurally_compatible']:
                self.assertIsNone(r['review_packet_template']['candidate_answer'])
                self.assertIsNone(r['review_packet_template']['judge_result'])
            else:
                self.assertIsNone(r['applicable_dimensions']);self.assertIsNone(r['review_packet_template'])
                self.assertTrue(all(e['severity'] is None for e in r['critical_errors']))
    def test_prompt_reference_and_requirements_are_not_substituted(self):
        for field in ('prompt','reference_answer','critical_requirements'):
            source=deepcopy(c.load());source['proposal']['variants'][4]['candidate_case'][field]='substitution'
            with self.assertRaisesRegex(ValueError,'Selected content changed'):c.build(source)
    def test_offline_only_and_no_adoption(self):
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')):
            v=c.build();self.assertEqual(v['provider_calls'],0);self.assertFalse(v['adopted'] or v['historical_scores_changed'])
        source=deepcopy(c.load());source['proposal']['variants'][0]['approved_for_numeric_use']=True
        with self.assertRaisesRegex(ValueError,'not adopted'):c.build(source)
