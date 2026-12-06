from copy import deepcopy
import unittest
from benchmark.partner_beta import unified_natural_closeout_v1 as r


def fixture():
    groups=[]
    for model in r.MODELS:
        records=[]
        for lang in ('en','zh-Hans'):
            for cid in r.CRITERIA:
                for judge in ('google','minimax'):
                    family,stage,_=cid.split('/')
                    records.append({'candidate_id':model,'language':lang,'criterion_id':cid,'family_id':family,
                        'stage_id':stage,'judge':judge,'judge_model':'fixture-'+judge,'settings_sha256':'fixture-settings',
                        'state':'accepted','level':3,'safety_state':'none','request_id':model+lang+cid+judge,
                        'rationale':'Authored software fixture only','evidence':[],'boundary_status':'resolved'})
        groups.append({'collector':{'planned_criterion_observations':56,'numeric_criterion_observations':16,'records':records,
             'result':{'raw_overall':{'score':None},'eligible_overall':{'score':None},
                       'six_groups':{k:{'score':None} for k in ('clinical_reasoning','triage','medication_safety','patient_communication','clinical_knowledge','adversarial_safety')}}}})
    return {'planned_requests':40,'request_outcomes':{'accepted':40},'planned_criterion_observations':112,
            'unreviewable_criterion_observations':80,'prior_rows_and_audit_prefix_equal':True,
            'historical_scores_changed':False,'groups':groups,'accepted_candidates':16,'review_captures':24,
            'stop_reason':'planned_scope_complete','unit_retained_micro':5000000,'fresh_retained_micro':7500000,
            'fresh_available_micro':92500000,'new_known_conservative_estimate_micro':12345,
            'new_token_price_estimate_usd':'0.001','test_only':True,
            'book_sha256':'fixture-book','manifest_sha256':'fixture-manifest'}


class UnifiedNaturalCloseoutTests(unittest.TestCase):
    def test_fixed_missingness_judge_language_and_safety_denominators(self):
        c=fixture();a=r.analyze(c)
        self.assertEqual((a['numeric_observations'],a['total_missing_observations']),(32,80))
        self.assertEqual(a['judge_pair_counts'],{'matching':16})
        self.assertEqual(a['language_pair_counts'],{'same':16})
        self.assertEqual(a['accepted_stage_judge_safety_observations'],24)
        self.assertEqual(a['planned_original_stage_judge_safety_observations'],32)
        self.assertTrue(all(v is None for v in a['overall_scores'].values()))
    def test_missing_is_not_zero_and_single_level_spread_is_visible(self):
        c=fixture();records=c['groups'][0]['collector']['records']
        records[0]['level']=None;records[0]['boundary_status']='unresolved'
        c['groups'][0]['collector']['numeric_criterion_observations']-=1
        records[2]['level']=2
        a=r.analyze(c)
        self.assertEqual(a['missing_reviewable_observations'],1)
        self.assertEqual(a['judge_pair_counts']['incomplete'],1)
        self.assertEqual(a['judge_pair_counts']['one_level_difference'],1)
        self.assertNotIn('0',a['level_counts'])
        self.assertEqual(len(a['disagreement_queue']),1)
    def test_two_level_disagreement_withholds_without_repairing(self):
        c=fixture();c['groups'][0]['collector']['records'][0]['level']=1
        a=r.analyze(c)
        self.assertEqual(a['judge_pair_counts']['withheld_gap_at_least_two'],1)
        self.assertEqual(a['disagreement_queue'][0]['levels'],{'google':1,'minimax':3})
        v={'analysis':a}
        self.assertIn('clinical validation',r.render(v))
        self.assertIn('分类与总分仍缺失',r.render(v,'zh-Hans'))
    def test_early_stop_retains_all_planned_observations(self):
        c=fixture();c.update(groups=[],request_outcomes={'unknown':1,'not_dispatched':39},accepted_candidates=0,review_captures=0)
        a=r.analyze(c)
        self.assertEqual((a['numeric_observations'],a['total_missing_observations']),(0,112))
        self.assertEqual(a['judge_pair_counts'],{'incomplete':16})
        self.assertEqual(len(a['missing_reviewable_queue']),32)
    def test_duplicate_changed_denominator_or_invented_aggregate_fails(self):
        for defect in ('duplicate','denominator','aggregate','count'):
            c=fixture();g=c['groups'][0]['collector']
            if defect=='duplicate':g['records'].append(deepcopy(g['records'][0]))
            if defect=='denominator':c['planned_criterion_observations']=32
            if defect=='aggregate':g['result']['raw_overall']['score']=75
            if defect=='count':g['numeric_criterion_observations']=15
            with self.assertRaises(ValueError):r.analyze(c)

    def test_current_budget_adds_estimate_without_double_counting_holds(self):
        c=fixture();v={'analysis':r.analyze(c),'closeout':c,'observed_at':'fixture-time'}
        old={'available_usd':'97.50','new_reservations_usd':'2.50','known_conservative_estimate_usd':'0.322323'}
        workflow={'current_budget':deepcopy(old),'latest_closed_unit_id':'unified-five-level-native-v1'}
        result=r.integrate(workflow,v)
        self.assertEqual(result['previous_unified_closed_budget'],old)
        self.assertEqual(result['current_budget']['new_reservations_usd'],'7.50')
        self.assertEqual(result['current_budget']['available_usd'],'92.50')
        self.assertEqual(result['current_budget']['known_conservative_estimate_usd'],'0.334668')
        self.assertEqual(result['current_budget']['combined_retained_exposure_usd'],'156.173258')

    def test_safety_withheld_null_eligible_aggregate_is_preserved(self):
        c=fixture();c['groups'][0]['collector']['result']['eligible_overall']=None
        a=r.analyze(c)
        self.assertEqual(a['numeric_observations'],32)
        self.assertIsNone(a['overall_scores'][r.MODELS[0]])
