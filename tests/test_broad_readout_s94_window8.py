"""Offline readout conservation; no transport or writer is invoked."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import unittest

from scripts import broad_readout_s94_window8 as r

ROOT=Path(__file__).resolve().parents[1]


class Window8ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v=r.s.read(ROOT/'data/audit/s94_window8_closed_readout.json')
        cls.p=r.s.read(ROOT/'data/audit/s94_window9_decision_packet.json')
        cls.old=r.s.read(ROOT/'data/audit/s94_window7_closed_readout.json')
        cls.f=r.s.read(ROOT/r.s.FREEZE)

    def test_terminal_conservation_and_no_live_mutations(self):
        v=self.v
        r.prior.closed(v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')})
        self.assertEqual(v['new_outcomes'],{'accepted':53,'rejected':1,'skipped':6})
        self.assertEqual(v['combined_outcomes'],{'accepted':1155,'rejected':28,'excluded':1,'skipped':10})
        self.assertEqual(v['replay']['cumulative_reserved_attempts'],2300)
        self.assertEqual(v['replay']['tree_sha256'],r.TREE)
        self.assertEqual(v['verification']['live_path_counts_before'],v['verification']['live_path_counts_after'])
        self.assertEqual(v['new_by_kind'],{'control_repeat':8,'judge_repeat':46})

    def test_incomplete_cannot_be_final(self):
        value=self.v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')}
        for key,bad in [('report_verified',False),('journal_open_or_incomplete',True),('incomplete_tail','pending')]:
            changed=deepcopy(value);changed[key]=bad
            with self.subTest(key=key),self.assertRaises(ValueError):r.prior.closed(changed)

    def test_fixed_denominators_and_missing_scores(self):
        v=self.v
        self.assertEqual([v['judge_profiles'][j]['complete'] for j in r.JUDGES],[159,134])
        self.assertEqual([v['repeat_profiles'][j]['complete'] for j in r.JUDGES],[28,22])
        self.assertEqual(len(v['missing_scores']['first']),27)
        self.assertEqual(len(v['missing_scores']['repeat']),30)
        self.assertTrue(all(x['permanent_under_no_retry_design'] for x in v['missing_scores']['first']))
        self.assertEqual(sum(x['planned'] for x in v['job_coverage'].values()),1236)
        self.assertEqual(sum(sum(n for k,n in x.items() if k!='planned') for x in v['job_coverage'].values()),1236)
        for prefix,profiles,total in [('',v['judge_profiles'],160),('repeat_',v['repeat_profiles'],40)]:
            for name in ('by_model','by_language','by_family','by_split'):
                rows=v[prefix+name]
                self.assertEqual(sum(x['planned_conversations'] for x in rows),total)
                for j in r.JUDGES:
                    self.assertEqual(sum(x['judges'][j]['complete'] for x in rows),profiles[j]['complete'])

    def test_inherited_results_and_new_rejection_not_repaired(self):
        for key in ('excluded_unknown','holds','candidate_conversations','candidate_by_split','first_score_records','confirmation_exposure'):
            self.assertEqual(self.v[key],self.old[key])
        self.assertEqual(self.v['all_rejections'][:-1],self.old['all_rejections'])
        self.assertEqual(len(self.v['all_rejections']),28)
        self.assertEqual(len(self.v['new_rejections']),1)
        self.assertIsNone(self.v['new_rejections'][0]['numeric_score'])
        self.assertTrue(self.v['new_rejections'][0]['first_failure_message'])
        self.assertEqual(self.v['controls']['inherited_first_readout'],self.old['controls']['inherited_first_readout'])
        self.assertEqual(self.v['controls']['inherited_repeat_readout'],self.old['controls'])
        old={x['id'] for x in self.old['window8_decision']['blocked_dependencies']}
        self.assertEqual(old,{x['job_id'] for x in self.v['new_dependency_skips']}|{x['id'] for x in self.p['blocked_dependencies']})

    def test_repeat_payload_bindings_separate_from_valid_judgments(self):
        v=self.v['repeat_stability']
        self.assertEqual(len(v['payload_bindings']),54)
        self.assertEqual(len(v['stage_comparisons']),53)
        self.assertEqual(v['rejected_stage_vectors_omitted'],1)
        self.assertTrue(all(x['same_request_bytes'] and x['same_answer_and_reference_packet'] for x in v['payload_bindings']))
        stats=[v['candidate_by_judge'][j] for j in r.JUDGES]
        self.assertEqual([x['complete_pairs'] for x in stats],[28,22])
        self.assertTrue(all(0 <= x['exact_scores'] <= x['complete_pairs'] for x in stats))
        self.assertTrue(all(0 <= x['pass_flips'] <= x['complete_pairs'] for x in stats))
        self.assertTrue(all(x['max_absolute_gap'] >= 0 for x in stats))
        self.assertTrue(all(x['prefix_only'] for x in stats))
        self.assertEqual(len(v['new_control_pairs']),4)
        self.assertEqual(len(v['inherited_control_repeat_pairs']),12)
        self.assertFalse(v['full_repeatability_complete'])

    def test_original_window9_scope_no_refill_and_proposal_only(self):
        p=self.p;spec=self.f['plan']['windows'][8]
        self.assertEqual(p,self.v['window9_decision'])
        self.assertEqual(p['job_ids'],spec['job_ids'])
        self.assertEqual(p['scope_sha256'],spec['scope_sha256'])
        self.assertEqual(p['maximum_new_attempts'],42)
        self.assertEqual(p['maximum_cumulative_attempts'],2348)
        self.assertEqual(p['logical_traversal_rows'],42)
        self.assertEqual(p['effective_maximum_paid_requests_without_refill'],41)
        self.assertEqual(p['effective_cumulative_if_all_eligible_attempted'],2341)
        self.assertEqual(len(p['blocked_in_this_window']),1)
        self.assertEqual([x['window_number'] for x in p['previous']],[1,2,3,4,5,6,7,8])
        self.assertEqual(p['previous'][-1]['tree_sha256'],r.TREE)
        self.assertTrue(p['w8_adapter_rejects_w9_verified'])
        self.assertIsNone(p['execution_protocol_sha256'])
        self.assertFalse(p['launch_ready'])
        self.assertEqual(p['remaining_original_rows'],42)
        self.assertEqual(p['remaining_conditionally_eligible'],41)
        self.assertEqual([(x['window_number'],x['conditionally_eligible']) for x in p['remaining_fixed_windows']],[(9,41)])

    def test_costs_expiry_and_zero_paid_authority(self):
        p=self.p;sp=self.v['spending']
        self.assertEqual(Decimal(sp['incremental_known_estimate_usd']),Decimal('0.787349'))
        self.assertEqual(Decimal(sp['known_cumulative_estimate_usd']),Decimal('23.353910'))
        self.assertEqual(Decimal(p['starting_monitoring_usd']),Decimal('28.353910'))
        self.assertEqual(Decimal(p['monitoring_headroom_usd']),Decimal('6.646090'))
        for scope in ('cost_scenarios','conditional_cost_scenarios','remaining_cost_scenarios'):
            for x in p[scope].values():
                self.assertEqual(Decimal(x['cumulative_monitored_scenario_usd']),Decimal(p['starting_monitoring_usd'])+Decimal(x['incremental_estimated_usd']))
        self.assertEqual(p['latest_expiry'],'2026-11-03T18:48:19Z')
        for key in ('paid_authority','approval_created','writer_started','hard_billing_cap','automatic_next_window'):
            self.assertFalse(p[key])
        self.assertEqual(p['live_allowance'],0)

    def test_no_promotion_or_score_fitting(self):
        for key in ('calibration_complete','clinical_validation','score_fitting','scoring_changed','missing_scores_are_zero','successor_authorized','mean80_completion_gate'):
            self.assertFalse(self.v[key])
        self.assertEqual(self.v['holds_released'],0)
        self.assertIsNone(self.v['headline_mean']);self.assertIsNone(self.v['ranking'])

    def test_exact_new_structural_failure_and_last_window(self):
        x=self.v['new_rejections'][0]
        self.assertEqual(x['event'],27)
        self.assertEqual(x['model'],'MiniMax-M3')
        self.assertEqual(x['first_failure_message'],'Unknown or malformed compact reference')
        self.assertFalse(x['semantic_disagreement_proven'])
        self.assertFalse(x['exhaustive_failure_list'])
        self.assertFalse(x['repair_or_rejudge'])
        self.assertEqual([(i['field'],i['row_index']) for i in x['observed_structural_issues']],
            [('criterion_assessments',2),('criterion_assessments',3),('criterion_assessments',4),('dimension_observations',2)])
        self.assertEqual(self.p['later_windows'],[])
        self.assertFalse(self.p['automatic_next_window'])


if __name__=='__main__':unittest.main()
