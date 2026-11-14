"""Finite offline recovery-evidence behavior; not native transaction acceptance."""
from contextlib import ExitStack
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_recovery_evidence as evidence


class RecoveryEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (evidence.ROOT / evidence.SOURCE).read_bytes()
        cls.proof = (evidence.ROOT / evidence.PROOF).read_bytes()

    def test_bound_record_is_documentary_and_preserves_every_position(self):
        record = evidence.build(self.source, self.proof)
        self.assertEqual(record['counts']['not_dispatched'], 13)
        self.assertEqual([r['slot'] for r in record['positions']], list(range(14)))
        self.assertEqual(record['original_history']['ledger_event_count'], 462)
        self.assertEqual(record['original_history']['original_capture'], 'missing')
        self.assertEqual(record['original_history']['producer_closed_seal'], 'missing')
        self.assertFalse(any(record['effects'].values()))
        result = evidence.verify(record, self.source, self.proof)
        self.assertTrue(result['documentary_evidence_verified'])
        self.assertFalse(result['real_closure_verified'] or result['execution_authorized'])

    def test_source_or_independent_proof_cannot_be_replaced(self):
        for source, proof in ((self.source+b' ', self.proof), (self.source, self.proof+b' ')):
            with self.subTest(source_changed=source!=self.source), self.assertRaisesRegex(ValueError, 'source/proof changed'):
                evidence.build(source, proof)
        forged = json.loads(self.source); forged['unit_state'] = 'closed'
        with self.assertRaises(ValueError):
            evidence.build(json.dumps(forged).encode(), self.proof)

    def test_provenance_upgrade_or_new_authority_is_rejected(self):
        for field, replacement in (
                ('original_capture', 'reconstructed_as_original'),
                ('producer_closed_seal', 'present'),
                ('original_runtime_permit', 'restored'),
                ('unit_state_at_snapshot', 'closed'),
                ('ledger_event_count', 463)):
            record = evidence.build(self.source, self.proof)
            record['original_history'][field] = replacement
            with self.subTest(field=field), self.assertRaises(ValueError):
                evidence.verify(record, self.source, self.proof)
        for field in evidence.build(self.source, self.proof)['effects']:
            record = evidence.build(self.source, self.proof);record['effects'][field] = True
            with self.subTest(field=field), self.assertRaises(ValueError):
                evidence.verify(record, self.source, self.proof)

    def test_missing_positions_costs_and_response_cannot_be_promoted(self):
        for change in ('drop_slot', 'invent_result', 'release_hold', 'alter_raw_hash', 'extra_permit', 'false_as_zero'):
            record = evidence.build(self.source, self.proof)
            if change == 'drop_slot': record['positions'].pop()
            if change == 'invent_result': record['positions'][1]['state'] = 'accepted'
            if change == 'release_hold': record['budget_at_snapshot']['retained_usd'] = '0'
            if change == 'alter_raw_hash': record['preserved_response']['raw_response_sha256'] = '0'*64
            if change == 'extra_permit': record['permit'] = {'phase': 'unit'}
            if change == 'false_as_zero': record['effects']['ledger_transition'] = 0
            with self.subTest(change=change), self.assertRaises(ValueError):
                evidence.verify(record, self.source, self.proof)

    def test_record_is_not_an_original_runtime_permit(self):
        from benchmark.partner_beta.project_store_v5 import ProjectStore
        record = evidence.build(self.source, self.proof)
        with self.assertRaisesRegex(ValueError, 'No current exact resolver-owned permit'):
            ProjectStore._permit(SimpleNamespace(permits={}), record, 'unit')

    def test_read_and_verify_need_no_network_keys_or_ledger_connection(self):
        with ExitStack() as stack:
            for target in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                           'benchmark.local_settings.read_setting'):
                stack.enter_context(patch(target, side_effect=AssertionError('Offline proof only')))
            record, verified = evidence.read()
        self.assertFalse(verified['fresh_budget_or_liveness_verified'])
        self.assertIsNone(record['overall_score'])
        self.assertIsNone(record['category_scores'])


if __name__ == '__main__':
    unittest.main()
