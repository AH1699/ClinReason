"""One finite inert lifecycle set and separately labelled pure contract fixtures."""
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import datetime, timedelta
import base64
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from benchmark.partner_beta import canonical_runtime_v2 as c
from scripts import canonical_runtime_v2 as cli

NAMES = ('boundary-v2-neutral', 'boundary-v2-interval-unknown', 'boundary-v2-interrupted')
RESULTS = {}


class CanonicalBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = c.audit.history(); cls.views = {}
        assert not c.BASE.exists()

    def test_01_neutral_ordinary_wire_and_closed_lifecycle(self):
        view = c.execute(NAMES[0], maximum_requests=4)
        self.views[NAMES[0]] = view; RESULTS['neutral'] = view
        self.assertEqual((view['dispatches'], view['aggregation']['complete'], view['aggregation']['planned']), (4, 1, 68))
        self.assertIsNone(view['aggregation']['overall'])
        self.assertEqual(view['aggregation']['units'][0]['score']['point_score'], 50)
        self.assertTrue(view['closed_verified']); self.assertEqual(c.g._FIXTURES, {})

    def test_02_interval_then_unknown_no_resend(self):
        view = c.execute(NAMES[1], c.InertTransport('interval-unknown'), maximum_requests=6)
        self.views[NAMES[1]] = view; RESULTS['interval_unknown'] = view
        self.assertEqual((view['dispatches'], view['aggregation']['complete'], view['aggregation']['missing']), (6, 1, 67))
        self.assertEqual(view['request_states']['unknown'], 1)
        first = view['aggregation']['units'][0]['score']
        self.assertEqual(first['criterion_score_interval'], [45.0, 55.0]); self.assertIsNone(first['point_score'])
        self.assertIsNone(view['aggregation']['overall']); self.assertFalse(view['resume_supported'])
        unknown = [x for x in view['wire_outcomes'] if x['state'] == 'unknown']
        self.assertEqual(len(unknown), 1); self.assertIsNone(unknown[0]['ordinary_codec_value_sha256'])
        self.assertIsNone(unknown[0]['raw_provider_usage']); self.assertFalse(unknown[0]['retry_permitted'])

    def test_03_interruption_before_wire_no_false_closure(self):
        with self.assertRaisesRegex(RuntimeError, 'Declared inert interruption'):
            c.execute(NAMES[2], c.InertTransport('interrupt-before-dispatch'), maximum_requests=1)
        reg, folder = c.paths(NAMES[2]); marker = c.p.read(reg / 'interrupted.json')
        self.assertEqual(marker['observed_inert_requests'], 0); self.assertFalse(marker['closed_published'])
        self.assertIn('interrupted-admission.sqlite', marker['retained_private_artifact_sha256'])
        with self.assertRaises(ValueError): c.report(NAMES[2])
        self.assertEqual(c.g._FIXTURES, {}); RESULTS['interruption'] = marker

    def test_04_consumed_ids_denied_before_any_enrollment(self):
        with patch.object(c.g, 'fixture_enrollment', side_effect=AssertionError('No duplicate enrollment')) as mock:
            for name in NAMES:
                with self.assertRaisesRegex(ValueError, 'Consumed/uncertain'): c.execute(name)
            self.assertEqual(mock.call_count, 0)

    def test_05_independent_process_reopen_without_budget_or_execution(self):
        child = subprocess.run([sys.executable, '-B', '-m', 'scripts.verify_canonical_runtime_v2', '--child-read', NAMES[0]],
                               cwd=c.p.ROOT, capture_output=True, text=True, timeout=180)
        self.assertEqual(child.returncode, 0, child.stderr)
        result = json.loads(child.stdout)
        self.assertEqual(result['analysis_sha256'], c.p.sha(self.views[NAMES[0]]))
        self.assertFalse(any(result['forbidden_callbacks'].values())); RESULTS['independent_reader'] = result

    def snapshot(self):
        return c.p.read(c.paths(NAMES[0])[0] / 'binding.json')['actual_budget_anchor']

    def test_06_pure_refresh_preserves_original_and_grants_nothing(self):
        original = self.snapshot(); saved = deepcopy(original)
        new = deepcopy(original); new['material']['base_usd'] = '38.923258'
        new['cost'] = c.audit.derive(new['material'])
        new['snapshot_sha256'] = c.p.sha({k: v for k, v in new.items() if k != 'snapshot_sha256'})
        now = datetime.fromisoformat(original['observed_at']) + timedelta(seconds=1)
        with self.assertRaisesRegex(ValueError, 'Budget changed'): c.audit.freshness(original, new, now)
        result = c.audit.freshness(new, new, now)
        self.assertFalse(result['real_admission']); self.assertEqual(result['reservation_created_usd'], '0.000000')
        self.assertEqual(c.audit.historical_snapshot(original)['estimated_reserved_total_usd'], '39.923258')
        self.assertEqual(new['cost']['estimated_reserved_total_usd'], '40.923258'); self.assertEqual(original, saved)
        with self.assertRaises(PermissionError): c.audit.deny_live(snapshot=new, verified=True)
        RESULTS['refresh_mechanics'] = {'kind': 'pure_contract_not_admission_or_financial_event',
            'old_exposure': original['cost']['estimated_reserved_total_usd'], 'fictional_new_exposure': new['cost']['estimated_reserved_total_usd'],
            'old_unchanged': True, 'new_real_claims': 0}

    def test_07_stale_tampered_budget_and_overcap_rejected(self):
        s = self.snapshot(); now = datetime.fromisoformat(s['expires_at'])
        with self.assertRaisesRegex(ValueError, 'Stale'): c.audit.freshness(s, s, now)
        for field in ('cost', 'material', 'snapshot_sha256'):
            bad = deepcopy(s)
            if field == 'cost': bad[field]['remaining_usd'] = '50.000000'
            elif field == 'material': bad[field]['child_counted_twice'] = True
            else: bad[field] = '0' * 64
            with self.subTest(field=field), self.assertRaises(ValueError): c.audit.historical_snapshot(bad)
        material = deepcopy(s['material']); material['base_usd'] = '49.000000'
        with self.assertRaisesRegex(ValueError, 'cap'): c.audit.derive(material)

    def test_08_actual_reader_refuses_unreviewed_inventory_refresh(self):
        with patch.object(c.audit.DiskEvidence, 'ledgers', return_value=()):
            with self.assertRaisesRegex(ValueError, 'Current actual liabilities changed'): c.audit.current_snapshot()
        fresh = c.audit.current_snapshot()
        self.assertEqual(fresh['cost']['estimated_reserved_total_usd'], '39.923258')
        a = c.audit._current_once(); b = deepcopy(a); b['actual_ledger_file_sha256'] = {}
        with patch.object(c.audit, '_current_once', side_effect=[a, b]):
            with self.assertRaisesRegex(ValueError, 'Concurrent'): c.audit.current_snapshot()

    def test_09_historical_report_does_not_use_todays_budget(self):
        with (patch.object(c.audit, 'current_snapshot', side_effect=AssertionError('Historical reader cannot refresh')) as read,
              patch.object(c.audit, 'history', side_effect=AssertionError('Do not compare old report to current inventory')) as history):
            value = c.report(NAMES[0])
            self.assertEqual(value, self.views[NAMES[0]]); self.assertEqual(read.call_count + history.call_count, 0)

    def test_10_wire_bytes_capture_usage_and_exact_protocol(self):
        view = self.views[NAMES[0]]; entries = view['wire_outcomes']
        self.assertEqual(len(entries), 4)
        self.assertTrue(all(x['raw_capture']['complete'] and x['raw_provider_usage'] for x in entries))
        self.assertEqual(len({x['request_id'] for x in entries}), 4)
        for row in entries:
            wire = row['wire']; self.assertEqual(len(base64.b64decode(wire['body_base64'])), wire['bytes'])
            self.assertEqual(wire['protocol'], view['protocol']); self.assertFalse(wire['headers_persisted'])
            self.assertTrue(wire['synthetic_only']); self.assertFalse(row['retry_permitted'])

    def events(self):
        return [c.p.read(path) for path in sorted((c.paths(NAMES[0])[0] / 'dispatches').glob('*.json'))]

    def test_11_pure_altered_wire_model_protocol_capture_refused(self):
        reg, folder = c.paths(NAMES[0]); record = c.p.read(reg / 'generic-registration.json')
        for field, replacement in (('body_base64', 'e30='), ('model', 'foreign'), ('body_sha256', '0' * 64),
                                    ('policy_binding_sha256', '0' * 64), ('protocol', {})):
            events = self.events(); events[0]['wire'][field] = replacement
            with self.subTest(field=field), c.proven.offline(folder / 'archive'), self.assertRaises(ValueError):
                c.audit.outcomes(folder, record, events)

    def bindings(self):
        values = []
        for name in NAMES[:2]:
            reg, _ = c.paths(name); value = c.p.read(reg / 'binding.json')
            value['registration'] = c.p.read(reg / 'generic-registration.json'); values.append(value)
        return values

    def test_12_incompatible_source_settings_judge_scorer_policy_refused(self):
        for key in ('candidate_settings_sha256', 'judge_settings_sha256', 'judge', 'scorer_sha256', 'version'):
            a, b = self.bindings(); b['registration']['policy_binding']['protocol'][key] = 'incompatible'
            with self.subTest(key=key), self.assertRaises(ValueError): c.compatible_bindings(a, b)
        for key in ('original_plan_sha256', 'measurement_sources_sha256', 'mapping_sha256', 'policy_sha256'):
            a, b = self.bindings(); b['registration']['policy_binding'][key] = '0' * 64
            with self.subTest(key=key), self.assertRaises(ValueError): c.compatible_bindings(a, b)
        a, b = self.bindings(); b['producer_sources']['foreign'] = '0' * 64
        with self.assertRaises(ValueError): c.compatible_bindings(a, b)

    def test_13_compatible_partial_comparison_retains_original_floors(self):
        value = c.compare(*NAMES[:2]); RESULTS['comparison'] = value
        self.assertEqual((value['common_complete'], value['planned']), (1, 68))
        self.assertFalse(value['comparison_eligible']); self.assertIsNone(value['overall_difference'])
        self.assertTrue(all(x is None for x in value['category_differences'].values()))
        self.assertFalse(value['real_model_compatibility_verified'])

    def test_14_false_closure_and_source_binding_refused(self):
        reg, folder = c.paths(NAMES[0]); binding = c.p.read(reg / 'binding.json')
        closed = c.p.read(reg / 'closed.json'); closed['state'] = 'unknown'
        with self.assertRaises(ValueError): c._check_package(binding, closed, folder)
        closed = c.p.read(reg / 'closed.json'); closed['artifact_sha256']['stored-scores.json'] = '0' * 64
        with self.assertRaises(ValueError): c._check_package(binding, closed, folder)
        record = c.p.read(reg / 'generic-registration.json'); bad = deepcopy(binding)
        bad['producer_sources'] = {}
        with self.assertRaises(ValueError): c._check_binding(bad, record)
        bad = deepcopy(binding); bad['observed_before_execution'] = False
        with self.assertRaises(ValueError): c._check_binding(bad, record)

    def test_15_concurrent_reader_writer_refused(self):
        with c.locked(writer=True):
            with self.assertRaisesRegex(ValueError, 'busy'): c.report(NAMES[0])
            with self.assertRaisesRegex(ValueError, 'busy'): c.execute('boundary-v2-denied-concurrent')
        self.assertFalse(c.paths('boundary-v2-denied-concurrent')[0].exists())

    def test_16_caller_flags_hashes_live_transport_no_authority(self):
        with self.assertRaises(TypeError): c.report(NAMES[0], verified=True)
        with self.assertRaises(TypeError): c.report(NAMES[0], receipt_sha256='0' * 64)
        with self.assertRaises(ValueError): c.report('not-registered')
        with self.assertRaises(ValueError): c.paths('../foreign')
        with self.assertRaises(ValueError): c.execute('denied-live', object())
        with self.assertRaises(ValueError): c.compare(NAMES[0], NAMES[0])
        self.assertFalse(c.paths('denied-live')[0].exists())

    def test_17_pure_original_full_plan_coverage_and_weighting(self):
        original = c.p.read(c.audit.old.PACKAGES / 'canonical-a/analysis.json')['aggregation']['units']
        config = c.p.read(c.audit.old.REGISTRY / 'canonical-a/generic-registration.json')['policy_binding']['config']
        checks = []
        for category, missing, eligible in (('triage', 1, False), ('medication_safety', 1, True),
                ('medication_safety', 2, False), ('clinical_reasoning', 1, True), ('clinical_reasoning', 2, False)):
            units = deepcopy(original)
            for row in [x for x in units if x['category'] == category and x['language'] == 'en'][:missing]:
                row.update(complete=False, score=None, reasons=['pure_contract_not_executed'])
            value = c.g.policy.aggregate(units, config)
            self.assertEqual(value['planned'], 68); self.assertEqual(value['overall_eligible'], eligible)
            self.assertEqual(value['categories'][category]['eligible'], eligible)
            checks.append({'category': category, 'missing_en': missing, 'eligible': eligible})
        weighted = deepcopy(original)
        for row in weighted:
            # Distinct topic/language values test the existing equal-weight rule,
            # not the unequal case-count average. Pure constants, never model data.
            value = {'triage': 100, 'medication_safety': 40, 'clinical_reasoning': 10}[row['category']]
            if row['language'] == 'zh-Hans': value -= 10
            row['score']['point_score'] = value; row['score']['criterion_score_interval'] = [value, value]
        weighted_result = c.g.policy.aggregate(weighted, config)
        self.assertEqual(c.g.policy.m.unpack(weighted_result['overall']), (45, 45, True))
        RESULTS['coverage_contract'] = {'kind': 'pure_copied_full_plan_inputs_not_executed_results', 'checks': checks}

    def test_18_missing_stored_score_and_unknown_not_zero(self):
        reg, folder = c.paths(NAMES[0]); b = c.p.read(reg / 'generic-registration.json')['policy_binding']
        records = c.p.read(folder / 'stored-scores.json')['records']; records[0]['score'] = None
        units = c.g.policy.m.inventory(b['original_plan'], records, b['protocol'])
        self.assertEqual(units[0]['reasons'], ['absent_stored_score']); self.assertIsNone(units[0]['score'])
        records[0]['stages']['initial']['judge'] = 'unknown'
        units = c.g.policy.m.inventory(b['original_plan'], records, b['protocol'])
        self.assertIn('initial:judge:unknown', units[0]['reasons']); self.assertIsNone(units[0]['score'])

    def test_19_public_cli_and_bilingual_retained_snapshot(self):
        stream = io.StringIO()
        with redirect_stdout(stream): cli.main(['report', '--name', NAMES[0], '--language', 'json'])
        self.assertEqual(json.loads(stream.getvalue()), self.views[NAMES[0]])
        _, folder = c.paths(NAMES[0])
        for lang in ('en', 'zh'):
            self.assertEqual((folder / ('ANALYSIS_' + lang.upper() + '.md')).read_text(), c.render(self.views[NAMES[0]], lang))
        self.assertIn('ORIGINAL admission', c.render(self.views[NAMES[0]], 'en'))

    def test_20_preservation_counts_and_cleanup(self):
        self.assertEqual(self.before, c.audit.history()); self.assertEqual(len(self.before['ledgers']), 24)
        self.assertEqual(sum(len(list((c.paths(n)[0] / 'dispatches').glob('*.json'))) for n in NAMES), 10)
        self.assertEqual(c.g._FIXTURES, {}); self.assertEqual(c.g.operator._EXECUTING, {})
