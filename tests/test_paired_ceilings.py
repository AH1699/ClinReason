"""Ceiling evidence from unchanged first scores; no model or scorer execution."""
from contextlib import redirect_stdout
from copy import deepcopy
from itertools import product
import io
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import item_diagnostics as diagnostic, evidence_report
from scripts import beta


class PairedCeilingTests(unittest.TestCase):
    def setUp(self):
        self.source=json.loads((diagnostic.ROOT/diagnostic.SOURCE).read_bytes())

    def small_source(self,values):
        # Two ordinary cells copied for mechanics tests, never saved as results.
        pairs=evidence_report.paired_judgments(self.source['cells'])['records'][:2]
        cells=[]
        for pair,points in zip(pairs,values):
            for judge,point in zip(evidence_report.JUDGES,points):
                original=next(c for c in self.source['cells']
                    if c['canonical']['cell_id']==pair['cell_id'] and c['canonical']['judge']==judge)
                cell=deepcopy(original);r=cell['canonical']
                if point is None:
                    cell.update(availability='missing',missing_reasons=[{'stage':'update','status':'rejected'}])
                    r.update(score=None,vector=None,stage_status={'initial':'accepted','update':'rejected'})
                else:
                    cell.update(availability='usable_point',missing_reasons=[])
                    r['stage_status']={'initial':'accepted','update':'accepted'}
                    r['score']['point_score']=point
                cells.append(cell)
        return {'cells':cells,'source':self.source['source']}

    def test_fixed_saved_ceiling_inventory(self):
        value=diagnostic.analyze_ceilings(self.source);s=value['summary']
        self.assertEqual((s['planned_pairs'],s['comparable_pairs'],s['unpaired']),(160,133,27))
        self.assertEqual((s['both_judges_100'],s['one_judge_100'],s['neither_judge_100']),(48,13,72))
        self.assertEqual((s['usable_scores_in_unpaired'],s['perfect_scores_in_unpaired']),(27,13))
        self.assertEqual(s['observed_both_ceiling_fraction'],{'numerator':48,'denominator':133})
        self.assertEqual(s['full_planned_both_ceiling_bounds'],{'lower_count':48,'upper_count':61,'denominator':160})

    def test_family_complete_and_incomplete_ceilings_are_separate(self):
        rows=diagnostic.analyze_ceilings(self.source)['family_coverage']
        full=[r for r in rows if r['all_planned_both_100']]
        self.assertEqual({(r['family_id'],r['language']) for r in full},
            {('HC-MT-REASON-022','en'),('HC-MT-REASON-022','zh-Hans')})
        for row in full:self.assertEqual((row['both_judges_100'],row['comparable_pairs'],row['planned_pairs']),(5,5,5))
        partial=[r for r in rows if r['all_comparable_both_100'] and not r['all_planned_both_100']]
        self.assertEqual({(r['family_id'],r['language']) for r in partial},
            {('HC-MT-REASON-014','en'),('HC-MT-REASON-014','zh-Hans')})
        for row in partial:self.assertEqual((row['both_judges_100'],row['comparable_pairs'],row['planned_pairs']),(4,4,5))

    def test_all_stratified_denominators_and_original_labels_survive(self):
        before=deepcopy(self.source);v=diagnostic.analyze_ceilings(self.source)
        self.assertEqual(self.source,before)
        for dimension in ('strata','category_coverage','family_coverage'):
            rows=v[dimension]
            self.assertEqual(sum(r['planned_pairs'] for r in rows),160)
            self.assertEqual(sum(r['unpaired'] for r in rows),27)
            self.assertEqual(sum(r['both_judges_100'] for r in rows),48)
            for row in rows:
                self.assertIn('language',row);self.assertIn('historical_split',row)
                self.assertEqual(row['both_judges_100']+row['one_judge_100']+row['neither_judge_100'],row['comparable_pairs'])
        self.assertTrue(all('candidate_model' in row for row in v['strata']))
        old=evidence_report.paired_judgments(self.source['cells'])['records']
        for a,b in zip(old,v['records']):self.assertEqual({k:b[k] for k in a},a)
        self.assertIsNone(v['new_category_score']);self.assertIsNone(v['ranking'])
        self.assertIsNone(v['reliability_estimate']);self.assertFalse(v['clinical_validation'])
        self.assertFalse(v['scores_changed']);self.assertFalse(v['missing_scores_filled'])

    def test_known_nonperfect_and_zero_exclude_joint_ceiling_without_imputation(self):
        v=diagnostic.analyze_ceilings(self.small_source([(0,None),(100,None)]))
        self.assertEqual([r['ceiling_status'] for r in v['records']],['unpaired','unpaired'])
        self.assertEqual([r['unpaired_could_be_both_100'] for r in v['records']],[False,True])
        self.assertEqual(v['summary']['full_planned_both_ceiling_bounds'],
            {'lower_count':0,'upper_count':1,'denominator':2})
        for row in v['records']:self.assertIsNone(row['criteria_equal'])

    def test_no_comparable_pairs_never_vacuously_means_full_ceiling(self):
        v=diagnostic.analyze_ceilings(self.small_source([(None,None),(None,None)]))['summary']
        self.assertIsNone(v['observed_both_ceiling_fraction'])
        self.assertFalse(v['all_planned_both_100']);self.assertFalse(v['all_comparable_both_100'])
        self.assertEqual(v['full_planned_both_ceiling_bounds'],{'lower_count':0,'upper_count':2,'denominator':2})

    def test_exact_bounds_exhaust_all_missing_ceiling_assignments(self):
        # Two pairs, 256 observation patterns; enumerate every unobserved event.
        for pattern in product((None,0,50,100),repeat=4):
            source=self.small_source([pattern[:2],pattern[2:]])
            bounds=diagnostic.analyze_ceilings(source)['summary']['full_planned_both_ceiling_bounds']
            unknown=[i for i,p in enumerate(pattern) if p is None];possible=[]
            for hypothetical in product((0,100),repeat=len(unknown)):
                filled=list(pattern)
                for i,p in zip(unknown,hypothetical):filled[i]=p
                possible.append(sum(filled[i]==filled[i+1]==100 for i in (0,2)))
            self.assertEqual((bounds['lower_count'],bounds['upper_count']),(min(possible),max(possible)))
            self.assertEqual(bounds['denominator'],2)
            # Only the test explores hypothetical assignments, never the report.
            self.assertEqual(source,self.small_source([pattern[:2],pattern[2:]]))

    def test_invalid_points_and_availability_are_rejected(self):
        for point in (-1,101,float('nan'),float('inf'),True,'100'):
            source=self.small_source([(point,100)])
            with self.subTest(point=point),self.assertRaisesRegex(ValueError,'Invalid original ceiling point'):
                diagnostic.analyze_ceilings(source)
        source=self.small_source([(100,100)]);source['cells'][0]['canonical']['score']['point_score']=None
        with self.assertRaisesRegex(ValueError,'availability'):diagnostic.analyze_ceilings(source)

    def test_missing_judge_row_and_duplicate_do_not_shrink_planned_pairs(self):
        source=self.small_source([(100,100)]);source['cells'].pop()
        with self.assertRaisesRegex(ValueError,'Missing planned'):diagnostic.analyze_ceilings(source)
        source=self.small_source([(100,100)]);source['cells'].append(deepcopy(source['cells'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate'):diagnostic.analyze_ceilings(source)

    def test_old_report_and_category_means_remain_exact(self):
        diagnostic.build()
        saved=json.loads((diagnostic.ROOT/'reports/beta_handoff/report.json').read_bytes())
        self.assertEqual(evidence_report.build(),saved)
        self.assertEqual([r['saved'] for r in saved['broad_study']['category_means']],self.source['language_slices'])

    def test_both_languages_work_without_network_credentials_sql_or_scorer(self):
        import benchmark.local_settings
        import benchmark.scoring_s36
        with patch('socket.socket',side_effect=AssertionError('No network')) as network, \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No keys')) as keys, \
             patch('sqlite3.connect',side_effect=AssertionError('No ledger')) as sql, \
             patch('benchmark.scoring_s36.combine',side_effect=AssertionError('No rescoring')) as score:
            for language in ('en','zh-Hans'):
                with redirect_stdout(io.StringIO()) as output:v=beta.main(['diagnostics','--language',language])
                self.assertIn('133/160',output.getvalue());self.assertIn('48–61',output.getvalue())
                self.assertIn('HC-MT-REASON-022',output.getvalue());self.assertEqual(v['paired_ceilings']['new_paid_calls'],0)
            self.assertEqual((network.call_count,keys.call_count,sql.call_count,score.call_count),(0,0,0,0))


if __name__=='__main__':unittest.main()
