"""Finite classification tests. No runtime execution or synthetic journals."""
from copy import deepcopy
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import base64
import unittest

from benchmark.partner_beta import finer_outcome_diagnostics_v1 as d
from scripts import finer_live_v3_closeout_v2 as route
from tests.finer_outcome_fixtures_v1 import fixtures


class OutcomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = d.p.read(d.p.ROOT / d.frozen.PLAN)['plan']
        cls.fixtures = {x['name']: x for x in fixtures(cls.plan)}
        cls.terminal = d.p.read(d.p.ROOT / d.TERMINAL)

    def diagnostic(self, name):
        f = self.fixtures[name]
        return d.classify(self.plan, self.plan['requests'][f['job_position']], f['row'], fixture_only=True)

    def test_valid_point_has_independent_local_and_pilot_validity(self):
        r = self.diagnostic('valid_point')
        self.assertTrue(r['local_contract']['valid'])
        self.assertTrue(r['strict_fixed_pilot']['states_eligible'])
        self.assertTrue(r['strict_fixed_pilot']['body_meets_unchanged_decoder_rules'])
        self.assertEqual(r['assessment_content']['rows'][0]['content_kind'], 'point')

    def test_valid_interval_is_preserved_but_not_pilot_success(self):
        r = self.diagnostic('valid_interval')
        self.assertTrue(r['local_contract']['valid'])
        self.assertFalse(r['sealed_acceptance_projection']['local_output_and_evidence_valid'])
        self.assertFalse(r['strict_fixed_pilot']['states_eligible'])
        self.assertEqual(r['historical']['failure'], 'format_identity_or_provider')
        a = r['assessment_content']['rows'][0]
        self.assertEqual(a['ordinal_interval'], [1, 3]); self.assertIsNone(a['level'])
        self.assertEqual(a['content_kind'], 'interval')
        self.assertFalse(r['assessment_content']['interval_midpoint_used'])

    def test_boundary_and_applicability_are_valid_unresolved(self):
        for name in ('anchor_boundary', 'applicability'):
            with self.subTest(name=name):
                r = self.diagnostic(name); a = r['assessment_content']['rows'][0]
                self.assertTrue(r['local_contract']['valid']); self.assertEqual(a['content_kind'], 'unresolved')
                self.assertIsNone(a['level']); self.assertIsNone(a['ordinal_interval'])
                self.assertTrue(a['boundary_concern']); self.assertFalse(r['strict_fixed_pilot']['states_eligible'])

    def test_malformed_json_schema_and_evidence_are_invalid_not_unresolved(self):
        for name in ('malformed_json', 'malformed_schema', 'malformed_evidence'):
            with self.subTest(name=name):
                r = self.diagnostic(name)
                self.assertTrue(r['provider']['completed_response_observed'])
                self.assertIs(r['local_contract']['valid'], False)
                self.assertEqual(r['local_contract']['classification'], 'invalid_local_output_contract')
                self.assertEqual(r['assessment_content']['rows'], [])

    def test_failed_unsupported_control_retains_strict_stop(self):
        r = self.diagnostic('failed_unsupported_control')
        self.assertTrue(r['local_contract']['valid'])
        self.assertFalse(r['strict_fixed_pilot']['states_eligible'])
        self.assertTrue(r['strict_fixed_pilot']['state_mismatches'][0]['unsupported_control_rule'])
        self.assertEqual(r['strict_fixed_pilot']['state_mismatches'][0]['expected'], 'unresolved_anchor')
        self.assertEqual(r['historical']['state'], 'rejected')

    def test_unknown_empty_and_partial_captures_are_unassessed(self):
        for name in ('unknown_transport', 'empty_capture', 'partial_capture'):
            with self.subTest(name=name):
                r = self.diagnostic(name)
                self.assertIsNone(r['local_contract']['valid']); self.assertEqual(r['assessment_content']['rows'], [])
                self.assertIsNone(r['provider']['completed_response_observed'])
                self.assertIsNone(r['strict_fixed_pilot']['body_meets_unchanged_decoder_rules'])
                self.assertEqual(r['historical']['state'], 'unknown')
        self.assertEqual(self.diagnostic('empty_capture')['capture']['outcome'], 'empty_capture')

    def test_usage_uncertainty_is_not_local_invalidity(self):
        for name, usage in (('unexpected_usage', 'unexpected_usage_or_http_status'), ('fees_uncertain', 'unknown_or_incoherent_usage')):
            with self.subTest(name=name):
                r = self.diagnostic(name)
                self.assertTrue(r['local_contract']['valid']); self.assertTrue(r['strict_fixed_pilot']['states_eligible'])
                self.assertFalse(r['strict_fixed_pilot']['body_meets_unchanged_decoder_rules'])
                self.assertEqual(r['usage']['status'], usage)
                self.assertEqual(r['historical']['failure'], 'unknown_or_unexpected_usage')

    def test_provider_identity_and_http_are_separate_from_local_shape(self):
        for name in ('wrong_provider_identity', 'http_error'):
            with self.subTest(name=name):
                r = self.diagnostic(name)
                self.assertTrue(r['local_contract']['valid'])
                self.assertFalse(r['provider']['completed_response_observed'])
                self.assertFalse(r['assessment_content']['provider_and_local_contract_valid'])
                self.assertFalse(r['strict_fixed_pilot']['body_meets_unchanged_decoder_rules'])
        self.assertFalse(self.diagnostic('wrong_provider_identity')['provider']['identity_matches'])

    def test_payload_capture_value_billing_and_reason_exactly_preserved(self):
        original_plan = deepcopy(self.plan)
        for name, f in self.fixtures.items():
            before = deepcopy(f['row']); r = self.diagnostic(name)
            self.assertEqual(f['row'], before)
            for key, value in r['historical'].items(): self.assertEqual(value, before[key])
            self.assertEqual(r['historical_row_sha256'], d.p.sha(before))
            if before['capture']:
                self.assertEqual(r['capture']['raw_sha256'], before['capture']['raw_sha256'])
                raw = base64.b64decode(before['capture']['raw_base64'])
                self.assertEqual(d.frozen.hashlib.sha256(raw).hexdigest(), r['capture']['raw_sha256'])
            if before['capture'] and before['capture']['complete']:
                self.assertEqual(r['usage']['redecoded_billing'], before['billing'])
                decoded = d.frozen.decode(self.plan, self.plan['requests'][f['job_position']], before['capture']['status'], raw)
                self.assertEqual(r['strict_fixed_pilot']['replayed_failure'], decoded[2])
        self.assertEqual(self.plan, original_plan)

    def test_tampered_capture_and_request_identity_fail_closed(self):
        for mutation in ('capture', 'request', 'payload'):
            with self.subTest(mutation=mutation):
                f = deepcopy(self.fixtures['valid_point']); row = f['row']; job = deepcopy(self.plan['requests'][0])
                if mutation == 'capture': row['capture']['raw_sha256'] = '0'*64
                elif mutation == 'request': row['id'] = 'different'
                else: job['payload']['model'] = 'different'
                with self.assertRaises(ValueError): d.classify(self.plan, job, row, fixture_only=True)

    def test_no_retry_resume_zero_imputation_or_scoring_adoption(self):
        for name in self.fixtures:
            r = self.diagnostic(name)
            for key in ('retry_permitted', 'resume_permitted', 'scoring_policy_adopted'): self.assertFalse(r[key])
            self.assertIsNone(r['assessment_content']['aggregate_score'])
            self.assertFalse(r['usage']['historical_reservation_released'])
            self.assertFalse(r['strict_fixed_pilot']['historical_rejection_or_unknown_overridden'])

    def test_real_saved_terminal_diagnostics_without_reexecution(self):
        before = deepcopy(self.terminal); r = d.diagnose_closed(self.plan, self.terminal)
        self.assertEqual(self.terminal, before)
        self.assertEqual(r['historical_state_counts'], {'accepted': 13, 'unknown': 1})
        self.assertEqual((r['local_contract_valid_count'], r['local_contract_invalid_count'], r['local_contract_not_assessable_count']), (13, 0, 3))
        self.assertEqual(r['diagnostic_assessment_states'], {'graded': 12, 'unresolved_anchor': 31})
        self.assertIsNone(r['outcomes'][13]['local_contract']['valid'])
        self.assertEqual(r['outcomes'][13]['capture']['outcome'], 'empty_capture')
        self.assertFalse(r['outcomes'][14]['historical_record_present'])

    def test_active_unit_not_final(self):
        x = deepcopy(self.terminal); x['snapshot']['unit']['closed'] = False
        with self.assertRaises(ValueError): d.diagnose_closed(self.plan, x)

    def test_bilingual_render_keeps_unknown_and_measurement_scope(self):
        value = {'fixture_only': False, 'outcome_diagnostics': d.diagnose_closed(self.plan, self.terminal)}
        en = route.render(value, 'en'); zh = route.render(value, 'zh')
        self.assertIn('13 historically accepted, one unknown and two never reached', en)
        self.assertIn('13项原先接受、1项不确定、2项未执行', zh)
        self.assertIn('| 13 | unknown | empty_capture |', en)
        self.assertIn('35.923258', en); self.assertIn('14.076742', zh)
        value['fixture_only'] = True
        with self.assertRaises(ValueError): route.render(value)

    def test_known_not_sent_retains_allocation_without_unknown_charge_claim(self):
        r = self.diagnostic('known_not_sent')
        self.assertEqual(r['historical']['state'], 'not_sent')
        self.assertEqual(r['capture']['outcome'], 'no_capture_known_not_sent')
        self.assertEqual(r['usage']['status'], 'known_not_sent_allocation_retained')
        self.assertGreater(r['historical']['exposure'], 0)
        self.assertIsNone(r['local_contract']['valid'])
        self.assertFalse(r['usage']['historical_reservation_released'])

    def test_nonobject_envelopes_report_projection_error_without_crash(self):
        for name in ('envelope_array', 'envelope_null', 'envelope_scalar'):
            with self.subTest(name=name):
                r = self.diagnostic(name)
                self.assertTrue(r['provider']['envelope_json_valid'])
                self.assertFalse(r['provider']['envelope_object_valid'])
                self.assertIsNone(r['local_contract']['valid'])
                self.assertIsNone(r['sealed_acceptance_projection'])
                self.assertEqual(r['sealed_acceptance_projection_error']['type'], 'AttributeError')

    def test_valid_output_does_not_override_historical_integrity_rejection(self):
        r = self.diagnostic('post_response_integrity')
        self.assertTrue(r['local_contract']['valid'])
        self.assertTrue(r['assessment_content']['provider_and_local_contract_valid'])
        self.assertTrue(r['strict_fixed_pilot']['body_meets_unchanged_decoder_rules'])
        self.assertFalse(r['strict_fixed_pilot']['historically_accepted'])
        self.assertEqual(r['historical']['failure'], 'post_response_integrity_failure')
        self.assertFalse(r['strict_fixed_pilot']['historical_rejection_or_unknown_overridden'])

    def test_readonly_guard_rejects_write_connections_and_execution(self):
        import sqlite3
        with route.read_only_guard():
            with self.assertRaises(ValueError): sqlite3.connect(':memory:')
            with self.assertRaises(AssertionError): route.old.l.run()
            with self.assertRaises(AssertionError): Path('/tmp/no-report-write').write_text('forbidden')

    def test_legacy_readonly_connection_is_pinned_to_immutable(self):
        import sqlite3
        uri = (d.p.ROOT / 'work/finer-stage-v3-coordinator/claims.sqlite').as_uri()
        with patch.object(sqlite3, 'connect') as original:
            with route.read_only_guard() as opened:
                sqlite3.connect(uri + '?mode=ro', uri=True)
                original.assert_called_once_with(uri + '?mode=ro&immutable=1', uri=True)
                self.assertEqual(opened, ['work/finer-stage-v3-coordinator/claims.sqlite'])
                with self.assertRaises(ValueError): sqlite3.connect(uri + '?mode=rw', uri=True)
                with self.assertRaises(ValueError): sqlite3.connect(uri + '?mode=ro&immutable=0', uri=True)

    def test_all_fixtures_use_no_database_network_credentials_or_writers(self):
        before, budget = d.preserved()
        with ExitStack() as guards:
            for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                           'sqlite3.connect', 'benchmark.local_settings.read_setting', 'benchmark.partner_beta.finer_atomic_v3.execute'):
                guards.enter_context(patch(target, side_effect=AssertionError('No execution or I/O')))
            for name in ('write_text', 'write_bytes'): guards.enter_context(patch.object(Path, name, side_effect=AssertionError('No writes')))
            for name in self.fixtures: self.diagnostic(name)
        self.assertEqual(d.preserved(), (before, budget))


if __name__ == '__main__': unittest.main()
