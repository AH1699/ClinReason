"""Synthetic native-envelope fixtures only; no network or authored-draft tests."""
import base64
from copy import deepcopy
import hashlib
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from . import measurement_runtime as m, keyed_contract as c
from companions.bank_v2_m5 import measurement_prices as p
from companions.bank_v2_m5.admission import digest
from .test_contract import fixture
from companions.output_reliability_v1 import protocol as flat
from benchmark.partner_beta import unified_provider_bridge_v1 as wire


def fixture_plan():
    packet, value = fixture()
    h = packet['parent']['host']
    setting = {'provider': 'minimax', 'model': 'MiniMax-M3', 'service_tier': 'standard',
               'max_completion_tokens': 32768, 'temperature': 0, 'thinking': {'type': 'adaptive'}, 'reasoning_split': True}
    price = {'evidence_kind': 'authored_offline_fixture', 'observed_at': 1, 'expires_at': 86401,
             'rates': {'minimax': {'model': 'MiniMax-M3', 'input_rate_per_million_usd': '0.30',
                'output_rate_per_million_usd': '1.20', 'source_url': p.URL, 'source_sha256': 'a'*64}}}
    quote = wire.quote(setting, price, 1)
    slots = []
    for i in range(24):
        parent = flat.base.prepare(h['definition'], h['context'], h['answer'] + f' Fixture {i}.',
            h['language'], h['anchor'], h['critical_definitions'], h['scope'])
        packet = c.upgrade(parent)
        body = wire._body(packet, setting)
        compiled = {'compact_packet': packet, 'body': body, 'settings': setting}
        raw = wire.encoded(body)
        request = {'id': digest({'fixture': i}), 'logical': digest({'logical': i}), 'semantic': digest({'semantic': i}),
            'provider': 'minimax', 'model': 'MiniMax-M3', 'kind': 'judge', 'body': body, 'compiled_review': compiled,
            'quote': quote, 'quote_micro': 86678, 'historical_quote_reference_micro': 86678,
            'historical_input_bound': 65536, 'endpoint': wire.ENDPOINTS['minimax'],
            'payload_sha256': hashlib.sha256(raw).hexdigest(), 'request_bytes_base64': base64.b64encode(raw).decode(),
            'wire_base64': base64.b64encode(raw).decode(), 'compiled_review_sha256': digest(compiled),
            'candidate_answer_sha256': hashlib.sha256(parent['host']['answer'].encode()).hexdigest(), 'contract_version': c.VERSION}
        slots.append({'id': f'fixture-{i}', 'kind': 'judge', 'provider': 'minimax', 'request_model': 'MiniMax-M3',
            'model': 'saved-development-answer', 'language': 'en', 'family_id': f'f{i}', 'category': 'fixture',
            'unit': 1, 'quote_micro': 86678, 'first_request': request,
            'saved_answer_sha256': request['candidate_answer_sha256'], 'is_control': i >= 17, 'control_level': 4 if i >= 17 else None})
    return {'version': 'm5-24-input-remeasure-v2', 'slots': slots, 'maximum_hold_micro': m.MAXIMUM_MICRO,
        'forecast_micro': m.MAXIMUM_MICRO, 'historical_blocked_identities': {k: [] for k in m.FIELDS},
        'lifetime_counters_before': {'content_blocks': {'google': 3, 'minimax': 0, 'openrouter': 0},
            'transport_unknowns': {'google': 1, 'minimax': 0, 'openrouter': 0}, 'source_sha256': 'a'*64}}, value, price


def envelope(request, value=None, *, missing=False, usage=True, wrong_model=False):
    if value is None:
        _, value = fixture()
    text = wire.encoded(c.encode(value, request['compiled_review']['compact_packet']['parent'])).decode()
    data = {'model': 'wrong' if wrong_model else request['model'], 'object': 'chat.completion', 'service_tier': 'standard',
            'choices': [{'finish_reason': 'length' if missing else 'stop', 'message': {'role': 'assistant', 'content': text}}]}
    if usage:
        data['usage'] = {'prompt_tokens': 100, 'completion_tokens': 40, 'total_tokens': 140,
                         'completion_tokens_details': {'reasoning_tokens': 10}}
    raw = wire.encoded(data)
    return {'status': 200, 'complete': True, 'raw_base64': base64.b64encode(raw).decode(),
        'request_id': request['id'], 'payload_sha256': request['payload_sha256'], 'raw_sha256': hashlib.sha256(raw).hexdigest()}


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.plan, self.value, self.price = fixture_plan()
        self.admission = {'cap_micro': m.CAP_MICRO, 'protected_micro': m.PROTECTED_MICRO,
            'maximum_new_hold_micro': m.MAXIMUM_MICRO, 'owner_balance': {'remaining_micro': m.MAXIMUM_MICRO},
            'fresh_prices': {**self.price, 'observed_at': time.time()-10, 'expires_at': time.time()+3600}}

    def book(self):
        return m.RemeasureRuntime.create_measurement(self.path / 'book.sqlite', self.plan, self.admission)

    def test_full_success_24_control_agreement_and_journal(self):
        book = self.book()
        with book.lease():
            report = m.execute(book, self.path, lambda request: envelope(request))
        self.assertTrue(report['gate_pass'])
        self.assertEqual((report['completed_first'], report['numeric'], report['replacements']), (24, 24, 0))
        self.assertEqual(report['control_agreement']['exact_level_equal'], 7)
        self.assertEqual(report['aggregate_protected_micro'], 283964212)
        self.assertTrue(book.verify()['hold_conservation'])

    def test_decoder_reject_E8_identical_wire_and_no_caller_reject(self):
        book = self.book()
        calls = []
        def send(request):
            calls.append(request)
            result = envelope(request)
            if len(calls) == 1:
                raw = base64.b64decode(result['raw_base64'])
                data = wire.strict_json(raw, wire.LIMIT)
                keyed = wire.strict_json(data['choices'][0]['message']['content'].encode(), wire.LIMIT)
                keyed['observations']['o0']['extra'] = 'model error'
                data['choices'][0]['message']['content'] = wire.encoded(keyed).decode()
                raw = wire.encoded(data)
                result.update(raw_base64=base64.b64encode(raw).decode(), raw_sha256=hashlib.sha256(raw).hexdigest())
            return result
        with book.lease():
            report = m.execute(book, self.path, send)
        self.assertTrue(report['gate_pass'])
        self.assertEqual((report['first_rejects'], report['replacements']), (1, 1))
        self.assertNotEqual(calls[0]['id'], calls[1]['id'])
        self.assertEqual(calls[0]['request_bytes_base64'], calls[1]['request_bytes_base64'])
        self.assertTrue(book.verify()['replay_equal'])

    def test_complete_accounted_missing_final_is_terminal_never_E8(self):
        book = self.book()
        with book.lease():
            report = m.execute(book, self.path, lambda request: envelope(request, missing=True))
        self.assertEqual((report['completed_first'], report['replacements'], report['terminal_events']), (1, 0, 1))
        attempt = next(iter(book.snapshot()['attempts'].values()))
        self.assertEqual(attempt['outcome'], 'final_missing')
        self.assertIsNotNone(attempt['cost_micro'])
        self.assertFalse(report['gate_pass'])

    def test_host_decoder_fault_or_bad_accounting_keeps_full_hold(self):
        book = self.book()
        with book.lease(), patch.object(c, 'validate', side_effect=ValueError('host fault')):
            report = m.execute(book, self.path, lambda request: envelope(request))
        self.assertEqual(report['held_micro'], m.MAXIMUM_MICRO)
        self.assertEqual(report['replacements'], 0)
        self.assertIn('UNKNOWN_delivery_or_accounting', report['stop_reasons'])
        self.assertTrue(book.verify()['hold_conservation'])

    def test_unknown_usage_and_content_block_stop_without_resend(self):
        for mode in ('usage', 'block'):
            path = self.path / mode
            path.mkdir()
            book = m.RemeasureRuntime.create_measurement(path / 'book.sqlite', self.plan, self.admission)
            def send(request):
                if mode == 'usage':
                    return envelope(request, usage=False)
                raw = wire.encoded({'error': {'code': 'content_blocked', 'message': 'fixture'}})
                return {'status': 400, 'complete': True, 'raw_base64': base64.b64encode(raw).decode()}
            with book.lease():
                report = m.execute(book, path, send)
            self.assertEqual((report['held_micro'], report['replacements']), (m.MAXIMUM_MICRO, 0))
            self.assertEqual(report['completed_first'], 1)
            self.assertEqual(next(iter(book.snapshot()['attempts'].values()))['outcome'],
                             'unknown' if mode == 'usage' else 'provider_content_block')
            self.assertFalse(report['gate_pass'])

    def test_pinned_request_and_raw_capture_cannot_drift(self):
        book = self.book()
        spec = self.plan['slots'][0]
        request = deepcopy(spec['first_request'])
        with book.lease():
            request['logical'] = 'e'*64
            with self.assertRaises(ValueError):
                book.claim(spec['id'], request)
            request = spec['first_request']
            book.claim(spec['id'], request)
            capture = envelope(request)
            capture['raw_sha256'] = 'f'*64
            with self.assertRaises(ValueError):
                book.settle_http(request['id'], capture)
            self.assertIsNone(book.snapshot()['attempts'][request['id']]['outcome'])
            book.recover_uncertain_intents()
            with self.assertRaises(ValueError):
                book.claim(spec['id'], request)

    def test_missing_go_refuses_before_network_or_execution_creation(self):
        with patch.object(p, 'observe') as network:
            with self.assertRaisesRegex(ValueError, 'go record does not exist'):
                m.launch(self.path / 'nonexistent-go.json', root=self.path, directory=self.path)
            network.assert_not_called()
        self.assertFalse((self.path / 'execution').exists())

    def test_bounds_and_cap_are_fixed_no_trimming(self):
        requests = [s['first_request'] for s in self.plan['slots']]
        self.assertEqual(p.check_bounds(requests, self.price, 1)['maximum_hold_micro'], m.MAXIMUM_MICRO)
        bad = deepcopy(requests)
        bad[0]['historical_input_bound'] = 32768
        with self.assertRaises(ValueError):
            p.check_bounds(bad, self.price, 1)
        bad = deepcopy(self.price)
        bad['rates']['minimax']['output_rate_per_million_usd'] = '2.40'
        with self.assertRaises(ValueError):
            p.check_bounds(requests, bad, 1)
        bad = deepcopy(self.admission)
        bad['cap_micro'] = 950000000
        with self.assertRaises(ValueError):
            m.RemeasureRuntime.create_measurement(self.path / 'changed-cap.sqlite', self.plan, bad)

    def test_go_binds_review_preparation_minimum_and_message_time(self):
        p.save(self.path / 'EXECUTION_PREPARATION.json', {'fixture': True})
        review = self.path / 'review.md'
        review.write_text('Synthetic approval evidence fixture; not an owner go.\n')
        plan = {'prepared_manifest_sha256': 'b'*64}
        go = {'phase': 'minimax_keyed_remeasure_r2', 'owner_go': True, 'maximum_micro': m.MAXIMUM_MICRO,
            'execution_preparation_sha256': p.file_hash(self.path / 'EXECUTION_PREPARATION.json'),
            'prepared_manifest_sha256': 'b'*64, 'owner_balance_confirmation': True,
            'confirmed_minimum_micro': m.MAXIMUM_MICRO, 'no_competing_spend': True,
            'go_message_at': 99, 'owner_evidence': 'Synthetic test message only', 'claude_check': True,
            'claude_evidence': {'path': 'review.md', 'sha256': p.file_hash(review)}}
        for name in (m.PROTECTION, m.PROTECTION_VERIFICATION):
            p.save(self.path / name, {'synthetic': True})
        go.update(contract_version=c.VERSION, protected_before_micro=m.PROTECTED_MICRO,
            prior_readout_sha256=p.file_hash(self.path/m.PROTECTION),
            prior_verification_sha256=p.file_hash(self.path/m.PROTECTION_VERIFICATION))
        receipt = m.authorize(go, {}, plan, self.path, self.path, 100)
        self.assertEqual(receipt['owner_balance']['observed_at'], 99)
        self.assertEqual(receipt['owner_balance']['remaining_micro'], m.MAXIMUM_MICRO)
        for key, value in [('owner_go', False), ('maximum_micro', 4160545), ('confirmed_minimum_micro', 0),
                           ('prepared_manifest_sha256', 'c'*64), ('no_competing_spend', False),
                           ('go_message_at', 101), ('claude_check', False), ('contract_version', 'source-evidence-keyed-output-v1'), ('protected_before_micro', 275643124)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                m.authorize({**go, key: value}, {}, plan, self.path, self.path, 100)

        with self.assertRaises(ValueError):
            m.authorize(go, {}, plan, self.path, self.path, 99+m.GO_MAX_AGE_SECONDS+1)

    def test_consumed_execution_refuses_even_with_another_go(self):
        go = self.path / 'fixture_go.json'
        p.save(go, {'synthetic': True})
        (self.path / 'execution/remeasure').mkdir(parents=True)
        with patch.object(m, 'verify_preparation', return_value=({}, self.plan)), \
             patch.object(m, 'authorize', return_value=self.admission), patch.object(p, 'observe') as network:
            with self.assertRaisesRegex(ValueError, 'Single-use execution directory consumed'):
                m.launch(go, root=self.path, directory=self.path)
            network.assert_not_called()


if __name__ == '__main__':
    unittest.main()
