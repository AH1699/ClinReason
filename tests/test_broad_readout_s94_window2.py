"""Minimal saved-data reporting and exact-next-decision checks only."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import unittest

from scripts import broad_readout_s94_window2 as r

ROOT=Path(__file__).resolve().parents[1]


class Window2ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v=r.s.read(ROOT/'data/audit/s94_window2_closed_readout.json')
        cls.p=r.s.read(ROOT/'data/audit/s94_window3_decision_packet.json')
        cls.f=r.s.read(ROOT/r.s.FREEZE)

    def test_closure_and_preservation(self):
        v=self.v
        r.prior.closed(v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')})
        self.assertEqual(v['verification']['journal_tree_sha256'],r.TREE)
        self.assertTrue(v['verification']['all_frozen_bindings_match'])
        self.assertEqual(v['verification']['frozen_file_count'],462)
        self.assertTrue(v['verification']['historical_sources_unchanged'])
        self.assertEqual(v['new_outcomes'],{'accepted':60})
        self.assertEqual(v['combined_outcomes'],{'accepted':812,'rejected':17,'excluded':1})

    def test_unclosed_report_cannot_certify(self):
        value=self.v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')}
        for key,bad in [('report_verified',False),('incomplete_tail','unsettled'),('journal_open_or_incomplete',True)]:
            candidate=deepcopy(value);candidate[key]=bad
            with self.assertRaises(ValueError):r.prior.closed(candidate)

    def test_coverage_conservation_and_no_zero_imputation(self):
        v=self.v
        self.assertEqual(sum(x['planned'] for x in v['job_coverage'].values()),1236)
        self.assertEqual(v['candidate_conversations'],{'complete':130,'initial_only':2,'unreached':28})
        self.assertEqual([(v['judge_profiles'][j]['complete'],v['judge_profiles'][j]['missing']) for j in r.JUDGES],[(130,30),(112,48)])
        for group in ('by_model','by_language','by_family','by_split'):
            self.assertEqual(sum(x['planned_conversations'] for x in v[group]),160)
            self.assertEqual(sum(x['matched_complete'] for x in v[group]),v['matched_summary']['matched'])
            self.assertEqual(sum(x['criterion_or_dimension_disagreements'] for x in v[group]),len(v['criterion_disagreements']))
        self.assertFalse(v['missing_scores_are_zero'])
        self.assertEqual(len(v['historical_rejections']),17)
        self.assertTrue(all(x['numeric_score'] is None for x in v['historical_rejections']))

    def test_confirmation_exposure_is_not_complete_confirmation(self):
        c=self.v['confirmation_exposure']
        self.assertEqual(c['accepted_initial_answers'],2)
        self.assertEqual([x['event'] for x in c['records']],[59,60])
        self.assertEqual([x['reserved_at'] for x in c['records']],['2026-11-02T00:23:23.164370Z','2026-11-02T00:23:38.016939Z'])
        self.assertEqual({x['language'] for x in c['records']},{'en','zh-Hans'})
        self.assertTrue(all(x['model']=='MiniMax-M3.1-Flash' and x['family_id']=='HC-MT-MEDSAFE-024' and x['stage']=='initial' for x in c['records']))
        for e in c['records']:
            for k in ('case_hash','answer_sha256','payload_sha256','raw_capture_sha256','anchors_sha256','protocol_sha256'):
                self.assertEqual(len(e[k]),64)
        self.assertFalse(c['untouched_confirmation']);self.assertFalse(c['post_exposure_tuning_allowed'])
        self.assertFalse(c['reuse_as_unexposed_under_new_design_allowed'])
        self.assertEqual(self.v['candidate_by_split']['confirmation'],{'initial_only':2,'unreached':18})
        confirm=next(x for x in self.v['by_split'] if x['split']=='confirmation')
        self.assertEqual(confirm['matched_complete'],0)
        self.assertTrue(all(x['complete']==0 for x in confirm['judges'].values()))

    def test_control_results_and_missing_repeats(self):
        c=self.v['controls']
        self.assertEqual(len(c['new_records']),12)
        self.assertTrue(all(x['origin']=='S94 window 2' and x['stage']=='update' for x in c['new_records']))
        self.assertEqual(len(c['new_full_scores']),12)
        for judge in r.JUDGES:self.assertEqual(c['coverage'][judge]['control_first'],{'accepted':24,'unreached':8})
        for k in ('control_repeat','judge_repeat','sensitivity_B'):self.assertEqual(self.v['job_coverage'][k].get('accepted',0),0)

    def test_original_next_scope_chain_and_remaining(self):
        p=self.p;spec=self.f['plan']['windows'][2]
        self.assertEqual(p,self.v['window3_decision']);self.assertEqual(p['job_ids'],spec['job_ids'])
        self.assertEqual(len(set(p['job_ids'])),60)
        self.assertEqual(p['scope_sha256'],spec['scope_sha256'])
        self.assertEqual([x['window_number'] for x in p['previous']],[1,2])
        self.assertEqual(p['previous'][-1]['tree_sha256'],r.TREE)
        self.assertEqual(p['maximum_cumulative_attempts'],2006)
        self.assertEqual(p['by_kind'],{'candidate':18,'judge_first':40,'control_first':2})
        self.assertEqual(p['remaining_original_rows'],406)
        self.assertEqual(p['remaining_conditionally_eligible'],402);self.assertEqual(len(p['blocked_dependencies']),4)

    def test_money_and_deadline(self):
        p=self.p;v=self.v['spending']
        self.assertEqual(Decimal(v['incremental_known_estimate_usd']),Decimal('0.670691'))
        self.assertEqual(Decimal(v['known_cumulative_estimate_usd']),Decimal('18.271661')+Decimal(v['incremental_known_estimate_usd']))
        self.assertEqual(Decimal(p['starting_monitoring_usd']),Decimal('18.942352')+Decimal('5'))
        self.assertEqual(Decimal(p['monitoring_headroom_usd']),Decimal('11.057648'))
        for scope in ('cost_scenarios','remaining_cost_scenarios'):
            for c in p[scope].values():self.assertEqual(Decimal(c['cumulative_monitored_scenario_usd']),Decimal(p['starting_monitoring_usd'])+Decimal(c['incremental_estimated_usd']))
        self.assertEqual(p['latest_expiry'],'2026-11-02T16:07:23Z')
        self.assertFalse(v['reserve_is_charge_bound'])

    def test_no_paid_authority_or_scientific_promotion(self):
        with self.assertRaises(ValueError):r.s.validate(self.f,self.p,'live',self.p['prepared_at'])
        self.assertFalse(self.p['paid_authority']);self.assertEqual(self.p['live_allowance'],0)
        self.assertFalse(self.p['approval_created']);self.assertFalse(self.p['writer_started'])
        for k in ('calibration_complete','clinical_validation','score_fitting','scoring_changed','successor_authorized'):self.assertFalse(self.v[k])
        self.assertIsNone(self.v['headline_mean']);self.assertIsNone(self.v['ranking']);self.assertEqual(self.v['holds_released'],0)


if __name__=='__main__':unittest.main()
