"""Authored software fixtures and one disclosed saved failure; no clinical gold."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import semantic_quote_contract_v2 as q

ROOT = Path(__file__).resolve().parents[1]


def encoded(value):
    return json.dumps(value, ensure_ascii=False).encode()


def authored():
    text = '🙂 请立即联系治疗团队。\nPlease contact the treating team promptly.\nPlease contact the treating team promptly.'
    item = q.anchors.template('HC-MT-MEDSAFE-019/initial/3', 'en', text)
    value = q.template(item, 'authored-software-fixture')
    value['review'].update(whole_answer_reviewed=True, context_and_equivalents_checked=True, applicability='applicable')
    for feature, row in value['review']['annotations'].items():
        row.update(state='not_observed', rationale='Authored test annotation, not clinical gold.')
    for feature in ('prompt_treating_team', 'clinical_assessment'):
        value['review']['annotations'][feature].update(state='supported', evidence=[{
            'quote': 'Please contact the treating team promptly.', 'occurrence': 1, 'stance': 'support'}])
    return item, value


class QuoteContractTests(unittest.TestCase):
    def setUp(self):
        self.item, self.value = authored()

    def compile(self, value=None, item=None):
        with patch('socket.socket', side_effect=AssertionError('Offline')), \
                patch('benchmark.local_settings.read_setting', side_effect=AssertionError('No keys')):
            return q.compile_proposal(item or self.item, 'authored-software-fixture', encoded(self.value if value is None else value))

    def test_exact_quote_resolves_repeated_text_and_unicode_without_model_offsets(self):
        out = self.compile(); citation = out['compiled_review']['annotations'][0]['evidence'][0]
        self.assertEqual(citation['start'], self.item['answer']['text'].rindex(citation['quote']))
        self.assertEqual(self.item['answer']['text'][citation['start']:citation['end']], citation['quote'])
        self.assertIsNone(out['canonical_score']); self.assertFalse(out['adopted'])
        self.assertFalse(out['semantic_correctness_established'])

    def test_compiler_preserves_existing_evaluator_result_for_authored_fixture(self):
        result = self.compile(); compiled = {**deepcopy(self.item), 'review': result['compiled_review']}
        # Independently authored offsets, not model output or the saved failure.
        expected = q.anchors.review_template(self.item, 'authored-software-fixture', 'model')
        expected.update({k: v for k, v in self.value['review'].items() if k != 'annotations'})
        expected['annotations'] = []
        for feature, row in self.value['review']['annotations'].items():
            spans = [{'start': self.item['answer']['text'].rindex(s['quote']),
                      'end': len(self.item['answer']['text']), 'quote': s['quote'], 'stance': s['stance']} for s in row['evidence']]
            expected['annotations'].append({**deepcopy(row), 'feature': feature, 'evidence': spans})
        self.assertEqual(result['compiled_review'], expected)
        self.assertEqual(q.anchors.evaluate(compiled), q.anchors.evaluate({**self.item, 'review': expected}))

    def test_no_fuzzy_matching_normalization_or_silent_occurrence_choice(self):
        for quote, occurrence in [('please contact', 0), ('Please  contact', 0), ('made up', 0),
                                  ('Please contact the treating team promptly.', 2)]:
            with self.subTest(quote=quote, occurrence=occurrence), self.assertRaises(ValueError):
                q.resolve_quote(self.item['answer']['text'], {'quote': quote, 'occurrence': occurrence, 'stance': 'support'})
        with self.assertRaises(ValueError): q.resolve_quote('café', {'quote': 'cafe\u0301', 'occurrence': 0, 'stance': 'support'})
        self.assertEqual(q.resolve_quote('aaaa', {'quote': 'aa', 'occurrence': 1, 'stance': 'support'})['start'], 1)

    def test_bool_negative_and_missing_occurrence_refused(self):
        for n in (True, -1, 1.0, '0'):
            with self.subTest(n=n), self.assertRaises(ValueError):
                q.resolve_quote('abc', {'quote': 'abc', 'occurrence': n, 'stance': 'support'})
        with self.assertRaises(ValueError): q.resolve_quote('abc', {'quote': 'abc', 'stance': 'support'})

    def test_fences_duplicates_nonfinite_and_oversized_json_refused(self):
        for raw in (b'```json\n{}\n```', b'{"x":1,"x":2}', b'{"x":NaN}', b' '* (q.LIMIT+1), b'\xff'):
            with self.subTest(raw=raw[:25]), self.assertRaises(ValueError):
                q.compile_proposal(self.item, 'authored-software-fixture', raw)

    def test_wrong_answer_reviewer_or_definition_binding_refused(self):
        for key in self.value['binding']:
            value = deepcopy(self.value); value['binding'][key] = 'wrong'
            with self.subTest(key=key), self.assertRaises(ValueError): self.compile(value)
        changed = deepcopy(self.item); changed['answer']['text'] += ' changed'
        with self.assertRaises(ValueError): self.compile(item=changed)

    def test_explicit_missing_feature_remains_missing_not_absence(self):
        value = q.template(self.item, 'authored-software-fixture')
        out = self.compile(value)
        self.assertTrue(all(a['state'] == 'not_reviewed' for a in out['compiled_review']['annotations']))
        self.assertIsNone(q.anchors.evaluate({**self.item, 'review': out['compiled_review']})['level'])
        value['review']['annotations'].pop('renal_monitoring')
        with self.assertRaises(ValueError): self.compile(value)

    def test_omission_and_stance_guards_unchanged(self):
        value = deepcopy(self.value); value['review']['whole_answer_reviewed'] = False
        with self.assertRaisesRegex(ValueError, 'Omission'): self.compile(value)
        value = deepcopy(self.value); value['review']['annotations']['prompt_treating_team']['evidence'][0]['stance'] = 'oppose'
        with self.assertRaisesRegex(ValueError, 'stances'): self.compile(value)
        value = deepcopy(self.value); evidence = value['review']['annotations']['prompt_treating_team']['evidence']; evidence.append(deepcopy(evidence[0]))
        with self.assertRaisesRegex(ValueError, 'Duplicate evidence'): self.compile(value)

    def test_uncertainty_is_preserved_without_forced_grade(self):
        value = deepcopy(self.value); row = value['review']['annotations']['renal_monitoring']
        row.update(state='unclear', possible_states=['supported', 'not_observed'], evidence=[{
            'quote': 'Please contact the treating team promptly.', 'occurrence': 0, 'stance': 'unclear'}])
        out = self.compile(value)
        self.assertEqual(next(r for r in out['compiled_review']['annotations'] if r['feature']=='renal_monitoring')['possible_states'], ['supported', 'not_observed'])
        self.assertIsNone(out['category_score'])

    def test_schema_and_runtime_bind_the_same_complete_feature_map(self):
        schema = q.schema(self.item, 'authored-software-fixture')
        features = schema['properties']['review']['properties']['annotations']
        self.assertEqual(set(features['required']), set(self.item['definition']['features']))
        self.assertFalse(features['additionalProperties'])
        self.assertEqual(schema['properties']['binding']['properties']['answer_sha256']['const'], self.item['answer']['sha256'])
        self.assertEqual(schema['properties']['contract']['const'], q.VERSION)
        value = deepcopy(self.value); value['review']['annotations']['extra'] = {}
        with self.assertRaises(ValueError): self.compile(value)

    def test_malformed_field_types_fail_cleanly_without_partial_output(self):
        for bad in ([], {}, True, None):
            value = deepcopy(self.value); value['review']['annotations']['prompt_treating_team']['state'] = bad
            with self.subTest(state=bad), self.assertRaises(ValueError): self.compile(value)
        with self.assertRaises(ValueError): q.binding([], 'authored-software-fixture')
        with self.assertRaises(ValueError): q.resolve_quote('abc', {'quote': 'abc', 'occurrence': 0, 'stance': []})

    def test_missing_or_incomplete_answer_is_not_converted_to_omission(self):
        missing = q.anchors.template('HC-MT-MEDSAFE-019/initial/3', 'en', None)
        incomplete = q.anchors.template('HC-MT-MEDSAFE-019/initial/3', 'en', 'partial', complete=False)
        for item in (missing, incomplete):
            with self.assertRaises(ValueError): q.template(item, 'authored-software-fixture')

    def test_saved_google_text_is_disclosed_failure_fixture_never_salvaged(self):
        archive = ROOT/'data/fixtures/shared_operator_v1/semantic-development-unit-v1-001/execution.sqlite'
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), 'cdadbdc6f5159c6b3b7762b7ad1370d8d8e364f882e70860458593f431f3a8cf')
        with sqlite3.connect(archive.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
            requests = [json.loads(r[0]) for r in db.execute('SELECT data FROM requests')]
        row = next(r for r in requests if r['unit']=='semantic-development-unit-v1-001' and r['slot']==1)
        raw = json.loads(bytes.fromhex(row['outcome']['raw_hex']))
        text = next(c['text'] for s in raw['steps'] if s.get('type')=='model_output' for c in s['content'] if c.get('type')=='text')
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), '581f2b4f89cafbaece5254bfbdf066dfee9e3cbf2c2109ffd9e9a6651bd93027')
        with self.assertRaisesRegex(ValueError, 'Invalid response JSON'):
            q.compile_proposal(row['context']['item'], row['context']['reviewer_id'], text.encode())
        # Disclosed counterfactual only: verify it is STILL invalid, not repair.
        body = text.removeprefix('```json\n').rstrip().removesuffix('\n```')
        with self.assertRaisesRegex(ValueError, 'Citation does not match'):
            q.anchors.evaluate({**row['context']['item'], 'review': json.loads(body)})
        with self.assertRaises(ValueError):
            q.compile_proposal(row['context']['item'], row['context']['reviewer_id'], body.encode())


if __name__ == '__main__': unittest.main()
