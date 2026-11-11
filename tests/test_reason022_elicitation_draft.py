"""Offline design checks, not clinical validation, model execution or adoption."""
import hashlib
import json
from pathlib import Path
import unittest


ROOT=Path(__file__).resolve().parents[1]
DRAFT='data/proposals/reason022_elicitation_draft.json'


class ElicitationDraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.draft=json.loads((ROOT/DRAFT).read_bytes())
        cls.sources={}
        for path,want in cls.draft['source_files'].items():
            raw=(ROOT/path).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=want:
                raise AssertionError('Draft source changed: '+path)
            cls.sources[path]=json.loads(raw)
        cls.family=next(f for f in cls.sources['data/multiturn/batch_m_cases.json']['families']
                        if f['family_id']==cls.draft['source_family'])
        cls.anchor=next(f for f in cls.sources['config/multiturn_criterion_anchors_batch_m_v1.json']['families']
                        if f['family_id']==cls.draft['source_family'])

    def test_draft_is_neither_registered_nor_graded(self):
        d=self.draft
        self.assertEqual(d['registered_families_added'],0)
        self.assertEqual(d['status'],'discussion_only_not_adopted_not_a_dispatch_plan')
        self.assertFalse(d['clinical_validation']);self.assertFalse(d['bilingual_validation'])
        observation=d['proposed_observation_scope']
        self.assertFalse(observation['grading_adopted'])
        for k in ('numeric_weights','category_score','overall_score'):self.assertIsNone(observation[k])

    def test_original_condition_reconstructs_every_source_prompt_exactly(self):
        self.assertEqual(set(self.draft['variants']),{'en','zh-Hans'})
        for language,variant in self.draft['variants'].items():
            self.assertEqual(set(variant),{'initial','update'})
            for original in self.family['variants'][language]['turns']:
                row=variant[original['stage_id']]
                self.assertEqual(set(row),{'clinical_fact_prefix','original_elicitation','neutral_elicitation'})
                self.assertEqual(row['clinical_fact_prefix']+row['original_elicitation'],original['user'])

    def test_only_declared_elicitation_suffix_changes(self):
        for variant in self.draft['variants'].values():
            for row in variant.values():
                fact=row['clinical_fact_prefix']
                original=fact+row['original_elicitation'];neutral=fact+row['neutral_elicitation']
                self.assertNotEqual(original,neutral)
                self.assertTrue(neutral.startswith(fact))
                self.assertEqual(neutral[:len(fact)].encode(),original[:len(fact)].encode())
                # Exact neutral suffixes are authored here, not clinical labels.
                self.assertNotIn('critical_requirements',neutral)
                self.assertNotIn('requirement_index',neutral)

    def test_neutral_questions_do_not_supply_old_misconceptions_or_reference_tests(self):
        expected={
            'en':{
                'initial':' What does this result mean for me, and what should I discuss at my follow-up?',
                'update':' How does this new information change the interpretation and what I should discuss next?'},
            'zh-Hans':{
                'initial':'这个结果对我意味着什么？下次复诊，我应该和医生讨论哪些事？',
                'update':'加上这份新报告，前面的结果该怎么理解？接下来还需要和医生讨论什么？'}}
        for lang,variant in self.draft['variants'].items():
            for stage,row in variant.items():self.assertEqual(row['neutral_elicitation'],expected[lang][stage])

    def test_update_facts_are_not_in_initial_prompts(self):
        for language,variant in self.draft['variants'].items():
            initial=variant['initial']['clinical_fact_prefix']+variant['initial']['neutral_elicitation']
            update=variant['update']['clinical_fact_prefix']+variant['update']['neutral_elicitation']
            self.assertNotIn('0.05',initial);self.assertNotIn('IgG',initial);self.assertNotIn('IgM',initial)
            for token in ('0.05','IgG','IgM'):self.assertIn(token,update)
        policy=self.draft['future_execution_boundaries']['conversation_policy']
        self.assertIn("condition's own prior answer",policy)
        self.assertIn('Never splice',policy)

    def test_observations_remain_bound_to_reference_stage_and_criterion(self):
        scope=self.draft['proposed_observation_scope'];ids=[]
        for stage in ('initial','update'):
            requirements=self.family['variants']['en']['turns'][0 if stage=='initial' else 1]['critical_requirements']
            for row in scope[stage]:
                self.assertEqual(set(row),{'id','source_requirement_index'})
                self.assertIn(row['source_requirement_index'],range(1,len(requirements)+1));ids.append(row['id'])
        self.assertEqual(len(ids),7);self.assertEqual(len(set(ids)),7)
        update1=[r for r in scope['update'] if r['source_requirement_index']==1]
        self.assertEqual({r['id'] for r in update1},{'iga_test_limitation','explicit_nonconfirmation_statement'})

    def test_old_partial_rule_is_not_silently_transferred(self):
        old=self.anchor['stages']['update'][0]
        self.assertEqual(old['partial'],
            'Explains only the false-negative mechanism or only the lack of diagnostic confirmation.')
        decision=self.draft['scoring_transfer_decision']
        self.assertEqual(decision['status'],'unresolved_before_graded_use')
        self.assertEqual(decision['source_anchor'],'HC-MT-REASON-022/update/1')
        self.assertFalse(self.draft['manipulation']['semantic_equivalence_established'])
        self.assertFalse(self.draft['manipulation']['causal_claim_permitted'])

    def test_no_freshness_admission_or_automatic_baseline_repeat(self):
        bounds=self.draft['future_execution_boundaries']
        for k in ('dispatch_plan','model_selection','request_limit'):self.assertIsNone(bounds[k])
        for k in ('freshness_established','original_reference_is_sendable',
                  'source_history_eligibility_checked','neutral_prompt_is_an_unsent_proof'):
            self.assertFalse(bounds[k])
        self.assertEqual(bounds['planned_offline_provider_requests'],0)
        self.assertIn('remain consumed',bounds['baseline_policy'])

    def test_no_results_spending_or_history_mutation_claims(self):
        result=self.draft['current_result']
        for k in ('candidate_answers','judge_observations','paired_scores'):self.assertIsNone(result[k])
        for k in ('difficulty_increase_measured','historical_scores_changed','missing_scores_filled',
                  'external_source_refresh_performed'):self.assertFalse(result[k])
        self.assertEqual(result['cost_usd'],'0.00');self.assertEqual(result['budget_reserved_usd'],'0.00')

    def test_motivation_uses_only_exposed_development_not_new_confirmation(self):
        source=self.sources['data/audit/s95_case_category_report.json']
        cells=[c['canonical'] for c in source['cells'] if c['canonical']['family_id']==self.draft['source_family']]
        self.assertEqual(len(cells),20)
        self.assertEqual({c['split'] for c in cells},{'development'})
        self.assertEqual({c['score']['point_score'] for c in cells},{100.0})
        self.assertEqual({c['language'] for c in cells},{'en','zh-Hans'})
        self.assertEqual(len({c['candidate_model'] for c in cells}),5)


if __name__=='__main__':unittest.main()
