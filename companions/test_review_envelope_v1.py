import hashlib
import unittest
from companions.review_envelope_v1 import decode


class EnvelopeTests(unittest.TestCase):
    def test_plain_json_keeps_exact_payload_hash(self):
        raw = b'  {"x":1}\n'
        result = decode(raw, 100)
        self.assertEqual(result['value'], {'x': 1})
        self.assertEqual(result['mode'], 'strict_json')
        self.assertEqual(result['payload_sha256'], hashlib.sha256(raw).hexdigest())
        self.assertFalse(result['receipt_accepted'])
        self.assertFalse(result['schema_validated'])

    def test_fence_requires_explicit_opt_in(self):
        with self.assertRaises(ValueError):
            decode(b'```json\n{"x":1}\n```', 100)

    def test_single_complete_fence_with_provenance(self):
        for newline in (b'\n', b'\r\n'):
            raw = b' \n```json' + newline + b'{"x":1}' + newline + b'```\t'
            result = decode(raw, 100, allow_single_json_fence=True)
            self.assertEqual(result['value'], {'x': 1})
            self.assertEqual(result['mode'], 'single_json_fence')
            self.assertEqual(result['original_sha256'], hashlib.sha256(raw).hexdigest())
            self.assertEqual(result['payload_sha256'], hashlib.sha256(b'{"x":1}').hexdigest())

    def test_refuses_prose_multiple_blocks_bad_fences_and_repairs(self):
        samples = [
            b'Here is JSON:\n```json\n{}\n```', b'```json\n{}\n```\nDone',
            b'```json\n{}\n```\n```json\n{}\n```', b'```json\n{}',
            b'```JSON\n{}\n```', b'```python\n{}\n```', b'```\n{}\n```',
            b'```json\n{"x":1,}\n```', b'```json\n{"x":1}\n``',
        ]
        for raw in samples:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw, 1000, allow_single_json_fence=True)

    def test_inner_duplicate_fields_and_nonfinite_values_remain_rejected(self):
        for payload in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}', b'{"x":-Infinity}'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                decode(b'```json\n' + payload + b'\n```', 1000, allow_single_json_fence=True)

    def test_full_envelope_size_is_bounded_before_unwrapping(self):
        raw = b'```json\n{}\n```'
        with self.assertRaises(ValueError):
            decode(raw, len(raw) - 1, allow_single_json_fence=True)
        self.assertEqual(decode(raw, len(raw), allow_single_json_fence=True)['value'], {})

    def test_nested_exponent_overflow_is_rejected_in_both_modes(self):
        for payload in (b'{"rows":[{"value":1e999}]}', b'{"rows":[{"value":-1e999}]}'):
            for raw in (payload, b'```json\n' + payload + b'\n```'):
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    decode(raw, 1000, allow_single_json_fence=True)
        self.assertEqual(decode(b'{"rows":[{"value":1e3}]}', 100)['value']['rows'][0]['value'], 1000)

    def test_input_and_policy_types_are_strict(self):
        for raw, limit, flag in [('{}', 100, True), (b'{}', True, True), (b'{}', 0, True), (b'{}', 100, 1)]:
            with self.subTest(values=(raw, limit, flag)), self.assertRaises(ValueError):
                decode(raw, limit, allow_single_json_fence=flag)


if __name__ == '__main__':
    unittest.main()
