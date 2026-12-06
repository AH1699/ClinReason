"""Finite checks of actual saved-answer bindings, not clinical validity tests."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import preliminary_annotation_review_v1 as a


class PreliminaryAnnotationReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.value = a.build()
        cls.context = a.source_context()
        cls.definition = cls.context[4]

    def item(self, language='en'):
        return deepcopy(next(r['preliminary_input'] for r in self.value['observations'] if r['language'] == language))

    def test_fixed_selection_and_original_denominators(self):
        selection = self.value['selection']; coverage = self.value['coverage']
        self.assertEqual(selection['selected_observation_ids'], list(a.IDS))
        self.assertTrue(selection['selection_before_saved_answer_inspection'])
        self.assertFalse(selection['selection_blinded_to_all_project_history'])
        self.assertFalse(selection['automatic_replacement_or_expansion'])
        self.assertFalse(selection['repeats_count_as_new_observations'])
        self.assertEqual(a.p.digest(a.p.ROOT/a.SELECTION), a.SELECTION_SHA)
        self.assertEqual((coverage['original_unresolved_primary'], coverage['selected_planned'],
                          coverage['selected_available_complete'], coverage['selected_reviewed'],
                          coverage['unselected_unreviewed']), (30, 2, 2, 2, 28))
        self.assertEqual(coverage['planned_component_language_positions'], 6)
        self.assertEqual(coverage['preliminarily_annotated'], 6)
        self.assertEqual(coverage['selected_missing_or_truncated'], 0)

    def test_actual_capture_identity_and_exact_saved_text(self):
        for row in self.value['observations']:
            origin = row['origin']; files = origin['candidate_files']
            outcome = a.p.read(a.p.ROOT/files['outcome']['path'])
            raw = json.loads((a.p.ROOT/files['raw']['path']).read_bytes())
            self.assertTrue(row['actual_saved_model_answer']); self.assertFalse(row['synthetic_test_answer'])
            self.assertEqual(origin['candidate_model'], 'MiniMax-M3.1-Flash')
            self.assertEqual(origin['candidate_provider'], 'minimax')
            self.assertTrue(origin['complete_body']); self.assertFalse(origin['simulation_only'])
            self.assertEqual((origin['candidate_status'], origin['http_status'], origin['finish_reason']), ('accepted', 200, 'stop'))
            self.assertEqual(outcome['result']['text'], row['preliminary_input']['answer']['text'])
            self.assertEqual(raw['choices'][0]['message']['content'], outcome['result']['text'])
            self.assertEqual(origin['answer_text_sha256'], a.c.text_sha(outcome['result']['text']))
            self.assertEqual(origin['answer_json_value_sha256'], a.p.sha(outcome['result']['text']))
            for file in files.values(): self.assertEqual(a.p.digest(a.p.ROOT/file['path']), file['file_sha256'])
            self.assertEqual(origin['candidate_tree_authority']['files'], 1659)
            self.assertEqual(origin['candidate_tree_authority']['path'], a.CLOSEOUT)
            self.assertTrue(origin['historical_budget_not_current_balance'])

    def test_six_exact_source_and_answer_spans_including_chinese_newlines(self):
        seen = 0
        for row in self.value['observations']:
            item = row['preliminary_input']; text = item['answer']['text']
            self.assertEqual(a.c.inspect(self.definition, item), row['validated_annotation_structure'])
            for interpretation in row['interpretations']:
                span = interpretation['span']; src = interpretation['source_excerpt']
                self.assertEqual(text[span['start']:span['end']], span['quote'])
                self.assertEqual(span['end']-span['start'], len(span['quote']))
                self.assertEqual((span['language'], span['stage'], span['turn']), (row['language'], 'initial', 1))
                self.assertEqual(span['answer_sha256'], item['answer']['sha256'])
                self.assertEqual(src['source']['quote'][src['start_codepoint']:src['end_codepoint']], src['quote'])
                self.assertTrue(interpretation['interpretation_en']); self.assertTrue(interpretation['interpretation_zh'])
                self.assertTrue(interpretation['uncertainty_en']); self.assertTrue(interpretation['uncertainty_zh'])
                if row['language'] == 'zh-Hans' and interpretation['component_id'] == 'direct_measurement':
                    self.assertIn('  \n', span['quote']); self.assertEqual(span['quote'].count('\n'), 2)
                seen += 1
        self.assertEqual(seen, 6)

    def test_original_descriptors_and_primary_unresolved_facts_preserved(self):
        inventory = self.context[5][a.INVENTORY]
        self.assertEqual(self.value['historical_primary_state_counts'], {'graded': 10, 'unresolved_anchor': 30})
        for row in self.value['observations']:
            source = next(x for x in inventory['observations'] if x['observation_id'] == row['observation_id'])
            for field in ('original_requirement', 'original_descriptors', 'descriptor_refs', 'source_support', 'source_limits', 'original_unresolved_reason'):
                self.assertEqual(row[field], source[field])
            self.assertEqual(row['historical_primary_fact'], source['historical_primary_assessment'])
            prior = row['historical_primary_fact']['assessment']
            self.assertEqual(prior['state'], 'unresolved_anchor')
            self.assertIsNone(prior['level']); self.assertIsNone(prior['ordinal_interval'])
            self.assertIsNone(row['new_numeric_grade']); self.assertFalse(row['boundary_adopted'])

    def test_one_preliminary_author_no_fabricated_second_reviewer(self):
        self.assertIn('visible', self.value['author_notes']['prior_judgment_visibility'])
        for row in self.value['observations']:
            self.assertEqual(row['review_kind'], 'single_assistant_authored_preliminary_interpretation')
            self.assertIsNone(row['second_reviewer'])
            self.assertEqual(row['view_slot_roles']['right'], 'unfilled_slot_not_a_reviewer')
            comparison = row['evidence_view_with_unfilled_slot']
            self.assertEqual(comparison['coverage']['original_planned_components'], 3)
            self.assertEqual(comparison['coverage']['jointly_reviewed'], 0)
            self.assertEqual(comparison['coverage']['jointly_determinate'], 0)
            self.assertEqual({r['right']['state'] for r in comparison['rows']}, {'missing_review'})
            self.assertIsNone(comparison['agreement_rate']); self.assertIsNone(comparison['quality_score'])
        self.assertEqual(self.value['coverage']['independently_reviewed'], 0)

    def test_missing_truncated_and_unreviewed_are_not_zero_or_omission(self):
        # Temporary structural variants only; not extra observed answers/reviews.
        for scenario, state in (('absent', 'missing_answer'), ('truncated', 'incomplete_answer'),
                                ('no_review', 'missing_review'), ('unreviewed', 'not_reviewed')):
            item = self.item(); item['review'] = None
            if scenario == 'absent': item['answer'] = None
            elif scenario == 'truncated': item['answer']['complete'] = False
            elif scenario == 'unreviewed': item['review'] = {'whole_answer_reviewed': False, 'annotations': []}
            checked = a.c.inspect(self.definition, item)
            self.assertEqual({x['state'] for x in checked['components']}, {state})
            self.assertEqual(len(checked['components']), 3)
            self.assertIsNone(checked['quality_score']); self.assertIsNone(checked['ordinal_level'])
        item = self.item(); item['review']['annotations'][0]['state'] = 'not_observed'
        with self.assertRaises(ValueError): a.c.inspect(self.definition, item)
        item['review']['annotations'][0]['evidence'] = []; item['review']['whole_answer_reviewed'] = False
        with self.assertRaises(ValueError): a.c.inspect(self.definition, item)

    def test_wrong_identity_or_evidence_is_denied_without_altering_files(self):
        for fault in ('case_hash', 'language', 'stage', 'answer_hash', 'quote', 'offset', 'turn', 'span_language', 'whole_review'):
            item = self.item(); span = item['review']['annotations'][0]['evidence'][0]
            if fault in ('case_hash', 'language', 'stage'): item[fault] = 'changed'
            elif fault == 'answer_hash': item['answer']['sha256'] = '0'*64
            elif fault == 'quote': span['quote'] = 'not the saved quote'
            elif fault == 'offset': span['start'] += 1
            elif fault == 'turn': span['turn'] = 2
            elif fault == 'span_language': span['language'] = 'zh-Hans'
            else: item['review']['whole_answer_reviewed'] = False
            with self.subTest(fault=fault), self.assertRaises(ValueError): a.c.inspect(self.definition, item)

    def test_sealed_selection_notes_sources_and_original_tree_drift_denied(self):
        digest = a.p.digest
        for rel in (a.SELECTION, a.NOTES, a.PARENT, a.CLOSEOUT, a.INVENTORY, a.PILOT):
            with self.subTest(path=rel), patch.object(a.p, 'digest', side_effect=lambda path, rel=rel:
                                                    '0'*64 if path == a.p.ROOT/rel else digest(path)):
                with self.assertRaises(ValueError): a.source_context()
        with patch.object(a, 'tree_hash', return_value=(1659, '0'*64)):
            with self.assertRaises(ValueError): a.source_context()

    def test_candidate_identity_capture_and_outcome_mismatch_denied(self):
        _, _, pins, _, _, values, tree = self.context
        row = next(x for x in values[a.INVENTORY]['observations'] if x['observation_id'] == a.IDS[0])
        packet = values[a.PILOT]['packets'][4]['packet']; read = a.p.read
        prefix = a.RUN+'/jobs/0170/'
        for name, fault in (('request.json', 'model'), ('outcome.json', 'identity'),
                            ('outcome.json', 'answer'), ('capture.json', 'incomplete')):
            path = a.p.ROOT/(prefix+('transport/' if name == 'capture.json' else '')+name)
            changed = deepcopy(read(path))
            if fault == 'model': changed['context']['model'] = 'different-model'
            elif fault == 'identity': changed['logical_id'] = '0'*64
            elif fault == 'answer': changed['result']['text'] = ''
            else: changed['complete_body'] = False
            with self.subTest(fault=fault), patch.object(a.p, 'read', side_effect=lambda candidate, path=path, changed=changed:
                                                       deepcopy(changed) if candidate == path else read(candidate)):
                with self.assertRaises(ValueError): a.actual_answer(row, packet, 'en', pins, values, tree)

    def test_positive_text_does_not_resolve_five_levels_or_validate_clinical_claims(self):
        self.assertEqual(self.value['coverage']['assistant_supported_text'], 6)
        self.assertEqual(self.value['coverage']['newly_resolved_five_level_observations'], 0)
        self.assertIn('no contrasting omission', self.value['boundary_gap']['en'])
        self.assertIn('仍未解决', self.value['boundary_gap']['zh'])
        self.assertIsNone(self.value['numeric_quality_score']); self.assertIsNone(self.value['agreement_rate'])
        for flag in ('clinical_gold', 'semantic_validation', 'bilingual_signoff', 'historical_regrade', 'source_expansion', 'automatic_successor'):
            self.assertFalse(self.value[flag])
        self.assertEqual(self.value['new_answers_generated'], 0); self.assertEqual(self.value['new_calls'], 0)
        zh = next(r for r in self.value['observations'] if r['language'] == 'zh-Hans')
        self.assertIn('虚假 reassurance', zh['interpretations'][2]['quote'])
        self.assertIn('不扣分或加分', zh['interpretations'][2]['uncertainty_zh'])
        for row in self.value['observations']:
            self.assertFalse(row['clinical_validation']); self.assertFalse(row['safe_answer_claim'])

    def test_json_roundtrip_bilingual_render_and_tamper_rejection(self):
        restored = json.loads(json.dumps(self.value, ensure_ascii=False, sort_keys=True))
        self.assertEqual(a.validate(restored), self.value)
        for lang in ('en', 'zh'):
            text = a.render(restored, lang)
            self.assertEqual(text, a.render(self.value, lang))
            self.assertIn(a.SELECTION_SHA, text)
            self.assertIn('虚假 reassurance', text)
            self.assertIn('10.076742', text)
            for row in self.value['observations']:
                self.assertIn(row['observation_id'], text)
                self.assertIn(row['origin']['answer_text_sha256'], text)
        changed = deepcopy(restored); changed['coverage']['selected_reviewed'] = 30
        with self.assertRaises(ValueError): a.render(changed)
        changed['display_sha256'] = a.p.sha({k: v for k, v in changed.items() if k != 'display_sha256'})
        with self.assertRaises(ValueError): a.validate(changed)
        with self.assertRaises(ValueError): a.render(restored, 'invalid')

    def test_all_protected_files_actual_ledgers_and_retained_costs_unchanged(self):
        kept = a.preservation()
        self.assertEqual(len(kept['files']), 1410)
        self.assertEqual(len(kept['ledgers']), 24)
        self.assertEqual(kept['original_candidate_tree'][0], 1659)
        self.assertEqual(self.value['cost'], kept['cost'])
        self.assertEqual(kept['cost']['estimated_reserved_total_usd'], '39.923258')
        self.assertEqual(kept['cost']['remaining_usd'], '10.076742')
        self.assertTrue(kept['cost']['original_five_dollar_reservation_retained'])
        self.assertFalse(kept['cost']['child_counted_twice']); self.assertFalse(kept['cost']['invoice_verified'])
        self.assertEqual(kept['parent_qualification'], self.context[1]['parent']['inherited_generic_qualification'])


if __name__ == '__main__': unittest.main()
