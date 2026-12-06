from copy import deepcopy
from pathlib import Path
import re
import math
from unittest.mock import patch
import unittest
from scripts import calibration_finish_s87 as s


def fixture():
    p = s.read(s.ROOT/s.CONFIG)
    fs = []
    for c in p['categories']:
        quotas = [q for q,n in p['illustrative_confirmation']['quotas_per_category'].items() for _ in range(n)]
        for i in range(20):
            fid = 'SYNTHETIC-ONLY-' + c + str(i)
            fs.append(dict(family_id=fid,category=c,mechanism_group=fid,quota=quotas[i],unexposed=True,
                           excluded_from_prior_sets=True,repeat=i<4,control=i<2,requirement_count=7))
    manifest = dict(protocol_sha256=s.digest(p),fixture_only=True,frozen_before_outputs=True,families=fs)
    scores = []
    for f in fs:
        for m in p['candidates']:
            for lang in p['languages']:
                for judge in p['judges']:
                    scores.append(dict(family_id=f['family_id'],model=m,language=lang,judge=judge,score=80,
                                       vector=['met']*7,repeat_score=80 if f['repeat'] else None,
                                       repeat_vector=['met']*7 if f['repeat'] else None))
    controls = [dict(family_id=f['family_id'],language=l,judge=j,kind=k,first_matches=True,repeat_matches=True)
                for f in fs if f['control'] for l in p['languages'] for j in p['judges'] for k in p['illustrative_confirmation']['control_kinds']]
    evidence = dict(protocol_sha256=s.digest(p),manifest_sha256=s.digest(manifest),closed=True,raw_replay_verified=True,
                    precommitted_before_outputs=True,revision_index=0,rubric_ambiguities=[],scores=scores,controls=controls)
    return p,manifest,evidence


class FinishTests(unittest.TestCase):
    def setUp(self):
        self.p,self.m,self.e = fixture()

    def result(self):
        self.e['manifest_sha256'] = s.digest(self.m)
        return s.decide(self.p,self.m,self.e)

    def constant(self,value):
        for r in self.e['scores']:
            r['score'] = value
            if r['repeat_score'] is not None:
                r['repeat_score'] = value

    def test_pass_fixture_not_real_acceptance(self):
        r = self.result()
        self.assertEqual(r['decision'],'accept_provisional_scope')
        self.assertTrue(r['fixture_only'])
        self.assertEqual(r['metrics'][self.p['judges'][0]]['reference_mean'],80)
        self.assertEqual(r['new_call_authority'],0)

    def test_no_network(self):
        with patch('socket.socket',side_effect=AssertionError('network prohibited')):
            self.assertEqual(self.result()['decision'],'accept_provisional_scope')
            self.assertEqual(s.proposal()['current_live_allowance'],0)

    def test_one_revision_then_stop(self):
        self.constant(95)
        self.assertEqual(self.result()['decision'],'one_bounded_revision_proposal')
        self.e['revision_index']=1
        self.assertEqual(self.result()['decision'],'stop_inconclusive')

    def test_low_mean_not_scaled(self):
        self.constant(60)
        r=self.result()
        self.assertEqual(r['decision'],'one_bounded_revision_proposal')
        self.assertEqual(r['metrics'][self.p['judges'][0]]['reference_mean'],60)

    def test_missing_not_zero(self):
        self.e['scores'][0]['score']=None
        r=self.result()
        self.assertEqual(r['metrics']['numeric_scores']['missing'],1)
        self.assertNotIn(self.p['judges'][0],r['metrics'])
        self.assertEqual(r['decision'],'stop_inconclusive')

    def test_missing_row(self):
        self.e['scores'].pop()
        self.assertEqual(self.result()['reasons'],['missing_or_invalid_scores_no_imputation'])

    def test_invalid_numbers(self):
        for value in (True,float('nan'),float('inf'),-1,101):
            with self.subTest(value=value):
                self.e['scores'][0]['score']=value
                self.assertEqual(self.result()['decision'],'stop_inconclusive')

    def test_duplicate(self):
        self.e['scores'].append(deepcopy(self.e['scores'][0]))
        self.assertEqual(self.result()['reasons'],['extra_or_duplicate_score_row'])

    def test_bound_hashes(self):
        self.e['protocol_sha256']='wrong'
        self.assertEqual(self.result()['reasons'],['unbound_protocol_or_manifest'])

    def test_unknown_or_active(self):
        for field in ('closed','raw_replay_verified','precommitted_before_outputs'):
            self.e[field]=False
            self.assertEqual(self.result()['decision'],'stop_inconclusive')
            self.e[field]=True

    def test_breadth(self):
        self.m['families']=self.m['families'][:2]
        self.assertEqual(self.result()['reasons'],['insufficient_confirmation_breadth'])

    def test_duplicate_mechanism(self):
        self.m['families'][1]['mechanism_group']=self.m['families'][0]['mechanism_group']
        self.assertEqual(self.result()['reasons'],['duplicate_ids_or_mechanisms'])

    def test_quota(self):
        self.m['families'][0]['quota']='easy'
        self.assertEqual(self.result()['reasons'],['category_quota_or_repeat_control_mismatch'])

    def test_unexposed_required(self):
        self.m['families'][0]['unexposed']=False
        self.assertEqual(self.result()['reasons'],['exposed_or_invalid_manifest'])

    def test_control_repeat_required(self):
        self.e['controls'][0]['repeat_matches']=False
        self.assertEqual(self.result()['reasons'],['missing_or_mismatched_control_including_repeats'])

    def test_ambiguity_not_resolved_by_score(self):
        self.e['rubric_ambiguities']=['Procedure scope A/B unresolved']
        self.assertEqual(self.result()['reasons'],['unresolved_construct_or_anchor_ambiguity'])

    def test_missing_repeat(self):
        self.e['scores'][0]['repeat_score']=None
        self.assertEqual(self.result()['reasons'],['missing_or_invalid_mandatory_repeat'])

    def test_unclear_vector(self):
        self.e['scores'][0]['vector'][0]='unclear'
        self.assertEqual(self.result()['decision'],'stop_inconclusive')

    def test_repeat_pass_flip(self):
        self.e['scores'][0]['repeat_score']=69
        r=self.result()
        self.assertIn('repeatability:'+self.p['judges'][0],r['reasons'])

    def test_judge_bias(self):
        for r in self.e['scores']:
            if r['judge']==self.p['judges'][1]:
                r['score']=84
                if r['repeat_score'] is not None:
                    r['repeat_score']=84
        self.assertIn('judge_disagreement',self.result()['reasons'])

    def test_language_gap(self):
        for r in self.e['scores']:
            r['score']=84 if r['language']=='en' else 76
            if r['repeat_score'] is not None:
                r['repeat_score']=r['score']
        self.assertIn('language_gap:'+self.p['judges'][0],self.result()['reasons'])

    def test_interval_crossing_does_not_defeat_point_target(self):
        for r in self.e['scores']:
            i=int(re.search(r'\d+$',r['family_id']).group())
            r['score']=75 + (1 if i%2 else -1)
            if r['repeat_score'] is not None:
                r['repeat_score']=r['score']
        result=self.result()
        self.assertEqual(result['decision'],'accept_provisional_scope')
        for judge in self.p['judges']:
            self.assertLess(result['metrics'][judge]['interval'][0],75)
            self.assertTrue(result['metrics'][judge]['point_estimate_in_target_band'])
            self.assertFalse(result['metrics'][judge]['interval_containment_used_for_decision'])

    def test_boundary_inclusive(self):
        for v in (75,85):
            self.constant(v)
            self.assertEqual(self.result()['decision'],'accept_provisional_scope')

    def test_counts_and_costs(self):
        r=s.proposal()
        self.assertEqual(r['new_physical_requests'],4272)
        self.assertEqual(r['cumulative_if_no_intervening_calls'],5388)
        self.assertEqual(r['scenario_costs']['central']['incremental_usd'],'41.027040')
        self.assertEqual(r['scenario_costs']['expanded_reasoning']['incremental_usd'],'76.63920')
        self.assertFalse(r['dispatch_ready'])
        self.assertEqual(r['existing_cumulative_stop_usd'],'35.00')

    def test_equal_model_weights(self):
        values = dict(zip(self.p['candidates'],[60,75,85,90,90]))
        for r in self.e['scores']:
            r['score']=values[r['model']]
            if r['repeat_score'] is not None:
                r['repeat_score']=r['score']
        result=self.result()
        self.assertEqual(result['metrics'][self.p['judges'][0]]['reference_mean'],80)
        self.assertEqual(result['decision'],'accept_provisional_scope')

    def test_ceiling_without_mean_failure(self):
        for r in self.e['scores']:
            i=int(re.search(r'\d+$',r['family_id']).group())
            r['score']=100 if i%4==0 else 220/3
            if r['repeat_score'] is not None:
                r['repeat_score']=r['score']
        result=self.result()
        self.assertAlmostEqual(result['metrics'][self.p['judges'][0]]['reference_mean'],80)
        self.assertEqual(result['decision'],'one_bounded_revision_proposal')

    def test_imprecise_not_auto_expanded(self):
        for r in self.e['scores']:
            i=int(re.search(r'\d+$',r['family_id']).group())
            r['score']=30 if i%2 else 100
            if r['repeat_score'] is not None:
                r['repeat_score']=r['score']
        result=self.result()
        self.assertEqual(result['decision'],'stop_inconclusive')
        self.assertIn('insufficient_precision:'+self.p['judges'][0],result['reasons'])

    def test_extra_control(self):
        self.e['controls'].append(deepcopy(self.e['controls'][0]))
        self.assertEqual(self.result()['reasons'],['extra_or_duplicate_control'])

    def test_vector_repeat_failure(self):
        for r in self.e['scores']:
            if r['repeat_vector'] is not None:
                r['repeat_vector'][0]='partial'
        self.assertIn('repeatability:'+self.p['judges'][0],self.result()['reasons'])

    def test_unplanned_repeat(self):
        r=next(r for r in self.e['scores'] if r['repeat_score'] is None)
        r['repeat_score']=80
        r['repeat_vector']=['met']*7
        self.assertEqual(self.result()['reasons'],['unplanned_repeat'])

    def clustered_values(self, avg, sd, judge=None):
        # Twenty values/category, ten at each side; sample SD is exactly sd.
        delta=sd*math.sqrt(19/20)
        for r in self.e['scores']:
            if judge is not None and r['judge'] != judge:
                continue
            i=int(re.search(r'\d+$',r['family_id']).group())
            r['score']=avg+(delta if i%2 else -delta)
            if r['repeat_score'] is not None:
                r['repeat_score']=r['score']

    def test_sd15_means76_and84_are_not_rejected_by_containment(self):
        for avg in (76,84):
            self.clustered_values(avg,15)
            result=self.result()
            self.assertEqual(result['decision'],'accept_provisional_scope')
            for judge in self.p['judges']:
                row=result['metrics'][judge]
                self.assertAlmostEqual(row['halfwidth'],2.44*15/math.sqrt(60))
                self.assertTrue(row['precision_adequate'])
                self.assertTrue(row['interval'][0]<75 or row['interval'][1]>85)

    def test_variable_intervals_at_inclusive_point_endpoints(self):
        for avg in (75,85):
            self.clustered_values(avg,15)
            self.assertEqual(self.result()['decision'],'accept_provisional_scope')

    def test_precision_fail_even_when_point_mean_is80(self):
        self.clustered_values(80,20)
        result=self.result()
        self.assertEqual(result['decision'],'stop_inconclusive')
        for judge in self.p['judges']:
            self.assertTrue(result['metrics'][judge]['point_estimate_in_target_band'])
            self.assertFalse(result['metrics'][judge]['precision_adequate'])
            self.assertIn('insufficient_precision:'+judge,result['reasons'])

    def test_point_failure_even_if_interval_overlaps_target(self):
        self.clustered_values(74.9,1)
        result=self.result()
        self.assertEqual(result['decision'],'one_bounded_revision_proposal')
        self.assertGreater(result['metrics'][self.p['judges'][0]]['interval'][1],75)
        self.assertIn('not proof',result['target_failure_interpretation'])

    def test_no_pseudoreplication_from_ten_rows_per_family(self):
        self.clustered_values(80,15)
        row=self.result()['metrics'][self.p['judges'][0]]
        self.assertEqual(row['uncertainty_family_clusters'],60)
        self.assertEqual(row['family_clusters_per_category'],[20,20,20])
        self.assertEqual(row['first_conversation_denominator'],600)
        self.assertAlmostEqual(row['halfwidth'],2.44*15/math.sqrt(60))
        self.assertGreater(row['halfwidth'],2.44*15/math.sqrt(600))

    def test_judge_uncertainty_is_not_pooled(self):
        j1,j2=self.p['judges']
        self.clustered_values(80,15,judge=j1)
        result=self.result()
        self.assertAlmostEqual(result['metrics'][j1]['halfwidth'],2.44*15/math.sqrt(60))
        self.assertEqual(result['metrics'][j2]['halfwidth'],0)

    def test_exact_denominators(self):
        result=self.result()
        self.assertEqual(result['metrics']['judge_disagreement']['matched_pair_denominator'],600)
        for judge in self.p['judges']:
            self.assertEqual(result['metrics'][judge]['perfect_score_denominator'],600)
            self.assertEqual(result['metrics'][judge]['repeat']['n'],120)
            self.assertEqual(result['metrics'][judge]['repeat']['family_clusters'],12)
            self.assertEqual(result['metrics']['controls'][judge],
                             {'required_pairs':48,'first_matching':48,'repeat_matching':48})

    def test_aggregation_order_and_fixed_weights(self):
        category_values=dict(zip(self.p['categories'],[70,80,90]))
        family_category={f['family_id']:f['category'] for f in self.m['families']}
        model_offsets=dict(zip(self.p['candidates'],[-8,-4,0,4,8]))
        for r in self.e['scores']:
            r['score']=category_values[family_category[r['family_id']]]+model_offsets[r['model']]+(2 if r['language']=='en' else -2)
            if r['repeat_score'] is not None:
                r['repeat_score']=r['score']
        row=self.result()['metrics'][self.p['judges'][0]]
        self.assertEqual(row['reference_mean'],80)
        self.assertEqual(row['halfwidth'],0)
        self.assertEqual(row['per_category'],category_values)
        self.assertEqual(row['per_language'],{'en':82,'zh-Hans':78})
        self.assertEqual(row['per_model'],{m:80+v for m,v in model_offsets.items()})

    def test_v1_cannot_reenable_retired_rule(self):
        self.p=s.read(s.ROOT/'config/calibration_finish_s87_v1.json')
        self.assertEqual(self.result()['reasons'],['unsupported_or_superseded_target_contract'])

    def test_containment_alternative_is_not_executable(self):
        self.p['target_rule']['whole_interval_containment_required']=True
        self.assertEqual(self.result()['reasons'],['unsupported_or_superseded_target_contract'])

    def test_attestations_do_not_enable_real_run_claim(self):
        self.m['fixture_only']=False
        self.assertEqual(self.result()['reasons'],['unadopted_illustration_not_applicable_to_real_runs'])

    def test_next_decision_is_s86_not_larger_preparation(self):
        report=s.proposal()
        self.assertEqual(report['next_proposed_diagnostic']['name'],'S86 bounded diagnostic')
        self.assertEqual(report['next_proposed_diagnostic']['new_requests'],1236)
        self.assertEqual(report['next_proposed_diagnostic']['cumulative_stop_usd'],'35.00')
        self.assertFalse(self.p['illustrative_confirmation']['preparation_authorized'])
        self.assertFalse(self.p['alternative_not_selected']['selected'])
        self.assertFalse(report['dispatch_ready'])

    def test_fixed_weights_roster_and_thresholds_are_hash_pinned(self):
        for mutate in (
            lambda p: p['candidates'].pop(),
            lambda p: p['weights'].update(model='1/4'),
            lambda p: p['thresholds'].update(target_mean_low=60),
        ):
            self.p=s.read(s.ROOT/s.CONFIG)
            mutate(self.p)
            self.assertEqual(self.result()['reasons'],['changed_fixed_specification_requires_new_version'])


if __name__ == '__main__':
    unittest.main()
