"""Bounded saved-report checks; no model calls or execution rehearsal."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import unittest

from scripts import broad_readout_s94_window5 as r

ROOT = Path(__file__).resolve().parents[1]


class Window5ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v = r.s.read(ROOT/'data/audit/s94_window5_closed_readout.json')
        cls.old = r.s.read(ROOT/'data/audit/s94_window4_closed_readout.json')
        cls.p = r.s.read(ROOT/'data/audit/s94_window6_decision_packet.json')
        cls.f = r.s.read(ROOT/r.s.FREEZE)

    def test_closure_and_preservation(self):
        v = self.v
        r.prior.closed(v['replay'] | {'report': r.s.read(ROOT/r.DIRECTORY/'report.json')})
        self.assertEqual(v['replay']['tree_sha256'], r.TREE)
        self.assertEqual(v['new_outcomes'], {'accepted': 56, 'rejected': 4})
        self.assertEqual(v['combined_outcomes'], {'accepted': 983, 'rejected': 26, 'excluded': 1})
        self.assertEqual(v['historical_rejections'], self.old['all_rejections'])
        self.assertEqual(v['excluded_unknown'], self.old['excluded_unknown'])
        self.assertEqual(v['holds'], self.old['holds'])
        self.assertEqual(v['verification']['frozen_file_count'], 462)
        self.assertEqual(v['replay']['new_reserved_attempts'], 60)
        self.assertEqual(v['replay']['new_settled_attempts'], 60)

    def test_incomplete_cannot_certify(self):
        v = self.v['replay'] | {'report': r.s.read(ROOT/r.DIRECTORY/'report.json')}
        for key, bad in [('report_verified', False), ('incomplete_tail', 'pending'), ('journal_open_or_incomplete', True)]:
            x = deepcopy(v); x[key] = bad
            with self.assertRaises(ValueError):
                r.prior.closed(x)

    def test_denominators_and_missingness(self):
        v = self.v
        self.assertEqual(v['candidate_conversations'], {'complete': 160})
        self.assertEqual(v['candidate_by_split'], {'development': {'complete': 140}, 'confirmation': {'complete': 20}})
        self.assertEqual([(v['judge_profiles'][j]['complete'], v['judge_profiles'][j]['missing']) for j in r.JUDGES], [(152, 8), (129, 31)])
        self.assertEqual(len(v['first_score_records']), 320)
        self.assertEqual(sum(x['planned'] for x in v['job_coverage'].values()), 1236)
        self.assertEqual(sum(sum(n for k,n in x.items() if k != 'planned') for x in v['job_coverage'].values()), 1236)
        for group in ('by_model', 'by_language', 'by_family', 'by_split'):
            self.assertEqual(sum(x['planned_conversations'] for x in v[group]), 160)
            self.assertEqual(sum(x['matched_complete'] for x in v[group]), v['matched_summary']['matched'])
            for j in r.JUDGES:
                self.assertEqual(sum(x['judges'][j]['complete'] for x in v[group]), v['judge_profiles'][j]['complete'])
        for kind in ('control_repeat', 'judge_repeat', 'sensitivity_B'):
            self.assertEqual(v['job_coverage'][kind].get('accepted', 0), 0)
        self.assertFalse(v['missing_scores_are_zero'])

    def test_strict_rejections_and_dependency_conservation(self):
        v = self.v; p = self.p
        self.assertEqual([x['event'] for x in v['new_rejections']], [8, 34, 38, 60])
        self.assertEqual([x['stage'] for x in v['new_rejections']], ['update', 'initial', 'initial', 'update'])
        self.assertTrue(all(x['model'] == 'MiniMax-M3' and x['http_status'] == 200 for x in v['new_rejections']))
        self.assertEqual(len(v['all_rejections']), 26)
        self.assertEqual([x['first_failure'] for x in v['new_rejections']],
                         ['unknown_or_malformed_reference']*3 + ['required_evidence_missing_or_invalid'])
        self.assertEqual(v['new_rejections'][-1]['observed_structural_issues'],
                         [{'field':'criterion_assessments', 'row_index':1,
                           'issue':'required_reference_resolves_to_whitespace_only', 'resolved_characters':1}])
        for x in v['all_rejections']:
            self.assertIsNone(x['numeric_score'])
            self.assertFalse(x['repair_or_rejudge'])
            self.assertFalse(x['semantic_disagreement_proven'])
            self.assertFalse(x['exhaustive_failure_list'])
        self.assertEqual(p['remaining_original_rows'], 226)
        self.assertEqual(p['remaining_conditionally_eligible'], 215)
        self.assertEqual(len(p['blocked_dependencies']), 11)
        self.assertEqual(len(p['newly_blocked_dependencies']), 3)
        self.assertEqual(p['remaining_conditionally_eligible'] + len(p['blocked_dependencies']), 226)
        inherited = {x['id'] for x in self.old['window5_decision']['blocked_dependencies']}
        blocked = {x['id'] for x in p['blocked_dependencies']}
        self.assertTrue(inherited <= blocked)
        self.assertEqual({x['id'] for x in p['newly_blocked_dependencies']}, blocked - inherited)
        window_jobs = {rid for w in self.f['plan']['windows'][5:] for rid in w['job_ids']}
        self.assertEqual({rid for x in v['new_rejections'] for rid in x['direct_later_dependents']} & window_jobs,
                         {x['id'] for x in p['newly_blocked_dependencies']})

    def test_controls_unchanged_confirmation_exposure_preserved(self):
        v = self.v
        for key in v['controls']:
            if not key.startswith('new_'):
                self.assertEqual(v['controls'][key], self.old['controls'][key])
        self.assertEqual(v['controls']['new_records'], [])
        self.assertEqual(v['job_coverage']['control_first'], {'planned': 64, 'accepted': 64})
        self.assertEqual(v['historical_confirmation_exposure'], self.old['confirmation_exposure'])
        exposures = v['new_confirmation_exposures_in_window5']
        self.assertEqual(len(exposures), 20)
        self.assertTrue(all(x['family_id'] == 'HC-MT-REASON-030' and not x['candidate_text_in_readout'] for x in exposures))
        self.assertEqual(v['confirmation_exposure']['records'], self.old['confirmation_exposure']['records'] + self.old['confirmation_exposure']['new_records'] + exposures)
        self.assertEqual(v['confirmation_exposure']['first_exposure_in_window'], 2)
        self.assertEqual(v['confirmation_exposure']['complete_two_turn_candidate_conversations'], 20)
        self.assertFalse(v['confirmation_exposure']['post_exposure_tuning_allowed'])
        self.assertFalse(v['confirmation_exposure']['reuse_as_unexposed_under_new_design_allowed'])

    def test_original_window6_binding_and_no_refill(self):
        p = self.p; spec = self.f['plan']['windows'][5]
        self.assertEqual(p, self.v['window6_decision'])
        self.assertEqual(p['job_ids'], spec['job_ids'])
        self.assertEqual(p['scope_sha256'], spec['scope_sha256'])
        self.assertEqual(p['maximum_new_attempts'], 60)
        self.assertEqual(p['starting_physical_requests'], 2126)
        self.assertEqual(p['maximum_cumulative_attempts'], 2186)
        self.assertEqual(p['by_kind'], {'judge_first': 14, 'control_repeat': 8, 'judge_repeat': 38})
        self.assertEqual([x['window_number'] for x in p['previous']], [1, 2, 3, 4, 5])
        self.assertEqual(p['previous'][-1]['tree_sha256'], r.TREE)
        self.assertEqual(p['conditionally_eligible_in_this_window'] + len(p['blocked_in_this_window']), 60)
        self.assertEqual(p['immediately_dependency_eligible'], 60)
        self.assertEqual(p['blocked_in_this_window'], [])
        self.assertEqual([(w['window_number'],w['conditionally_eligible']) for w in p['remaining_fixed_windows']],
                         [(6,60),(7,60),(8,54),(9,41)])
        self.assertEqual(p['optimistic_full_scores'], {'judge_first:gemini-3.8-flash':159,
                         'judge_repeat:gemini-3.8-flash':39,'judge_first:MiniMax-M3':134,'judge_repeat:MiniMax-M3':30})
        self.assertEqual(sum(w['conditionally_eligible'] for w in p['remaining_fixed_windows']), p['remaining_conditionally_eligible'])
        self.assertTrue(all(not w['refill_allowed'] for w in p['remaining_fixed_windows']))

    def test_cost_conservation_and_expiry(self):
        p = self.p; v = self.v['spending']
        self.assertEqual(Decimal(v['incremental_known_estimate_usd']), Decimal('0.790090'))
        self.assertEqual(Decimal(v['known_cumulative_estimate_usd']), Decimal('20.284594') + Decimal('0.790090'))
        self.assertEqual(Decimal(p['starting_monitoring_usd']), Decimal('21.074684') + Decimal('5'))
        self.assertEqual(Decimal(p['monitoring_headroom_usd']), Decimal('8.925316'))
        for scope in ('cost_scenarios', 'conditional_cost_scenarios', 'remaining_cost_scenarios'):
            for x in p[scope].values():
                self.assertEqual(Decimal(x['cumulative_monitored_scenario_usd']), Decimal(p['starting_monitoring_usd']) + Decimal(x['incremental_estimated_usd']))
        self.assertEqual(p['latest_expiry'], '2026-11-02T16:07:23Z')
        self.assertEqual(p['maximum_elapsed_seconds'], 3600)
        self.assertFalse(p['hard_billing_cap'])
        self.assertFalse(v['reserve_is_charge_bound'])

    def test_no_paid_authority_or_promotion(self):
        with self.assertRaises(ValueError):
            r.s.validate(self.f, self.p, 'live', self.p['prepared_at'])
        self.assertFalse(self.p['paid_authority'])
        self.assertEqual(self.p['live_allowance'], 0)
        self.assertFalse(self.p['approval_created'])
        self.assertFalse(self.p['writer_started'])
        for k in ('calibration_complete', 'clinical_validation', 'score_fitting', 'scoring_changed', 'successor_authorized'):
            self.assertFalse(self.v[k])
        self.assertIsNone(self.v['headline_mean'])
        self.assertIsNone(self.v['ranking'])
        self.assertEqual(self.v['holds_released'], 0)


if __name__ == '__main__':
    unittest.main()
