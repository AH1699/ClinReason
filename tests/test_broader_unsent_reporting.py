"""Saved uncertainty stays separate from grades and from historical attempts."""
from decimal import Decimal
from unittest.mock import patch
import unittest
from benchmark.partner_beta import workflow_views as views


class BroaderUnsentReportingTests(unittest.TestCase):
    def test_unknown_is_not_rejected_free_or_scored(self):
        v=views.build();r=v['previous_unsent_attempt'];b=v['previous_unsent_attempt']['budget']
        self.assertEqual((r['planned'],r['dispatched'],r['accepted'],r['rejected'],r['unknown'],r['not_dispatched']),(23,1,0,0,1,22))
        unknown=[x for x in r['rows'] if x['state']=='unknown']
        self.assertEqual(len(unknown),1);self.assertEqual(unknown[0]['transport_error'],'TimeoutError')
        self.assertIsNone(unknown[0]['accounting']);self.assertIsNone(unknown[0]['http_status'])
        self.assertEqual(b['unknown_usage_requests'],1);self.assertTrue(b['actual_invoice_unknown'])
        self.assertEqual(Decimal(b['total_retained_usd'])+Decimal(b['available_usd']),Decimal(50))
        self.assertEqual(b['total_retained_usd'],'17.92');self.assertFalse(b['holds_released'])
        self.assertTrue(all(x['level'] is None and x['canonical_score'] is None for x in r['rows']))

    def test_old_rows_and_distinct_denominator_remain_separate(self):
        v=views.build();old=v['first_development_attempt'];new=v['previous_unsent_attempt'];distinct=v['previous_distinct_development_targets']
        self.assertEqual(old,views.checked_view('broader_live'))
        self.assertEqual(old['unsent'],23);self.assertEqual(old['budget']['total_retained_usd'],'13.22')
        self.assertEqual([x['original_slot'] for x in new['rows']],list(range(1,24)))
        self.assertEqual((distinct['planned'],distinct['physical_attempts'],distinct['missing_levels']),(24,2,24))
        self.assertEqual(distinct['rejected']+distinct['unknown']+distinct['not_dispatched'],24)
        self.assertFalse(distinct['historical_parent_rows_changed']);self.assertIsNone(distinct['new_scores'])

    def test_coverage_and_settings_are_explicit(self):
        r=views.build()['previous_unsent_attempt']
        self.assertEqual(sum(s['planned'] for s in r['slices']),23)
        self.assertEqual(sum(s['unknown'] for s in r['slices']),1)
        self.assertEqual(sum(s['not_dispatched'] for s in r['slices']),22)
        self.assertEqual(sum(s['missing_levels'] for s in r['slices']),23)
        self.assertTrue(all(x['candidate_model'] and x['candidate_settings'] and x['judge_settings'] and x['context_sha256'] for x in r['rows']))
        self.assertEqual(sum(x['planned_in_continuation'] for x in r['answer_pairs']),23)
        self.assertTrue(all(x['interpretation']!='matching numeric levels' for x in r['answer_pairs']))

    def test_readout_is_offline_and_does_not_claim_lineage_fixture_is_real(self):
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')),patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')):
            v=views.build()
            for language in ('en','zh-Hans'):
                text=views.render(v,language);self.assertIn('17.92',text);self.assertIn('32.08',text)
        self.assertTrue(v['stage_lineage']['example_simulation_only'])
        self.assertFalse(v['stage_lineage']['included_in_portable_bundle'] or v['stage_lineage']['historical_retrofit'])
        self.assertEqual(v['previous_case_preparation']['collected_reviews'],0)
        self.assertFalse(v['historical_scores_changed'] or v['missing_is_zero'] or v['clinical_validation'])
