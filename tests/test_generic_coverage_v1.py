"""One bounded generic integration suite; mechanical boundaries are not runs."""
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import threading
import unittest
from unittest.mock import patch

from tests import generic_coverage_fixtures_v1 as f

b = f.b
RESULTS = {}


class GenericCoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = f.Harness(); cls.h.__enter__(); cls.addClassCleanup(cls.h.__exit__, None, None, None)
        cls.reports = {}
        for name, count, faults in (
            ('full', 272, []), ('unknown', 272, [{'slot': 5, 'attempt': 0, 'fault': 'timeout'}]),
            ('interval', 4, [{'slot': 1, 'attempt': 0, 'fault': 'unclear'}])):
            cls.h.enroll(name, count)
            print('Fresh generic inert run: '+name, flush=True)
            cls.reports[name] = b.run_fixture(name, faults=faults)
            r = cls.reports[name]
            RESULTS[name] = {k: r[k] for k in ('terminal_reason', 'planned', 'complete', 'missing', 'overall', 'floors')}
            RESULTS[name].update(dispatches=r['archive']['dispatches'], states=r['archive']['original_request_states'],
                journal_tail=r['archive']['journal_tail'], registration_sha256=r['registration_sha256'],
                stored_scores_sha256=r['stored_scores_sha256'], canonical_scorecard_sha256=b.p.sha(r['canonical_scorecard']))

    def test_01_fresh_full_generic_end_to_end(self):
        r = self.reports['full']
        self.assertEqual((r['planned'], r['complete'], r['missing'], r['archive']['dispatches']), (68, 68, 0, 272))
        self.assertEqual(r['terminal_reason'], 'complete_intent')
        self.assertEqual(r['archive']['original_request_states'], {'accepted': 272})
        self.assertEqual(r['criterion_diagnostic']['coverage']['valid'], 446)
        self.assertEqual(len(r['canonical_scorecard']['case_cells']), 68)
        self.assertEqual(r['overall']['point_exact'], b.policy.m.exact(Fraction(50)))
        self.assertTrue(r['fixture_only']); self.assertFalse(r['measured_model_scores'])
        self.assertIsNone(r['current_budget']); self.assertTrue(r['historical_fixture_accounting']['not_current_project_budget'])

    def test_02_binding_before_both_stage_roles_and_stored_scores(self):
        r = self.reports['full']; record = b.load_registration('full')
        self.assertEqual(record['pre_admission_claims'], 0)
        trace = [x for x in f.OBSERVATIONS['dispatch_origins'] if x['run_id'] == 'full']
        self.assertEqual(len(trace), 272)
        for role in ('candidate', 'judge_first'): self.assertEqual(sum(x['kind'] == role for x in trace), 136)
        self.assertTrue(all(x['policy_binding_sha256'] == r['binding_sha256'] for x in trace))
        self.assertEqual(len(r['stage_results']), 272)
        self.assertTrue(all(x['origin']['policy_binding_sha256'] == r['binding_sha256'] for x in r['stage_results']))
        self.assertEqual(b.report('full')['canonical_scorecard'], r['canonical_scorecard'])

    def test_03_actual_unknown_stops_tail_and_never_resends(self):
        r = self.reports['unknown']
        self.assertEqual(r['archive']['dispatches'], 6)
        self.assertEqual(r['archive']['original_request_states'], {'accepted': 5, 'unknown': 1})
        self.assertEqual((r['complete'], r['missing']), (1, 67)); self.assertIsNone(r['overall'])
        self.assertEqual(sum(not x['attempts'] for x in r['stage_results']), 266)
        before = len(f.OBSERVATIONS['dispatch_origins'])
        with self.assertRaises(ValueError): b.run_fixture('unknown')
        with self.assertRaises(ValueError): b.run_fixture('full')
        self.assertEqual(before, len(f.OBSERVATIONS['dispatch_origins']))
        self.assertTrue(any(x['journal_state'] == 'dependency_blocked' for x in r['stage_results']))

    def test_04_actual_interval_uses_unchanged_scorer(self):
        r = self.reports['interval']; self.assertEqual((r['complete'], r['missing']), (1, 67))
        score = next(x['score'] for x in r['units'] if x['complete'])
        self.assertIsNone(score['point_score']); self.assertLess(*score['criterion_score_interval'])
        self.assertIsNone(r['overall']); self.assertEqual(r['archive']['dispatches'], 4)
        self.assertEqual(sum(g['interval_only'] for c in r['categories'].values() for g in c['languages'].values()), 1)

    def test_05_six_mechanical_floor_boundaries_not_controller(self):
        original = self.reports['full']['units']; cfg = self.reports['full']['binding']['config']; rows = []
        for category, planned in (('triage', 7), ('medication_safety', 13), ('clinical_reasoning', 14)):
            for language in b.policy.m.LANGUAGES:
                units = deepcopy(original); group = [x for x in units if (x['category'], x['language']) == (category, language)]
                floor = (9*planned+9)//10
                for row in group[:planned-floor]: row.update(complete=False, score=None, reasons=['mechanical_unknown'])
                self.assertTrue(b.policy.aggregate(units, cfg)['overall_eligible'])
                group[planned-floor].update(complete=False, score=None, reasons=['mechanical_unknown'])
                result = b.policy.aggregate(units, cfg)
                self.assertFalse(result['overall_eligible']); self.assertIsNone(result['overall'])
                self.assertEqual(result['categories'][category]['languages'][language]['planned'], planned)
                rows.append({'category': category, 'language': language, 'planned': planned, 'floor': floor})
        RESULTS['mechanical_boundaries_not_controller_runs'] = rows

    def test_06_mechanical_asymmetric_common_subset(self):
        left = deepcopy(self.reports['full']['units']); right = deepcopy(left); cfg = self.reports['full']['binding']['config']
        indices = [i for i, x in enumerate(left) if (x['category'], x['language']) == ('medication_safety', 'en')]
        for units, i in ((left, indices[0]), (right, indices[1])):
            units[i].update(complete=False, score=None, reasons=['mechanical_missing'])
            self.assertTrue(b.policy.aggregate(units, cfg)['overall_eligible'])
        result = b.common_subset(left, right, cfg)
        self.assertEqual((result['planned'], result['common_complete']), (68, 66))
        self.assertFalse(result['comparison_eligible']); self.assertIsNone(result['overall_difference'])
        group = result['left']['categories']['medication_safety']['languages']['en']
        self.assertEqual((group['planned'], group['minimum'], group['complete']), (13, 12, 11))
        RESULTS['mechanical_common_subset_not_controller'] = {'common': 66, 'planned': 68, 'eligible': False, 'group': group}
        # Genuine authenticated comparison uses original plans, not boundary data.
        result = b.compare_fixtures('full', 'unknown')
        self.assertEqual(result['common_complete'], 1); self.assertFalse(result['comparison_eligible'])

    def test_07_mechanical_interval_safety_language_category_arithmetic(self):
        units = deepcopy(self.reports['full']['units']); cfg = self.reports['full']['binding']['config']
        for u in units:
            n = (100 if u['language'] == 'en' else 0) if u['category'] == 'medication_safety' else 20
            u['score'].update(point_score=n, criterion_score_interval=[n, n])
        result = b.policy.aggregate(units, cfg)
        self.assertEqual(result['overall']['point_exact'], b.policy.m.exact(Fraction(30)))
        units[0]['score'].update(point_score=None, criterion_score_interval=[0, 100], hard_fail=True,
                                 independent_dimension_review=['safety'])
        result = b.policy.aggregate(units, cfg)
        self.assertEqual(result['complete'], 68); self.assertIsNone(result['overall']['point_exact'])
        self.assertEqual(sum(g['interval_only'] for c in result['categories'].values() for g in c['languages'].values()), 1)
        self.assertEqual(sum(g['hard_fail_count'] for c in result['categories'].values() for g in c['languages'].values()), 1)
        RESULTS['mechanical_interval_preserved_not_controller'] = result['overall']

    def test_08_policy_source_settings_tamper_before_claim(self):
        entry = self.h.enroll('tamper', 1)
        for label, mutate in (
            ('policy', lambda r: r['policy_binding'].update(policy_sha256='0'*64)),
            ('plan', lambda r: r['policy_binding']['original_plan'].pop()),
            ('settings', lambda r: r['manifest']['config']['adapter'].update(timeout_seconds=120))):
            old = f.altered_pin(entry, 'registration', mutate, label)
            try:
                with self.assertRaises(ValueError): b.run_fixture('tamper')
            finally: entry['registration'] = old
        with patch.object(b, 'sources', return_value={'wrong': '0'*64}):
            with self.assertRaises(ValueError): b.run_fixture('tamper')
        saved = b.operator.atomic.AdmissionWriter(entry['runtime'].store, self.h.reader, lambda: self.h.now).recover()
        self.assertEqual(saved['claims'], 0); self.assertFalse(entry['runtime'].path.exists())

    def test_09_result_origin_score_and_archive_tamper_rejected(self):
        entry = self.h.entries['interval']; closed = b.read_pin(entry['closure'], Path(entry['root']))
        for label, transform in (
            ('origin', lambda x: x['stage_results'][0]['origin'].update(run_id='old-run')),
            ('score', lambda x: x['records'][0].update(score=None))):
            material = b.read_pin(closed['stored_scores'], Path(entry['root'])); transform(material)
            path = Path(entry['root'])/('negative-result-'+label+'.json'); b.write_new(path, material)
            changed = deepcopy(closed); changed['stored_scores'] = b.pin(path)
            path = Path(entry['root'])/('negative-close-'+label+'.json'); b.write_new(path, changed)
            old = entry['closure']; entry['closure'] = b.pin(path)
            try:
                with self.assertRaises(ValueError): b.report('interval')
            finally: entry['closure'] = old
        old = f.altered_pin(entry, 'closure', lambda x: x['archive']['artifact_sha256'].update(**{'execution.sqlite': '0'*64}), 'archive')
        try:
            with self.assertRaises(ValueError): b.report('interval')
        finally: entry['closure'] = old

    def test_10_concurrency_interruption_no_reopen(self):
        entry = self.h.enroll('failure', 1); entry['lock'].acquire(); denied = []
        def contender():
            try: b.run_fixture('failure')
            except ValueError: denied.append(True)
        t = threading.Thread(target=contender); t.start(); t.join(5); entry['lock'].release()
        self.assertFalse(t.is_alive()); self.assertEqual(denied, [True]); self.assertFalse(entry['entered'])
        def fault(phase, db):
            if phase == 'after_execution_claim': raise RuntimeError('inert interruption after atomic claim')
        with self.assertRaises(RuntimeError): b.run_fixture('failure', fault=fault)
        saved = b.operator.atomic.AdmissionWriter(entry['runtime'].store, self.h.reader, lambda: self.h.now).recover()
        self.assertEqual(saved['claims'], 1); self.assertEqual(saved['retained_fixture_reserve_usd'], '8.000000')
        with self.assertRaises(ValueError): b.run_fixture('failure')
        with self.assertRaises(ValueError): b.report('failure')
        self.assertFalse(entry['runtime'].path.exists())

    def test_11_real_model_compatibility_strict_and_profile_only(self):
        bundle = b.p.panel(); protocols = {}; settings = {}
        base = self.reports['full']['binding']['protocol']
        for model in (b.saved.MODEL, 'MiniMax-M3.1-Flash'):
            settings[model] = b.saved.expected_candidate_settings(bundle, model)
            protocols[model] = {**base, 'candidate_model': model, 'candidate_settings_sha256': b.p.sha(settings[model])}
        a, z = b.saved.MODEL, 'MiniMax-M3.1-Flash'
        result = b.adopted_model_conditions(protocols[a], protocols[z], settings[a], settings[z], bundle)
        self.assertNotEqual(protocols[a]['candidate_settings_sha256'], protocols[z]['candidate_settings_sha256'])
        self.assertTrue(result['model_specific_candidate_settings_compatible'])
        for change in ('settings', 'judge', 'unknown'):
            other = deepcopy(protocols[z]); other_settings = deepcopy(settings[z])
            if change == 'settings': other_settings['generation']['stream'] = True; other['candidate_settings_sha256'] = b.p.sha(other_settings)
            elif change == 'judge': other['judge_settings_sha256'] = '0'*64
            else: other['candidate_model'] = 'unknown-provider'
            with self.assertRaises(ValueError): b.adopted_model_conditions(protocols[a], other, settings[a], other_settings, bundle)
        RESULTS['adopted_model_profiles_only_not_controller_execution'] = result

    def test_12_default_live_lookup_and_old_archive_denied_before_io(self):
        with patch.object(b, 'sources', side_effect=AssertionError('No source IO')):
            for fn in (b.report, b.run_fixture):
                with self.assertRaises(PermissionError): fn('closed-historical-run')
            with self.assertRaises(PermissionError): b.operator.run_authorized('untrusted', 'new-id')
        self.assertFalse(b.PRODUCTION_ENABLED); self.assertFalse(b.operator.PRODUCTION_ENABLED)
        self.assertEqual(dict(b.operator.PRODUCTION_INTENTS), {})
        self.assertEqual(f.OBSERVATIONS['real_network_or_credentials'], 0)
