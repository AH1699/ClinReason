"""Exact fixture arithmetic, bounded reuse rules and historical preservation."""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch

from scripts import beta_report_s99 as s


def score(point=80,interval=None,hard_fail=False):
    return {'score_version':'s36-v1-variable-criteria-provisional','point_score':point,
            'criterion_score_interval':interval if interval is not None else [point,point],
            'hard_fail':hard_fail,'provisional_pass':None if point is None else point>=70,
            'clinical_review_status':'unreviewed'}


def fixture():
    families={f'{c}-{i}':c for c,n in zip(s.CATEGORIES,(7,13,14)) for i in range(n)}
    cells={(fid,l):{'eligible':True,'score':score(),'reasons':[]} for fid in families for l in s.LANGUAGES}
    return families,cells


def rational(value):
    return Fraction(int(value['numerator']),int(value['denominator']))


class ArithmeticTests(unittest.TestCase):
    def test_complete_constant(self):
        f,c=fixture();r=s.aggregate(c,f)
        self.assertEqual((r['point'],r['status'],r['planned_cells']),(80,'complete_point',68))
        self.assertEqual(rational(r['point_exact']),80)
        self.assertIsNone(r['scoring_interval'])

    def test_equal_categories_not_pooled_family_mean(self):
        f,c=fixture()
        for (fid,_),v in c.items():v['score']=score(dict(zip(s.CATEGORIES,(100,60,20)))[f[fid]])
        self.assertEqual(rational(s.aggregate(c,f)['point_exact']),60)

    def test_fixed_family_weight_and_balanced_languages(self):
        f,c=fixture()
        for v in c.values():v['score']=score(0)
        for lang in s.LANGUAGES:c['triage-0',lang]['score']=score(100)
        self.assertEqual(rational(s.aggregate(c,f)['point_exact']),Fraction(100,21))
        cat={k:v for k,v in c.items() if f[k[0]]=='triage'}
        self.assertEqual(rational(s.aggregate(cat,f,'triage')['point_exact']),Fraction(100,7))

    def test_languages_not_reweighted(self):
        f,c=fixture()
        for (_,l),v in c.items():v['score']=score(100 if l=='en' else 0)
        self.assertEqual(s.aggregate(c,f)['point'],50)

    def test_one_missing_withholds_point_and_interval(self):
        f,c=fixture();c[next(iter(c))]={'eligible':False,'score':None,'reasons':['missing_original_first_score']}
        r=s.aggregate(c,f)
        self.assertEqual((r['planned_cells'],r['point_cells'],r['missing_cells']),(68,67,1))
        self.assertEqual(r['status'],'partial');self.assertIsNone(r['point']);self.assertIsNone(r['scoring_interval'])

    def test_incompatible_existing_score_is_not_used(self):
        f,c=fixture();v=c[next(iter(c))];v['eligible']=False;v['reasons']=['unproven_execution_provenance'];v['score']=score(100)
        self.assertIsNone(s.aggregate(c,f)['point'])

    def test_no_input_is_not_zero(self):
        f,c=fixture()
        for v in c.values():v.update(eligible=False,score=None,reasons=['no_allowed_record'])
        r=s.aggregate(c,f);self.assertEqual(r['status'],'unavailable');self.assertIsNone(r['point']);self.assertIsNone(r['scoring_interval'])

    def test_original_intervals_propagate_no_midpoint(self):
        f,c=fixture()
        for v in c.values():v['score']=score(None,[40,60])
        r=s.aggregate(c,f);self.assertEqual(r['status'],'complete_interval');self.assertIsNone(r['point'])
        self.assertEqual(rational(r['scoring_interval']['lower_exact']),40)
        self.assertEqual(rational(r['scoring_interval']['upper_exact']),60)

    def test_mixed_points_intervals_exact_weights(self):
        f,c=fixture();c['triage-0','en']['score']=score(None,[40,60])
        r=s.aggregate(c,f)
        self.assertEqual(rational(r['scoring_interval']['lower_exact']),80-Fraction(40,42))
        self.assertEqual(rational(r['scoring_interval']['upper_exact']),80-Fraction(20,42))
        self.assertIsNone(r['point'])

    def test_interval_plus_missing_stays_unavailable(self):
        f,c=fixture();c['triage-0','en']['score']=score(None,[40,60])
        c['triage-0','zh-Hans'].update(eligible=False,score=None,reasons=['missing'])
        r=s.aggregate(c,f);self.assertIsNone(r['point']);self.assertIsNone(r['scoring_interval'])

    def test_rounding_only_final_half_up(self):
        self.assertEqual(s.display(Fraction('99.995')),'100.00')
        self.assertEqual(s.display(Fraction('0.005')),'0.01')
        self.assertEqual(s.display(Fraction(1,3)),'0.33')
        f,c=fixture()
        for v in c.values():v['score']=score(99.995)
        r=s.aggregate(c,f);self.assertEqual(r['point_display'],'100.00');self.assertEqual(rational(r['point_exact']),Fraction('99.995'))

    def test_interval_display_collapse_not_point(self):
        f,c=fixture()
        for v in c.values():v['score']=score(None,[50.001,50.004])
        r=s.aggregate(c,f);self.assertIsNone(r['point']);self.assertEqual(r['status'],'complete_interval')
        self.assertNotEqual(r['scoring_interval']['lower_exact'],r['scoring_interval']['upper_exact'])

    def test_invalid_and_nonfinite_bounds_fail(self):
        for v in [True,-1,101,float('nan'),float('inf')]:
            with self.assertRaises(ValueError):s.fraction(v)
        for value in [score(None,[60,40]),score(40,[30,50]),score(None,[0])]:
            with self.assertRaises(ValueError):s.score_bounds(value)

    def test_missing_planned_membership_fails(self):
        f,c=fixture();c.pop(next(iter(c)))
        with self.assertRaisesRegex(ValueError,'planned membership'):s.aggregate(c,f)

    def test_safety_scores_and_flags_not_recomputed(self):
        f,c=fixture()
        for v in c.values():v['score']=score(20,hard_fail=True)
        before=deepcopy(c);self.assertEqual(s.aggregate(c,f)['point'],20);self.assertEqual(c,before)


class ReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.rule,cls.ledger,cls.report=s.generate()

    def test_actual_eligible_counts_and_exclusive_reasons(self):
        self.assertEqual(self.ledger['eligible_by_source'],{'S94':163,'S83':78})
        self.assertEqual(self.ledger['exclusive_disposition_counts'],{'eligible':241,'no_allowed_first_evidence':240,
            'missing_original_first_score':30,'unproven_execution_provenance':153,'case_anchor_or_request_version_mismatch':16})
        self.assertEqual(self.report['counts']['unavailable'],439)

    def test_request_contract_comparison_complete(self):
        self.assertEqual(self.ledger['comparison_counts'],{
            'S94':{'available_requests':960,'exact_target_matches':960,'settings_matches':960},
            'S83':{'available_requests':867,'exact_target_matches':819,'settings_matches':867},
            'S63':{'available_requests':168,'exact_target_matches':0,'settings_matches':83}})

    def test_no_S63_or_older_S94_panel_substitution(self):
        panel={x['canonical']['family_id'] for x in self.report['historical_S97_results_unchanged']['canonical_cells']}
        for c in self.ledger['cells']:
            self.assertNotEqual(c['selected_source'],'S63')
            if c['family_id'] in panel:self.assertEqual(c['selected_source'],'S94')
            for e in c['evidence']:
                if e['source']=='S63':self.assertFalse(e['eligible'])
                if e['source']=='S83' and c['family_id'] in panel:self.assertIn('S94_panel_priority_no_older_replacement',e['reasons'])

    def test_rejected_unknown_and_missing_first_scores_preserved(self):
        missing=[c for c in self.ledger['cells'] if c['selected_source']=='S94' and 'missing_original_first_score' in c['reasons']]
        self.assertEqual(len(missing),27)
        self.assertTrue(all(not c['eligible'] and c['score'] is None for c in missing))
        unknown=[e for c in missing for e in c['evidence'] if e['source']=='S94' and 'original470' in str(e['historical_stage_evidence'])]
        self.assertEqual(len(unknown),1)

    def test_every_imported_score_is_original_and_flag_complete(self):
        for c in self.ledger['cells']:
            if c['eligible']:
                e=next(e for e in c['evidence'] if e['source']==c['selected_source'])
                self.assertEqual(s.sha(c['score']),e['saved_first_score_sha256'])
                self.assertEqual(c['score'],e['first_result_flags'])
                self.assertTrue(all(e['checks'].values()))

    def test_no_measured_headline_or_full_category_fabricated(self):
        self.assertEqual(len(self.report['scorecards']),10)
        for c in self.report['scorecards']:
            self.assertIsNone(c['headline']['point']);self.assertIsNone(c['headline']['scoring_interval'])
            self.assertEqual(c['headline']['planned_cells'],68)
            self.assertEqual(sum(c['headline'][k] for k in ['point_cells','interval_only_cells','missing_cells']),68)
            for cat in c['categories']:
                self.assertIsNone(cat['bilingual']['point'])

    def test_historical_categories_and_canonical_cells_byte_identity(self):
        self.assertEqual(self.report['historical_S97_results_unchanged'],s.read(s.ROOT/s.base.LIST))
        self.assertIn('95.00 (1/5)',s.render(self.report,'EN'))

    def test_judges_separate_identity_and_safety_counts(self):
        for c in self.report['scorecards']:
            self.assertEqual(c['same_model'],c['candidate_model']==c['judge_model'])
            self.assertIsNone(c['candidate_snapshot']);self.assertIsNone(c['judge_snapshot'])
            self.assertIsNone(c['rank']);self.assertIsNone(c['model_pass']);self.assertIsNone(c['dimensions'])
            self.assertEqual(c['safety']['evaluated_cells'],c['headline']['point_cells'])
            self.assertTrue(c['safety']['absence_is_not_proof_of_safety'])

    def test_provenance_is_not_fixed_by_git_existence(self):
        for c in self.ledger['cells']:
            if 'unproven_execution_provenance' in c['reasons']:self.assertFalse(c['eligible'])
        self.assertEqual(self.ledger['overlapping_exclusion_reason_counts']['unproven_execution_provenance'],164)

    def test_duplicate_logical_sources_fail(self):
        with self.assertRaisesRegex(ValueError,'Duplicate'):s.selected_source('x',{'x'},[{'source':'S94'},{'source':'S94'}])

    def test_no_paid_or_dispatch_authority(self):
        self.assertEqual(self.rule['new_paid_allowance'],0);self.assertFalse(self.rule['new_evaluation_admission'])
        self.assertFalse(self.report['automatic_successor']);self.assertEqual(self.report['paid_calls'],0)
        self.assertEqual(self.report['spending_unchanged'],s.read(s.ROOT/s.base.LIST)['spending'])

    def test_execution_and_scorer_tripwires(self):
        with s.history.evidence_only():
            with self.assertRaises(AssertionError):socket.create_connection(('example.com',443))
            with self.assertRaises(AssertionError):s.history.standalone.score.combine(None,None,None,None)
            with self.assertRaises(AssertionError):s.history.broad.Engine.report(None)

    def test_deterministic_generation(self):
        self.assertEqual((self.rule,self.ledger,self.report),s.generate())

    def test_no_overwrite_partial_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/s.CONTRACT;p.parent.mkdir(parents=True);p.touch()
            with patch.object(s,'ROOT',root),patch.object(s,'outputs',return_value={s.CONTRACT:'x',s.REPORT:'y'}),patch('sys.argv',['report','--save']):
                with self.assertRaisesRegex(ValueError,'overwrite'):s.main()
            self.assertFalse((root/s.REPORT).exists())

    def test_model_row_eligible_counts(self):
        self.assertEqual([c['headline']['point_cells'] for c in self.report['scorecards']],[36,18,38,13,18,15,37,14,38,14])


if __name__=='__main__':unittest.main()
