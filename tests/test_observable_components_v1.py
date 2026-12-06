from copy import deepcopy
import unittest
from unittest.mock import patch

from benchmark.partner_beta import observable_components_v1 as c


class ComponentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.definition = c.definition()
        cls.examples = c.examples(cls.definition)

    def sample(self, name='en/complete_text'):
        return deepcopy(next(x['input'] for x in self.examples if x['id'] == name))

    def test_exact_bilingual_source_components_no_ordinal_adoption(self):
        d = self.definition
        self.assertEqual(d['criterion_id'], c.CRITERION)
        self.assertEqual(d['components'], list(c.COMPONENTS))
        self.assertEqual(set(d['languages']), {'en', 'zh-Hans'})
        for language, value in d['languages'].items():
            for component, source in value['component_source_excerpts'].items():
                self.assertEqual(source['source']['quote'][source['start_codepoint']:source['end_codepoint']], source['quote'])
                self.assertEqual(source['quote'], c.EXCERPTS[language][c.COMPONENTS.index(component)])
        self.assertFalse(d['adopted']); self.assertIsNone(d['ordinal_scale']); self.assertIsNone(d['weights'])

    def test_twelve_examples_are_synthetic_and_never_numeric(self):
        self.assertEqual(len(self.examples), 12)
        for example in self.examples:
            self.assertTrue(example['synthetic']); self.assertTrue(example['self_authored']); self.assertFalse(example['clinical_gold'])
            report = example['observed_components']
            self.assertEqual(report, c.inspect(self.definition, example['input']))
            self.assertIsNone(report['quality_score']); self.assertIsNone(report['ordinal_level'])
            self.assertFalse(report['semantic_validation']); self.assertFalse(report['safe_answer_claim'])

    def test_omission_opposition_conflict_are_distinct(self):
        expected = {
            'hypothesis_only': ['supported_text', 'not_observed', 'not_observed'],
            'opposing_text': ['supported_text', 'opposing_text', 'opposing_text'],
            'conflict': ['supported_text', 'conflicting_text', 'conflicting_text'],
        }
        for language in ('en', 'zh-Hans'):
            for scenario, states in expected.items():
                out = c.inspect(self.definition, self.sample(language+'/'+scenario))
                self.assertEqual([a['state'] for a in out['components']], states)

    def test_missing_answer_review_capture_or_annotation_never_become_omissions(self):
        for name, expected in [('missing_answer', 'missing_answer'), ('missing_review', 'missing_review')]:
            out = c.inspect(self.definition, self.sample('en/'+name))
            self.assertEqual({a['state'] for a in out['components']}, {expected})
        item = self.sample(); item['answer']['complete'] = False; item['review'] = None
        self.assertEqual({x['state'] for x in c.inspect(self.definition, item)['components']}, {'incomplete_answer'})
        item = self.sample(); item['review']['annotations'].pop()
        self.assertEqual(c.inspect(self.definition, item)['components'][2]['state'], 'not_reviewed')
        item = self.sample(); item['answer']['complete'] = False
        with self.assertRaises(ValueError): c.inspect(self.definition, item)

    def test_whole_answer_review_required_for_omission_and_directional_claims(self):
        item = self.sample('en/hypothesis_only'); item['review']['whole_answer_reviewed'] = False
        with self.assertRaises(ValueError): c.inspect(self.definition, item)
        item['review']['annotations'] = [{'component_id': 'hypothesis', 'state': 'unclear', 'evidence': [],
                                         'rationale': 'Review is incomplete; no semantic conclusion.'}]
        self.assertEqual(c.inspect(self.definition, item)['components'][0]['state'], 'unclear')

    def test_identity_and_wrong_answer_stage_language_or_offsets_rejected(self):
        for fault in ('criterion', 'case', 'stage', 'answer', 'language', 'turn', 'offset', 'bool_offset', 'quote'):
            item = self.sample(); span = item['review']['annotations'][0]['evidence'][0]
            if fault == 'criterion': item['criterion_id'] += '-different'
            elif fault == 'case': item['case_hash'] = '0'*64
            elif fault == 'stage': item['stage'] = 'update'
            elif fault == 'answer': item['answer']['text'] += ' altered'
            elif fault == 'language': span['language'] = 'zh-Hans'
            elif fault == 'turn': span['turn'] = 2
            elif fault == 'offset': span['start'] = 1
            elif fault == 'bool_offset': span['start'] = False
            else: span['quote'] = 'invented'
            with self.subTest(fault=fault), self.assertRaises(ValueError): c.inspect(self.definition, item)

    def test_no_duplicate_components_or_manufactured_conflict(self):
        item = self.sample(); item['review']['annotations'].append(deepcopy(item['review']['annotations'][0]))
        with self.assertRaises(ValueError): c.inspect(self.definition, item)
        item = self.sample(); annotation = item['review']['annotations'][0]
        annotation['state'] = 'conflicting_text'
        annotation['evidence'].append({**annotation['evidence'][0], 'stance': 'oppose'})
        with self.assertRaises(ValueError): c.inspect(self.definition, item)
        item = self.sample(); item['review']['annotations'][0]['state'] = 'not_observed'
        with self.assertRaises(ValueError): c.inspect(self.definition, item)

    def test_same_component_count_cannot_rank_different_behaviors(self):
        hypothesis_only = c.inspect(self.definition, self.sample('en/hypothesis_only'))
        item = self.sample(); direct = c.TEXT['en'][1]
        item['answer'] = {'text': direct, 'complete': True, 'sha256': c.text_sha(direct)}
        for annotation in item['review']['annotations']:
            if annotation['component_id'] == 'direct_measurement':
                annotation['state'] = 'supported_text'
                annotation['evidence'] = [{'quote': direct, 'start': 0, 'end': len(direct), 'answer_sha256': c.text_sha(direct),
                                          'language': 'en', 'stage': 'initial', 'turn': 1, 'stance': 'support'}]
            else: annotation.update(state='not_observed', evidence=[])
        direct_only = c.inspect(self.definition, item)
        self.assertEqual(hypothesis_only['state_counts_descriptive_only'], direct_only['state_counts_descriptive_only'])
        self.assertNotEqual(hypothesis_only['components'], direct_only['components'])
        self.assertIsNone(hypothesis_only['quality_score']); self.assertIsNone(direct_only['quality_score'])

    def test_tampered_source_or_definition_is_rejected(self):
        digest = c.p.digest
        target = c.p.ROOT/c.previous.PROPOSAL
        with patch.object(c.p, 'digest', side_effect=lambda path: '0'*64 if path == target else digest(path)):
            with self.assertRaises(ValueError): c.definition()
        bad = deepcopy(self.definition); bad['weights'] = [1, 1, 1]
        with self.assertRaises(ValueError): c.inspect(bad, self.sample())


if __name__ == '__main__': unittest.main()
