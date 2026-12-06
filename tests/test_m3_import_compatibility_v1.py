"""One finite source-authentication suite; all mutations are in-memory only."""
from copy import deepcopy
import json
import unittest

from benchmark.partner_beta import m3_import_compatibility_v1 as m
from scripts import m3_import_compatibility_v1 as cli


class M3ImportCompatibilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.view = m.build()
        cls.index = cls.view['exclusions']
        cls.source_files = {event: {leaf: m.read_bytes(event + '/' + leaf) for leaf in m.EVENT_FILES}
                            for event in m.EVENTS}

    def values(self, n=0):
        item = self.view['imports'][n]
        return (deepcopy(self.source_files[item['source_event']]), deepcopy(item['source_trace']),
                deepcopy(item['context']), deepcopy(item['row']))

    def verify(self, values):
        return m.verify_candidate(*values)

    def rebind(self, values):
        """Synthetic coherent mutation of lower seam; never changes real anchors."""
        files, trace, context, _ = values
        reservation = m.parse(files['reservation.json'])
        payload = m.parse(files['payload.json'])
        reservation['payload_sha256'] = m.digest(files['payload.json'])
        reservation['context_sha256'] = m.sha(context)
        files['reservation.json'] = m.encoded(reservation).encode()
        files['transport/0001.payload.json'] = files['payload.json']
        attempt = m.parse(files['transport/0001.attempt.json'])
        attempt['payload_sha256'] = m.digest(files['payload.json'])
        files['transport/0001.attempt.json'] = m.encoded(attempt).encode()
        result = m.parse(files['result.json'])
        result['capture_hashes'] = {k[10:]: m.digest(v) for k, v in files.items() if k.startswith('transport/')}
        files['result.json'] = m.encoded(result).encode()
        trace.update(reservation_sha256=m.digest(files['reservation.json']), settlement_sha256=m.digest(files['result.json']),
                     payload_file_sha256=m.digest(files['payload.json']), context_sha256=m.sha(context),
                     outcome=deepcopy(result['outcome']))
        return values

    def test_01_actual_traceable_two_answer_import(self):
        items = self.view['imports']
        self.assertEqual([x['source_event'] for x in items], list(m.EVENTS))
        self.assertEqual([x['slot'] for x in items], [0, 2])
        self.assertTrue(all(x['origin'] == 'imported_accepted_candidate' and not x['executed_in_this_contract']
                            and not x['resend_permitted'] for x in items))
        self.assertEqual([self.verify(self.values(i))['answer'] for i in (0, 1)], [x['answer'] for x in items])

    def test_02_exact_initial_update_dependency(self):
        a, b = self.view['imports']
        self.assertEqual(a['dependency_source_events'], [])
        self.assertEqual(b['dependency_source_events'], [m.EVENTS[0]])
        messages = b['context']['payload']['messages']
        self.assertEqual(messages[2], {'role': 'assistant', 'content': a['answer']['text']})
        self.assertEqual(b['row']['dependencies'], [a['row']['id']])

    def test_03_exact_model_specific_settings(self):
        for item in self.view['imports']:
            p = item['context']['payload']
            self.assertEqual(p['model'], m.MODEL)
            self.assertEqual(p['service_tier'], 'standard')
            self.assertTrue(p['reasoning_split'])
            self.assertEqual(p['thinking'], {'type': 'adaptive'})
            self.assertEqual(p['max_completion_tokens'], 32768)
            self.assertNotIn('reasoning_effort', p)

    def test_04_original_plan_and_relative_order(self):
        plan = self.view['original_plan']
        self.assertEqual((len(plan['cells']), len(plan['rows'])), (68, 272))
        self.assertEqual([(x['kind'], x['stage']) for x in plan['rows'][:4]],
                         [('candidate', 'initial'), ('judge_first', 'initial'), ('candidate', 'update'), ('judge_first', 'update')])
        self.assertEqual(self.view['candidate_execution_requests'], [])

    def test_05_coverage_and_missing_rules_unchanged(self):
        p = self.view['original_plan']
        self.assertEqual(p['coverage_policy_sha256'], m.coverage.POLICY_SHA256)
        self.assertEqual(p['coverage_config']['minimum_each_language'], {
            'triage': {'en': 7, 'zh-Hans': 7}, 'medication_safety': {'en': 12, 'zh-Hans': 12},
            'clinical_reasoning': {'en': 13, 'zh-Hans': 13}})
        self.assertFalse(p['missing_is_zero']); self.assertFalse(p['interval_midpoint'])

    def test_06_old_scores_copied_never_regraded(self):
        original = m.parse(m.read_bytes(m.S94))
        expected = [x for x in original['first_score_records'] if
                    (x['family_id'], x['language'], x['candidate_model']) == (m.FAMILY, m.LANGUAGE, m.MODEL)]
        self.assertEqual(self.view['old_score_cells_preserved'], expected)
        self.assertFalse(self.view['historical_scores_changed'])

    def test_07_new_protocol_not_old_judgment_promotion(self):
        self.assertFalse(self.view['old_scores_are_current_protocol_judgments'])
        self.assertEqual(self.view['complete_current_protocol_conversations'], 0)
        self.assertIsNone(self.view['current_overall_score'])
        self.assertTrue(all(x is None for x in self.view['current_category_scores'].values()))
        for q in self.view['judge_measurements']:
            self.assertEqual(q['protocol'], m.refs.VERSION)
            self.assertIsNone(q['judgment']); self.assertFalse(q['new_request_id_issued'])
            self.assertTrue(q['payload_derived_from_complete_saved_answers'])

    def test_08_raw_canonical_serialization_duplicate(self):
        item = self.view['imports'][0]
        self.assertEqual(item['payload_file_sha256'], '915e560da5a807d8a31f3178cdb54324c57563487cc570bfda4306e3f5585c03')
        self.assertEqual(item['payload_canonical_sha256'], '2053ee47dfce9d3f8d6fd9c0c90cd3460af6d32039930e6dac10aaad46a258af')
        for raw in (self.source_files[m.EVENTS[0]]['payload.json'], m.encoded(item['context']['payload']).encode()):
            result = m.assess(self.index, 'new-spelling-does-not-help', raw)
            self.assertTrue(result['known_payload_match']); self.assertFalse(result['eligible_for_dispatch'])

    def test_09_suffixed_alias_normalizes(self):
        item = self.view['imports'][0]; job = item['row']['id']
        for alias in (job, job + '__' + m.MODEL):
            self.assertTrue(set(m.identities(alias)).issubset(set(self.index['blocked'])))
        records = [x for x in self.index['records'] if x['payload_canonical_sha256'] == item['payload_canonical_sha256']]
        self.assertTrue(any('/s86-runs/' in x['event'] for x in records))
        self.assertTrue(any('/s69-runs/' in x['event'] for x in records))

    def test_10_every_inherited_v5_block_carried(self):
        old = m.parse(m.read_bytes(m.V5))['metadata']['history_exclusions']
        self.assertTrue(set(old['blocked']).issubset(self.index['blocked']))
        self.assertTrue(set(old['payloads']).issubset(self.index['payloads']))
        self.assertEqual((len(old['blocked']), len(old['payloads'])), (913, 260))

    def test_11_uncertain_470_remains_excluded(self):
        self.assertTrue(set(m.identities(m.UNCERTAIN)).issubset(self.index['blocked']))
        records = [x for x in self.index['records'] if x['row']['id'] == m.UNCERTAIN]
        self.assertTrue(any(x['outcome']['status'] != 'accepted' for x in records))
        self.assertFalse(m.assess(self.index, m.UNCERTAIN, {})['eligible_for_dispatch'])

    def test_12_m3_and_m31_consumed_candidates_blocked(self):
        for model in ('MiniMax-M3', 'MiniMax-M3.1-Flash'):
            for stage in ('initial', 'update'):
                job = '__'.join(('candidate', m.FAMILY, m.LANGUAGE, model, stage))
                self.assertTrue(m.assess(self.index, job, {})['known_identity_match'])

    def test_13_unseen_is_not_eligible_even_caller_flag(self):
        fabricated = deepcopy(self.index); fabricated['project_history_complete'] = True
        result = m.assess(fabricated, 'never-seen', {'model': 'new'})
        self.assertEqual(result['status'], 'novelty_not_certified')
        self.assertFalse(result['eligible_for_dispatch'])
        self.assertFalse(self.index['project_history_complete'])

    def test_14_unanchored_source_refused(self):
        with self.assertRaisesRegex(ValueError, 'Anchored source changed'):
            m.bound_json(m.HISTORY, '0' * 64)

    def test_15_changed_request_file_bytes_refused(self):
        v = self.values(); v[0]['payload.json'] += b'\n'
        with self.assertRaises(ValueError): self.verify(v)

    def test_16_changed_answer_file_refused(self):
        v = self.values(); a = m.parse(v[0]['transport/0001.accepted.json'])
        a['result']['text'] += ' Altered answer.'
        v[0]['transport/0001.accepted.json'] = m.encoded(a).encode()
        with self.assertRaises(ValueError): self.verify(v)

    def test_17_rejected_unknown_outcomes_refused(self):
        for status in ('rejected', 'unknown', 'not_dispatched'):
            v = self.values(); d = m.parse(v[0]['result.json']); d['outcome']['status'] = status
            v[0]['result.json'] = m.encoded(d).encode()
            with self.assertRaisesRegex(ValueError, 'accepted candidates'): self.verify(self.rebind(v))

    def test_18_coherent_settings_change_refused(self):
        v = self.values(); v[2]['payload']['service_tier'] = 'priority'
        v[0]['payload.json'] = m.encoded(v[2]['payload']).encode()
        with self.assertRaisesRegex(ValueError, 'Original M3 settings'): self.verify(self.rebind(v))

    def test_19_wrong_model_refused(self):
        v = self.values(); v[3]['model'] = 'MiniMax-M3.1-Flash'
        with self.assertRaisesRegex(ValueError, 'Wrong model/case/language/stage'): self.verify(v)

    def test_20_wrong_case_refused(self):
        v = self.values(); v[3]['cell_id'] = v[3]['cell_id'].replace('013', '014')
        with self.assertRaisesRegex(ValueError, 'Wrong model/case/language/stage'): self.verify(v)

    def test_21_wrong_language_refused(self):
        v = self.values(); v[3]['cell_id'] = v[3]['cell_id'].replace('__en__', '__zh-Hans__')
        with self.assertRaisesRegex(ValueError, 'Wrong model/case/language/stage'): self.verify(v)

    def test_22_wrong_stage_refused(self):
        v = self.values(); v[3]['stage'] = 'update'
        with self.assertRaisesRegex(ValueError, 'Wrong model/case/language/stage'): self.verify(v)

    def test_23_missing_provenance_file_refused(self):
        v = self.values(); del v[0]['transport/0001.accounting.json']
        with self.assertRaisesRegex(ValueError, 'ten accepted-event'): self.verify(v)

    def test_24_coherent_wrong_response_model_refused(self):
        v = self.values(); files, trace, _, _ = v
        raw = m.parse(files['transport/0001.raw.bin']); raw['model'] = 'wrong-model'
        files['transport/0001.raw.bin'] = m.encoded(raw).encode(); h = m.digest(files['transport/0001.raw.bin'])
        cap = m.parse(files['transport/0001.capture.json']); cap.update(body_sha256=h, bytes_saved=len(files['transport/0001.raw.bin']))
        files['transport/0001.capture.json'] = m.encoded(cap).encode()
        accepted = m.parse(files['transport/0001.accepted.json']); accepted['raw_sha256'] = h
        files['transport/0001.accepted.json'] = m.encoded(accepted).encode(); trace['raw_reply_sha256'] = h
        with self.assertRaisesRegex(ValueError, 'model mismatch'): self.verify(self.rebind(v))

    def test_25_incomplete_capture_refused(self):
        v = self.values(); cap = m.parse(v[0]['transport/0001.capture.json']); cap['body_eof'] = False
        v[0]['transport/0001.capture.json'] = m.encoded(cap).encode()
        with self.assertRaisesRegex(ValueError, 'HTTP200'): self.verify(self.rebind(v))

    def test_26_reconstructed_history_change_refused(self):
        v = self.values(1); v[2]['payload']['messages'][2]['content'] = 'Not the original accepted answer'
        with self.assertRaisesRegex(ValueError, 'source/context'): self.verify(v)

    def test_27_complete_named_scope_not_complete_project(self):
        self.assertEqual((len(self.index['checked_journal_trees']), len(self.index['records'])), (19, 2619))
        self.assertTrue(self.index['unreconciled_scope'])
        self.assertIsNone(self.view['first_defensible_new_measurement'])
        self.assertTrue(all(not x['resend_permitted'] for x in self.index['records']))

    def test_28_public_summary_no_grade_or_execution(self):
        value = json.loads(cli.render(self.view))
        self.assertEqual(value['imports'], 2)
        self.assertEqual(value['new_calls'], 0)
        self.assertFalse(value['historical_scores_changed'])
        self.assertIsNone(self.view['production_registration'])
        self.assertFalse(self.view['dispatch_authorized'])
