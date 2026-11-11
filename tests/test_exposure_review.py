"""Native saved-parent contract checks; no real admission or provider execution.

Repeatable tests use the immutable archive, not a renewable current-ledger
certificate. Separately run preflight checks the actual current ledger.
"""
from contextlib import ExitStack
from copy import deepcopy
from datetime import timedelta
import sqlite3
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import exposure_review as r
from tests.test_semantic_quote_provider_v3 import envelope


class ExposureReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at = r.op.policy.timestamp('2026-11-11T15:00:00Z')
        with ExitStack() as stack:
            for target in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                           'benchmark.partner_beta.shared_operator_v1.run',
                           'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator._write'):
                stack.enter_context(patch(target, side_effect=AssertionError('Offline archive checks only')))
            cls.plan = r.proposal(cls.at)
            cls.metadata, cls.parent = r.closed_parent()
            with r.active(), r.old.installed_replay(cls.parent['tables']['units'][r.old.UID]['plan']):
                ref = r.archive.reference(r.old.UID)
                folder, _ = r.archive._check(ref)
                registration = r.p.read(folder / 'registration.json')
                view = r.archive._ArchivedCoordinator(ref, registration)
                with sqlite3.connect((folder / 'execution.sqlite').as_uri() + '?mode=ro&immutable=1', uri=True) as db:
                    db.row_factory = sqlite3.Row
                    cls.snap = view._read(db)
        cls.row = cls.plan['manifest']['rows'][0]
        cls.ctx = r.context(cls.plan, cls.row, {})

    def setUp(self):
        self.stack = ExitStack()
        self.before = r.p.digest(r.p.ROOT / r.source.LEDGER)
        self.denied = [self.stack.enter_context(patch(target, side_effect=AssertionError('No paid operation')))
            for target in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                           'benchmark.partner_beta.shared_operator_v1.run',
                           'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator._write')]
        connect = sqlite3.connect
        def readonly(path, *args, **kwargs):
            self.assertTrue(kwargs.get('uri'))
            self.assertTrue(str(path).endswith('?mode=ro&immutable=1'))
            return connect(path, *args, **kwargs)
        self.stack.enter_context(patch('sqlite3.connect', side_effect=readonly))

    def tearDown(self):
        try:
            self.assertFalse(any(x.call_count for x in self.denied))
            self.assertEqual(self.before, r.p.digest(r.p.ROOT / r.source.LEDGER))
            self.assertFalse(r.op._RUNNING or r.op._PRODUCTION_OPERATORS or r.op._PRODUCTION_TRANSPORTS or r.c._APPLICATION_INSTALLATIONS)
        finally: self.stack.close()

    def response(self, *, invalid=False, fees=False, mismatch=False, over=False):
        # Newly authored unfinished review fixture, NOT a label for this answer.
        proposal = r.review.q.template(self.ctx['item'], self.ctx['reviewer_id'])
        if invalid:
            next(iter(proposal['review']['annotations'].values()))['possible_states'] = ['supported']
        value = envelope('minimax', 'MiniMax-M3', proposal)
        if fees: value['fees_uncertain'] = True
        if mismatch: value['model'] = 'MiniMax-M3.1-Flash'
        if over: value['usage'].update(prompt_tokens=200001, total_tokens=200026)
        return {'http_status': 200, 'raw': r.review.wire.encoded(value)}

    def test_exact_one_review_validates_against_native_parent_and_old_allowance(self):
        with r.active(), r.installed_reader(self.plan) as record:
            self.assertEqual(r.validate(record, r.UID, self.plan, self.at), self.plan)
            r.s.carry_guard(self.snap, self.plan)
            r.epoch.guard(record, self.snap, self.plan, self.at, reserve=r.ENVELOPE)
            r.s.no_resend(record, self.snap, self.plan, self.row, self.ctx)
        self.assertEqual(r.s.frozen_parent(self.snap), self.parent)
        allowance = self.snap['accounting']['allowance_epoch']
        self.assertEqual((allowance['new_estimated_reserved_usd'], allowance['new_remaining_usd']),
                         ('4.230000', '45.770000'))
        self.assertEqual(len(self.parent['tables']['requests']), 8)
        self.assertEqual(len(self.plan['manifest']['rows']), 1)
        self.assertFalse(self.plan['retries'] or self.plan['fallback'] or self.plan['resume'])

    def test_answer_definition_identity_and_payload_do_not_regenerate_old_work(self):
        facts = r.source.proposed_source()
        self.assertEqual(self.ctx['item'], facts['item'])
        self.assertIsNone(self.ctx['item']['review'])
        self.assertEqual(r.identity(self.plan, self.row), facts['semantic'])
        self.assertNotEqual(facts['semantic'], facts['consumed_initial3_semantic'])
        self.assertEqual(self.row['dependencies'], [])
        self.assertEqual(self.ctx['quote_request'], r.review.compose(
            facts['item'], r.source.REVIEWER, 'minimax', 'MiniMax-M3', mode='prompt_only', max_output_tokens=32768))
        self.assertEqual(self.ctx['payload']['max_completion_tokens'], 32768)
        self.assertNotIn('response_format', self.ctx['payload'])
        with self.assertRaisesRegex(ValueError, 'no candidate'):
            r.context(self.plan, self.row, {'candidate': {}})

    def test_budget_estimate_and_old_unknown_are_retained_without_new_hold(self):
        quote = r.s.quote(self.plan['manifest'], self.row, self.ctx)
        self.assertEqual(quote['maximum_usd'], '0.229119')
        self.assertLessEqual(r.op.policy.ticks(quote['maximum_usd']), r.ENVELOPE)
        with r.active(), r.installed_reader(self.plan) as record:
            with self.assertRaisesRegex(ValueError, 'allowance or financial uncertainty'):
                r.epoch.guard(record, self.snap, self.plan, self.at, reserve=45770001)
            bad = deepcopy(self.snap)
            unknown = next(v for v in bad['tables']['requests'].values() if v['state'] == 'unknown')
            unknown['state'] = 'accepted'
            with self.assertRaisesRegex(ValueError, 'Immutable parent row'):
                r.s.carry_guard(bad, self.plan)
        self.assertTrue(self.snap['accounting']['original_five_dollar_reservation_retained'])
        self.assertFalse(self.snap['accounting']['child_counted_twice'])

    def test_all_old_exclusions_and_new_concurrent_unknown_block_dispatch(self):
        with r.active(), r.installed_reader(self.plan) as record:
            blocked = r.exclusions(record, self.plan)
            for request in self.parent['tables']['requests'].values():
                for key, field in zip(r.source.h.BLOCK_KEYS, ('logical', 'payload_sha256', 'semantic')):
                    self.assertIn(request[field], blocked[key])
            bad = deepcopy(self.snap)
            bad['tables']['requests']['other-unknown'] = {'id': 'other-unknown', 'logical': 'other',
                'semantic': r.identity(self.plan, self.row), 'payload_sha256': 'different'}
            with self.assertRaisesRegex(ValueError, 'Consumed/uncertain'):
                r.s.no_resend(record, bad, self.plan, self.row, self.ctx)

    def test_changed_settings_role_or_parent_fail_not_reprice_or_rebind(self):
        # Full rebuild tested above. Isolate mutation branches against that
        # exact plan, without pretending a fabricated plan passed admission.
        with r.active(), patch.object(r, 'proposal', return_value=self.plan):
            for field, value in [('retries', 1), ('fallback', True), ('resume', True)]:
                bad = deepcopy(self.plan); bad[field] = value
                with r.installed_reader(bad) as record, self.assertRaisesRegex(ValueError, 'Exact installed'):
                    r.validate(record, r.UID, bad, self.at)
            variants = [deepcopy(self.plan) for _ in range(3)]
            variants[0]['manifest']['operator_config']['unit_max_calls'] = 2
            variants[1]['manifest']['semantic_settings'][r.ROLE]['generation']['max_output_tokens'] = 65536
            variants[2]['accounts'][r.ROLE]['endpoint'] = 'https://other.invalid/v1/chat/completions'
            for bad in variants:
                with r.installed_reader(bad) as record, self.assertRaisesRegex(ValueError, 'Exact installed'):
                    r.validate(record, r.UID, bad, self.at)
        bad = deepcopy(self.plan); bad['new_grant']['parent']['event_count'] -= 1
        with r.active(), r.installed_reader(bad) as record, self.assertRaisesRegex(ValueError, 'Exact finite source'):
            r.exclusions(record, bad)

    def test_expiry_and_current_hash_drift_do_not_renew_archived_clearance(self):
        with self.assertRaisesRegex(ValueError, 'price evidence/window expired'):
            r.proposal(self.at + timedelta(days=2))
        with r.active(), r.installed_reader(self.plan) as record, patch.object(r, 'proposal', return_value=self.plan):
            with self.assertRaisesRegex(ValueError, 'window expired'):
                r.validate(record, r.UID, self.plan, self.at + timedelta(hours=1))
            with patch.object(r.source, 'LEDGER_SHA', '0' * 64), self.assertRaises(ValueError):
                r.current_snapshot(record)

    def test_supplier_never_reads_key_for_offline_reader_or_wrong_profile(self):
        facts = r.supplier_source()
        with r.installed_reader(self.plan) as record:
            handle = record.handles[facts['supplier_handle']]
            self.assertIs(type(handle), r.Supplier)
            with self.assertRaisesRegex(ValueError, 'No exact real exposure runtime'):
                handle(facts['profile'])
            with self.assertRaisesRegex(ValueError, 'profile mismatch'):
                handle({**facts['profile'], 'model': 'wrong'})
        self.assertFalse(r.op._PRODUCTION_OPERATORS or r.op._PRODUCTION_TRANSPORTS)

    def test_unfinished_review_is_accepted_observations_but_never_zero_or_category_score(self):
        value, bill, failure, _ = r.evaluate(self.plan['manifest'], self.row, self.ctx, self.response())
        self.assertIsNone(failure); self.assertIsNotNone(bill)
        self.assertEqual(value['observation_decode']['state'], 'unresolved_review')
        self.assertIsNone(value['component_result']['level'])
        self.assertIsNone(value['component_result']['canonical_score'])
        self.assertIsNone(value['component_result']['category_score'])
        self.assertFalse(value['adopted'] or value['observation_decode']['provenance_authenticated'])

    def test_bad_review_keeps_attributable_cost_and_never_repairs_response(self):
        response = self.response(invalid=True); before = deepcopy(response)
        value, bill, failure, _ = r.evaluate(self.plan['manifest'], self.row, self.ctx, response)
        self.assertIsNone(value); self.assertIsNotNone(bill)
        self.assertEqual(failure, 'prospective_observation_contract_rejected')
        self.assertEqual(response, before)

    def test_unknown_model_fees_and_out_of_scenario_usage_keep_financial_stop(self):
        value, bill, _, _ = r.evaluate(self.plan['manifest'], self.row, self.ctx, self.response(mismatch=True))
        self.assertIsNone(value); self.assertIsNone(bill)
        for response in (self.response(fees=True), self.response(over=True)):
            value, bill, _, _ = r.evaluate(self.plan['manifest'], self.row, self.ctx, response)
            self.assertTrue(bill['unexpected'])  # coordinator retains at least quote and stops
            self.assertIsNone(value['component_result']['level'])

    def test_no_existing_origin_can_be_replaced_by_execution_installation(self):
        with patch.object(r.op, 'BASE', r.p.ROOT / 'benchmark'), patch.object(r, 'UID', 'partner_beta'):
            with self.assertRaisesRegex(ValueError, 'Consumed exposure origin'):
                with r.installed_execution(self.plan): pass

    def test_dormant_native_route_never_admits_and_refuses_a_changed_current_parent(self):
        # A real current check, not an archive-only statement. Future parent
        # advancement must refuse this exact old proposal, not renew the test.
        with r.active(), patch.object(r.c, '_utc', return_value=self.at):
            if self.before != r.source.LEDGER_SHA:
                with self.assertRaises(ValueError):
                    with r.installed_execution(self.plan): pass
                return
            with r.installed_execution(self.plan) as (entry, transport):
                self.assertIs(transport.connection_type, r.op._ORIGINAL_HTTPS)
                self.assertFalse(r.op.bound_authority(entry, transport))
                self.assertNotIn(r.UID, self.snap['tables']['units'])
                facts = r.supplier_source()
                with self.assertRaisesRegex(ValueError, 'No exact real exposure runtime'):
                    transport.supplier_handles[facts['supplier_handle']](facts['profile'])

    def test_wire_uses_the_exact_future_codec_and_never_persists_inert_auth(self):
        # Exercise the native capture seam with an inert connection, never a
        # registered real runtime, supplier, send permit or provider response.
        calls, events = [], []
        class Connection:
            observed_route = [{'host': 'api.minimax.io', 'port': 443, 'timeout': 240}]
            def request(self, method, path, *, body, headers):
                calls.append((method, path, body, headers))
        request_id = 'inert-one-use-id'
        account = self.plan['accounts'][r.ROLE]
        claim = {'id': request_id, 'slot': 0, 'state': 'sent', 'account': account,
                 'context': self.ctx, 'payload_sha256': r.p.sha(self.ctx['payload'])}
        runtime = SimpleNamespace(mode='production', entry=None,
            transport=SimpleNamespace(connection_type=Connection), _credential=(request_id, 'INERT_TEST_AUTH'))
        reg = SimpleNamespace(plan=self.plan, manifest=self.plan['manifest'], runtime=runtime,
            pending_request=request_id, store=SimpleNamespace(snapshot=lambda: {'tables': {'requests': {request_id: claim}}}),
            observations={request_id: {'wire': None}}, event=lambda *args: events.append(args))
        body = r.p.encoded(self.ctx['payload']).encode()
        headers = {'Content-Type': 'application/json', 'Authorization': 'Bearer INERT_TEST_AUTH'}
        with patch.object(r.op, 'bound_authority', return_value=True):
            with self.assertRaisesRegex(ValueError, 'Exact owned claim'):
                r.capture(reg, Connection(), 'POST', '/v1/chat/completions', body + b' ', headers)
            self.assertEqual(calls, [])
            r.capture(reg, Connection(), 'POST', '/v1/chat/completions', body, headers)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][2], body)
        self.assertIsNone(runtime._credential)
        self.assertNotIn('INERT_TEST_AUTH', r.p.encoded(events))
        self.assertEqual(reg.observations[request_id]['wire']['quote_wire_version'], r.VERSION)


if __name__ == '__main__': unittest.main()
