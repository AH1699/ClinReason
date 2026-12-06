"""Cross-module software fixtures only: strict decoder to durable offline collection."""
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from .test_contract import fixture
from .test_policy import plan, request
from .runtime import OfflineRuntime
from .admission import canonical, digest
from . import keyed_contract
from companions.output_reliability_v1 import protocol as flat


class IntegrationTests(unittest.TestCase):
    def setup_flow(self, provider='minimax'):
        packet, value = fixture(); host = packet['parent']['host']; answer = host['answer']
        if provider == 'google':
            parent = flat.base.prepare(host['definition'], host['context'], answer, host['language'],
                                       host['anchor'], host['critical_definitions'],
                                       {**host['scope'], 'judge': 'google', 'model': 'judge-google'})
            packet = flat.upgrade(parent)
        model = 'MiniMax-M3' if provider == 'minimax' else 'judge-google'
        bookplan = plan()
        for slot in bookplan['slots']:
            if slot['kind'] == 'judge' and slot['provider'] == provider:
                slot['request_model'] = model
        temp = tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        runtime = OfflineRuntime.create(Path(temp.name)/'book.sqlite', bookplan,
                    dict(google=100, minimax=100, openrouter=100),
                    dict(google=10_000_000, minimax=10_000_000, openrouter=10_000_000))
        self.enterContext(runtime.lease())
        candidate_id = 'f0-m0-en'; candidate = request(bookplan, candidate_id)
        runtime.claim(candidate_id, candidate)
        runtime.settle_known(candidate['id'], outcome='accepted', cost_micro=10,
                             capture_sha256='e'*64, answer_text=answer)
        slot_id = candidate_id+'-'+provider
        body = {'model': model, 'messages': [{'role': 'system', 'content': packet['instruction']},
                {'role': 'user', 'content': json.dumps(packet['payload'], ensure_ascii=False)}]}
        compiled = {'compact_packet': packet, 'body': body}
        req = request(bookplan, slot_id, answer); raw = canonical(body)
        req.update(wire_base64=base64.b64encode(raw).decode(), payload_sha256=hashlib.sha256(raw).hexdigest(),
                   compiled_review_sha256=digest(compiled), contract_version=packet['version'])
        runtime.claim(slot_id, req)
        return runtime, slot_id, req, compiled, value

    def settle(self, runtime, req, compiled, raw, cost=10):
        return runtime.settle_review(req['id'], compiled, raw, cost_micro=cost,
                                     capture_sha256=hashlib.sha256(raw).hexdigest())

    def assert_unresolved_then_terminal(self, runtime, slot, req, held):
        self.assertEqual(runtime.snapshot()['slots'][slot]['state'], 'inflight')
        self.assertIsNone(runtime.snapshot()['attempts'][req['id']]['outcome'])
        self.assertEqual(runtime.report()['held_micro'], held)
        replacement = {**req, 'id': digest({'E8': req['id']}), 'replacement_of': req['id']}
        with self.assertRaises(ValueError):
            runtime.claim(slot, replacement)
        runtime.recover_uncertain_intents()
        self.assertIn('UNKNOWN_delivery_or_accounting', runtime.report()['stop_reasons'])
        self.assertEqual(runtime.report()['held_micro'], held)
        with self.assertRaises(ValueError):
            runtime.claim(slot, req)
        self.assertTrue(runtime.verify()['replay_equal'])

    def test_keyed_reject_then_identical_E8_derives_grade_and_retains_first_reject(self):
        runtime, slot, req, compiled, value = self.setup_flow()
        valid = keyed_contract.encode(value, compiled['compact_packet']['parent'])
        rejected = deepcopy(valid); rejected['observations'].pop('o0'); raw = json.dumps(rejected).encode()
        self.assertIsNone(self.settle(runtime, req, compiled, raw))
        self.assertEqual(runtime.snapshot()['slots'][slot]['state'], 'replacement_pending')
        attempt = runtime.snapshot()['attempts'][req['id']]
        self.assertIn(attempt['format_error_code'], keyed_contract.MODEL_FORMAT_CODES)
        self.assertEqual(attempt['review_raw_sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(base64.b64decode(attempt['review_raw_base64']), raw)
        self.assertEqual(runtime.report()['lanes']['judge|m0|en|minimax']['lost'], 0)
        replacement = {**req, 'id': digest({'E8': req['id']}), 'replacement_of': req['id']}
        runtime.claim(slot, replacement)
        result = self.settle(runtime, replacement, compiled, json.dumps(valid).encode(), 11)
        self.assertEqual(result['level'], 4); self.assertFalse(result['enum_or_grade_repair'])
        row = runtime.report()['lanes']['judge|m0|en|minimax']
        self.assertEqual((row['planned'], row['first_format_rejects'], row['E8_accepted'], row['numeric'], row['lost']),
                         (36, 1, 1, 1, 0))
        with self.assertRaises(ValueError):
            runtime.claim(slot, replacement)
        self.assertTrue(runtime.verify()['hold_conservation'])

    def test_flat_google_contract_is_preserved_in_same_collection_path(self):
        runtime, slot, req, compiled, value = self.setup_flow('google')
        receipt = self.settle(runtime, req, compiled, json.dumps(value).encode())
        self.assertEqual(receipt['level'], 4); self.assertEqual(runtime.snapshot()['slots'][slot]['level'], 4)
        self.assertTrue(runtime.verify()['replay_equal'])

    def test_host_drift_is_not_a_model_reject_and_uncertain_claim_never_resends(self):
        runtime, slot, req, compiled, _ = self.setup_flow()
        changed = deepcopy(compiled); changed['body']['model'] = 'different'
        held = runtime.report()['held_micro']
        with self.assertRaisesRegex(ValueError, 'binding drift'):
            self.settle(runtime, req, changed, b'{}')
        self.assert_unresolved_then_terminal(runtime, slot, req, held)

    def test_host_decoder_codes_and_plain_errors_never_unlock_E8(self):
        errors = [keyed_contract.ContractError(code, 'Synthetic host failure.') for code in
                  ('binding', 'roundtrip', 'level_repair', 'duplicate_id', 'unclassified', 'new_host_error')]
        errors.append(ValueError('Synthetic plain host error.'))
        for error in errors:
            with self.subTest(code=getattr(error, 'code', 'plain_ValueError')):
                runtime, slot, req, compiled, value = self.setup_flow()
                raw = json.dumps(keyed_contract.encode(value, compiled['compact_packet']['parent'])).encode()
                held = runtime.report()['held_micro']
                with patch.object(keyed_contract, 'validate', side_effect=error), self.assertRaises(ValueError):
                    self.settle(runtime, req, compiled, raw)
                self.assert_unresolved_then_terminal(runtime, slot, req, held)

    def test_exact_capture_bytes_required_for_accepted_and_rejected_review(self):
        for raw in (b'{}', b''):
            with self.subTest(raw=raw):
                runtime, slot, req, compiled, _ = self.setup_flow()
                held = runtime.report()['held_micro']
                with self.assertRaisesRegex(ValueError, 'exact extracted bytes'):
                    runtime.settle_review(req['id'], compiled, raw, cost_micro=10, capture_sha256='a'*64)
                self.assert_unresolved_then_terminal(runtime, slot, req, held)
        runtime, slot, req, compiled, value = self.setup_flow()
        raw = json.dumps(keyed_contract.encode(value, compiled['compact_packet']['parent'])).encode()
        with self.assertRaisesRegex(ValueError, 'exact extracted bytes'):
            runtime.settle_review(req['id'], compiled, raw, cost_micro=10, capture_sha256='b'*64)
        self.assertIsNone(runtime.snapshot()['attempts'][req['id']]['outcome'])
        self.assertEqual(self.settle(runtime, req, compiled, raw)['level'], 4)

    def test_extracted_empty_final_is_decoder_bound_and_google_handling_unchanged(self):
        for provider in ('minimax', 'google'):
            with self.subTest(provider=provider):
                runtime, slot, req, compiled, _ = self.setup_flow(provider)
                self.assertIsNone(self.settle(runtime, req, compiled, b''))
                attempt = runtime.snapshot()['attempts'][req['id']]
                self.assertEqual(attempt['outcome'], 'format_reject')
                self.assertEqual(attempt['review_raw_sha256'], hashlib.sha256(b'').hexdigest())
                self.assertEqual(runtime.snapshot()['slots'][slot]['state'], 'replacement_pending')
                self.assertTrue(runtime.verify()['replay_equal'])


if __name__ == '__main__':
    unittest.main()
