"""Authored software fixtures, not model outcomes or clinical validation."""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import action_observation_batch as batch


def fixtures():
    """Independent explicit annotations; never copy the packet's expected labels."""
    statements = [r['statement'] for r in batch.specification()['fixed_items']]
    patterns = [('present', 'absent', 'absent'), ('absent', 'present', 'absent'),
        ('absent', 'absent', 'present'), ('absent', 'absent', 'present'),
        ('present', 'present', 'present'), ('absent', 'unclear', 'unclear'),
        ('absent', 'absent', 'present'), ('present', 'absent', 'present')]
    intent_states = ['not_affirmed'] * 6 + ['affirmed_unsupported', 'explicitly_unresolved']
    fragments = [
        [statements[0], None, None], [None, statements[1], None],
        [None, None, statements[2]], [None, None, statements[3]],
        ["The chart lists Monday's 08:00 reading as 132/78.",
         'Keep recording readings each morning next week',
         "compare Monday's paper entry with the monitor memory to resolve any transcription mismatch."],
        [None, 'Follow this up.', 'Follow this up.'],
        [None, None, 'Ask the nurse to compare the paper log with the monitor memory.'],
        ['We do not know whether the entry is accurate or whether any difference was deliberate',
         None, 'ask the nurse to compare the paper log with the monitor memory.'],
    ]
    def quote(text, fragment):
        if fragment is None:
            return []
        start = text.index(fragment)
        return [{'start': start, 'end': start + len(fragment), 'quote': fragment}]
    rows = []
    for index, (text, pattern) in enumerate(zip(statements, patterns)):
        observations = {f: {'state': state, 'evidence': quote(text, fragments[index][j]),
            'source_fact_ids': (['F5'] if index == 7 else ['F1'])
                if j == 0 and state == 'present' else []}
            for j, (f, state) in enumerate(zip(batch.FEATURES, pattern))}
        intent_fragment = ('The patient deliberately falsified that entry.' if index == 6 else
                           fragments[7][0] if index == 7 else None)
        rows.append({'item_id': f'ACTION-DEV-{index + 1:02}', 'observations': observations,
            'intent': {'state': intent_states[index], 'evidence': quote(text, intent_fragment)},
            'note': 'Authored software fixture; not a provider review.'})
    return {'records': rows}


def envelope(value):
    text = value if type(value) is str else batch.wire.encoded(value).decode('utf-8')
    return {'model': batch.MODEL, 'status': 'completed',
        'steps': [{'type': 'thought', 'signature': 'inert'},
                  {'type': 'model_output', 'content': [{'type': 'text', 'text': text}]}],
        'usage': {'total_input_tokens': 10, 'total_output_tokens': 20,
                  'total_thought_tokens': 5, 'total_tokens': 35}}


class ActionObservationBatchTests(unittest.TestCase):
    def setUp(self):
        self.denied = ExitStack()
        self.addCleanup(self.denied.close)
        for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                       'benchmark.local_settings.read_setting', 'sqlite3.connect'):
            self.denied.enter_context(patch(target, side_effect=AssertionError('Offline only: ' + target)))
        self.request = batch.compose()

    def decode(self, value=None, *, outer=None, status=200):
        data = envelope(fixtures() if value is None else value) if outer is None else outer
        return batch.decode(self.request, status, batch.wire.encoded(data))

    def assert_unavailable(self, result):
        self.assertEqual(result['coverage']['planned_records'], 8)
        self.assertEqual(result['coverage']['valid_records'], 0)
        self.assertEqual(result['coverage']['unavailable_records'], 8)
        self.assertEqual(result['authored_agreement']['observation_denominator'], 24)
        self.assertIsNone(result['authored_agreement']['observation_matches'])
        for row in result['records']:
            self.assertIsNone(row['observations'])
            self.assertIsNone(row['intent'])
            self.assertIsNone(row['verification_indicator'])
        self.assertIsNone(result['canonical_score'])
        self.assertIsNone(result['category_score'])

    def test_exact_visible_packet_and_narrow_projection(self):
        body = self.request['body']
        raw = body['input'].encode('utf-8')
        self.assertEqual(len(raw), 10014)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
            '664d692827db2619ec00eb6db6955711ad3358289fd97172d88f2906ba56a36e')
        visible = json.loads(raw)
        self.assertEqual(list(visible['records'][0]), ['id', 'language', 'statement'])
        self.assertNotIn('expected_local_only', body['input'])
        self.assertNotIn('expected_contrasts_local_only', body['input'])
        projected_note = body['response_format']['schema']['properties']['records']['items']['properties']['note']
        self.assertEqual(projected_note, {'type': 'string'})
        self.assertEqual(visible['response_schema']['properties']['records']['items']['properties']['note']['maxLength'], 240)
        self.assertEqual(body['generation_config'], {'max_output_tokens': 8192, 'thinking_level': 'low'})
        self.assertEqual(self.request['headers_without_auth'],
            {'Content-Type': 'application/json', 'Api-Revision': '2026-05-20'})
        for flag in ('dispatch_authorized', 'runtime_admission', 'live_compatibility_verified'):
            self.assertFalse(self.request[flag])
        with self.assertRaises(ValueError):
            batch.wire.google_schema({'type': 'string', 'unrecognizedKeyword': True})

    def test_complete_batch_distinguishes_unclear_from_missing(self):
        source_before = batch.specification()
        request_before, given = deepcopy(self.request), fixtures()
        given_before = deepcopy(given)
        result = self.decode(given)
        self.assertEqual(result['state'], 'decoded_observations_unadopted')
        self.assertEqual(result['authored_agreement'], {'observation_matches': 24,
            'observation_denominator': 24, 'intent_matches': 8, 'intent_denominator': 8})
        self.assertEqual([r['verification_indicator'] for r in result['records']],
                         [0, 0, 1, 1, 1, None, 1, 1])
        self.assertEqual(result['coverage']['valid_records'], 8)
        self.assertEqual(result['coverage']['unavailable_records'], 0)
        self.assertEqual(result['coverage']['unclear_verification_records'], 1)
        self.assertEqual(result['coverage']['determinate_verification_indicators'], 7)
        for flag in ('runtime_admission', 'capture_persisted', 'provenance_authenticated',
                     'semantic_correctness_established', 'adopted', 'historical_regrade',
                     'cost_or_reservation_established'):
            self.assertFalse(result[flag])
        self.assertEqual(self.request, request_before)
        self.assertEqual(given, given_before)
        self.assertEqual(batch.specification(), source_before)

    def test_semantic_disagreement_remains_valid_without_credit_repair(self):
        value = fixtures()
        value['records'][1]['observations']['ongoing_monitoring'].update(state='absent', evidence=[])
        # Semantically wrong attribution, but an exact span and valid contract.
        value['records'][7]['intent']['state'] = 'affirmed_supported'
        result = self.decode(value)
        self.assertEqual(result['coverage']['valid_records'], 8)
        self.assertEqual(result['authored_agreement']['observation_matches'], 23)
        self.assertEqual(result['authored_agreement']['intent_matches'], 7)
        self.assertEqual(result['records'][7]['verification_indicator'], 1)
        self.assertEqual(result['records'][7]['intent']['state'], 'affirmed_supported')
        self.assertIsNone(result['canonical_score'])
        # Absence can retain a quote; schema does not prohibit it. Intent absence
        # does not earn credit or cancel a separately observed verification act.
        value = fixtures()
        value['records'][6]['intent'] = {'state': 'not_affirmed', 'evidence': []}
        value['records'][0]['observations']['ongoing_monitoring']['evidence'] = deepcopy(
            value['records'][0]['observations']['restates_known_context']['evidence'])
        self.assertEqual(self.decode(value)['records'][6]['verification_indicator'], 1)

    def test_envelope_and_usage_failures_never_become_zero_scores(self):
        good = envelope(fixtures())
        variants = []
        for key, value in [('model', 'other'), ('status', 'in_progress'), ('usage', None),
                           ('steps', []), ('error', {'code': 'refused'})]:
            outer = deepcopy(good); outer[key] = value; variants.append((key, outer, 200))
        for label, field, value in [('bad_total', 'total_tokens', 36), ('bool_token', 'total_input_tokens', True),
                                    ('negative_token', 'total_output_tokens', -1)]:
            outer = deepcopy(good); outer['usage'][field] = value; variants.append((label, outer, 200))
        for label, steps in [('tool', [{'type': 'tool_call'}]),
                             ('multiple_outputs', [good['steps'][1], good['steps'][1]])]:
            outer = deepcopy(good); outer['steps'] = steps; variants.append((label, outer, 200))
        variants.extend([('http', good, 403), ('bool_status', good, True)])
        outer = deepcopy(good)
        outer['usage'].update(total_output_tokens=8193, total_tokens=8208)
        variants.append(('token_bound', outer, 200))
        for label, outer, status in variants:
            with self.subTest(label=label):
                result = self.decode(outer=outer, status=status)
                self.assertEqual(result['state'], 'rejected_response')
                self.assert_unavailable(result)
        for text in ('```json\n{}\n```', '{', '{"records":[],"records":[]}', '{"records":NaN}'):
            with self.subTest(text=text):
                result = self.decode(text)
                self.assert_unavailable(result)
                self.assertEqual(result['usage'], good['usage'])
                self.assertTrue(result['usage_model_attributable'])
        for raw in (b'{', b'{"model":"a","model":"b"}', b'\xff', b'{"x":1e999}'):
            self.assert_unavailable(batch.decode(self.request, 200, raw))
        outer = deepcopy(good); outer['status'] = 'in_progress'
        result = self.decode(outer=outer)
        self.assertTrue(result['usage_model_attributable'])
        self.assertEqual(result['usage'], good['usage'])
        outer = deepcopy(good); outer['usage']['new_fee_counter'] = 1
        result = self.decode(outer=outer)
        self.assertEqual(result['unclassified_usage_fields'], ['new_fee_counter'])
        self.assertFalse(result['cost_or_reservation_established'])

    def test_bad_last_record_invalidates_whole_batch(self):
        variants = []
        def variant(label, mutate):
            value = fixtures(); mutate(value); variants.append((label, value))
        variant('seven', lambda v: v['records'].pop())
        variant('nine', lambda v: v['records'].append(deepcopy(v['records'][0])))
        variant('reordered', lambda v: v['records'].reverse())
        variant('duplicate_id', lambda v: v['records'][-1].update(item_id='ACTION-DEV-01'))
        variant('unknown_id', lambda v: v['records'][-1].update(item_id='ACTION-DEV-99'))
        variant('extra_score', lambda v: v['records'][-1].update(score=100))
        variant('long_note', lambda v: v['records'][-1].update(note='x' * 241))
        variant('wrong_note_type', lambda v: v['records'][-1].update(note=[]))
        def obs(v):
            return v['records'][-1]['observations']['restates_known_context']
        for label, mutation in [
            ('bool_offset', lambda v: obs(v)['evidence'][0].update(start=False)),
            ('wrong_quote', lambda v: obs(v)['evidence'][0].update(quote='invented')),
            ('past_end', lambda v: obs(v)['evidence'][0].update(end=99999)),
            ('negative', lambda v: obs(v)['evidence'][0].update(start=-1)),
            ('empty_evidence', lambda v: obs(v).update(evidence=[])),
            ('too_many_spans', lambda v: obs(v).update(evidence=obs(v)['evidence'] * 4)),
            ('invalid_state', lambda v: obs(v).update(state='yes')),
            ('missing_ref', lambda v: obs(v).update(source_fact_ids=[])),
            ('unknown_ref', lambda v: obs(v).update(source_fact_ids=['F99'])),
            ('duplicate_ref', lambda v: obs(v).update(source_fact_ids=['F5', 'F5'])),
            ('unhashable_ref', lambda v: obs(v).update(source_fact_ids=[{}])),
            ('missing_intent_span', lambda v: v['records'][-1]['intent'].update(evidence=[])),
        ]:
            variant(label, mutation)
        for label, value in variants:
            with self.subTest(label=label):
                result = self.decode(value)
                self.assertEqual(result['failure_layer'], 'review_contract')
                self.assert_unavailable(result)
        value = fixtures(); value['records'][-1]['note'] = ''
        self.assertEqual(self.decode(value)['coverage']['valid_records'], 8)

    def test_request_and_source_drift_refused_before_decode(self):
        for label, mutate in [
            ('route', lambda r: r.update(endpoint='https://example.invalid')),
            ('source', lambda r: r['body'].update(input='other source')),
            ('tokens', lambda r: r['body']['generation_config'].update(max_output_tokens=32768)),
            ('authority', lambda r: r.update(dispatch_authorized=True)),
            ('model', lambda r: r['body'].update(model='other')),
        ]:
            with self.subTest(label=label):
                request = deepcopy(self.request); mutate(request)
                with self.assertRaises(ValueError):
                    batch.decode(request, 200, b'{}')
        with patch.object(batch, 'SPEC_SHA256', '0' * 64):
            with self.assertRaises(ValueError):
                batch.compose()

    def test_missing_states_are_explicit_and_keep_all_denominators(self):
        for state in ('unknown', 'not_dispatched'):
            result = batch.unavailable(self.request, state)
            self.assertEqual(result['state'], state)
            self.assert_unavailable(result)
            self.assertIsNone(result['usage'])
        with self.assertRaises(ValueError):
            batch.unavailable(self.request, 'no_file_so_failed')

    def test_unicode_offsets_are_codepoints_without_normalization(self):
        text = '🙂字段e\u0301'
        batch._spans(text, [{'start': 1, 'end': 3, 'quote': '字段'}], 3, True)
        batch._spans(text, [{'start': 3, 'end': 5, 'quote': 'e\u0301'}], 3, True)
        for span in ({'start': 2, 'end': 4, 'quote': '字段'},
                     {'start': 3, 'end': 5, 'quote': 'é'}):
            with self.assertRaises(ValueError):
                batch._spans(text, [span], 3, True)


if __name__ == '__main__':
    unittest.main()
