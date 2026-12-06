"""Small saved-report checks; no transport or whole execution rehearsal."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import unittest

from scripts import broad_readout_s94_window3 as r

ROOT=Path(__file__).resolve().parents[1]


class Window3ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v=r.s.read(ROOT/'data/audit/s94_window3_closed_readout.json')
        cls.p=r.s.read(ROOT/'data/audit/s94_window4_decision_packet.json')
        cls.f=r.s.read(ROOT/r.s.FREEZE)

    def test_closed_and_preserved(self):
        v=self.v
        r.prior.closed(v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')})
        self.assertEqual(v['replay']['tree_sha256'],r.TREE)
        self.assertEqual(v['new_outcomes'],{'accepted':56,'rejected':4})
        self.assertEqual(v['combined_outcomes'],{'accepted':868,'rejected':21,'excluded':1})
        self.assertEqual(v['verification']['frozen_file_count'],462)
        self.assertTrue(v['verification']['historical_sources_unchanged'])

    def test_incomplete_cannot_certify(self):
        v=self.v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')}
        for key,bad in [('report_verified',False),('incomplete_tail','pending'),('journal_open_or_incomplete',True)]:
            x=deepcopy(v);x[key]=bad
            with self.assertRaises(ValueError):r.prior.closed(x)

    def test_coverage_fixed_denominators(self):
        v=self.v
        self.assertEqual(sum(x['planned'] for x in v['job_coverage'].values()),1236)
        self.assertEqual(v['candidate_conversations'],{'complete':140,'unreached':20})
        self.assertEqual([(v['judge_profiles'][j]['complete'],v['judge_profiles'][j]['missing']) for j in r.JUDGES],[(139,21),(119,41)])
        for group in ('by_model','by_language','by_family','by_split'):
            self.assertEqual(sum(x['planned_conversations'] for x in v[group]),160)
            self.assertEqual(sum(x['matched_complete'] for x in v[group]),v['matched_summary']['matched'])
        for kind in ('control_repeat','judge_repeat','sensitivity_B'):
            self.assertEqual(v['job_coverage'][kind].get('accepted',0),0)
        self.assertFalse(v['missing_scores_are_zero'])

    def test_strict_failures_unchanged_nonnumeric(self):
        v=self.v;rows=v['new_rejections']
        self.assertEqual([x['event'] for x in rows],[41,44,52,56])
        self.assertEqual(len(v['historical_rejections']),17);self.assertEqual(len(v['all_rejections']),21)
        self.assertEqual([x['first_failure'] for x in rows],['unknown_or_malformed_reference',
            'unknown_or_malformed_reference','evidence_range_or_turn_invalid','unknown_or_malformed_reference'])
        for row in v['all_rejections']:
            self.assertIsNone(row['numeric_score']);self.assertFalse(row['repair_or_rejudge'])
            self.assertFalse(row['semantic_disagreement_proven']);self.assertFalse(row['exhaustive_failure_list'])
        self.assertTrue(all(x['stage']=='update' for x in rows))
        issue=rows[2]['observed_structural_issues'][0]
        self.assertEqual(issue['row_index'],3);self.assertTrue(issue['reversed_range'])
        self.assertFalse(issue['crosses_assistant_turns']);self.assertFalse(issue['criterion_wrong_scored_turn'])

    def test_confirmation_separate_and_exposed(self):
        c=self.v['confirmation_exposure']
        self.assertEqual(len(c['records']),2);self.assertEqual(len(c['new_records']),18)
        self.assertEqual(c['complete_two_turn_candidate_conversations'],10)
        self.assertEqual(c['complete_first_scores_per_judge'],dict(zip(r.JUDGES,(9,7))))
        self.assertFalse(c['untouched_confirmation']);self.assertFalse(c['post_exposure_tuning_allowed'])
        self.assertFalse(c['reuse_as_unexposed_under_new_design_allowed'])
        rows=self.v['confirmation_score_records'];self.assertEqual(len(rows),40)
        for j in r.JUDGES:self.assertEqual(sum(x['judge']==j for x in rows),20)
        missing=[x for x in rows if x['score'] is None];self.assertEqual(len(missing),24)
        self.assertEqual(len(self.v['controls']['new_records']),2)
        self.assertEqual(self.v['controls']['new_full_scores'],[])

    def test_original_next_scope_and_dependencies(self):
        p=self.p;spec=self.f['plan']['windows'][3]
        self.assertEqual(p,self.v['window4_decision'])
        self.assertEqual(p['job_ids'],spec['job_ids']);self.assertEqual(p['scope_sha256'],spec['scope_sha256'])
        self.assertEqual(p['maximum_new_attempts'],60);self.assertEqual(p['starting_physical_requests'],2006)
        self.assertEqual(p['maximum_cumulative_attempts'],2066)
        self.assertEqual([x['window_number'] for x in p['previous']],[1,2,3])
        self.assertEqual(p['previous'][-1]['tree_sha256'],r.TREE)
        self.assertEqual(p['remaining_original_rows'],346)
        self.assertEqual(p['remaining_conditionally_eligible']+len(p['blocked_dependencies']),346)
        self.assertEqual(sum(x['conditionally_eligible'] for x in p['remaining_fixed_windows']),p['remaining_conditionally_eligible'])
        self.assertEqual(p['blocked_in_this_window'],[])
        self.assertEqual(len(p['blocked_dependencies']),8)
        self.assertEqual(len(p['newly_blocked_dependencies']),4)
        self.assertEqual(p['remaining_conditionally_eligible'],338)
        self.assertEqual([(x['window_number'],len(x['blocked_job_ids'])) for x in p['remaining_fixed_windows']],
                         [(4,0),(5,0),(6,0),(7,0),(8,4),(9,0)])
        self.assertEqual(p['optimistic_full_scores'],{'judge_first:gemini-3.8-flash':159,
            'judge_repeat:gemini-3.8-flash':39,'judge_first:MiniMax-M3':139,'judge_repeat:MiniMax-M3':33})
        self.assertTrue(all(not x['refill_allowed'] for x in p['remaining_fixed_windows']))

    def test_cost_and_expiry(self):
        p=self.p;v=self.v['spending']
        self.assertEqual(Decimal(v['incremental_known_estimate_usd']),Decimal('0.749722'))
        self.assertEqual(Decimal(v['known_cumulative_estimate_usd']),Decimal('18.942352')+Decimal('0.749722'))
        self.assertEqual(Decimal(p['starting_monitoring_usd']),Decimal('19.692074')+Decimal('5'))
        self.assertEqual(Decimal(p['monitoring_headroom_usd']),Decimal('10.307926'))
        for scope in ('cost_scenarios','remaining_cost_scenarios'):
            for c in p[scope].values():self.assertEqual(Decimal(c['cumulative_monitored_scenario_usd']),Decimal(p['starting_monitoring_usd'])+Decimal(c['incremental_estimated_usd']))
        self.assertEqual(p['latest_expiry'],'2026-11-02T16:07:23Z')
        self.assertFalse(v['reserve_is_charge_bound']);self.assertFalse(p['hard_billing_cap'])

    def test_proposal_not_paid_authority_or_scientific_pass(self):
        with self.assertRaises(ValueError):r.s.validate(self.f,self.p,'live',self.p['prepared_at'])
        self.assertFalse(self.p['paid_authority']);self.assertEqual(self.p['live_allowance'],0)
        self.assertFalse(self.p['approval_created']);self.assertFalse(self.p['writer_started'])
        for k in ('calibration_complete','clinical_validation','score_fitting','scoring_changed','successor_authorized'):self.assertFalse(self.v[k])
        self.assertIsNone(self.v['headline_mean']);self.assertIsNone(self.v['ranking'])
        self.assertEqual(self.v['holds_released'],0)


if __name__=='__main__':unittest.main()
