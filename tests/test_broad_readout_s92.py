"""Saved-data consistency tests; no new inference or credential access."""
from decimal import Decimal
from pathlib import Path
import unittest
from scripts import broad_readout_s92 as r

ROOT = Path(__file__).resolve().parents[1]

class ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.v = r.audit(ROOT)

    def test_closed_replay_and_preservation(self):
        v = self.v
        self.assertTrue(v['replay']['report_verified'])
        self.assertIsNone(v['replay']['incomplete_tail'])
        self.assertTrue(v['verification']['unchanged'])
        self.assertEqual(v['verification']['before_after_binding']['s92_tree_sha256'], r.TREE)
        self.assertEqual(sorted(x['file_count'] for x in v['verification']['before_after_binding']['frozen_bindings'].values()), [421,430,435,445])

    def test_outcome_conservation(self):
        c = self.v['counts']
        self.assertEqual(c['new_accepted']+c['new_rejected'],98)
        self.assertEqual((c['combined_accepted'],c['combined_rejected'],c['excluded_unknown']),(670,17,1))
        self.assertEqual(c['candidate_conversations'],{'complete':110,'unreached':50})
        self.assertEqual(sum(x['planned'] for x in self.v['job_coverage'].values()),1236)

    def test_exact_remaining_tail(self):
        v = self.v['remaining']
        self.assertEqual(v['tail_ids_sha256'],'00055771895555e59cc1330e3164c933cc757cf699d48f938d69fd51a1031c4f')
        self.assertEqual(v['tail_by_kind'],{'candidate':10,'judge_first':12})
        self.assertEqual((v['immediately_eligible'],v['dependent_on_new_answers']),(14,8))
        self.assertEqual((v['unreached_original_rows'],v['conditionally_eligible_original_rows'],len(v['blocked_dependencies'])),(548,544,4))

    def test_group_denominators_and_disagreements(self):
        self.assertEqual([self.v['judge_profiles'][j]['complete'] for j in r.JUDGES],[108,91])
        for field in ('by_model','by_language','by_family','by_split'):
            self.assertEqual(sum(x['planned_conversations'] for x in self.v[field]),160)
            self.assertEqual(sum(x['matched_complete'] for x in self.v[field]),self.v['matched_summary']['complete'])
        for field in self.v['matched_by_group'].values():
            self.assertEqual(sum(x['matched'] for x in field.values()),self.v['matched_summary']['complete'])

    def test_missing_not_zero(self):
        p=r.profile([{'score':None},{'score':{'point_score':100,'hard_fail':False,'provisional_pass':True}}])
        self.assertEqual((p['planned'],p['numeric'],p['missing'],p['minimum']),(2,1,1,100))
        self.assertIsNone(p['headline_mean'])

    def test_rejections_and_costs(self):
        v=self.v['rejections'];self.assertEqual((len(v['inherited']),len(v['new'])),(15,2))
        for x in v['inherited']+v['new']:
            self.assertIsNone(x['numeric_score']);self.assertFalse(x['repair_or_rejudge'])
        c=self.v['spending']
        self.assertEqual(Decimal(c['new_estimated_usd']),Decimal('1.177623'))
        self.assertEqual(Decimal(c['known_cumulative_estimated_usd'])+Decimal(c['unknown_reserves_usd']),Decimal('22.403213'))
        self.assertEqual(c['new_unknown'],0);self.assertEqual(c['http_status'],{'200':98})

    def test_no_completion_claim(self):
        for k in ('calibration_complete','clinical_validation','score_fitting','score_rules_changed','new_window_authorized','historical_records_changed'):
            self.assertFalse(self.v[k])
        for k in ('judge_repeat','control_repeat','sensitivity_B'):
            self.assertEqual(self.v['job_coverage'][k].get('accepted',0),0)
        self.assertEqual(next(x for x in self.v['by_split'] if x['split']=='confirmation')['matched_complete'],0)

    def test_saved_matches_replay(self):
        self.assertEqual(r.w.sha(r.w.read(ROOT/'data/audit/s92_window1_readout.json')),r.w.sha(self.v))

if __name__=='__main__': unittest.main()
