import copy
import json
import unittest
from companions.semantic_check_v1 import protocol as old, plan, review
from . import protocol as p


class Tests(unittest.TestCase):
    def setUp(self):
        design = plan.build()
        self.compiled = review.prepare(design, design['review_slots'][4], design['inherited_answers'])
        self.parent = self.compiled['compact_packet']
        self.packet = p.upgrade(self.parent)
        self.value = review.fixture(self.compiled, 4)

    def inspect(self, value):
        return p.inspect(self.packet, json.dumps(value).encode(), expected_binding=self.packet['binding_sha256'])

    def test_exact_passages_are_host_resolved_not_semantic_proof(self):
        r = self.inspect(self.value)
        self.assertFalse(r['semantic_truth_verified'])
        self.assertFalse(r['historical_regrade'])
        for f in r['functions'].values():
            for o in f['observations']:
                for s in o['support_resolved']:
                    self.assertEqual(s['quote'], self.parent['host']['answer'][s['start']:s['end']])

    def test_parent_unchanged_and_distinct_bound_instructions(self):
        before = copy.deepcopy(self.parent)
        p.upgrade(self.parent)
        self.assertEqual(before, self.parent)
        self.assertNotEqual(self.packet['binding_sha256'], self.parent['binding_sha256'])
        for field in ('instruction', 'payload', 'output_schema'):
            q = copy.deepcopy(self.packet)
            q[field] = 'tampered'
            with self.assertRaises(ValueError):
                p.inspect(q, b'{}', expected_binding=q['binding_sha256'])

    def test_no_wrong_case_or_extra_fields_or_string_references(self):
        for mutation in ('camelcase', 'extra_observation', 'bare_reference', 'bad_alias', 'empty_support'):
            with self.subTest(mutation=mutation):
                v = copy.deepcopy(self.value)
                if mutation == 'camelcase':
                    v['whole_answerReviewed'] = v.pop('whole_answer_reviewed')
                elif mutation == 'extra_observation':
                    v['observations'][0]['function'] = 'invented'
                elif mutation == 'bare_reference':
                    v['observations'][0]['support'] = [v['observations'][0]['support'][0]['id']]
                elif mutation == 'bad_alias':
                    v['observations'][0]['support'] = [{'id': 'a.s00000'}]
                else:
                    v['observations'][0]['support'] = []
                with self.assertRaises(ValueError):
                    self.inspect(v)

    def test_reject_extra_null_critical_keys_and_wrong_inventory(self):
        h = copy.deepcopy(self.parent['host'])
        h['critical_definitions'] = {'test_error': 'Endorses the declared prohibited action.'}
        h['anchor']['critical_defeat_functions'] = {'test_error': next(iter(h['definition']['components']))}
        self.parent = old.prepare(h['definition'], h['context'], h['answer'], h['language'],
                                  h['anchor'], h['critical_definitions'], h['scope'])
        self.packet = p.upgrade(self.parent)
        self.value['critical'] = [{'id': 'k0', 'state': 'absent', 'evidence': [], 'rationale': 'Software fixture only.'}]
        for key in ('conflict', 'state_note'):
            v = copy.deepcopy(self.value)
            v['critical'][0][key] = None
            with self.assertRaises(ValueError):
                self.inspect(v)
        v = copy.deepcopy(self.value)
        v['observations'][0]['id'] = v['critical'][0]['id']
        with self.assertRaises(ValueError):
            self.inspect(v)

    def test_duplicate_json_keys_rejected_without_salvage(self):
        raw = json.dumps(self.value).replace('"state": "supported"', '"state":"absent","state":"supported"', 1)
        with self.assertRaises(ValueError):
            p.inspect(self.packet, raw.encode(), expected_binding=self.packet['binding_sha256'])

    def test_compound_partial_does_not_gain_complete_function(self):
        # Fixture has at least two observations within a function. One valid
        # supporting span cannot compensate for an explicitly absent requirement.
        v = copy.deepcopy(self.value)
        o = v['observations'][0]
        o.update(state='absent', support=[], opposition=[], rationale='Required meaning absent.')
        with self.assertRaises(ValueError):
            self.inspect(v)  # high-grade prerequisite now fails

    def test_does_not_claim_to_detect_semantic_lie(self):
        # Deliberately wrong interpretation of a real span: structural checks
        # can accept this. Real judge checks, not this unit test, must detect it.
        self.value['observations'][0]['rationale'] = 'Deliberately false interpretation in a software fixture.'
        r = self.inspect(self.value)
        self.assertFalse(r['semantic_truth_verified'])


if __name__ == '__main__':
    unittest.main()
