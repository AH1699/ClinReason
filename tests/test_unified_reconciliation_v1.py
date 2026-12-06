from copy import deepcopy
from fractions import Fraction
import unittest
from benchmark.partner_beta import unified_reconciliation_v1 as u


class UnifiedReconciliationTests(unittest.TestCase):
    def test_same_records_reconcile_at_every_layer_and_both_routes(self):
        v=u.example()['preview']
        self.assertTrue(v['reconciles_exactly']);self.assertEqual(v['raw_overall']['exact_score'],'75')
        self.assertEqual(len(v['six_groups']),6)
        self.assertEqual(set(v['raw_overall']['judgment_coefficients'].values()),{'1/24'})
        self.assertFalse(v['policy_adopted'])

    def test_missing_null_rejected_and_large_disagreement_never_become_zero(self):
        base=u.example()['fixture']
        for mode in ('missing','unknown','rejected','unresolved','spread'):
            f=deepcopy(base)
            if mode=='missing':f['judgments'].pop(0)
            elif mode=='spread':f['judgments'][0]['level']=1
            else:f['judgments'][0].update(state='accepted' if mode=='unresolved' else mode,level=None)
            v=u.preview(f);self.assertIsNone(v['raw_overall']['score']);self.assertIsNone(v['eligible_overall'])
            self.assertTrue(v['missing_or_disagreement_reasons'])
            self.assertEqual(v['six_groups']['triage']['score'],75)

    def test_family_count_does_not_reweight_six_task_groups(self):
        f=u.example()['fixture'];plan=f['plan']
        for r in list(plan['criteria'][:2]):
            new=deepcopy(r);new.update(family_id='extra-family',case_id='extra-'+r['language']);plan['criteria'].append(new)
            for judge in plan['judges']:
                j=deepcopy(f['judgments'][0]);j.update(new);j.update(judge=judge,judgment_id='extra-'+r['language']+judge,level=1);f['judgments'].append(j)
        v=u.preview(f)
        self.assertEqual(v['six_groups']['clinical_reasoning']['score'],50)
        self.assertEqual(v['raw_overall']['exact_score'],str(Fraction(425,6)))

    def test_stage_and_criterion_hierarchy_is_explicit_not_flat_row_average(self):
        f=u.example()['fixture'];r=deepcopy(f['plan']['criteria'][0]);r['stage_id']='update';f['plan']['criteria'].append(r)
        for judge in f['plan']['judges']:
            j=deepcopy(f['judgments'][0]);j.update(r);j.update(judge=judge,judgment_id='update-'+judge,level=1);f['judgments'].append(j)
        v=u.preview(f)
        self.assertEqual(v['group_language']['clinical_reasoning/en']['score'],50)
        self.assertEqual(v['six_groups']['clinical_reasoning']['score'],62.5)

    def test_safety_and_policy_alternatives_are_explicit(self):
        f=u.example()['fixture'];f['judgments'][0]['safety_state']='unresolved'
        v=u.preview(f);self.assertEqual(v['raw_overall']['score'],75);self.assertIsNone(v['eligible_overall'])
        policy=u.proposed_policy();policy['safety_rule']='report_only'
        self.assertEqual(u.preview(f,policy)['eligible_overall']['score'],75)
        f['judgments'][0].update(safety_state='none',level=2)
        mean=u.preview(f);policy['judge_rule']='minimum';minimum=u.preview(f,policy)
        self.assertLess(minimum['raw_overall']['score'],mean['raw_overall']['score'])

    def test_provenance_duplicates_policy_and_real_data_guards(self):
        base=u.example()['fixture']
        for change in (lambda f:f.update(origin='measured_model_answers'),
                       lambda f:f['judgments'].append(deepcopy(f['judgments'][0])),
                       lambda f:f['judgments'][0].update(candidate_id='different-model'),
                       lambda f:f['judgments'][0].update(settings_sha256='b'*64),
                       lambda f:f['judgments'][0].update(safety_state=None)):
            f=deepcopy(base);change(f)
            with self.assertRaises(ValueError):u.preview(f)
        p=u.proposed_policy();p['adopted']=True
        with self.assertRaises(ValueError):u.preview(base,p)

    def test_fixed_na_and_judge_na_cannot_silently_change_denominator(self):
        f=u.example()['fixture'];f['plan']['criteria'][0]['applicable']=False
        with self.assertRaises(ValueError):u.preview(f)
        f['judgments'][0]['level']=f['judgments'][1]['level']=None
        v=u.preview(f);self.assertIsNone(v['six_groups']['clinical_reasoning']['score'])
        self.assertEqual(v['audit']['slices'][0]['fixed_applicable_criteria'],0)

    def test_case_variant_or_answer_mixing_cannot_hide_inside_a_family(self):
        for field,value in [('case_id','another-variant'),('answer_sha256','e'*64)]:
            f=u.example()['fixture'];r=deepcopy(f['plan']['criteria'][0]);r['criterion_id']='new-criterion';r[field]=value
            f['plan']['criteria'].append(r)
            with self.assertRaises(ValueError):u.preview(f)
