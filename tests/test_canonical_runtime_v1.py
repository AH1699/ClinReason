"""One declared lifecycle set, plus clearly separated pure full-plan mechanics."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from benchmark.partner_beta import canonical_runtime_v1 as c
from scripts import canonical_runtime_v1 as cli

NAMES = ('canonical-a', 'canonical-b', 'canonical-unknown', 'canonical-interrupted')
RESULTS = {}


def progress(name, done, limit):
    print(f'Inert canonical lifecycle {name}: {done}/{limit}', flush=True)


class CanonicalRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Setup never executes a runtime or constructs a shortened panel.
        cls.before = c.audit.preservation()
        cls.views = {}
        cls.controls = {}
        assert all(not c.paths(name)[0].exists() and not c.paths(name)[1].exists() for name in NAMES)

    def test_01_full_neutral_lifecycle(self):
        view = c.execute(NAMES[0], c.InertTransport('neutral'), progress=progress)
        self.views[NAMES[0]] = view
        self.assertEqual((view['dispatches'], view['aggregation']['complete'], view['aggregation']['planned']), (272, 68, 68))
        self.assertEqual(c.g.policy.m.unpack(view['aggregation']['overall']), (50, 50, True))
        self.assertTrue(all(x['eligible'] for x in view['aggregation']['categories'].values()))
        self.assertEqual(c.g._FIXTURES, {}); self.assertEqual(c.g.operator._EXECUTING, {})
        RESULTS['full_neutral'] = view

    def test_02_full_replaceable_interval_transport(self):
        view = c.execute(NAMES[1], c.InertTransport('unclear'), progress=progress)
        self.views[NAMES[1]] = view
        self.assertEqual((view['dispatches'], view['aggregation']['complete'], view['aggregation']['planned']), (272, 68, 68))
        first = view['aggregation']['units'][0]['score']
        self.assertEqual(first['criterion_score_interval'], [45.0, 55.0])
        self.assertIsNone(first['point_score']); self.assertIsNone(view['aggregation']['overall']['point_exact'])
        self.assertEqual(c.g._FIXTURES, {})
        RESULTS['full_interval'] = view

    def test_03_unknown_request_has_closed_partial_report(self):
        view = c.execute(NAMES[2], c.InertTransport('timeout'), progress=progress)
        self.views[NAMES[2]] = view
        self.assertEqual((view['dispatches'], view['aggregation']['complete'], view['aggregation']['missing']), (6, 1, 67))
        self.assertEqual(view['request_states']['unknown'], 1)
        self.assertIsNone(view['aggregation']['overall'])
        self.assertTrue(view['closed_verified']); self.assertFalse(view['resume_supported'])
        RESULTS['closed_unknown'] = view

    def test_04_interruption_retains_consumed_identity_without_false_closure(self):
        with self.assertRaisesRegex(RuntimeError, 'Declared inert interruption'):
            c.execute(NAMES[3], c.InertTransport('interrupt-before-dispatch'), progress=progress)
        reg, folder = c.paths(NAMES[3])
        marker = c.p.read(reg / 'interrupted.json')
        self.assertEqual(marker['observed_inert_requests'], 0)
        self.assertFalse(marker['closed_published']); self.assertFalse((reg / 'closed.json').exists())
        self.assertIn('interrupted-admission.sqlite', marker['retained_private_artifact_sha256'])
        self.assertFalse((folder / 'archive').exists())
        with self.assertRaises(ValueError): c.report(NAMES[3])
        self.assertEqual(c.g._FIXTURES, {}); self.assertEqual(c.g.operator._EXECUTING, {})
        RESULTS['interrupted'] = marker

    def test_05_all_consumed_ids_refuse_duplicate_before_enrollment(self):
        with patch.object(c.g, 'fixture_enrollment', side_effect=AssertionError('Duplicate must deny before enrollment')) as enroll:
            for name in NAMES:
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Consumed/uncertain'):
                    c.execute(name)
            self.assertEqual(enroll.call_count, 0)
        RESULTS['duplicate_send_guard'] = {'identities_denied': 4, 'new_enrollments': 0, 'new_dispatches': 0}

    def test_06_new_interpreter_reopens_after_private_cleanup(self):
        child = subprocess.run([sys.executable, '-B', '-m', 'scripts.verify_canonical_runtime_v1', '--child-read', NAMES[0]],
                               cwd=c.p.ROOT, capture_output=True, text=True, timeout=180)
        if child.returncode:
            c.proven.new_text(c.BASE / 'independent-reader-error.txt', child.stderr)
        self.assertEqual(child.returncode, 0, child.stderr)
        result = json.loads(child.stdout)
        self.assertEqual(result['analysis_sha256'], c.p.sha(self.views[NAMES[0]]))
        self.assertTrue(result['private_runtime_empty']); self.assertFalse(any(result['forbidden_callbacks'].values()))
        RESULTS['independent_reader'] = result

    def test_07_compatible_saved_common_case_comparison(self):
        value = c.compare(NAMES[0], NAMES[1])
        self.assertEqual((value['common_complete'], value['planned']), (68, 68))
        self.assertTrue(value['comparison_eligible'])
        self.assertEqual(value['overall_difference']['kind'], 'scoring_interval')
        self.assertIsNone(value['overall_difference']['point_exact'])
        self.assertFalse(value['real_model_compatibility_verified'])
        RESULTS['compatible_comparison'] = value

    def test_08_partial_comparison_keeps_original_denominators(self):
        value = c.compare(NAMES[0], NAMES[2])
        self.assertEqual((value['common_complete'], value['planned']), (1, 68))
        self.assertFalse(value['comparison_eligible']); self.assertIsNone(value['overall_difference'])
        self.assertTrue(all(x is None for x in value['category_differences'].values()))
        RESULTS['partial_comparison'] = value

    def bindings(self):
        result = []
        for name in NAMES[:2]:
            directory, _ = c.paths(name)
            value = c.p.read(directory / 'binding.json')
            value['registration'] = c.p.read(directory / 'generic-registration.json')
            result.append(value)
        return result

    def test_09_incompatible_settings_judge_protocol_scorer_reject(self):
        for field in ('candidate_settings_sha256', 'judge_settings_sha256', 'judge', 'scorer_sha256', 'version'):
            a, b = self.bindings()
            b['registration']['policy_binding']['protocol'][field] = 'incompatible'
            with self.subTest(field=field), self.assertRaises(ValueError): c.compatible_bindings(a, b)
        a, b = self.bindings(); b['registration']['policy_binding']['protocol']['candidate_model'] = 'real-model'
        with self.assertRaises(ValueError): c.compatible_bindings(a, b)

    def test_10_source_version_case_mapping_and_plan_reject(self):
        a, b = self.bindings(); b['version'] = 'other'
        with self.assertRaises(ValueError): c.compatible_bindings(a, b)
        for key in ('measurement_sources_sha256', 'mapping_sha256', 'original_plan_sha256'):
            a, b = self.bindings(); b['registration']['policy_binding'][key] = '0' * 64
            with self.subTest(key=key), self.assertRaises(ValueError): c.compatible_bindings(a, b)
        a, b = self.bindings(); b['producer_sources']['foreign'] = '0' * 64
        with self.assertRaises(ValueError): c.compatible_bindings(a, b)

    def test_11_tampered_copy_is_not_imported_or_repaired(self):
        reg, folder = c.paths(NAMES[0])
        target = c.BASE / 'negative-tampered-copy'
        shutil.copytree(folder, target, ignore=shutil.ignore_patterns('stored-scores.json'))
        value = c.p.read(folder / 'stored-scores.json'); value['records'][0]['score']['point_score'] = 99
        c.proven.write_new(target / 'stored-scores.json', value)
        with self.assertRaises(ValueError):
            c._check_package(c.p.read(reg / 'binding.json'), c.p.read(reg / 'closed.json'), target)
        self.assertFalse((c.REGISTRY / 'negative-tampered-copy').exists())
        with self.assertRaises(ValueError): c.report('negative-tampered-copy')
        self.assertEqual(c.p.digest(folder / 'stored-scores.json'),
                         c.p.read(reg / 'closed.json')['artifact_sha256']['stored-scores.json'])

    def test_12_unknown_closure_and_wrong_runtime_origin_reject(self):
        reg, folder = c.paths(NAMES[0]); binding = c.p.read(reg / 'binding.json')
        closed = c.p.read(reg / 'closed.json'); closed['state'] = 'unknown'
        with self.assertRaises(ValueError): c._check_package(binding, closed, folder)
        registration = c.p.read(reg / 'generic-registration.json')
        binding['runtime_identity']['store_key'] = 'foreign'
        with self.assertRaises(ValueError): c._check_binding(binding, registration)
        binding = c.p.read(reg / 'binding.json'); binding['observed_before_execution'] = False
        with self.assertRaises(ValueError): c._check_binding(binding, registration)

    def test_13_pure_full_plan_coverage_boundaries_separate_from_execution(self):
        original = self.views[NAMES[0]]['aggregation']['units']
        binding = self.bindings()[0]['registration']['policy_binding']
        checks = []
        for cat, missing, eligible in (('triage', 1, False), ('medication_safety', 1, True),
                                       ('medication_safety', 2, False), ('clinical_reasoning', 1, True),
                                       ('clinical_reasoning', 2, False)):
            units = deepcopy(original)
            selected = [x for x in units if x['category'] == cat and x['language'] == 'en']
            for row in selected[:missing]:
                row.update(complete=False, score=None, reasons=['pure_arithmetic_boundary_not_executed'])
            value = c.g.policy.aggregate(units, binding['config'])
            self.assertEqual(value['planned'], 68)
            self.assertEqual(bool(value['categories'][cat]['eligible']), eligible)
            self.assertEqual(bool(value['overall_eligible']), eligible)
            checks.append({'category': cat, 'missing_en': missing, 'eligible': eligible, 'original_planned': 68})
        RESULTS['coverage_mechanics'] = {'kind': 'pure_copied_score_inputs_not_executed_outcomes', 'checks': checks}

    def test_14_pure_missing_stored_score_and_unknown_never_zero(self):
        reg, folder = c.paths(NAMES[0]); binding = c.p.read(reg / 'generic-registration.json')['policy_binding']
        records = c.p.read(folder / 'stored-scores.json')['records']
        records[0]['score'] = None
        units = c.g.policy.m.inventory(binding['original_plan'], records, binding['protocol'])
        self.assertEqual(units[0]['reasons'], ['absent_stored_score']); self.assertIsNone(units[0]['score'])
        records[0]['stages']['initial']['judge'] = 'unknown'
        units = c.g.policy.m.inventory(binding['original_plan'], records, binding['protocol'])
        self.assertIn('initial:judge:unknown', units[0]['reasons']); self.assertFalse(units[0]['complete'])
        self.assertIsNone(units[0]['score'])
        RESULTS['missing_mechanics'] = {'kind': 'pure_copied_records_not_executed_outcomes',
                                        'stored_missing_not_filled': True, 'unknown_not_zero': True}

    def test_15_caller_hash_flag_path_and_same_run_do_not_create_authority(self):
        with self.assertRaises(ValueError): c.report('unregistered')
        with self.assertRaises(TypeError): c.report(NAMES[0], verified=True)
        with self.assertRaises(TypeError): c.report(NAMES[0], receipt_sha256='0' * 64)
        with self.assertRaises(ValueError): c.compare(NAMES[0], NAMES[0])
        with self.assertRaises(ValueError): c.paths('../foreign')
        with self.assertRaises(ValueError): c.execute('not-admitted', object())
        self.assertFalse(c.paths('not-admitted')[0].exists())

    def test_16_concurrent_operator_entry_is_denied(self):
        with c.locked(writer=True):
            with self.assertRaisesRegex(ValueError, 'busy'): c.report(NAMES[0])

    def test_17_public_cli_json_and_bilingual_persistence(self):
        capture = io.StringIO()
        with redirect_stdout(capture): result = cli.main(['report', '--name', NAMES[0], '--language', 'json'])
        self.assertEqual(result, self.views[NAMES[0]]); self.assertEqual(json.loads(capture.getvalue()), result)
        _, folder = c.paths(NAMES[0])
        for language in ('en', 'zh'):
            self.assertEqual((folder / ('ANALYSIS_' + language.upper() + '.md')).read_text(), c.render(result, language))
        RESULTS['public_cli'] = {'json_equal': True, 'saved_bilingual_equal': True}

    def test_18_preservation_and_exact_declared_lifecycle_totals(self):
        self.assertEqual(c.audit.preservation(), self.before)
        counts = {name: len(list((c.paths(name)[0] / 'dispatches').iterdir())) for name in NAMES}
        self.assertEqual(counts, dict(zip(NAMES, (272, 272, 6, 0))))
        self.assertEqual(sum(counts.values()), 550)
        self.assertEqual(c.g._FIXTURES, {}); self.assertEqual(c.g.operator._ENROLLED, {})
        self.assertFalse(c.g.operator.PRODUCTION_ENABLED)
        self.assertEqual(c.g.operator.PRODUCTION_INTENTS, {})
        RESULTS['lifecycle_totals'] = {'four_new_lifecycles_only': True, 'inert_send_entries': counts,
                                      'total': 550, 'provider_calls': 0, 'real_claims': 0}
