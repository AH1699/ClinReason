import unittest
from scripts import coverage_proposal_counts_v1 as c


class ProposedCountTests(unittest.TestCase):
    def test_exact_per_language_ceiling(self):
        self.assertEqual([c.ceiling_count(n,9,10) for n in (13,14,7)],[12,13,7])

    def test_exact_pooled_ceiling(self):
        self.assertEqual([c.ceiling_count(n,9,10) for n in (26,28,14)],[24,26,13])

    def test_no_rounding_down_small_category(self):
        self.assertEqual(c.ceiling_count(7,9,10),7)
        self.assertNotEqual(c.ceiling_count(7,9,10),int(7*.9))

    def test_pooled_language_imbalance_example(self):
        floor=c.ceiling_count(13,9,10)
        self.assertGreaterEqual(13+11,c.ceiling_count(26,9,10))
        self.assertLess(11,floor)

    def test_triage_one_missing_fails_per_language(self):
        self.assertLess(6,c.ceiling_count(7,9,10))
        self.assertGreaterEqual(7+6,c.ceiling_count(14,9,10))

    def test_95_example_is_complete_in_this_panel_not_overall_policy(self):
        self.assertEqual([c.ceiling_count(n,19,20) for n in (13,14,7)],[13,14,7])

    def test_full_coverage_threshold(self):
        self.assertEqual([c.ceiling_count(n,1,1) for n in (13,14,7)],[13,14,7])

    def test_reject_float_boolean_invalid_counts_and_thresholds(self):
        for args in [(7.0,9,10),(True,9,10),(0,9,10),(7,0,10),(7,11,10),(7,9,0),(7,9.0,10)]:
            with self.assertRaises(ValueError):c.ceiling_count(*args)

    def test_saved_proposal_remains_non_effective_and_preserves_v2(self):
        r=c.check()
        self.assertFalse(r['effective'])
        self.assertEqual((r['joint_per_language_floor_total'],r['joint_pooled_floor_total']),(64,63))
        self.assertEqual(r['model_scores_evaluated'],0)
        self.assertEqual(r['provider_calls'],0)

    def test_recovery_wording_and_scope_are_consistent(self):
        import json
        q=json.loads((c.ROOT/c.PROPOSAL).read_text())['recommended_bundle']
        self.assertTrue(c.check()['recovery_limit_is_proposed_and_manifest_wide'])
        self.assertIn('confirmed-delivered malformed new-judge',q['finite_recovery'])
        self.assertIn('completed candidate request',q['finite_recovery'])
        en=(c.ROOT/'docs/COVERAGE_ELIGIBILITY_PROPOSAL_V1_EN.md').read_text()
        zh=(c.ROOT/'docs/COVERAGE_ELIGIBILITY_PROPOSAL_V1_ZH.md').read_text()
        self.assertIn('six across one frozen finite manifest/version',en)
        self.assertIn('no new manual routine-approval gate',en)
        self.assertIn('同一冻结的有限清单／协议版本合计六次',zh)
        self.assertIn('不新增逐次人工批准环节',zh)


if __name__ == '__main__':unittest.main()
