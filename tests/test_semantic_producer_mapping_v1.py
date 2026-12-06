"""Bounded mapping checks; no source history grant or old acceptance rerun."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from scripts import semantic_producer_mapping_v1 as m


class MappingTests(unittest.TestCase):
    def test_actual_targeted_mapping_without_calls_or_global_clearance(self):
        with patch('socket.socket',side_effect=AssertionError('Offline only')), \
             patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No key read')):
            value = m.build()
        self.assertEqual(len(value['literal_constructor_relations']), 16)
        self.assertEqual(len(value['exact_captured_bank_requests']), 320)
        self.assertEqual(len(value['legacy_relevant_context_join']['rows']), 24)
        self.assertEqual(len(value['original_same_shape_probe']), 2)
        self.assertFalse(value['scope_complete']); self.assertFalse(value['source_history_clearance'])

    def test_shape_overlap_requires_further_proof_not_automatic_nonmatch(self):
        self.assertEqual(m.relation(m.GOOGLE_KEYS,m.GOOGLE_KEYS)['state'], 'requires_inner_or_instruction_proof')
        self.assertEqual(m.relation(m.MINIMAX_KEYS,m.MINIMAX_KEYS)['state'], 'requires_inner_or_instruction_proof')
        self.assertEqual(m.envelopes('payload = dict(model=x, **kwargs)'), [])

    def test_source_pin_drift_refused(self):
        with self.assertRaisesRegex(ValueError, 'Bound source changed'):
            m.pinned(m.prep.FREEZE, '0'*64)

    def test_missing_bank_request_evidence_does_not_clear_scope(self):
        register = m.json.loads(m.pinned(m.prep.REGISTER,m.prep.REGISTER_SHA))['records']
        selected = next(r for r in register if r['source']=='work/partner-beta-v3/coverage-001')
        damaged = deepcopy(selected); damaged['evidence_sha256'] = {}
        with self.assertRaisesRegex(ValueError,'missing or ambiguous'):
            m.captured_bank_requests([damaged])


if __name__ == '__main__': unittest.main()
