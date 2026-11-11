"""Native saved-source joins; read-only, no grants or provider calls."""
from contextlib import ExitStack
from copy import deepcopy
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import canonical_task_history as history


class CanonicalHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = history.h.public_inputs()

    def bank(self):
        record = deepcopy(next(r for r in self.inputs['register']['records']
                               if r['record_id'] == 'work/partner-beta-gemini-v2/run-001/jobs/0088'))
        return record, history.evidence(record, '/request.json'), history.evidence(record, '/request.json', transport=True)

    def test_native_source_inspection_preserves_exclusions_and_does_not_admit(self):
        before = history.p.digest(history.p.ROOT / history.LEDGER)
        connect = sqlite3.connect
        def readonly(path, *args, **kwargs):
            self.assertIn('?mode=ro&immutable=1', path); self.assertTrue(kwargs['uri'])
            return connect(path, *args, **kwargs)
        with ExitStack() as stack:
            denied = [stack.enter_context(patch(target, side_effect=AssertionError('No external or writable operation')))
                      for target in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                                     'benchmark.partner_beta.shared_operator_v1.run',
                                     'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator.__init__')]
            stack.enter_context(patch.object(sqlite3, 'connect', side_effect=readonly))
            value = history.inspect()
            self.assertFalse(any(m.call_count for m in denied))
        self.assertEqual(before, history.p.digest(history.p.ROOT / history.LEDGER))
        self.assertEqual((len(value['original_journals']), len(value['original_banks']), len(value['original_judges'])),
                         (2619, 319, 57))
        self.assertEqual(value['checked_producer_sources'] + len(value['reference_relations']), 50)
        self.assertEqual(value['registered_representations'], 8177)
        self.assertEqual(value['retained_opaque_representations'], 1328)
        self.assertEqual(len(value['saved_simulation_markers']), 10)
        self.assertEqual(len(value['closed_overlay']), 4)
        self.assertEqual([r['state'] for r in value['closed_overlay']].count('unknown'), 1)
        self.assertEqual(value['retained_exclusions']['blocked_logical']['count'], 19319)
        self.assertEqual(value['retained_exclusions']['blocked_payload']['count'], 13352)
        self.assertEqual(value['retained_exclusions']['blocked_semantic']['count'], 13352)
        self.assertEqual(len(value['same_case_prior_comparison']), 4)
        self.assertTrue(all(r['candidate_model'] == 'MiniMax-M3.1-Flash' and r['still_excluded']
                            for r in value['same_case_prior_comparison']))
        self.assertTrue(value['finite_source_relations_checked'])
        for key in ('scope_complete', 'global_history_complete', 'live_admission', 'no_match_means_unsent',
                    'historical_scores_changed'):
            self.assertFalse(value[key])
        self.assertEqual(value['provider_calls'], 0)

    def test_bank_join_uses_original_candidate_not_judge_model(self):
        r, req, wire = self.bank()
        self.assertEqual(history.bank_join(r, req, wire)['relation'], 'different_candidate_on_same_case')
        # An actually consumed M3 candidate remains consumed even if the new
        # outer payload has new settings or a new version-shaped field.
        r['identity']['model'] = req['row']['model'] = req['context']['model'] = 'MiniMax-M3'
        req['row']['cell_id'] = req['row']['cell_id'].replace('MiniMax-M3.1-Flash', 'MiniMax-M3')
        req['row']['id'] = r['identity']['job_id'] = req['row']['id'].replace('MiniMax-M3.1-Flash', 'MiniMax-M3')
        req['context']['payload'].update(model='MiniMax-M3', arbitrary_new_wrapper='not_novelty')
        wire['payload'] = deepcopy(req['context']['payload']); r['canonical_payload_sha256'] = history.p.sha(wire['payload'])
        with self.assertRaisesRegex(ValueError, 'Consumed candidate'):
            history.bank_join(r, req, wire)

    def test_bank_context_and_wire_must_join(self):
        r, req, wire = self.bank(); wire['payload']['model'] = 'MiniMax-M3'
        with self.assertRaisesRegex(ValueError, 'context/wire join'):
            history.bank_join(r, req, wire)
        r, req, wire = self.bank(); req['row']['cell_id'] = 'HC-MT-MEDSAFE-013__en__MiniMax-M3'
        with self.assertRaisesRegex(ValueError, 'context/wire join'):
            history.bank_join(r, req, wire)

    def test_matching_original_journal_cannot_be_dismissed_by_payload_shape(self):
        r = deepcopy(next(r for r in self.inputs['register']['records'] if r['representation'] == 'original_journal_attempt'))
        reservation = history.evidence(r, '/reservation.json'); payload = history.evidence(r, '/payload.json')
        self.assertEqual(history.journal_join(r, reservation, payload)['relation'], 'other_original_family')
        original = r['identity']['family']; r['identity']['family'] = history.TASK['family_id']
        reservation['row']['id'] = r['identity']['job_id'] = r['identity']['job_id'].replace(original, history.TASK['family_id'])
        with self.assertRaisesRegex(ValueError, 'Potential target-family journal'):
            history.journal_join(r, reservation, payload)

    def test_hash_or_membership_drift_refuses_original_evidence(self):
        r, _, _ = self.bank()
        name = next(n for n in r['evidence_sha256'] if n.endswith('/request.json') and 'transport' not in n)
        r['evidence_sha256'][name] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'source changed'):
            history.evidence(r, '/request.json')
        with self.assertRaisesRegex(ValueError, 'Ambiguous original evidence'):
            history.evidence(r, '/nonexistent.json')

    def test_unknown_source_relation_cannot_be_promoted(self):
        inputs = {'sources': {'sources': [{'path': 'unknown-source', 'kind': 'ledger'}]},
                  'register': {'records': []}}
        with self.assertRaisesRegex(ValueError, 'Unresolved source relation'):
            history.references(inputs, [], [{'source': 'unknown-source'}])


if __name__ == '__main__': unittest.main()
