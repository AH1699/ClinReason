from copy import deepcopy
import fcntl
import json
import os
import unittest
from unittest.mock import patch

from tests.saved_coverage_bridge_fixtures_v1 import Harness, b, history_fixture, preservation

RESULTS = {}


class SavedCoverageBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = preservation(); cls.guard, cls.history, _ = history_fixture()
        cls.plan = b.p.read(b.p.ROOT/b.timing.e.PLAN)
    @classmethod
    def tearDownClass(cls): assert preservation() == cls.before
    def h(self, **kwargs):
        value = Harness(self.plan, self.history, self.guard, **kwargs); value.__enter__()
        self.addCleanup(value.__exit__, None, None, None); return value

    def test_default_lookup_and_live_entry_deny_before_io(self):
        with patch.object(b, 'read_pin', side_effect=AssertionError('No I/O')):
            for function in (lambda: b.load_registration('historical'), lambda: b.run_authorized('historical'),
                             lambda: b.load_report('historical')):
                with self.assertRaises(PermissionError): function()
        self.assertIsNone(b.TRUSTED_FIXTURES); self.assertFalse(b.PRODUCTION_ENABLED)

    def test_actual_persisted_registration_roundtrip_before_claim(self):
        h = self.h(); record = b.load_registration(h.run_id)
        self.assertEqual(record, json.loads(json.dumps(record)))
        self.assertEqual(record['policy_binding']['policy_sha256'], b.policy.POLICY_SHA256)
        self.assertEqual(len(record['policy_binding']['original_plan']), 12)
        self.assertTrue(all(x == {'en': 2, 'zh-Hans': 2} for x in record['policy_binding']['config']['minimum_each_language'].values()))
        self.assertEqual(list(h.directory.iterdir()), [])
        self.assertEqual(b.timing.load_registration(h.identity), h.record)
        self.assertGreater(h.binding['credential_file']['mtime_ns'], 2**53)
        self.assertEqual(h.sent, []); self.assertEqual(h.lookups, 0)
        RESULTS['registration'] = {'planned': 12, 'metadata_integer_exact': True, 'claims_before_binding': 0,
                                    'policy_sha256': record['policy_binding']['policy_sha256']}

    def test_missing_or_changed_policy_binding_blocks_before_key(self):
        h = self.h(); h.registrations[h.run_id]['registration']['sha256'] = '0'*64
        with self.assertRaises(ValueError): h.run()
        self.assertEqual((h.sent, h.lookups), ([], 0)); self.assertEqual(list(h.directory.iterdir()), [])

    def test_valid_different_adopted_model_settings_are_not_forged_equal(self):
        h = self.h(); right = h.profile(); result = b.compatible(h.run_id, right)
        a, z = (b.load_registration(x) for x in (h.run_id, right))
        self.assertNotEqual(a['profile']['protocol']['candidate_settings_sha256'], z['profile']['protocol']['candidate_settings_sha256'])
        self.assertTrue(result['model_specific_candidate_settings_compatible'])
        self.assertFalse(result['candidate_settings_identical']); self.assertFalse(result['numeric_comparison_eligible'])
        self.assertEqual(result['version'], b.saved.CONDITIONS)
        with self.assertRaises(ValueError): b.load_report(right)
        RESULTS['model_settings_compatibility'] = {'conditions': result,
            'gemini_settings_sha256': a['profile']['protocol']['candidate_settings_sha256'],
            'minimax_settings_sha256': z['profile']['protocol']['candidate_settings_sha256'],
            'profile_only_not_execution_or_scored_evidence': True}

    def test_rehashed_candidate_settings_tamper_rejected(self):
        h = self.h(); right = h.profile()
        def change(record):
            record['profile']['candidate_settings']['generation'] = {'temperature': 123}
            value = b.p.sha(record['profile']['candidate_settings'])
            record['profile']['protocol']['candidate_settings_sha256'] = value
            record['policy_binding']['protocol']['candidate_settings_sha256'] = value
        h.changed_registration(right, change, 'settings')
        with self.assertRaises(ValueError): b.compatible(h.run_id, right)

    def test_judge_scorer_protocol_and_source_drift_rejected(self):
        h = self.h(); right = h.profile()
        for field in ('judge', 'judge_settings_sha256', 'scorer_sha256', 'version'):
            def change(record):
                record['profile']['protocol'][field] = 'changed'
                record['policy_binding']['protocol'][field] = 'changed'
            original = h.changed_registration(right, change, field)
            with self.subTest(field=field), self.assertRaises(ValueError): b.compatible(h.run_id, right)
            h.registrations[right]['registration'] = original
        original = h.changed_registration(right, lambda r: r['profile'].update(measurement_sources_sha256='0'*64), 'source')
        with self.assertRaises(ValueError): b.compatible(h.run_id, right)
        h.registrations[right]['registration'] = original

    def test_original_scope_not_reduced_to_observed_cases(self):
        h = self.h(); right = h.profile()
        root = b.Path(h.registrations[right]['root']); original = b.load_registration(right)
        planned = [x for x in original['policy_binding']['original_plan'] if x['family_id'] != 'HC-MT-REASON-014']
        different = b.coverage_record(right, 'MiniMax-M3.1-Flash', planned)
        path = root/'smaller-plan.json'; b.write_new(path, different)
        h.registrations[right]['registration'] = b.pin(path)
        with self.assertRaisesRegex(ValueError, 'scope/source/policy'): b.compatible(h.run_id, right)

    def test_historical_run_and_profile_cannot_be_activated(self):
        h = self.h(); right = h.profile()
        with self.assertRaises(ValueError): b.run_fixture(right)
        with self.assertRaises(ValueError): b.load_report('994c6dc0-1543-4f50-9371-29569368c0bf')
        with self.assertRaises(PermissionError): b.policy.resolve_future_binding(h.run_id)
        self.assertEqual(b.policy.m.ADOPTED_POLICIES, {}); self.assertEqual(h.sent, [])

    def test_persisted_controller_score_origin_roundtrip_intervals_and_no_resume(self):
        h = self.h(interval=True); report = h.run()
        self.assertEqual(h.sent, [0, 1]); self.assertEqual(len(h.wire_policy_checks), 2)
        self.assertEqual((report['planned'], report['complete'], report['missing']), (12, 1, 11))
        self.assertIsNone(report['overall']); self.assertTrue(report['fixture_only']); self.assertFalse(report['measured_model_scores'])
        self.assertEqual(report, b.load_report(h.run_id))
        complete = next(x for x in report['stage_records'] if x['score'] is not None)
        self.assertIsNone(complete['score']['point_score'])
        self.assertEqual(complete['origin_controller_registration_sha256'], h.identity)
        self.assertTrue(all(x['capture_sha256'] for x in complete['stage_origins'].values()))
        same = b.compare(h.run_id, h.run_id)
        self.assertEqual((same['planned'], same['common_complete']), (12, 1)); self.assertFalse(same['comparison_numeric_eligible'])
        self.assertEqual(same['left_original']['request_counts'], report['request_counts'])
        before = (len(h.sent), h.lookups)
        with self.assertRaises(ValueError): h.run()
        self.assertEqual((len(h.sent), h.lookups), before)
        RESULTS['controller_path'] = {'fixture_only': True, 'inert_http_calls': 2, 'real_calls': 0,
            'planned': 12, 'complete': 1, 'missing': 11, 'request_counts': report['request_counts'],
            'interval_score_preserved': True, 'result_origin_sha256': report['result_origin_sha256'],
            'policy_verified_at_wire_boundaries': h.wire_policy_checks, 'no_resume': True}
        entry = h.registrations[h.run_id]; original_pin = deepcopy(entry['closure'])
        closure = b.read_pin(original_pin, h.root)
        for fault in ('run', 'binding', 'score'):
            changed = deepcopy(closure)
            if fault == 'run': changed['run_id'] = 'old-other-run'
            elif fault == 'binding': changed['policy_binding_sha256'] = '0'*64
            else:
                scores = b.read_pin(changed['scores'], h.root)
                next(row for row in scores['records'] if row['score'] is not None)['score'] = None
                path = h.root/'wrong-scores.json'; b.write_new(path, scores); changed['scores'] = b.pin(path)
            path = h.root/('wrong-origin-'+fault+'.json'); b.write_new(path, changed); entry['closure'] = b.pin(path)
            with self.subTest(fault=fault), self.assertRaises(ValueError): b.load_report(h.run_id)
            entry['closure'] = original_pin

    def test_unknown_capture_stays_missing_and_reserved_without_resend(self):
        h = self.h(allow=1); h.fail[0] = 'partial'; report = h.run()
        self.assertEqual((report['complete'], report['request_counts']['unknown']), (0, 1))
        self.assertIsNone(report['overall']); self.assertEqual(h.rows()[0]['state'], 'unknown')
        self.assertIsNone(h.rows()[0]['billing']); self.assertEqual(h.unit.snapshot()['outer_retained_reserve_usd'], '2.000000')
        before = len(h.sent)
        with self.assertRaises(ValueError): h.run()
        self.assertEqual(len(h.sent), before)

    def test_policy_drift_after_capture_preserves_rejected_failure_evidence(self):
        h = self.h(allow=1)
        def changed(): h.registrations[h.run_id]['registration']['sha256'] = '0'*64
        h.after_response = changed
        with self.assertRaises(ValueError): h.run()
        row = h.rows()[0]
        self.assertEqual(row['state'], 'rejected'); self.assertTrue(row['capture']['complete'])
        self.assertIsNotNone(row['billing']); self.assertIn('post_response_integrity_failure', row['failure'])
        self.assertEqual(h.sent, [0])
        self.assertTrue((h.root/'controller-terminal.json').exists())
        self.assertEqual(b.p.read(h.root/'controller-terminal.json')['snapshot']['requests'][0], row)

    def test_shared_controller_lock_rejects_concurrency_before_claim(self):
        h = self.h(); fd = os.open(h.record['storage']['lock_path'], os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX|fcntl.LOCK_NB)
            with self.assertRaises(b.timing.old.atomic.Busy): h.run()
            self.assertEqual((h.sent, h.lookups), ([], 0)); self.assertEqual(list(h.directory.iterdir()), [])
        finally: os.close(fd)

    def test_existing_policy_math_and_sealed_resolvers_untouched(self):
        self.assertEqual(b.policy.POLICY_SHA256, '5da3d53bd996ed9bc61acdc04760ae094f99a5e6294d2093557e244d43ba43a9')
        self.assertEqual(b.policy.m.ADOPTED_POLICIES, {})
        self.assertEqual(len(self.before['ledgers']), 24)
        self.assertEqual(self.before['cost']['estimated_reserved_total_usd'], '39.923258')


if __name__ == '__main__': unittest.main()
