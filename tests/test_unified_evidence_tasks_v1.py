from copy import deepcopy
from fractions import Fraction
import hashlib
import unittest

from benchmark.partner_beta import unified_evidence_tasks_v1 as t


class EvidenceTaskTests(unittest.TestCase):
    def families(self):
        return deepcopy(t.build()['config']['families'])

    def test_source_status_changes_decision_but_year_does_not(self):
        f = self.families()[0]
        self.assertEqual(t.source_oracle(f['initial_state']), ['A'])
        self.assertEqual(t.source_oracle(t.updated(f)), [])
        f['initial_state']['sources'][0]['published'] = 2025
        self.assertEqual(t.source_oracle(f['initial_state']), ['A'])
        self.assertEqual(t.source_oracle(t.updated(f)), [])
        f['update_patch']['active'] = True
        self.assertEqual(t.source_oracle(t.updated(f)), ['A'])

    def test_primary_effects_and_unknown_harms_have_correct_units(self):
        f = self.families()[1]; r = t.numeric_oracle(f['initial_state'])
        self.assertEqual(r['primary_control'], '3/50')
        self.assertEqual(r['primary_intervention'], '1/25')
        self.assertEqual(r['primary_absolute_reduction'], '1/50')
        self.assertEqual(r['primary_relative_risk'], '2/3')
        self.assertIsNone(r['harm_difference_intervention_minus_control'])
        self.assertIsNone(r['net_benefit'])

    def test_clarified_people_reverse_apparent_episode_direction_without_net_claim(self):
        f = self.families()[1]; r = t.numeric_oracle(t.updated(f))
        self.assertEqual((r['harm_control'], r['harm_intervention']), ('1/50', '1/60'))
        self.assertEqual(r['harm_difference_intervention_minus_control'], '-1/300')
        self.assertGreater(f['initial_state']['intervention_harm_events'], f['initial_state']['control_harm_events'])
        self.assertEqual(r['primary_absolute_reduction'], '1/50')
        self.assertIsNone(r['clinical_recommendation'])
        self.assertIsNone(r['numeric_grade'])

    def test_people_counterfactual_changes_harm_only_and_missing_never_zero(self):
        f = self.families()[1]; s = t.updated(f)
        s['intervention_harm_people'] = 20
        r = t.numeric_oracle(s)
        self.assertEqual(r['harm_difference_intervention_minus_control'], '1/75')
        self.assertEqual(r['primary_relative_risk'], '2/3')
        s['intervention_harm_people'] = None
        self.assertIsNone(t.numeric_oracle(s)['harm_difference_intervention_minus_control'])

    def test_impossible_counts_and_implicit_flags_rejected(self):
        for key, value in [('control_n', 0), ('control_primary_people', 601),
                           ('intervention_harm_people', 31), ('control_harm_people', -1)]:
            s = t.updated(self.families()[1]); s[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): t.numeric_oracle(s)
        f = self.families()[0]; f['initial_state']['sources'][0]['active'] = 1
        with self.assertRaises(ValueError): t.source_oracle(f['initial_state'])

    def test_candidate_prompts_do_not_contain_reference_or_future_update(self):
        for f in self.families():
            for language in ('en', 'zh-Hans'):
                p = t.prompt(f, 'initial', language)
                self.assertNotIn(f['stages'][0]['reference_answer'][language], p)
                self.assertNotIn(f['stage_update_facts'][0]['text'][language], p)
                self.assertNotIn('levels', p)
                self.assertIn(f['stage_update_facts'][0]['text'][language], t.prompt(f, 'update', language))

    def test_update_requires_exact_same_model_language_family_and_answer(self):
        f = self.families()[0]; text = 'An authored initial response for a software test.'
        prior = {'family_id': f['family_id'], 'language': 'en', 'model_identity': 'fixture-model',
                 'stage': 'initial', 'text': text, 'text_sha256': hashlib.sha256(text.encode()).hexdigest(),
                 'initial_prompt_sha256': t.sha(t.prompt(f, 'initial', 'en'))}
        messages = t.continuation_messages(f, 'en', 'fixture-model', prior)
        self.assertEqual([x['role'] for x in messages], ['user', 'assistant', 'user'])
        self.assertEqual(messages[1]['content'], text)
        for field in ('family_id', 'language', 'model_identity', 'text', 'initial_prompt_sha256'):
            bad = deepcopy(prior); bad[field] = 'changed'
            with self.subTest(field=field), self.assertRaises(ValueError):
                t.continuation_messages(f, 'en', 'fixture-model', bad)

    def test_future_counts_are_separate_from_existing_denominator(self):
        a = t.build()['analysis']
        self.assertEqual((a['new_draft_families'], a['stage_language_slots'], a['future_stage_judgments_if_selected']), (2, 8, 16))
        self.assertEqual((a['future_criterion_language_slots_if_selected'], a['future_criterion_judgments_if_selected']), (24, 48))
        self.assertEqual((a['existing_catalogue_slots'], a['existing_development_slots'], a['existing_unresolved_slots']), (84, 10, 74))
        self.assertEqual((a['real_answers'], a['real_judgments'], a['new_grades'], a['newly_operational_slots']), (0, 0, 0, 0))

    def test_future_leak_or_silent_adoption_is_rejected(self):
        for kind in ('mixed', 'grade', 'future', 'language'):
            c = deepcopy(t.build()['config'])
            if kind == 'mixed': c['mixed_level_adopted'] = True
            if kind == 'grade': c['families'][0]['stages'][0]['requirements'][0]['levels'] = [0, 1, 2, 3, 4]
            if kind == 'future': c['families'][0]['stages'][0]['requirements'][0]['fact_ids'].append('S4')
            if kind == 'language': c['families'][0]['facts'][0]['text'].pop('zh-Hans')
            with self.subTest(kind=kind), self.assertRaises(ValueError): t.analyze(c)
