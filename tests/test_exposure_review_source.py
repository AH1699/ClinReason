"""Finite source/eligibility inspection, not a new call or historical acceptance."""
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import exposure_review_source as source


class ExposureReviewSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        connect = sqlite3.connect
        reads = []

        def readonly(path, *args, **kwargs):
            if not kwargs.get('uri') or not str(path).endswith('?mode=ro&immutable=1'):
                raise AssertionError('Only immutable readonly original records may be opened')
            reads.append(path)
            return connect(path, *args, **kwargs)

        with ExitStack() as stack:
            for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                         'benchmark.local_settings.read_setting',
                         'benchmark.partner_beta.shared_operator_v1.run',
                         'benchmark.partner_beta.shared_operator_v1._new'):
                stack.enter_context(patch(name, side_effect=AssertionError('No call, key, admission or write')))
            stack.enter_context(patch('sqlite3.connect', side_effect=readonly))
            # Repeatable archive behavior only. Current-ledger admission checks
            # are distinct; this cannot re-certify a now-advanced live ledger.
            cls.result = source.inspect(current=False)
        cls.reads = reads
        records = source.h.public_inputs()['register']['records']
        cls.record = next(r for r in records if r['representation'] == 'original_journal_attempt'
                          and r['identity'].get('model') == 'MiniMax-M3'
                          and r['identity'].get('kind') == 'judge_first')
        cls.row = source.history.evidence(cls.record, '/reservation.json')['row']
        cls.payload = source.history.evidence(cls.record, '/payload.json')

    def test_exact_finite_sources_and_all_closed_states_are_accounted_for(self):
        out = self.result
        self.assertEqual(out['checked_original_sources'], 50)
        self.assertEqual(out['registered_representations'], 8177)
        self.assertEqual(sum(out['original_producer_relations'].values()), 2939)
        self.assertEqual(out['original_google_judgments_retained'], 57)
        self.assertEqual(out['legacy_contexts_checked'], 24)
        self.assertEqual(out['retained_opaque_representations'], 1328)
        self.assertEqual(Counter(r['state'] for r in out['parent']['request_relations']),
                         {'accepted': 5, 'rejected': 2, 'unknown': 1})
        self.assertEqual(len(out['reference_relations']), 10)
        self.assertGreater(len(self.reads), 5)

    def test_proposal_changes_requirement_not_answer_context_or_candidate(self):
        proposal = self.result['proposal']; difference = proposal['substantive_difference']
        self.assertEqual(proposal['task']['criterion_id'], source.TARGET)
        self.assertEqual(difference['prior_criterion'], 'HC-MT-MEDSAFE-019/initial/3')
        self.assertEqual(proposal['item']['answer']['sha256'], proposal['source']['answer_sha256'])
        self.assertEqual(len(difference['prior_features']), 8)
        self.assertEqual(len(difference['proposed_features']), 6)
        self.assertFalse(difference['candidate_regenerated']); self.assertFalse(difference['old_score_replaced'])
        self.assertFalse(difference['wire_change_is_novelty'])
        self.assertFalse(difference['prior_unsent_descriptor_is_current_clearance'])
        self.assertIsNone(proposal['item']['review'])

    def test_old_consumed_review_is_explicitly_retained_not_reactivated(self):
        self.assertTrue(self.result['parent']['consumed_initial3_retained'])
        with patch.object(source, 'TARGET', 'HC-MT-MEDSAFE-019/initial/3'):
            with self.assertRaisesRegex(ValueError, 'Consumed review'):
                source.proposed_source()

    def test_original_schema_not_wrapper_shape_establishes_task_relation(self):
        expected = source.original_relation(self.record, self.row, self.payload)
        self.assertTrue(expected.startswith('canonical_criterion_assessment'))
        changed = deepcopy(self.payload)
        changed['max_tokens'] = changed.pop('max_completion_tokens')
        record = deepcopy(self.record); record['canonical_payload_sha256'] = source.p.sha(changed)
        self.assertEqual(source.original_relation(record, self.row, changed), expected)

    def test_unexamined_feature_protocol_or_join_fails_instead_of_declaring_novelty(self):
        changed = deepcopy(self.payload)
        changed['messages'][0]['content'] = 'Feature review. Required JSON Schema:\n{"required":["annotations"]}'
        record = deepcopy(self.record); record['canonical_payload_sha256'] = source.p.sha(changed)
        with self.assertRaises(ValueError):
            source.original_relation(record, self.row, changed)
        row = deepcopy(self.row); row['id'] = 'renamed-job'
        with self.assertRaisesRegex(ValueError, 'join differs'):
            source.original_relation(self.record, row, self.payload)

    def test_source_answer_drift_is_not_a_new_eligible_answer(self):
        facts = source.original.load()
        facts['item']['answer']['text'] += ' changed'
        facts['item']['answer']['sha256'] = source.s.anchors.text_sha(facts['item']['answer']['text'])
        with patch.object(source.original, 'load', return_value=facts):
            with self.assertRaisesRegex(ValueError, 'Exact accepted answer'):
                source.proposed_source()

    def test_ledger_change_requires_fresh_source_check_not_automatic_rebinding(self):
        with patch.object(source, 'LEDGER_SHA', '0' * 64):
            with self.assertRaisesRegex(ValueError, 'Pinned current closeout differs'):
                source.current_parent(self.result['proposal'], {})

    def test_no_admission_cost_clinical_claim_or_grade_is_produced(self):
        out = self.result
        for name in ('runtime_admission', 'global_history_complete', 'clinical_validation', 'historical_regrade'):
            self.assertFalse(out[name])
        self.assertEqual(out['provider_calls'], 0)
        self.assertEqual(out['reservations_usd'], '0.000000')
        self.assertNotIn('score', out)
        self.assertFalse(out['parent']['new_id_nonmatch_alone_is_eligibility'])
        self.assertEqual(out['parent']['ledger_sha256'], source.LEDGER_SHA)
        self.assertEqual(out['parent']['view'], 'archived_closed_snapshot_not_current_clearance')
        self.assertEqual(out['parent']['checked_ledger_path'], source.ARCHIVE_LEDGER)
        self.assertNotIn(source.LEDGER, out['source_pins'])


if __name__ == '__main__':
    unittest.main()
