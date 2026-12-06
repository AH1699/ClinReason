"""Bounded saved-output checks only; no writer, model call or new experiment."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import unittest

from scripts import broad_readout_s94_window6 as r

ROOT=Path(__file__).resolve().parents[1]


class Window6ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v=r.s.read(ROOT/'data/audit/s94_window6_closed_readout.json')
        cls.p=r.s.read(ROOT/'data/audit/s94_window7_decision_packet.json')
        cls.old=r.s.read(ROOT/'data/audit/s94_window5_closed_readout.json')
        cls.f=r.s.read(ROOT/r.s.FREEZE)

    def test_terminal_conservation_and_no_live_mutations(self):
        v=self.v
        r.prior.closed(v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')})
        self.assertEqual(v['new_outcomes'],{'accepted':60,'skipped':3})
        self.assertEqual(v['combined_outcomes'],{'accepted':1043,'rejected':26,'excluded':1,'skipped':3})
        self.assertEqual(v['replay']['cumulative_reserved_attempts'],2186)
        self.assertEqual(v['replay']['tree_sha256'],r.TREE)
        self.assertEqual(v['verification']['live_path_counts_before'],v['verification']['live_path_counts_after'])
        self.assertEqual(sum(v['new_by_kind'].values()),60)
        self.assertEqual(v['new_by_kind'],{'judge_first':14,'control_repeat':8,'judge_repeat':38})

    def test_incomplete_cannot_be_final(self):
        value=self.v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')}
        for key,bad in [('report_verified',False),('journal_open_or_incomplete',True),('incomplete_tail','pending')]:
            changed=deepcopy(value);changed[key]=bad
            with self.subTest(key=key),self.assertRaises(ValueError):r.prior.closed(changed)

    def test_first_and_repeat_coverage_groups(self):
        v=self.v
        self.assertEqual([v['judge_profiles'][j]['complete'] for j in r.JUDGES],[159,134])
        self.assertEqual([v['repeat_profiles'][j]['complete'] for j in r.JUDGES],[10,7])
        self.assertEqual(len(v['missing_scores']['first']),27)
        self.assertTrue(all(x['permanent_under_no_retry_design'] for x in v['missing_scores']['first']))
        self.assertEqual(sum(x['planned'] for x in v['job_coverage'].values()),1236)
        self.assertEqual(sum(sum(n for k,n in x.items() if k!='planned') for x in v['job_coverage'].values()),1236)
        for prefix,profiles,total in [('',v['judge_profiles'],160),('repeat_',v['repeat_profiles'],40)]:
            for name in ('by_model','by_language','by_family','by_split'):
                rows=v[prefix+name]
                self.assertEqual(sum(x['planned_conversations'] for x in rows),total)
                for j in r.JUDGES:
                    self.assertEqual(sum(x['judges'][j]['complete'] for x in rows),profiles[j]['complete'])

    def test_inherited_records_never_repaired(self):
        for key in ('all_rejections','excluded_unknown','holds','candidate_conversations','candidate_by_split'):
            self.assertEqual(self.v[key],self.old[key])
        self.assertEqual(len(self.v['all_rejections']),26)
        self.assertEqual(self.v['new_rejections'],[])
        self.assertEqual(self.v['controls']['inherited_first_readout'],self.old['controls'])
        self.assertEqual(self.v['confirmation_exposure']['records'],self.old['confirmation_exposure']['records'])
        self.assertEqual(self.v['confirmation_exposure']['new_records'],self.old['confirmation_exposure']['new_records'])
        old={x['id'] for x in self.old['window6_decision']['blocked_dependencies']}
        self.assertEqual(old,{x['job_id'] for x in self.v['new_dependency_skips']}|{x['id'] for x in self.p['blocked_dependencies']})

    def test_repeat_payloads_vectors_and_prefix(self):
        v=self.v['repeat_stability']
        self.assertEqual(len(v['payload_bindings']),46)
        self.assertTrue(all(x['same_request_bytes'] and x['same_answer_and_reference_packet'] for x in v['payload_bindings']))
        stats=[v['candidate_by_judge'][j] for j in r.JUDGES]
        self.assertEqual([x['complete_pairs'] for x in stats],[10,7])
        self.assertEqual([x['exact_scores'] for x in stats],[9,5])
        self.assertEqual([x['pass_flips'] for x in stats],[0,0])
        self.assertEqual([x['max_absolute_gap'] for x in stats],[10,11.67])
        self.assertTrue(all(x['prefix_only'] for x in stats))
        self.assertEqual(len(v['new_control_pairs']),4)
        self.assertTrue(all(x['first_score_numeric_semantics_match'] for x in v['new_control_pairs']))
        self.assertFalse(v['full_repeatability_complete'])

    def test_original_window7_scope_and_pending_readiness(self):
        p=self.p;spec=self.f['plan']['windows'][6]
        self.assertEqual(p,self.v['window7_decision'])
        self.assertEqual(p['job_ids'],spec['job_ids'])
        self.assertEqual(p['scope_sha256'],spec['scope_sha256'])
        self.assertEqual(p['maximum_new_attempts'],60)
        self.assertEqual(p['maximum_cumulative_attempts'],2246)
        self.assertEqual(p['logical_traversal_rows'],61)
        self.assertEqual(len(p['intervening_preexcluded_dependency_skips']),1)
        self.assertEqual(p['immediately_dependency_eligible'],60)
        self.assertEqual(p['blocked_in_this_window'],[])
        self.assertEqual([x['window_number'] for x in p['previous']],[1,2,3,4,5,6])
        self.assertEqual(p['previous'][-1]['tree_sha256'],r.TREE)
        self.assertTrue(p['w6_adapter_rejects_w7_verified'])
        self.assertIsNone(p['execution_protocol_sha256'])
        self.assertFalse(p['launch_ready'])
        self.assertEqual(p['remaining_original_rows'],163)
        self.assertEqual(p['remaining_conditionally_eligible'],155)
        self.assertEqual(len(p['blocked_dependencies']),8)
        self.assertEqual([(x['window_number'],x['conditionally_eligible']) for x in p['remaining_fixed_windows']],[(7,60),(8,54),(9,41)])

    def test_costs_deadline_and_no_paid_authority(self):
        p=self.p;sp=self.v['spending']
        self.assertEqual(Decimal(sp['incremental_known_estimate_usd']),Decimal('0.808486'))
        self.assertEqual(Decimal(sp['known_cumulative_estimate_usd']),Decimal('21.074684')+Decimal('0.808486'))
        self.assertEqual(Decimal(p['starting_monitoring_usd']),Decimal('26.883170'))
        self.assertEqual(Decimal(p['monitoring_headroom_usd']),Decimal('8.116830'))
        for scope in ('cost_scenarios','conditional_cost_scenarios','remaining_cost_scenarios'):
            for x in p[scope].values():
                self.assertEqual(Decimal(x['cumulative_monitored_scenario_usd']),Decimal(p['starting_monitoring_usd'])+Decimal(x['incremental_estimated_usd']))
        self.assertEqual(p['latest_expiry'],'2026-11-03T18:48:19Z')
        for key in ('paid_authority','approval_created','writer_started','hard_billing_cap','automatic_next_window'):
            self.assertFalse(p[key])
        self.assertEqual(p['live_allowance'],0)
        self.assertFalse(sp['reserve_is_charge_bound'])

    def test_no_promotion_or_score_fitting(self):
        for key in ('calibration_complete','clinical_validation','score_fitting','scoring_changed','missing_scores_are_zero','successor_authorized','mean80_completion_gate'):
            self.assertFalse(self.v[key])
        self.assertEqual(self.v['holds_released'],0)
        self.assertIsNone(self.v['headline_mean'])
        self.assertIsNone(self.v['ranking'])


if __name__=='__main__':unittest.main()
