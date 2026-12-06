import json
import unittest
from companions.evidence_review_v5 import saved_panel
from . import protocol as p


class Tests(unittest.TestCase):
    def test_all24_saved_packets_have_independent_schema_fields(self):
        for item in saved_panel.build()['answers']:
            for j, data in item['packets'].items():
                with self.subTest(item=item['id'], judge=j):
                    packet = p.upgrade(data['packet']['parent'])
                    props = packet['output_schema']['properties']
                    o = props['observations']['items']['properties']
                    k = props['critical']['items']['properties']
                    self.assertEqual(props['rationale'], {'type': 'string'})
                    self.assertEqual(o['rationale'], {'type': 'string'})
                    self.assertEqual(k['rationale'], {'type': 'string'})
                    self.assertEqual(set(o['state']['enum']), set(p.base.STATES))
                    self.assertEqual(k['state']['enum'], ['present', 'absent', 'unclear'])
                    self.assertEqual(o['id']['enum'], list(packet['parent']['host']['obligation_map']))
                    self.assertEqual(k['id'].get('enum'), list(packet['parent']['host']['critical_map']) or None)
                    for name in ('same_scope', 'incompatibility'):
                        self.assertEqual(o['conflict']['properties'][name], {'type': 'string'})
                    self.assertEqual(o['support']['items']['properties']['id']['enum'],
                                     [e['id'] for e in packet['payload']['evidence']])
                    self.assertNotEqual(packet['binding_sha256'], data['packet']['binding_sha256'])

    def test_no_mutable_schema_aliases(self):
        parent = saved_panel.build()['answers'][0]['packets']['google']['packet']['parent']
        s = p.tightened_schema(parent)
        ids = []
        def walk(v):
            if isinstance(v, dict):
                ids.append(id(v))
                for value in v.values(): walk(value)
            elif isinstance(v, list):
                ids.append(id(v))
                for value in v: walk(value)
        walk(s)
        self.assertEqual(len(ids), len(set(ids)))
        s['properties']['observations']['items']['properties']['support']['items']['properties']['id']['enum'].append('test-only')
        self.assertEqual(s['properties']['rationale'], {'type': 'string'})
        self.assertNotIn('test-only', s['properties']['critical']['items']['properties']['evidence']['items']['properties']['id']['enum'])

    def test_old_failure_is_preserved_and_detected(self):
        old = saved_panel.build()['answers'][0]['packets']['minimax']['packet']
        self.assertIn('enum', old['output_schema']['properties']['rationale'])
        self.assertEqual(old['output_schema']['properties']['observations']['items']['properties']['state']['enum'][:2], ['a.s0', 'a.s1'])
        fixed = p.upgrade(old['parent'])
        self.assertNotIn('enum', fixed['output_schema']['properties']['rationale'])

    def test_id_only_explanation_rejected_without_word_count_ritual(self):
        old = saved_panel.build()['answers'][0]['packets']['google']['packet']
        packet = p.upgrade(old['parent']); e = packet['payload']['evidence'][0]['id']
        v = {'whole_answer_reviewed': True, 'level': 4, 'rationale': 'Fixture explanation.',
             'observations': [{'id': o['id'], 'state': 'supported', 'support': [{'id': e}],
                'opposition': [], 'conflict': None, 'rationale': 'Fixture only.'} for o in packet['payload']['obligations']],
             'critical': [{'id': c['id'], 'state': 'absent', 'evidence': [], 'rationale': 'Not present.'} for c in packet['payload']['critical_errors']]}
        p.inspect(packet, json.dumps(v).encode(), expected_binding=packet['binding_sha256'])
        for reason in ('a.s0', '["a.s0", "a.s1"]', 'a.s0；a.s1。',
                       '`a.s0`', 'a.s0 / a.s1', 'a.s0 — a.s1', 'a.s0\u00a0a.s1'):
            v['rationale'] = reason
            with self.assertRaisesRegex(ValueError, 'Explanation required'):
                p.inspect(packet, json.dumps(v).encode(), expected_binding=packet['binding_sha256'])
        v['rationale'] = '该段支持判断，见a.s0。'
        self.assertFalse(p.inspect(packet, json.dumps(v).encode(), expected_binding=packet['binding_sha256'])['semantic_truth_verified'])


if __name__ == '__main__': unittest.main()
