"""Repeatable native component mechanics, separate from historical sealing.

The old all-history acceptance harness is retained unchanged. These tests call
only the pure contrast builder and its source-bound annotation checks; they do
not require an obsolete financial/source-tree snapshot to be current again.
"""
from copy import deepcopy
from contextlib import redirect_stdout
import io
import json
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

    def test_readable_example_preserves_saved_json_and_all_evidence_states(self):
        saved = beta.checked(beta.EXAMPLE, beta.EXAMPLE_SHA)
        before = deepcopy(saved)
        for language in ('en', 'zh-Hans'):
            text = beta.example_details(saved, language)
            self.assertIn('hypothesis_and_direct', text)
            self.assertIn('direct_and_limit', text)
            self.assertEqual(sum(line.startswith('| ') for line in text.splitlines()), 12)
            for name in ('hypothesis_and_direct', 'direct_and_limit'):
                item = next(e for e in saved['contrasts']['examples'] if e['id'] == language + '/' + name)
                self.assertIn(item['input']['answer']['text'], text)
            for label in (('not observed in reviewed answer', 'not reviewed', 'missing review', 'missing answer',
                           'incomplete answer capture', 'unclear', 'conflicting text', 'opposing text', 'supporting text')
                          if language == 'en' else
                          ('完整审阅后未见', '尚未审阅', '缺少评审', '缺少回答', '回答采集不完整', '无法明确判断',
                           '文本相互矛盾', '有相反文本', '有支持文本')):
                self.assertIn(label, text)
        self.assertEqual(saved, before)

    def test_example_cli_is_offline_bilingual_and_json_unchanged(self):
        with patch('socket.socket', side_effect=AssertionError('No network')) as net, \
             patch('sqlite3.connect', side_effect=AssertionError('No ledger')) as sql, \
             patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No keys')) as keys:
            for language in ('en', 'zh-Hans'):
                capture = io.StringIO()
                with redirect_stdout(capture): value = beta.main(['example', '--language', language])
                self.assertIn(beta.example_details(value, language), capture.getvalue())
                capture = io.StringIO()
                with redirect_stdout(capture): returned = beta.main(['example', '--language', language, '--json'])
                self.assertEqual(json.loads(capture.getvalue()), value)
                self.assertEqual(returned, value)
            self.assertEqual((net.call_count, sql.call_count, keys.call_count), (0, 0, 0))

    def test_unknown_display_state_and_language_are_not_silently_mapped(self):
        saved = beta.checked(beta.EXAMPLE, beta.EXAMPLE_SHA)
        saved['contrasts']['examples'][0]['observed_components']['components'][0]['state'] = 'new_state'
        with self.assertRaisesRegex(ValueError, 'Unsupported saved'): beta.example_details(saved)
        with self.assertRaisesRegex(ValueError, 'language'): beta.example_details(saved, 'unknown')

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
