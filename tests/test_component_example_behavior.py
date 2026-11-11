"""Repeatable native component mechanics, separate from historical sealing.

The old all-history acceptance harness is retained unchanged. These tests call
only the pure contrast builder and its source-bound annotation checks; they do
not require an obsolete financial/source-tree snapshot to be current again.
"""
from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import offline_component_contrasts_v1 as example
from scripts import beta


class ComponentExampleBehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value=example.contrasts()
        cls.examples={e['id']:e for e in cls.value['examples']}

    def test_exact_saved_examples_reproduce_without_grading_or_financial_access(self):
        import benchmark.local_settings
        with patch('socket.socket',side_effect=AssertionError('No network')) as net, \
             patch('sqlite3.connect',side_effect=AssertionError('No ledger')) as sql, \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')) as keys, \
             patch.object(example.walkthrough.scorer,'combine',side_effect=AssertionError('No grading')) as score:
            actual=example.contrasts()
            saved=beta.checked(beta.EXAMPLE,beta.EXAMPLE_SHA)['contrasts']
            self.assertEqual(actual,saved)
            self.assertEqual((net.call_count,sql.call_count,keys.call_count,score.call_count),(0,0,0,0))
        self.assertEqual((len(actual['examples']),len(actual['pairs'])),(24,14))

    def test_observation_review_and_capture_states_stay_distinct(self):
        for language in ('en','zh-Hans'):
            names=('hypothesis_only','opposing_text','conflict','partial_review','unclear_review',
                   'incomplete_capture','missing_review')
            states=[self.examples[language+'/'+name]['observed_components']['components'][1]['state'] for name in names]
            self.assertEqual(states,['not_observed','opposing_text','conflicting_text','not_reviewed',
                                     'unclear','incomplete_answer','missing_review'])

    def test_equal_component_counts_do_not_become_equal_quality(self):
        for language in ('en','zh-Hans'):
            a,b=[self.examples[language+'/'+name]['observed_components']
                 for name in ('hypothesis_and_direct','direct_and_limit')]
            self.assertEqual(a['state_counts_descriptive_only'],b['state_counts_descriptive_only'])
            self.assertNotEqual(a['components'],b['components'])
            self.assertIsNone(a['quality_score']);self.assertIsNone(b['quality_score'])
        self.assertFalse(self.value['feeds_scorer']);self.assertFalse(self.value['clinical_signoff'])
        self.assertFalse(self.value['confirmation_evidence'])

    def test_bad_quote_or_identity_is_rejected_not_repaired(self):
        for field,value in (('answer_sha256','wrong'),('start',1),('language','zh-Hans')):
            row=deepcopy(self.examples['en/hypothesis_and_direct']['input'])
            row['review']['annotations'][0]['evidence'][0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                example.c.inspect(self.value['definition'],row)


if __name__=='__main__':unittest.main()
