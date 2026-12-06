"""Authored analysis fixtures; never actual evaluator observations."""
from copy import deepcopy
import unittest
from benchmark.partner_beta import remaining_analysis as a


def example():
    rows=[];pairs=[]
    for sample in range(11):
        levels={}
        for judge in range(2):
            level=([1,4] if sample==0 else [4,None] if sample==1 else [None,None])[judge]
            rows.append({'original_slot':2+sample*2+judge,'sample_id':f'fixture-{sample}',
                'criterion_id':'fixture-criterion','judge':f'fixture-judge-{judge}',
                'candidate_model':f'fixture-candidate-{sample%2}',
                'language':'en' if sample%2==0 else 'zh-Hans',
                'state':'accepted' if sample<2 else 'unsent','level':level,
                'exact_decoder_error':None,'invalid_quote_diagnostics':[]})
            levels[f'fixture-judge-{judge}']=level
        pairs.append({'sample_id':f'fixture-{sample}','levels':levels,
            'interpretation':'different numeric levels' if sample==0 else 'incomplete or unresolved pair'})
    return {'state':'closed','verification':{'native_final_verification':True},
            'rows':rows,'answer_pairs':pairs,'accepted':4}


class RemainingAnalysisTests(unittest.TestCase):
    def test_actual_closeout_has_full_dispatch_and_missing_judge_reviews(self):
        from benchmark.partner_beta import workflow_views as views
        v=views.build();r=v['latest_development_run'];out=a.build(r)
        self.assertEqual((r['planned'],r['dispatched'],r['accepted'],r['rejected'],r['unknown'],r['not_dispatched']),(22,22,13,9,0,0))
        self.assertEqual(out['grade_distribution'],{'4':13});self.assertEqual(out['missing_levels'],9)
        self.assertEqual((out['numeric_pair_count'],out['different_numeric_pairs']),(5,0))
        self.assertEqual({c['candidate_model']:c['planned'] for c in out['candidate_coverage']},
            {'gemini-4-argon':10,'MiniMax-M3.1-Flash':12})
        self.assertEqual(out['rejection_reasons'],{'Quote occurrence not found verbatim in this answer':2,'Invalid response JSON':4,'State and evidence stances disagree':3})
        self.assertEqual((v['previous_broader_budget']['total_retained_usd'],v['previous_broader_budget']['available_usd']),('22.32','27.68'))
        self.assertTrue(v['previous_broader_budget']['estimate_included_in_hold']);self.assertFalse(v['previous_broader_budget']['holds_released'])
        self.assertEqual(v['distinct_development_targets']['missing_levels'],11)
        self.assertEqual(v['previous_unsent_attempt']['unknown'],1)
        self.assertEqual(v['first_development_attempt']['rejected'],1)
        for lang in ('en','zh-Hans'):
            text=views.render(v,lang);self.assertIn('22.32',text);self.assertIn('27.68',text)
            self.assertIn('13',text);self.assertIn('600',text)

    def test_missing_and_unresolved_do_not_become_zero_or_agreement(self):
        v=a.build(example());self.assertEqual((v['accepted'],v['graded'],v['accepted_unresolved'],v['missing_levels']),(4,3,1,19))
        self.assertEqual(v['grade_distribution'],{'1':1,'4':2})
        self.assertEqual((v['numeric_pair_count'],v['different_numeric_pairs']),(1,1))
        self.assertEqual(sum(x['planned'] for x in v['groups']),22)
        self.assertEqual(sum(x['missing_levels'] for x in v['groups']),19)
        self.assertIsNone(v['overall_score']);self.assertIsNone(v['category_score'])
    def test_active_or_incomplete_scope_cannot_be_final_analysis(self):
        for change in (lambda v:v.update(state='running'),lambda v:v['rows'].pop(),
                       lambda v:v['verification'].update(native_final_verification=False)):
            v=example();change(v)
            with self.assertRaises(ValueError):a.build(v)
    def test_quote_attribution_is_diagnostic_without_repair(self):
        v=example();row=v['rows'][4];row.update(state='rejected',exact_decoder_error='Quote occurrence not found verbatim in this answer',invalid_quote_diagnostics=[{'exact_context_matches':[{'turn':1,'role':'assistant'},{'turn':2,'role':'user'}]}])
        before=deepcopy(v);out=a.build(v)
        self.assertEqual((out['invalid_quote_count'],out['invalid_quotes_found_in_prior_assistant'],out['invalid_quotes_found_in_user_context']),(1,1,1))
        self.assertEqual(v,before);self.assertFalse(out['historical_regrading'] or out['clinical_validation'] or out['population_score_estimable'])
