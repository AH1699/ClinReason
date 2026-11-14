"""Finite evaluator/native-method tests; no transaction installation or calls."""
from contextlib import ExitStack
from copy import deepcopy
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import corrected_report_live as frozen
from benchmark.partner_beta import google_usage_accounting as integration
from benchmark.partner_beta import allowance_enforcement_v1 as epoch
from tests.test_action_observation_batch import envelope
from tests.test_corrected_report_discrimination import fixture

c, s, p = frozen.c, frozen.s, frozen.op.policy


class ProspectiveUsageAccountingTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack(); self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                     'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=AssertionError('Offline only')))
        self.saved = json.loads((integration.ROOT / 'data/audit/corrected_report_replay_v1.json').read_text())
        self.row = {'id': 'offline-usage-method-fixture', 'kind': 'review_google',
                    'model': frozen.batch.MODEL, 'dependencies': []}
        request = frozen.batch.compose()
        self.ctx = {'quote_request': request, 'payload': deepcopy(request['body']),
                    'provider': 'google', 'model': frozen.batch.MODEL,
                    'endpoint_descriptor': request['endpoint'],
                    'headers_without_auth': request['headers_without_auth']}
        self.m = {'semantic_version': s.VERSION,
            'action_batch_version': 'offline-prospective-usage-method-fixture', 'fixture_only': True,
            'created_at': '2026-11-14T02:00:01Z', 'deadline': '2026-11-14T03:00:01Z',
            'rows': [self.row], 'config': {'adapter': {'timeout_seconds': 240, 'max_response_bytes': 2097152}},
            'semantic_settings': {'review_google': {'generation': {'max_output_tokens': 8192},
                'input_token_ceiling': 32768, 'billed_output_ceiling': 8192}},
            'prices': {'roles': {'review_google': ['0.75', '3.75']},
                'observed_at': '2026-11-13T23:31:09Z', 'expires_at': '2026-11-14T11:31:09Z',
                'reserve_multiplier': '1.30', 'reserve_fee_usd': '0.10', 'usage_fee_usd': '0.01'},
            integration.FIELD: integration.binding()}
        self.raw = envelope(fixture())
        self.raw['usage'] = deepcopy(self.saved['result']['observations']['usage'])
        self.wrapped = integration.wrap(frozen.evaluate)

    def response(self, raw=None, status=200):
        return {'raw': frozen.batch.wire.encoded(self.raw if raw is None else raw), 'http_status': status}

    def evaluate(self, raw=None, m=None, status=200):
        return self.wrapped(self.m if m is None else m, self.row, self.ctx, self.response(raw, status))

    def test_historical_manifest_delegates_byte_equivalent_without_new_binding(self):
        m = deepcopy(self.m); m.pop(integration.FIELD); m['action_batch_version'] = frozen.VERSION
        expected = frozen.evaluate(m, self.row, self.ctx, self.response())
        with patch.object(integration, 'binding', side_effect=AssertionError('Historical path changed')):
            actual = self.evaluate(m=m)
        self.assertEqual(actual, expected)
        self.assertTrue(actual[1]['unexpected'])
        self.assertEqual(len(actual[0]['observation_decode']['unclassified_usage_fields']), 4)

    def test_prospective_evaluation_changes_accounting_only(self):
        before = deepcopy((self.m, self.ctx, self.raw))
        old = frozen.evaluate(self.m, self.row, self.ctx, self.response())
        value, bill, failure, retry = self.evaluate()
        self.assertEqual((value, failure, retry), (old[0], old[2], old[3]))
        self.assertFalse(bill['unexpected'])
        self.assertEqual(bill['estimated_reserved_usd'], '0.012376')
        self.assertFalse(bill['invoice_verified'])
        self.assertEqual(bill['usage'], self.raw['usage'])
        self.assertEqual(value['observation_decode']['coverage']['valid_records'], 4)
        self.assertEqual(len(value['observation_decode']['unclassified_usage_fields']), 4)
        self.assertEqual((self.m, self.ctx, self.raw), before)

    def test_original_native_dispatcher_routes_to_wrapper(self):
        expected = self.evaluate()
        with patch.object(s, 'evaluate', self.wrapped):
            self.assertEqual(c.evaluate(self.m, self.row, self.ctx, self.response()), expected)
        self.assertIsNot(s.evaluate, self.wrapped)

    def test_invalid_observation_stays_rejected_and_missing(self):
        raw = envelope({'records': []}); raw['usage'] = self.raw['usage']
        value, bill, failure, retry = self.evaluate(raw)
        self.assertIsNone(value)
        self.assertEqual(failure, 'action_batch_contract_rejected')
        self.assertFalse(bill['unexpected'])
        self.assertFalse(retry)

    def test_valid_disagreement_is_not_repaired_by_accounting(self):
        data = fixture(); data['records'][0]['precedence'] = 'contradicted'
        raw = envelope(data); raw['usage'] = self.raw['usage']
        old = frozen.evaluate(self.m, self.row, self.ctx, self.response(raw))
        result = self.evaluate(raw)
        self.assertIsNotNone(result[0])
        self.assertEqual(result[0], old[0])
        self.assertEqual(result[0]['observation_decode']['component_report']['component_coverage']
                         ['precedence']['disagreements'], 1)

    def test_every_non_metadata_financial_warning_remains_blocking(self):
        for mode in ('fee', 'new_field', 'cache', 'tool', 'modality', 'totals', 'oversize'):
            raw = deepcopy(self.raw)
            if mode == 'fee': raw['fees_uncertain'] = True
            if mode == 'new_field': raw['usage']['new_fee_counter'] = 0
            if mode in ('cache', 'tool'): raw['usage']['total_'+('cached' if mode=='cache' else 'tool_use')+'_tokens'] = 1
            if mode == 'modality': raw['usage']['input_tokens_by_modality'][0]['modality'] = 'image'
            if mode == 'totals': raw['usage']['total_tokens'] += 1
            if mode == 'oversize': raw['usage'].update(total_output_tokens=8193, total_tokens=8849)
            with self.subTest(mode=mode):
                result = self.evaluate(raw)
                self.assertTrue(result[1] is None or result[1]['unexpected'])

    def test_attribution_failure_does_not_acquire_a_bill(self):
        for mode in ('model', 'missing_usage', 'http'):
            raw = deepcopy(self.raw)
            if mode == 'model': raw['model'] = 'different'
            if mode == 'missing_usage': raw.pop('usage')
            result = self.evaluate(raw, status=400 if mode == 'http' else 200)
            self.assertIsNone(result[0]); self.assertIsNone(result[1])

    def test_partial_opt_in_source_drift_old_generation_and_dates_fail(self):
        for mode in ('missing_binding', 'digest', 'old', 'date', 'price', 'expiry'):
            m = deepcopy(self.m)
            if mode == 'missing_binding': m[integration.FIELD] = None
            if mode == 'digest': m[integration.FIELD]['source_sha256'][integration.SELF] = 'changed'
            if mode == 'old': m['action_batch_version'] = frozen.VERSION
            if mode == 'date': m['created_at'] = '2026-11-14T01:59:59Z'
            if mode == 'price': m['prices']['roles']['review_google'] = ['0.1', '0.2']
            if mode == 'expiry': m['deadline'] = '2026-11-15T00:00:00Z'
            with self.subTest(mode=mode), self.assertRaises(ValueError): self.evaluate(m=m)
        with patch.object(integration, 'digest', return_value='changed'), self.assertRaisesRegex(ValueError, 'source drift'):
            self.evaluate()

    def test_quote_overflow_cannot_be_hidden_by_classified_metadata(self):
        m = deepcopy(self.m); m['semantic_settings']['review_google']['billed_output_ceiling'] = 10
        self.assertTrue(self.evaluate(m=m)[1]['unexpected'])

    def test_changed_recipient_or_api_revision_is_not_opted_in(self):
        self.ctx['endpoint_descriptor'] = 'https://example.invalid/interactions'
        with self.assertRaisesRegex(ValueError, 'route'): self.evaluate()
        self.ctx['endpoint_descriptor'] = frozen.batch.compose()['endpoint']
        self.ctx['headers_without_auth']['Api-Revision'] = 'different'
        with self.assertRaisesRegex(ValueError, 'route'): self.evaluate()

    def test_unrecognized_base_callable_cannot_be_wrapped(self):
        with self.assertRaisesRegex(ValueError, 'base evaluator'):
            integration.wrap(lambda *args: (None, None, None, False))

    def test_native_outcome_method_keeps_outer_hold_and_unrelated_records(self):
        # Method-level integration with an in-memory transaction host, NOT an
        # admitted native lifecycle. Real SQL, credentials and sockets are denied.
        plan = {'manifest': self.m}; q = s.quote(self.m, self.row, self.ctx)
        for unexpected in (False, True):
            raw = deepcopy(self.raw)
            if unexpected: raw['fees_uncertain'] = True
            snap = {'tables': {'units': {'future-fixture': {'plan': plan, 'reserve': 180000}},
                'requests': {'new': {'id': 'new', 'unit': 'future-fixture', 'slot': 0,
                    'state': 'sent', 'context': self.ctx, 'quote': q},
                    'old': {'id': 'old', 'state': 'unknown', 'exposure': 171885}},
                'operations': {}}}
            old = deepcopy(snap['tables']['requests']['old'])
            def write(op_id, action, apply):
                self.assertEqual((op_id, action), ('outcome:new', 'outcome'))
                apply(None, snap)
            def set_row(db, table, key, value): snap['tables'][table][key] = value
            def permit(token, phase): self.assertEqual(phase, 'unit')
            host = SimpleNamespace(_permit=permit, _write=write, _set=set_row)
            with patch.object(s, 'evaluate', self.wrapped):
                c.OwnedCoordinator.record_outcome(host, SimpleNamespace(unit_id='future-fixture'),
                    'new', self.response(raw)['raw'], 200)
            self.assertEqual(snap['tables']['requests']['new']['state'], 'accepted')
            self.assertEqual(snap['tables']['requests']['new']['exposure'], 171885 if unexpected else 12376)
            self.assertEqual(snap['tables']['units']['future-fixture']['reserve'], 180000)
            self.assertEqual(snap['tables']['requests']['old'], old)

    def test_native_financial_guard_still_refuses_saved_uncertainty(self):
        # Isolate the original financial predicate, without claiming full admission.
        snap = {'accounting': deepcopy(self.saved['result']['budget'])}
        before = deepcopy(snap)
        plan = {'run_id': 'offline-guard-fixture', 'manifest': self.m}
        host = SimpleNamespace(record=SimpleNamespace(plans_json=c.p.encoded({plan['run_id']: plan}),
            clock=lambda: p.timestamp(self.m['created_at'])))
        with patch.object(c, '_history', return_value={}), \
             patch.object(c, 'validate_plan', return_value=plan), patch.object(epoch, 'guard'):
            with self.assertRaisesRegex(ValueError, 'Unresolved financial outcome'):
                c.OwnedCoordinator._ready(host, snap, plan['run_id'], starting=True)
        self.assertEqual(snap, before)
        self.assertEqual(len(snap['accounting']['financial_uncertainty']), 2)

    def test_original_no_resend_predicate_still_blocks_completed_and_uncertain(self):
        # Isolate the existing identity predicate; full installed history is a
        # separate readiness requirement. No alternate no-resend code is used.
        plan = {'manifest': self.m}; row = self.row; ctx = self.ctx
        history = {'blocked_logical': [], 'blocked_semantic': [], 'blocked_payload': []}
        with patch.object(s, 'exclusions', return_value=history), \
             patch.object(s, 'identity', return_value='fixture-semantic'):
            for state in ('accepted', 'rejected', 'unknown', 'sent'):
                snap = {'tables': {'requests': {'old': {'id': 'old', 'state': state,
                    'logical': p.logical_id(row['id']), 'semantic': 'fixture-semantic',
                    'payload_sha256': p.sha(ctx['payload'])}}}}
                before = deepcopy(snap)
                with self.subTest(state=state), self.assertRaisesRegex(ValueError, 'no resend'):
                    s.no_resend(None, snap, plan, row, ctx)
                self.assertEqual(snap, before)


if __name__ == '__main__': unittest.main()
