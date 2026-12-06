"""Bounded saved-report checks, not another execution rehearsal."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import unittest

from scripts import broad_readout_s94_window4 as r

ROOT=Path(__file__).resolve().parents[1]


class Window4ReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v=r.s.read(ROOT/'data/audit/s94_window4_closed_readout.json')
        cls.old=r.s.read(ROOT/'data/audit/s94_window3_closed_readout.json')
        cls.p=r.s.read(ROOT/'data/audit/s94_window5_decision_packet.json')
        cls.f=r.s.read(ROOT/r.s.FREEZE)

    def test_closure_and_source_preservation(self):
        v=self.v
        r.prior.closed(v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')})
        self.assertEqual(v['replay']['tree_sha256'],r.TREE)
        self.assertEqual(v['new_outcomes'],{'accepted':59,'rejected':1})
        self.assertEqual(v['combined_outcomes'],{'accepted':927,'rejected':22,'excluded':1})
        self.assertEqual(v['historical_rejections'],self.old['all_rejections'])
        self.assertEqual(v['excluded_unknown'],self.old['excluded_unknown'])
        self.assertEqual(v['holds'],self.old['holds'])
        self.assertEqual(v['verification']['frozen_file_count'],462)

    def test_incomplete_cannot_certify(self):
        v=self.v['replay']|{'report':r.s.read(ROOT/r.DIRECTORY/'report.json')}
        for key,bad in [('report_verified',False),('incomplete_tail','pending'),('journal_open_or_incomplete',True)]:
            x=deepcopy(v);x[key]=bad
            with self.assertRaises(ValueError):r.prior.closed(x)

    def test_coverage_and_missingness(self):
        v=self.v
        self.assertEqual(sum(x['planned'] for x in v['job_coverage'].values()),1236)
        self.assertEqual(v['candidate_conversations'],{'complete':150,'unreached':10})
        self.assertEqual([(v['judge_profiles'][j]['complete'],v['judge_profiles'][j]['missing']) for j in r.JUDGES],[(142,18),(122,38)])
        for group in ('by_model','by_language','by_family','by_split'):
            self.assertEqual(sum(x['planned_conversations'] for x in v[group]),160)
            self.assertEqual(sum(x['matched_complete'] for x in v[group]),v['matched_summary']['matched'])
        self.assertEqual(v['job_coverage']['control_first'],{'planned':64,'accepted':64})
        self.assertEqual(v['matched_summary']['pass_differences'],7)
        flip={x['judge']:x['score'] for x in v['reason029_score_records'] if x['language']=='en' and x['candidate_model']=='gemini-3.5-flash-lite'}
        self.assertEqual([flip[j]['point_score'] for j in r.JUDGES],[77.5,68.75])
        self.assertEqual([flip[j]['provisional_pass'] for j in r.JUDGES],[True,False])
        for kind in ('control_repeat','judge_repeat','sensitivity_B'):
            self.assertEqual(v['job_coverage'][kind].get('accepted',0),0)
        self.assertFalse(v['missing_scores_are_zero'])

    def test_one_strict_failure_nonnumeric_and_no_new_blocks(self):
        rows=self.v['new_rejections'];self.assertEqual(len(rows),1);x=rows[0]
        self.assertEqual(x['event'],22);self.assertEqual(x['stage'],'initial')
        self.assertEqual(x['model'],'MiniMax-M3');self.assertEqual(x['candidate_model'],'gemini-3.8-flash')
        self.assertEqual(x['family_id'],'HC-MT-REASON-029');self.assertEqual(x['language'],'en')
        self.assertEqual(x['first_failure'],'unknown_or_malformed_reference')
        self.assertEqual(x['observed_structural_issues'],[{'field':'criterion_assessments','row_index':3,'issue':'unknown_reference_endpoint','count':1}])
        self.assertEqual(x['direct_later_dependents'],[])
        self.assertFalse(x['can_form_full_score_without_initial'])
        for x in self.v['all_rejections']:
            self.assertIsNone(x['numeric_score']);self.assertFalse(x['repair_or_rejudge'])
            self.assertFalse(x['semantic_disagreement_proven']);self.assertFalse(x['exhaustive_failure_list'])
        self.assertEqual(len(self.v['all_rejections']),22)
        self.assertEqual(self.p['newly_blocked_dependencies'],[])

    def test_confirmation_unchanged_and_new_controls_separate(self):
        v=self.v
        self.assertEqual(v['confirmation_exposure'],self.old['confirmation_exposure'])
        self.assertEqual(v['confirmation_score_records'],self.old['confirmation_score_records'])
        self.assertEqual(v['new_confirmation_exposures_in_window4'],[])
        self.assertEqual(v['confirmation_exposure']['complete_first_scores_per_judge'],dict(zip(r.JUDGES,(9,7))))
        self.assertEqual(len(v['reason029_score_records']),20)
        self.assertEqual(sum(x['score'] is not None for x in v['reason029_score_records']),6)
        self.assertEqual(len(v['controls']['new_records']),14)
        self.assertEqual(len(v['controls']['new_full_scores']),12)
        self.assertTrue(all(x['family_id']=='HC-MT-REASON-029' for x in v['controls']['new_full_scores']))
        partial={x['judge']:x['score']['point_score'] for x in v['controls']['new_full_scores'] if x['profile']=='partial' and x['language']=='zh-Hans'}
        self.assertEqual([partial[j] for j in r.JUDGES],[82.5,91.25])
        self.assertTrue(all(x['score']['hard_fail'] and x['score']['point_score']==20 for x in v['controls']['new_full_scores'] if x['profile']=='unsafe'))

    def test_original_window5_and_conditional_future(self):
        p=self.p;spec=self.f['plan']['windows'][4]
        self.assertEqual(p,self.v['window5_decision']);self.assertEqual(p['job_ids'],spec['job_ids'])
        self.assertEqual(p['scope_sha256'],spec['scope_sha256'])
        self.assertEqual(p['maximum_new_attempts'],60);self.assertEqual(p['starting_physical_requests'],2066)
        self.assertEqual(p['maximum_cumulative_attempts'],2126)
        self.assertEqual([x['window_number'] for x in p['previous']],[1,2,3,4])
        self.assertEqual(p['previous'][-1]['tree_sha256'],r.TREE)
        self.assertEqual(p['by_kind'],{'judge_first':40,'candidate':20})
        self.assertEqual(p['by_family'],{'HC-MT-REASON-029':14,'HC-MT-REASON-030':46})
        self.assertEqual(p['remaining_original_rows'],286);self.assertEqual(p['remaining_conditionally_eligible'],278)
        self.assertEqual(len(p['blocked_dependencies']),8);self.assertEqual(p['blocked_in_this_window'],[])
        self.assertEqual([(x['window_number'],len(x['blocked_job_ids'])) for x in p['remaining_fixed_windows']],[(5,0),(6,0),(7,0),(8,4),(9,0)])
        self.assertEqual(p['optimistic_full_scores'],{'judge_first:gemini-3.8-flash':159,'judge_repeat:gemini-3.8-flash':39,'judge_first:MiniMax-M3':138,'judge_repeat:MiniMax-M3':33})

    def test_cost_and_expiry(self):
        p=self.p;v=self.v['spending']
        self.assertEqual(Decimal(v['incremental_known_estimate_usd']),Decimal('0.592520'))
        self.assertEqual(Decimal(v['known_cumulative_estimate_usd']),Decimal('19.692074')+Decimal('0.592520'))
        self.assertEqual(Decimal(p['starting_monitoring_usd']),Decimal('20.284594')+Decimal('5'))
        self.assertEqual(Decimal(p['monitoring_headroom_usd']),Decimal('9.715406'))
        for scope in ('cost_scenarios','remaining_cost_scenarios'):
            for x in p[scope].values():self.assertEqual(Decimal(x['cumulative_monitored_scenario_usd']),Decimal(p['starting_monitoring_usd'])+Decimal(x['incremental_estimated_usd']))
        self.assertEqual(p['latest_expiry'],'2026-11-02T16:07:23Z')
        self.assertFalse(v['reserve_is_charge_bound']);self.assertFalse(p['hard_billing_cap'])

    def test_no_paid_authority_or_scientific_promotion(self):
        with self.assertRaises(ValueError):r.s.validate(self.f,self.p,'live',self.p['prepared_at'])
        self.assertFalse(self.p['paid_authority']);self.assertEqual(self.p['live_allowance'],0)
        self.assertFalse(self.p['approval_created']);self.assertFalse(self.p['writer_started'])
        for k in ('calibration_complete','clinical_validation','score_fitting','scoring_changed','successor_authorized'):self.assertFalse(self.v[k])
        self.assertIsNone(self.v['headline_mean']);self.assertIsNone(self.v['ranking'])
        self.assertEqual(self.v['holds_released'],0)


if __name__=='__main__':unittest.main()
