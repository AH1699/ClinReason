"""Read-only frozen evidence checks and a pure diagnostic privacy contract.

No runtime installation, supplier (even fictional), account or request call.
These are not a reproduction of the consumed attempt or new acceptance record.
"""
import ast
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from benchmark.partner_beta import failure_evidence as evidence

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'data/fixtures/shared_operator_v1/medsafe019-en-exposure-observation-m3'


class PreWireEvidenceTests(unittest.TestCase):
    def test_saved_event_gap_has_no_original_exception_or_response(self):
        raw = (ARCHIVE / 'exchange-events.jsonl').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
            '3c64ef0e27df6e614d71f267ce564e5cd50040a77c7a7840cf1515c8a205bc7d')
        events = [json.loads(line)['body'] for line in raw.splitlines()]
        self.assertEqual([e['action'] for e in events],
                         ['claimed', 'single_use_send_consumed', 'unknown'])
        failure = events[-1]['value']
        self.assertEqual(set(failure), {'failure', 'capture'})
        self.assertEqual(failure['failure'], 'transport_or_capture_uncertain')
        self.assertEqual(failure['capture']['bytes'], 0)
        self.assertIsNone(failure['capture']['http_status'])
        self.assertFalse(failure['capture']['complete'])
        # Absence must remain absence, not a manufactured exception/phase.
        detail = evidence.describe_exception(None, None)
        self.assertEqual((detail['phase'], detail['exception_kind']), ('unknown', 'unavailable'))
        self.assertEqual(detail['delivery'], 'not_determined')

    def test_frozen_handler_and_wire_marker_explain_the_evidence_limit(self):
        raw = (ARCHIVE / 'registration.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
            '2ce6038ad16b8c4407a3c61dc9187878536f5144c3339a0c5fbd04cb83683f29')
        pins = json.loads(json.loads(raw)['source_json'])
        trees = {}
        for name in ('gated_http_v1.py', 'quote_runner_v1.py'):
            relative = 'benchmark/partner_beta/' + name
            source = (ROOT / relative).read_bytes()
            self.assertEqual(hashlib.sha256(source).hexdigest(), pins[relative])
            trees[name] = ast.parse(source)
        handler = next(n for n in ast.walk(trees['gated_http_v1.py'])
                       if isinstance(n, ast.ExceptHandler) and n.name == 'exc')
        calls = [n for n in ast.walk(handler) if isinstance(n, ast.Call)]
        uncertain = next(n for n in calls if ast.unparse(n.func) == 'self.registry.uncertain')
        self.assertIn('transport_or_capture_uncertain', ast.unparse(uncertain))
        self.assertNotIn('describe_exception', ast.unparse(handler))
        self.assertTrue(any(isinstance(n, ast.Raise) and isinstance(n.cause, ast.Constant)
                            and n.cause.value is None for n in ast.walk(handler)))
        capture = next(n for n in trees['quote_runner_v1.py'].body
                       if isinstance(n, ast.FunctionDef) and n.name == 'capture')
        calls = [n for n in ast.walk(capture) if isinstance(n, ast.Call)]
        marker = next(n for n in calls if ast.unparse(n.func) == 'reg.event')
        wire = next(n for n in calls
                    if ast.unparse(n.func) == 'runtime.transport.connection_type.request')
        self.assertEqual(marker.args[0].value, 'wire_entered')
        self.assertLess(marker.lineno, wire.lineno)
        # Source order narrows an unobserved boundary; it cannot prove this
        # archived attempt's exception, delivery, charge or non-delivery.

    def test_each_boundary_and_builtin_error_has_only_fixed_labels(self):
        for phase in evidence.PHASES:
            for cls, expected in evidence._KINDS:
                with self.subTest(phase=phase, error=expected):
                    result = evidence.describe_exception(phase, cls('INERT_SECRET clinical text'))
                    self.assertEqual((result['phase'], result['exception_kind']), (phase, expected))
                    self.assertNotIn('INERT_SECRET', json.dumps(result))
                    self.assertFalse(result['retry_permitted'] or result['release_permitted'])
                    self.assertEqual(result['delivery'], 'not_determined')

    def test_exception_data_and_custom_type_names_are_never_inspected(self):
        class Dangerous(Exception):
            def __str__(self): raise AssertionError('Never format exception')
            def __repr__(self): raise AssertionError('Never represent exception')
            def __getattribute__(self, name): raise AssertionError('Never inspect exception attributes')
        Dangerous.__name__ = 'INERT_SECRET_patient_text'
        result = evidence.describe_exception('request_capture', Dangerous('private'))
        self.assertEqual(result['exception_kind'], 'other_exception')
        self.assertNotIn('INERT_SECRET', json.dumps(result))
        self.assertNotIn('private', json.dumps(result))

    def test_unknown_phase_or_non_exception_never_echoes_external_text(self):
        class Dangerous:
            def __hash__(self): raise AssertionError('Do not hash caller object')
            def __eq__(self, other): raise AssertionError('Do not compare caller object')
            def __str__(self): raise AssertionError('Do not stringify caller object')
        for phase in ('INERT_SECRET_patient_text', {}, [], None, Dangerous()):
            result = evidence.describe_exception(phase, Dangerous())
            self.assertEqual((result['phase'], result['exception_kind']), ('unknown', 'unavailable'))
            self.assertNotIn('INERT_SECRET', json.dumps(result))

    def test_no_io_or_mutation_and_no_automatic_chained_exception_inference(self):
        original = ValueError('INERT_SECRET patient data')
        secondary = TypeError('another private value')
        secondary.__cause__ = original
        secondary.__context__ = original
        with patch('builtins.open', side_effect=AssertionError('No file access')), \
             patch('socket.socket', side_effect=AssertionError('No socket access')):
            one = evidence.describe_exception('observation_attachment', secondary)
            two = evidence.describe_exception('connection_constructor', None)
        self.assertEqual(one['exception_kind'], 'type_error')
        self.assertEqual(two['exception_kind'], 'unavailable')
        self.assertEqual(secondary.args, ('another private value',))
        self.assertIs(secondary.__cause__, original)
        self.assertEqual(set(one), {'version', 'phase', 'phase_basis', 'exception_kind',
                                    'delivery', 'retry_permitted', 'release_permitted'})


if __name__ == '__main__': unittest.main()
