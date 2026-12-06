from copy import deepcopy
import unittest
from benchmark.partner_beta import unified_nonce_reporting_v1 as r


def fixture():
    groups=[]
    for model in r.MODELS:
        rows=[]
        for lang in ('en','zh-Hans'):
            for judge in ('google','minimax'):
                rows.append({'candidate_id':model,'language':lang,'judge':judge,'criterion_id':r.CRITERION,
                  'level':3,'state':'accepted','judge_model':'fixture-'+judge,'settings_sha256':'fixture',
                  'request_id':model+lang+judge,'rationale':'Authored software fixture','evidence':[],'safety_state':'none'})
        groups.append({'collector':{'numeric_criterion_observations':4,'planned_criterion_observations':56,'records':rows,
                      'result':{'raw_overall':{'score':None},'eligible_overall':None,'six_groups':{'fixture':{'score':None}}}}})
    return {'planned_requests':8,'request_outcomes':{'accepted':8},'planned_criterion_observations':112,'selected_reviewable_observations':8,
      'prior_rows_and_audit_prefix_equal':True,'historical_scores_changed':False,'wire_protocol_changed':True,'rubric_changed':False,'groups':groups,
      'stop_reason':'planned_scope_complete','known_conservative_estimate_micro':123456,'token_price_estimate_usd':'0.01','unit_retained_micro':1000000,
      'fresh_retained_micro':8500000,'fresh_available_micro':91500000,'actual_charges_unknown':True,'book_sha256':'fixture','manifest_sha256':'fixture'}


class NonceReportingTests(unittest.TestCase):
    def test_full_selected_subset_keeps_original_missing_denominator(self):
        a=r.analyze(fixture());self.assertEqual((a['numeric_observations'],a['total_missing_observations']),(8,104))
        self.assertEqual(a['judge_pair_counts'],{'matching':4});self.assertEqual(a['language_pair_counts'],{'same':4})
        self.assertFalse(a['old_results_merged']);self.assertIsNone(a['overall_scores'])
    def test_missing_and_null_are_not_zero(self):
        c=fixture();g=c['groups'][0]['collector'];g['records'][0]['level']=None;g['numeric_criterion_observations']-=1
        a=r.analyze(c);self.assertEqual(a['missing_selected_observations'],1);self.assertEqual(a['judge_pair_counts']['incomplete'],1);self.assertNotIn('0',a['level_counts'])
    def test_two_level_gap_stays_visible_and_withheld(self):
        c=fixture();c['groups'][0]['collector']['records'][0]['level']=1;a=r.analyze(c)
        self.assertEqual(a['judge_pair_counts']['withheld_gap_at_least_two'],1);self.assertEqual(len(a['disagreement_queue']),1)
        self.assertIn('not merged or repaired',r.render({'analysis':a}));self.assertIn('未合并旧成绩',r.render({'analysis':a},'zh-Hans'))
    def test_early_stop_keeps_all_missing(self):
        c=fixture();c['request_outcomes']={'unknown':1,'not_dispatched':7};c['groups']=[];a=r.analyze(c)
        self.assertEqual((a['numeric_observations'],a['total_missing_observations']),(0,112));self.assertEqual(len(a['missing_queue']),8)
    def test_duplicate_changed_scope_or_invented_aggregate_fail(self):
        for defect in ('duplicate','criterion','aggregate','count','total'):
            c=fixture();g=c['groups'][0]['collector']
            if defect=='duplicate':g['records'].append(deepcopy(g['records'][0]))
            if defect=='criterion':g['records'][0]['criterion_id']='other'
            if defect=='aggregate':g['result']['raw_overall']['score']=75
            if defect=='count':g['numeric_criterion_observations']=3
            if defect=='total':c['planned_criterion_observations']=8
            with self.assertRaises(ValueError):r.analyze(c)
    def test_budget_preserves_previous_and_adds_estimate_inside_holds(self):
        c=fixture();old={'available_usd':'92.50','known_conservative_estimate_usd':'0.866668','new_reservations_usd':'7.50'}
        w={'current_budget':deepcopy(old),'latest_closed_unit_id':'unified-natural-native-v1'}
        out=r.integrate(w,{'analysis':r.analyze(c),'closeout':c,'observed_at':'fixture'})
        self.assertEqual(out['previous_nonce_budget'],old);self.assertEqual(out['current_budget']['available_usd'],'91.50')
        self.assertEqual(out['current_budget']['known_conservative_estimate_usd'],'0.990124');self.assertEqual(out['current_budget']['combined_retained_exposure_usd'],'157.173258')
