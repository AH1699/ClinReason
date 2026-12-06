from copy import deepcopy
import unittest
from unittest.mock import patch
from benchmark.partner_beta import category_score_bridge as bridge

class CategoryScoreBridgeTests(unittest.TestCase):
    def test_unchanged_aggregator_paths_and_full_missing_scope(self):
        with patch('socket.socket',side_effect=AssertionError('No network')),patch('sqlite3.connect',side_effect=AssertionError('No ledger')):
            result=bridge.build()
        self.assertEqual((result['compatible_variants'],result['blocked_variants'],len(result['rows'])),(8,4,12))
        self.assertEqual((result['real_answers'],result['planned_answers'],result['real_reviews'],result['planned_reviews']),(0,24,0,48))
        for row in result['rows']:
            if row['structurally_compatible']:
                s=row['synthetic_scenarios'];self.assertEqual(s['matching_fixture']['software_aggregate']['gated_score'],75)
                self.assertEqual(s['disagreement_fixture']['software_aggregate']['review_status'],'required')
                self.assertTrue(s['existing_error_fixture']['software_aggregate']['confirmed_critical_errors'])
            else:self.assertEqual(row['synthetic_scenarios'],{})
            self.assertIsNone(row['category_score'])
        self.assertFalse(result['numeric_method_adopted'] or result['historical_scores_changed'])

    def test_no_real_origin_missing_dimension_or_severity_invention(self):
        source=bridge.compatibility.load();rows=bridge.compatibility.build(source)['rows']
        row=next(r for r in rows if r['structurally_compatible']);cid=row['binding']['prepared_case_id']
        original=bridge.fixture_pair(row,source)
        for change in [lambda j:j[0].update(origin='saved_observations'),
                       lambda j:j[0]['dimension_scores'].pop(next(iter(j[0]['dimension_scores']))),
                       lambda j:j[0]['dimension_scores'][row['applicable_dimensions'][0]].update(score=None),
                       lambda j:j[0].update(critical_errors=[{'error_id':'invented','severity':3}])]:
            values=deepcopy(original);change(values)
            with self.assertRaises(ValueError):bridge.aggregate_fixture(cid,values)
        with self.assertRaises(ValueError):bridge.aggregate_fixture(cid,original[:1])
        blocked=next(r for r in rows if not r['structurally_compatible'])
        with self.assertRaises(ValueError):bridge.aggregate_fixture(blocked['binding']['prepared_case_id'],original)

if __name__=='__main__':unittest.main()
