from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from benchmark.partner_beta import unified_provider_bridge_v1 as b
from benchmark.partner_beta import unified_collector_v1 as c, unified_scoring_v1 as s


fixture = b.software_fixture
envelope = b.software_envelope


class UnifiedProviderBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.bundle = fixture()

    def capture(self, index=0, data=None, status=200, complete=True):
        r = self.bundle['requests'][index]
        return b.capture(self.bundle, r['id'], status, b.encoded(envelope(r) if data is None else data), complete)

    def test_complete_provider_to_category_overall_route_has_no_network_or_ledger(self):
        with (patch('socket.socket', side_effect=AssertionError('No network')),
              patch('sqlite3.connect', side_effect=AssertionError('No ledger'))):
            captures = [self.capture(i) for i in range(24)]
            out = b.replay(self.bundle, captures)
        self.assertEqual(out['captured_requests'], 24)
        self.assertEqual(out['collector']['numeric_criterion_observations'], 24)
        self.assertEqual(out['collector']['result']['eligible_overall']['score'], 75)
        self.assertFalse(out['collector']['result']['measured_model_performance'])
        self.assertEqual(out['unknown_usage_captures'], 0)
        self.assertEqual(out['provider_calls_made_by_replay'], 0)

    def test_both_provider_usage_contracts_do_not_double_count_thinking(self):
        for i in (0, 1):
            e = self.capture(i)['evaluation']
            self.assertTrue(e['can_continue'])
            self.assertEqual(e['accounting']['billed_output_tokens'], 40)
            self.assertEqual(e['accounting']['token_estimate_usd'], '0.000225')
            self.assertEqual(e['accounting']['estimate_micro'], 10293)
            self.assertFalse(e['hold_release_authorized'])

    def test_usage_inconsistency_unknown_fees_and_overscenario_stop(self):
        for i in (0, 1):
            for change in ('total', 'fee', 'unknown_field'):
                data = envelope(self.bundle['requests'][i])
                if change == 'total': data['usage']['total_tokens'] += 1
                elif change == 'fee': data['fees_uncertain'] = True
                else: data['usage']['undocumented_counter'] = 5
                e = self.capture(i, data)['evaluation']
                self.assertEqual(e['outcome'], 'accepted')  # Preserve usable review separately.
                self.assertIsNone(e['accounting']); self.assertFalse(e['can_continue'])
            data = envelope(self.bundle['requests'][i])
            if i == 0:
                data['usage'].update(total_input_tokens=70000, total_tokens=70040,
                                     input_tokens_by_modality=[{'modality': 'text', 'tokens': 70000}])
            else: data['usage'].update(prompt_tokens=70000, total_tokens=70040)
            e = self.capture(i, data)['evaluation']
            self.assertEqual(e['accounting']['state'], 'outside_reserved_scenario')
            self.assertFalse(e['can_continue'])

    def test_complete_provider_rejection_retains_cost_but_no_numeric_grade(self):
        for i in (0, 1):
            saved = self.capture(i, status=403)
            self.assertEqual(saved['evaluation']['outcome'], 'rejected')
            self.assertIsNotNone(saved['evaluation']['accounting'])
            out = b.replay(self.bundle, [saved])
            self.assertEqual(out['collector']['numeric_criterion_observations'], 0)
            self.assertIsNone(out['collector']['result']['raw_overall']['score'])
            self.assertEqual(out['collector']['records'][0]['state'], 'rejected')

    def test_incomplete_response_is_unknown_and_usage_remains_provisional(self):
        saved = self.capture(complete=False); e = saved['evaluation']
        self.assertEqual(e['outcome'], 'unknown'); self.assertFalse(e['can_continue'])
        out = b.replay(self.bundle, [saved])
        self.assertEqual(out['known_conservative_usage_estimate_micro'], 0)
        self.assertEqual(out['provisional_incomplete_capture_estimate_micro'], 10293)
        self.assertEqual(out['unknown_usage_captures'], 1)
        self.assertEqual(out['not_captured_requests'], 23)

    def test_wrong_model_finish_reason_multiple_outputs_and_invalid_json_rejected(self):
        for i in (0, 1):
            data = envelope(self.bundle['requests'][i]); data['model'] = 'unexpected-model'
            e = self.capture(i, data)['evaluation']
            self.assertEqual(e['outcome'], 'rejected'); self.assertIsNone(e['accounting'])
            data = envelope(self.bundle['requests'][i])
            if i == 0: data['steps'] *= 2
            else: data['choices'][0]['finish_reason'] = 'length'
            self.assertFalse(self.capture(i, data)['evaluation']['can_continue'])
        request = self.bundle['requests'][0]
        for raw in (b'{', b'{"model":"x","model":"y"}', b'{"extra":NaN}'):
            saved = b.capture(self.bundle, request['id'], 200, raw)
            self.assertEqual(saved['evaluation']['outcome'], 'rejected')
            self.assertIsNone(saved['evaluation']['accounting'])

    def test_replay_refuses_tampered_envelopes_derived_grades_and_duplicate_capture(self):
        saved = self.capture()
        for field in ('raw_sha256', 'request_body_sha256', 'bundle_sha256'):
            changed = deepcopy(saved); changed[field] = '0' * 64
            with self.assertRaises(ValueError): b.replay(self.bundle, [changed])
        changed = deepcopy(saved); changed['evaluation']['accounting']['estimate_micro'] = 0
        with self.assertRaises(ValueError): b.replay(self.bundle, [changed])
        with self.assertRaises(ValueError): b.replay(self.bundle, [saved, saved])

    def test_preparation_binds_exact_settings_and_prices_without_claiming_live_readiness(self):
        self.assertFalse(self.bundle['native_admission_ready'])
        changed = deepcopy(self.bundle); changed['requests'][0]['body']['model'] = 'other'
        with self.assertRaises(ValueError): b.verify(changed)
        args = [self.bundle['plan'], self.bundle['sources'], deepcopy(self.bundle['settings_by_judge']), self.bundle['price_evidence'], 101]
        args[2][self.bundle['plan']['judges'][0]]['generation_config']['max_output_tokens'] = 1
        with self.assertRaisesRegex(ValueError, 'Settings'): b.prepare(*args)
        settings = next(iter(self.bundle['settings_by_judge'].values()))
        with self.assertRaises(ValueError): b.quote(settings, self.bundle['price_evidence'], 1000)
        for invalid in ('NaN', '-1', 'Infinity'):
            p = deepcopy(self.bundle['price_evidence']); p['rates']['google']['input_rate_per_million_usd'] = invalid
            with self.assertRaises(ValueError): b.quote(settings, p, 101)

    def test_valid_unresolved_grade_stays_accepted_missing_not_zero(self):
        r = self.bundle['requests'][0]; saved = self.capture(data=envelope(r, None))
        self.assertTrue(saved['evaluation']['can_continue'])
        out = b.replay(self.bundle, [saved])
        self.assertEqual(out['collector']['accepted_criterion_observations'], 1)
        self.assertEqual(out['collector']['numeric_criterion_observations'], 0)
        self.assertIsNone(out['collector']['result']['eligible_overall'])

    def test_provider_pair_obeys_adopted_disagreement_boundary(self):
        captures = [self.capture(i) for i in range(24)]
        request = self.bundle['requests'][0]
        for level, complete in ((4, True), (1, False)):
            captures[0] = self.capture(data=envelope(request, level))
            result = b.replay(self.bundle, captures)['collector']['result']
            self.assertEqual(result['raw_overall']['score'] is not None, complete)
            if complete:
                self.assertGreater(result['raw_overall']['score'], 75)
                self.assertIsNotNone(result['eligible_overall'])
            else:
                self.assertIsNone(result['eligible_overall'])
                self.assertTrue(result['missing_or_disagreement_reasons'])

    def test_malformed_vector_is_not_repaired_and_consistent_usage_survives(self):
        for i in (0, 1):
            data = envelope(self.bundle['requests'][i])
            if i == 0: part = data['steps'][0]['content'][0]; key = 'text'
            else: part = data['choices'][0]['message']; key = 'content'
            reply = json.loads(part[key]); reply['criteria']['c0']['rationale'] = ''
            part[key] = json.dumps(reply)
            saved = self.capture(i, data); e = saved['evaluation']
            self.assertEqual(e['outcome'], 'rejected')
            self.assertIsNotNone(e['accounting']); self.assertFalse(e['can_continue'])
            out = b.replay(self.bundle, [saved])
            self.assertEqual(out['collector']['numeric_criterion_observations'], 0)
            self.assertEqual(out['known_conservative_usage_estimate_micro'], 10293)

