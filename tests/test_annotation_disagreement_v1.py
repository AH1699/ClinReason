from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmark.partner_beta import annotation_disagreement_v1 as a
from scripts import annotation_disagreement_v1 as cli


class AnnotationDisagreementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = a.paired_examples()
        cls.views = {p['id']: a.compare(p['left'], p['right']) for p in cls.pairs}

    def pair(self, name='en/matching'):
        return deepcopy(next(p for p in self.pairs if p['id'] == name))

    def test_exact_twelve_synthetic_pairs_reuse_saved_answers(self):
        self.assertEqual(len(self.pairs), 12)
        examples = {x['id']: x for x in a.saved_examples()['examples']}
        for pair in self.pairs:
            self.assertTrue(pair['synthetic']); self.assertTrue(pair['self_authored'])
            self.assertFalse(pair['independent_annotators']); self.assertFalse(pair['clinical_gold'])
            self.assertFalse(pair['answer_text_changed'])
            source = examples[pair['source_example']['id']]['input']
            self.assertEqual(pair['source_example']['original_input_sha256'], a.p.sha(source))
            for side in ('left', 'right'):
                self.assertEqual(pair[side]['observation']['answer'], source['answer'])

    def test_matching_counts_are_descriptive_not_validated_agreement(self):
        value = self.views['en/matching']; counts = value['coverage']
        self.assertEqual((counts['original_planned_components'], counts['jointly_reviewed'],
                          counts['jointly_determinate'], counts['same_determinate_state']), (3, 3, 3, 3))
        self.assertIsNone(value['agreement_rate']); self.assertIsNone(value['quality_score'])
        for key in ('independent_annotators_verified', 'semantic_validation', 'measured_semantic_agreement', 'automatic_adjudication', 'historical_regrade'):
            self.assertFalse(value[key])

    def test_opposing_annotations_keep_both_exact_quotes_without_adjudication(self):
        for lang in ('en', 'zh-Hans'):
            value = self.views[lang+'/opposite_annotations']; row = value['rows'][1]
            self.assertEqual(row['relation'], 'different_states')
            self.assertEqual((row['left']['state'], row['right']['state']), ('supported_text', 'opposing_text'))
            self.assertIsNone(row['adjudicated_state'])
            self.assertEqual(value['coverage']['different_determinate_states'], 1)
            for side, stance in (('left', 'support'), ('right', 'oppose')):
                span = row[side]['evidence'][0]
                self.assertEqual(span['stance'], stance)
                self.assertEqual(value['answer']['text'][span['start']:span['end']], span['quote'])
                self.assertEqual(span['answer_sha256'], value['identity']['answer_sha256'])

    def test_label_agreement_keeps_different_citation_visible(self):
        value = self.views['en/different_citation']
        self.assertEqual(value['coverage']['same_determinate_state'], 3)
        self.assertEqual(value['coverage']['same_state_different_citations'], 1)
        self.assertEqual(value['rows'][1]['relation'], 'same_state_different_evidence')
        self.assertNotEqual(value['rows'][1]['left']['evidence'], value['rows'][1]['right']['evidence'])

    def test_missing_review_is_not_affirmative_omission_or_agreement(self):
        value = self.views['en/review_missing']
        self.assertEqual(value['rows'][1]['left']['state'], 'not_observed')
        self.assertEqual(value['rows'][1]['right']['state'], 'missing_review')
        self.assertEqual(value['coverage']['jointly_reviewed'], 0)
        self.assertEqual(value['coverage']['same_determinate_state'], 0)
        self.assertEqual(value['coverage']['not_jointly_reviewed'], 3)
        self.assertTrue(all(x['relation'] == 'not_jointly_reviewed' for x in value['rows']))

    def test_partial_unclear_preserves_original_and_joint_denominators(self):
        value = self.views['en/partial_unclear']; counts = value['coverage']
        self.assertEqual((counts['original_planned_components'], counts['left_explicitly_annotated'],
                          counts['right_explicitly_annotated'], counts['jointly_reviewed'],
                          counts['jointly_determinate'], counts['jointly_reviewed_with_unclear'],
                          counts['not_jointly_reviewed']), (3, 3, 2, 2, 1, 1, 1))
        self.assertEqual(value['rows'][1]['relation'], 'unclear_in_pair')
        self.assertEqual(value['rows'][2]['right']['state'], 'not_reviewed')
        for view in self.views.values():
            x = view['coverage']
            self.assertEqual(x['original_planned_components'], x['jointly_reviewed']+x['not_jointly_reviewed'])
            self.assertEqual(x['jointly_reviewed'], x['jointly_determinate']+x['jointly_reviewed_with_unclear'])
            self.assertEqual(x['jointly_determinate'], x['same_determinate_state']+x['different_determinate_states'])

    def test_missing_and_incomplete_answers_never_establish_semantic_agreement(self):
        missing = self.views['en/answer_missing']
        self.assertTrue(missing['availability_only']); self.assertFalse(missing['identity']['same_answer_verified'])
        self.assertEqual(missing['coverage']['jointly_reviewed'], 0)
        pair = self.pair()
        for side in ('left', 'right'):
            pair[side]['observation']['answer']['complete'] = False
            pair[side]['observation']['review'] = None
        result = a.compare(pair['left'], pair['right'])
        self.assertTrue(result['identity']['same_answer_verified'])
        self.assertEqual(result['coverage']['jointly_reviewed'], 0)
        self.assertEqual({r['left']['state'] for r in result['rows']}, {'incomplete_answer'})
        pair['right']['observation']['answer'] = None
        with self.assertRaises(ValueError): a.compare(pair['left'], pair['right'])

    def test_wrong_answer_case_language_stage_turn_or_definition_denied(self):
        for fault in ('answer', 'case_hash', 'language', 'stage', 'criterion_id', 'turn', 'definition', 'capture'):
            pair = self.pair(); right = pair['right']; item = right['observation']
            if fault == 'answer':
                item['answer']['text'] += ' Another answer.'
                item['answer']['sha256'] = a.c.text_sha(item['answer']['text'])
            elif fault == 'turn': right['turn'] = 2
            elif fault == 'definition': right['definition_sha256'] = '0'*64
            elif fault == 'capture': item['answer']['complete'] = False
            else: item[fault] = 'changed'
            with self.subTest(fault=fault), self.assertRaises(ValueError): a.compare(pair['left'], right)
        pair = self.pair()
        for side in ('left', 'right'): pair[side]['observation']['case_hash'] = '0'*64
        with self.assertRaises(ValueError): a.compare(pair['left'], pair['right'])

    def test_original_validator_rejects_contradictory_annotation_structure(self):
        for fault in ('state', 'quote', 'turn', 'whole_review', 'duplicate'):
            pair = self.pair(); review = pair['right']['observation']['review']; row = review['annotations'][0]
            if fault == 'state': row['state'] = 'not_observed'
            elif fault == 'quote': row['evidence'][0]['quote'] = 'invented'
            elif fault == 'turn': row['evidence'][0]['turn'] = 2
            elif fault == 'whole_review': review['whole_answer_reviewed'] = False
            else: review['annotations'].append(deepcopy(row))
            with self.subTest(fault=fault), self.assertRaises(ValueError): a.compare(pair['left'], pair['right'])

    def test_evidence_order_alone_does_not_create_disagreement(self):
        pair = self.pair('en/opposite_annotations')
        pair['right'] = deepcopy(pair['left'])
        pair['right']['observation']['review']['annotations'][2]['evidence'].reverse()
        value = a.compare(pair['left'], pair['right'])
        self.assertEqual(value['coverage']['same_state_different_citations'], 0)
        self.assertEqual(value['coverage']['same_determinate_state'], 3)
        self.assertNotEqual(value['supplied_set_sha256']['left'], value['supplied_set_sha256']['right'])

    def test_unclear_without_whole_review_stays_unclear_not_omission(self):
        pair = self.pair(); review = pair['right']['observation']['review']
        review['whole_answer_reviewed'] = False
        review['annotations'] = [{'component_id': 'hypothesis', 'state': 'unclear', 'evidence': [],
                                  'rationale': 'Partial review only; unresolved.'}]
        value = a.compare(pair['left'], pair['right'])
        self.assertEqual(value['coverage']['jointly_reviewed'], 1)
        self.assertEqual(value['coverage']['jointly_determinate'], 0)
        self.assertFalse(value['whole_answer_reviewed']['right'])

    def test_inputs_and_all_supplied_provenance_preserved(self):
        pair = self.pair(); before = deepcopy(pair)
        value = a.compare(pair['left'], pair['right'])
        self.assertEqual(pair, before)
        for side in ('left', 'right'):
            self.assertEqual(value['supplied_sets'][side], pair[side])
            self.assertEqual(value['supplied_set_sha256'][side], a.p.sha(pair[side]))
        self.assertEqual(value['source_definition'], a.saved_examples()['definition']['languages']['en'])

    def test_json_roundtrip_bilingual_render_and_tamper_rejection(self):
        for value in self.views.values():
            restored = json.loads(json.dumps(value, ensure_ascii=False, sort_keys=True))
            self.assertEqual(value, restored)
            for lang in ('en', 'zh'):
                text = a.render(restored, lang)
                self.assertEqual(text, a.render(value, lang))
                self.assertIn(value['identity']['definition_sha256'], text)
                for row in value['rows']:
                    self.assertIn(row['component_id'], text)
                    self.assertIn(row['source']['source']['file_sha256'], text)
        changed = deepcopy(self.views['en/matching']); changed['coverage']['jointly_reviewed'] = 0
        with self.assertRaises(ValueError): a.render(changed)
        with self.assertRaises(ValueError): a.render(self.views['en/matching'], 'invalid')

    def test_sealed_example_or_parent_drift_rejected(self):
        digest = a.p.digest
        for rel in (a.PARENT, a.EXAMPLES):
            with self.subTest(path=rel), patch.object(a.p, 'digest', side_effect=lambda path, rel=rel: '0'*64 if path == a.p.ROOT/rel else digest(path)):
                with self.assertRaises(ValueError): a.saved_examples()

    def test_cli_synthetic_and_local_pair_paths(self):
        for language in ('en', 'zh', 'json'):
            output = io.StringIO()
            with redirect_stdout(output): cli.main(['--language', language])
            if language == 'json':
                decoded = json.loads(output.getvalue())
                self.assertIn('synthetic', decoded['origin'])
                self.assertEqual(decoded['comparison'], self.views['en/opposite_annotations'])
            else: self.assertIn('合成' if language == 'zh' else 'Synthetic', output.getvalue())
        pair = self.pair('zh-Hans/partial_unclear')
        with tempfile.TemporaryDirectory(prefix='annotation-input-fixture-', dir=a.p.ROOT/'work') as tmp:
            path = Path(tmp)/'pair.json'
            path.write_text(json.dumps({k: pair[k] for k in ('left', 'right')}, ensure_ascii=False))
            output = io.StringIO()
            with redirect_stdout(output): cli.main(['--input', str(path), '--language', 'json'])
            decoded = json.loads(output.getvalue())
            self.assertEqual(decoded['comparison'], self.views['zh-Hans/partial_unclear'])
            self.assertIn('independence_not_verified', decoded['origin'])
        with self.assertRaises(ValueError): cli.main(['--example', 'missing'])


if __name__ == '__main__': unittest.main()
