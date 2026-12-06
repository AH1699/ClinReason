"""S93 saved-data readout checks; no live transport."""
from decimal import Decimal
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts import broad_readout_s93 as r

ROOT=Path(__file__).resolve().parents[1]

class TerminalReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.v=r.audit(ROOT)

    def test_closed_and_historical_preservation(self):
        self.assertTrue(self.v['replay']['report_verified'])
        self.assertIsNone(self.v['replay']['incomplete_tail'])
        self.assertTrue(self.v['verification']['all_452_frozen_bindings_match'])
        self.assertTrue(self.v['verification']['historical_sources_unchanged'])

    def test_conservation_and_no_retry(self):
        v=self.v;n=v['replay']['new_settled_attempts']
        self.assertEqual(n,v['replay']['new_reserved_attempts']);self.assertLessEqual(n,22)
        self.assertEqual(v['replay']['cumulative_reserved_attempts'],1804+n)
        self.assertEqual(v['combined_outcomes']['accepted'],670+v['new_outcomes'].get('accepted',0))
        self.assertEqual(v['combined_outcomes']['rejected'],17+v['new_outcomes'].get('rejected',0))
        self.assertEqual(v['combined_outcomes']['excluded'],1)
        self.assertEqual(len({x['job_id'] for x in v['new_records']}),n)
        scope=r.s.read(ROOT/r.s.FREEZE)['plan']['windows'][0]['job_ids']
        self.assertTrue({x['job_id'] for x in v['new_records']}<=set(scope))

    def test_spending(self):
        v=self.v['spending']
        self.assertEqual(Decimal(v['known_cumulative_estimate_usd']),Decimal('17.403213')+Decimal(v['incremental_known_estimate_usd']))
        self.assertEqual(Decimal(v['monitored_usd']),Decimal(v['known_cumulative_estimate_usd'])+Decimal(v['unknown_reserves_usd']))
        self.assertFalse(v['reserve_is_charge_bound']);self.assertFalse(v['provider_invoice_verified'])

    def test_coverage_and_matched_denominators(self):
        v=self.v
        self.assertEqual(sum(x['planned'] for x in v['job_coverage'].values()),1236)
        self.assertEqual(sum(v['candidate_conversations'].values()),160)
        for field in ('by_model','by_language','by_family','by_split'):
            self.assertEqual(sum(x['planned_conversations'] for x in v[field]),160)
            self.assertEqual(sum(x['matched_complete'] for x in v[field]),v['matched_summary']['matched'])
        for p in v['judge_profiles'].values():self.assertEqual(p['complete']+p['missing'],160)

    def test_missing_and_future_work_not_scored_zero(self):
        v=self.v
        for k in ('judge_repeat','control_repeat','sensitivity_B'):
            self.assertEqual(v['job_coverage'][k].get('accepted',0),0)
        self.assertEqual(next(x for x in v['by_split'] if x['split']=='confirmation')['matched_complete'],0)
        for x in v['new_rejections']:self.assertIsNone(x['numeric_failure_score'])
        self.assertIsNone(v['headline_mean']);self.assertIsNone(v['ranking'])

    def test_no_authority_or_clinical_promotion(self):
        for k in ('calibration_complete','clinical_validation','score_fitting','scoring_changed','new_window_authorized','historical_rejections_repaired'):
            self.assertFalse(self.v[k])
        self.assertEqual(self.v['new_analysis_model_calls'],0)

    def test_active_report_refused(self):
        with patch.object(Path,'exists',return_value=False),self.assertRaisesRegex(ValueError,'Closed terminal'):
            r.audit(ROOT)

    def test_saved_matches_fresh(self):
        self.assertEqual(r.s.sha(self.v),r.s.sha(r.s.read(ROOT/'data/audit/s93_closed_readout.json')))

if __name__=='__main__':unittest.main()
