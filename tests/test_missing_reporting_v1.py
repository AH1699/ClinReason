from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path
import unittest
from benchmark.partner_beta import missing_reporting_v1 as m


def fixture():
    planned, records = [], []
    protocol = dict(version='test-v1', candidate_model='fake-candidate', judge='fake-judge', judge_settings_sha256='judge-settings',
                    candidate_settings_sha256='candidate-settings', scorer_sha256='s36')
    config = json.loads((Path(__file__).parents[1]/'config/missing_reporting_v1.pending.json').read_text())
    for cat, n in [('triage', 7), ('medication_safety', 13), ('clinical_reasoning', 14)]:
        for lang in m.LANGUAGES:
            config['minimum_each_language'][cat][lang] = n - (cat != 'triage')
            for i in range(n):
                p = dict(family_id=f'{cat}-{i}', language=lang, category=cat, case_hash=f'{cat}-{i}-{lang}')
                planned.append(p)
                records.append({**p, 'protocol': protocol.copy(),
                    'stages': {s: dict(candidate='accepted', judge='accepted') for s in m.STAGES},
                    'score': dict(score_version='s36-v1-variable-criteria-provisional',
                                  criterion_score_interval=[80, 80], point_score=80,
                                  hard_fail=False, independent_dimension_review=[])})
    config.update(arithmetic='observed_mean_within_language_equal_languages_categories',
                  intervals='preserve_bounds_no_midpoint')
    return planned, records, protocol, config


class MissingReportingTests(unittest.TestCase):
    def setUp(self):
        self.p, self.r, self.proto, self.c = fixture()

    def run_preview(self):
        return m.preview(self.p, self.r, self.proto, self.c, fixture_only=True)

    def missing(self, cat, lang, index=0, role='judge', reason='rejected'):
        r = next(r for r in self.r if r['family_id']==f'{cat}-{index}' and r['language']==lang)
        r['stages']['update'][role] = reason
        r['score'] = None

    def test_default_no_threshold_or_score(self):
        cfg = json.loads((Path(__file__).parents[1]/'config/missing_reporting_v1.pending.json').read_text())
        v = m.preview(self.p, self.r, self.proto, cfg)
        self.assertFalse(v['configured']); self.assertIsNone(v['overall'])

    def test_even_explicit_config_cannot_self_activate(self):
        v = m.preview(self.p, self.r, self.proto, self.c, prospective_run_id='invented')
        self.assertFalse(v['numeric_enabled']); self.assertEqual(v['mode'], 'activation_blocked')
        self.assertEqual(m.ADOPTED_POLICIES, {})

    def test_complete_fixture(self):
        v = self.run_preview()
        self.assertEqual(v['overall']['point_exact'], {'numerator':'80','denominator':'1'})
        self.assertEqual((v['planned'],v['missing']),(68,0))

    def test_no_95_percent_gate(self):
        for c in ('medication_safety','clinical_reasoning'):
            for l in m.LANGUAGES:self.missing(c,l)
        v=self.run_preview()
        self.assertEqual(v['missing'],4); self.assertIsNotNone(v['overall'])
        self.assertIsNone(v['global_percentage_gate'])

    def test_one_missing_triage_blocks(self):
        self.missing('triage','en');v=self.run_preview()
        self.assertIsNone(v['overall']);self.assertIsNotNone(v['categories']['medication_safety']['value'])

    def test_language_floor_not_pooled(self):
        self.missing('medication_safety','en',0);self.missing('medication_safety','en',1)
        self.assertIsNone(self.run_preview()['categories']['medication_safety']['value'])

    def test_both_stages_and_candidate_required(self):
        self.missing('triage','en',role='candidate',reason='unknown')
        v=self.run_preview();u=next(x for x in v['units'] if x['family_id']=='triage-0' and x['language']=='en')
        self.assertEqual(u['reasons'],['update:candidate:unknown']); self.assertIsNone(v['overall'])

    def test_incomplete_cannot_keep_score(self):
        self.r[0]['stages']['initial']['judge']='rejected'
        with self.assertRaises(ValueError):self.run_preview()

    def test_absent_not_inferred_unsent(self):
        self.r.pop(0);v=self.run_preview()
        self.assertTrue(any(u['reasons']==['absent_record_delivery_not_inferred'] for u in v['units']))

    def test_missing_score_distinct(self):
        self.r[0]['score']=None
        self.assertTrue(any(u['reasons']==['absent_stored_score'] for u in self.run_preview()['units']))

    def test_equal_languages_not_pooled(self):
        self.missing('medication_safety','en')
        for r in self.r:
            if r['category']=='medication_safety' and r['score']:
                n=100 if r['language']=='en' else 0
                r['score'].update(point_score=n,criterion_score_interval=[n,n])
        v=self.run_preview()['categories']['medication_safety']['value']
        self.assertEqual(v['point_exact'],{'numerator':'50','denominator':'1'})

    def test_intervals_not_midpoint_or_dropped(self):
        self.r[0]['score'].update(point_score=None,criterion_score_interval=[20,100])
        v=self.run_preview();self.assertEqual(v['overall']['kind'],'scoring_interval')
        self.assertIsNone(v['overall']['point_exact'])
        self.assertEqual(v['categories']['triage']['languages']['en']['interval_only'],1)

    def test_changed_weights_rejected(self):
        self.c['category_weights']['triage']='1/2'
        with self.assertRaises(ValueError):self.run_preview()

    def test_duplicate_or_extra_records_rejected(self):
        self.r.append(deepcopy(self.r[0]))
        with self.assertRaises(ValueError):self.run_preview()

    def test_case_mismatch_rejected(self):
        self.r[0]['case_hash']='changed'
        with self.assertRaises(ValueError):self.run_preview()

    def test_mixed_protocol_rejected(self):
        self.r[0]['protocol']['version']='other'
        with self.assertRaises(ValueError):self.run_preview()

    def test_invalid_floor_or_bounds_rejected(self):
        self.c['minimum_each_language']['triage']['en']=True
        with self.assertRaises(ValueError):self.run_preview()
        self.c['minimum_each_language']['triage']['en']=7
        self.r[0]['score']['criterion_score_interval']=[100,20]
        with self.assertRaises(ValueError):self.run_preview()

    def test_common_subset_uses_original_denominators(self):
        other=deepcopy(self.r)
        self.missing('medication_safety','en',0)
        x=next(r for r in other if r['family_id']=='medication_safety-1' and r['language']=='en')
        x['stages']['update']['judge']='rejected';x['score']=None
        v=m.compare(self.p,self.r,other,self.proto,self.proto,self.c,fixture_only=True)
        self.assertEqual(v['matched_complete'],66);self.assertFalse(v['comparison_numeric_eligible'])
        self.assertEqual(v['left_common_subset']['categories']['medication_safety']['languages']['en']['planned'],13)
        excluded=[u for u in v['left_common_subset']['units'] if not u['complete']]
        self.assertTrue(all(u['reasons']==['not_in_common_complete_subset'] for u in excluded))
        self.assertEqual(sum(not u['complete'] for u in v['left_original_inventory']),1)

    def test_different_protocol_cannot_compare_scores(self):
        other=deepcopy(self.r);proto={**self.proto,'version':'other'}
        for r in other:r['protocol']=proto
        v=m.compare(self.p,self.r,other,self.proto,proto,self.c,fixture_only=True)
        self.assertEqual(v['matched_complete'],68);self.assertFalse(v['comparison_numeric_eligible'])
        self.assertIsNone(v['left_common_subset']['overall'])

    def test_complete_match_fixture_no_rank(self):
        v=m.compare(self.p,self.r,self.r,self.proto,self.proto,self.c,fixture_only=True)
        self.assertTrue(v['comparison_numeric_eligible']);self.assertIsNone(v['ranking'])

    def test_different_candidate_identity_same_settings_allowed_in_fixture(self):
        proto={**self.proto,'candidate_model':'second-fake-model'};other=deepcopy(self.r)
        for r in other:r['protocol']=proto.copy()
        v=m.compare(self.p,self.r,other,self.proto,proto,self.c,fixture_only=True)
        self.assertTrue(v['comparison_numeric_eligible'])
        self.assertNotEqual(v['left_protocol']['candidate_model'],v['right_protocol']['candidate_model'])

    def test_non_boolean_preview_denied(self):
        with self.assertRaises(ValueError):m.preview(self.p,self.r,self.proto,self.c,fixture_only='false')

    def test_safety_flags_not_lost_in_mean(self):
        self.r[0]['score'].update(hard_fail=True, point_score=20, criterion_score_interval=[20,20],
                                independent_dimension_review=['safety'])
        v=self.run_preview()['categories']['triage']['languages']['en']
        self.assertEqual(v['hard_fail_count'],1);self.assertEqual(v['review_flagged_count'],1)

    def test_inputs_unchanged(self):
        before=deepcopy((self.p,self.r,self.proto,self.c));self.run_preview()
        self.assertEqual(before,(self.p,self.r,self.proto,self.c))


if __name__=='__main__':unittest.main()
