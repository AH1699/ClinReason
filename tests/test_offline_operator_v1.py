"""Finite CLI acceptance on real inert controller journals, not model scores."""
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from benchmark.partner_beta import offline_operator_v1 as o
from scripts import offline_operator_v1 as cli

RESULTS = {}
NAMES = {s: 'acceptance-v1-'+s for s in o.SCENARIOS}


class OfflineOperatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = o.preservation(); cls.outputs = {}; cls.reports = {}
        for scenario, name in NAMES.items():
            print('Executing CLI inert scenario: '+scenario, flush=True)
            output = io.StringIO()
            with redirect_stdout(output): result = cli.main(['run', '--name', name, '--scenario', scenario])
            assert json.loads(output.getvalue()) == result
            cls.outputs[scenario] = result
            cls.reports[scenario] = o.report(name, result['receipt_sha256'])
            RESULTS[scenario] = result

    def test_01_full_cli_controller_and_persisted_report(self):
        r = self.reports['complete']; folder = o.directory(NAMES['complete'])
        self.assertEqual((r['dispatches'], r['planned_requests']), (272, 272))
        self.assertEqual(r['request_states'], {'accepted': 272})
        self.assertEqual((r['aggregation']['complete'], r['aggregation']['planned'], r['aggregation']['missing']), (68, 68, 0))
        self.assertEqual(r['aggregation']['overall']['point_exact'], o.g.policy.m.exact(Fraction(50)))
        self.assertTrue(r['fixture_only']); self.assertFalse(r['measured_model_scores'])
        self.assertEqual(r['terminal_reason'], 'complete_intent')
        self.assertEqual(len(r['canonical_scorecard']['case_cells']), 68)
        self.assertEqual(r['criterion_diagnostic']['coverage']['valid'], 446)
        self.assertTrue(all((folder/f).is_file() for f in o.ARTIFACTS))
        # The closed private context has expired; no persistent runtime binding.
        self.assertNotIn(r['run_id'], o.g._FIXTURES)
        with self.assertRaises(PermissionError): o.g.report(r['run_id'])

    def test_02_readonly_replay_and_relocation_preserve_exact_original_material(self):
        folder = o.directory(NAMES['complete'])
        old = o.p.read(folder/'closure.json'); original = o.p.read(folder/'stored-scores.json')
        self.assertFalse(Path(old['archive']['directory']).exists())
        self.assertEqual(o.p.digest(folder/'stored-scores.json'), old['stored_scores']['sha256'])
        self.assertEqual(original['canonical_scorecard'], self.reports['complete']['canonical_scorecard'])
        self.assertEqual(original['archive_reference_sha256'], o.p.sha(old['archive']))
        self.assertEqual(o._files(folder/'archive', old['archive']['artifact_sha256']), old['archive']['artifact_sha256'])
        readout = o.report(NAMES['complete'], self.outputs['complete']['receipt_sha256'])
        self.assertEqual(readout, o.p.read(folder/'analysis.json'))
        self.assertFalse(readout['runtime_reenrolled']); self.assertFalse(readout['resume_supported'])

    def test_03_unknown_stops_original_order_and_keeps_unclaimed_tail(self):
        r = self.reports['unknown']; a = r['aggregation']
        self.assertEqual(r['dispatches'], 6)
        self.assertEqual(r['request_states'], {'accepted': 5, 'unknown': 1})
        self.assertEqual((a['complete'], a['missing']), (1, 67)); self.assertIsNone(a['overall'])
        self.assertEqual(sum(not x['attempts'] for x in r['request_outcomes']), 266)
        self.assertEqual(sum(x['journal_state'] == 'unknown' for x in r['request_outcomes']), 1)
        self.assertTrue(any(x['journal_state'] == 'dependency_blocked' for x in r['request_outcomes']))
        self.assertTrue(any('unknown' in reason for reason in r['missing_reasons']))
        before = o._files(o.directory(NAMES['unknown']), o.ARTIFACTS)
        with self.assertRaises(ValueError): o.run(NAMES['unknown'], 'unknown')
        self.assertEqual(before, o._files(o.directory(NAMES['unknown']), o.ARTIFACTS))

    def test_04_interval_keeps_bounds_and_missing_is_not_zero(self):
        r = self.reports['interval']; a = r['aggregation']
        self.assertEqual(r['dispatches'], 4)
        self.assertEqual((a['complete'], a['missing']), (1, 67)); self.assertIsNone(a['overall'])
        unit = next(u for u in a['units'] if u['complete'])
        self.assertIsNone(unit['score']['point_score']); self.assertLess(*unit['score']['criterion_score_interval'])
        self.assertEqual(sum(x['interval_only'] for cat in a['categories'].values() for x in cat['languages'].values()), 1)
        self.assertTrue(all(u['score'] is None and u['reasons'] for u in a['units'] if not u['complete']))
        self.assertIn(str(unit['score']['criterion_score_interval']), o.render(r))

    def test_05_exact_original_topic_language_floors(self):
        a = self.reports['complete']['aggregation']
        for cat, count, floor in (('triage', 7, 7), ('medication_safety', 13, 12), ('clinical_reasoning', 14, 13)):
            for lang in ('en', 'zh-Hans'):
                group = a['categories'][cat]['languages'][lang]
                self.assertEqual((group['planned'], group['minimum'], group['complete']), (count, floor, count))
                self.assertEqual(floor, (9*count+9)//10)
        for r in self.reports.values():
            self.assertEqual(r['policy_sha256'], o.g.policy.POLICY_SHA256)
            self.assertEqual(r['aggregation']['planned'], 68)
            self.assertTrue(r['aggregation']['missing_is_not_zero'])
            self.assertIsNone(r['aggregation']['global_percentage_gate'])
        # Pure reporting boundary only; not another executed near-full run.
        r = self.reports['complete']; units = deepcopy(a['units'])
        group = [u for u in units if (u['category'], u['language']) == ('medication_safety', 'en')]
        for u in group[:2]: u.update(complete=False, score=None, reasons=['mechanical_missing'])
        cfg = o.p.read(o.directory(NAMES['complete'])/'registration.json')['policy_binding']['config']
        result = o.g.policy.aggregate(units, cfg)
        self.assertEqual(result['planned'], 68); self.assertIsNone(result['overall'])
        self.assertEqual(result['categories']['medication_safety']['languages']['en']['complete'], 11)

    def test_06_analysis_keeps_missing_reasons_safety_and_stage_evidence(self):
        for scenario, r in self.reports.items():
            self.assertEqual(len(r['request_outcomes']), 272)
            self.assertEqual(len(r['stage_safety']), 136)
            self.assertEqual(len(r['aggregation']['units']), 68)
            for row in r['request_outcomes']:
                self.assertIn('state_evidence', row); self.assertIn('provenance', row)
            self.assertFalse(r['clinical_validation']); self.assertFalse(r['historical_scores_changed'])
            self.assertIsNone(r['formal_quality_dimension_scores'])
            self.assertIsNone(r['aggregation']['ranking'])
        self.assertEqual(self.reports['complete']['missing_reasons'], {})
        self.assertGreater(sum(x['critical_errors'] is None for x in self.reports['unknown']['stage_safety']), 0)

    def test_07_actual_cli_status_and_bilingual_analysis(self):
        name = NAMES['unknown']; sha = self.outputs['unknown']['receipt_sha256']
        for command, language in (('status', None), ('report', 'en'), ('report', 'zh'), ('report', 'json')):
            args = [command, '--name', name, '--receipt-sha256', sha]
            if language: args += ['--language', language]
            output = io.StringIO()
            with redirect_stdout(output): cli.main(args)
            text = output.getvalue()
            if command == 'status':
                parsed = json.loads(text); self.assertEqual(parsed['complete'], 1); self.assertFalse(parsed['saved_state_proves_liveness'])
            elif language == 'json': self.assertEqual(json.loads(text), self.reports['unknown'])
            else:
                self.assertEqual(text, o.render(self.reports['unknown'], language))
                self.assertIn('39.923258', text); self.assertIn('10.076742', text)
                self.assertIn('67', text); self.assertIn('unknown', text)
                self.assertIn('不是模型实测成绩' if language == 'zh' else 'NOT measured model scores', text)

    def test_08_integrity_source_and_policy_tamper_rejected(self):
        name = NAMES['interval']; sha = self.outputs['interval']['receipt_sha256']; folder = o.directory(name)
        with self.assertRaises(ValueError): o.report(name, '0'*64)
        with self.assertRaises(ValueError): o.report(name, None)
        with patch.object(o, 'sources', return_value={'changed': '0'*64}):
            with self.assertRaises(ValueError): o.report(name, sha)
        files = o._files
        def altered(root, names):
            value = files(root, names)
            if 'analysis.json' in value: value['analysis.json'] = '0'*64
            return value
        with patch.object(o, '_files', side_effect=altered):
            with self.assertRaises(ValueError): o.report(name, sha)
        read = o.p.read
        for fault in ('plan', 'origin', 'scores'):
            def altered_read(file, fault=fault):
                value = read(file)
                if file == folder/'registration.json':
                    if fault == 'plan': value['policy_binding']['original_plan'].pop()
                    elif fault == 'origin': value['stage_origins'][next(iter(value['stage_origins']))]['run_id'] = 'other'
                if file == folder/'stored-scores.json' and fault == 'scores': value['records'][0]['score'] = None
                return value
            with self.subTest(fault=fault), patch.object(o.p, 'read', side_effect=altered_read):
                with self.assertRaises(ValueError): o.report(name, sha)

    def test_09_saved_report_never_enrolls_claims_or_runs(self):
        with patch.object(o.g, 'fixture_enrollment', side_effect=AssertionError('No enrollment')), \
             patch.object(o.g, 'run_fixture', side_effect=AssertionError('No execution')), \
             patch.object(o.g.operator.atomic.AdmissionWriter, '__init__', side_effect=AssertionError('No writer')):
            self.assertEqual(o.report(NAMES['interval'], self.outputs['interval']['receipt_sha256']), self.reports['interval'])
        with patch.object(o.g, 'sources', side_effect=AssertionError('No IO before denial')):
            with self.assertRaises(PermissionError): o.g.run_fixture('unenrolled-real-model')
            with self.assertRaises(PermissionError): o.g.operator.run_authorized('untrusted', 'never-enrolled')
        self.assertFalse(o.g.PRODUCTION_ENABLED); self.assertFalse(o.g.operator.PRODUCTION_ENABLED)

    def test_10_interrupted_private_claim_retained_without_final_report_or_restart(self):
        name = 'acceptance-v1-interrupted'; original = o.g.run_fixture
        def fault(phase, db):
            if phase == 'after_execution_claim': raise RuntimeError('Controlled inert post-claim interruption')
        def interrupted(run_id, **kwargs): return original(run_id, fault=fault, **kwargs)
        with patch.object(o.g, 'run_fixture', side_effect=interrupted):
            with self.assertRaises(RuntimeError): o.run(name, 'interval')
        folder = o.directory(name); marker = o.p.read(folder/'interrupted.json')
        self.assertEqual(marker['observed_inert_dispatch_entries'], 0)
        self.assertTrue((folder/'interrupted-admission.sqlite').is_file())
        self.assertFalse((folder/'receipt.json').exists())
        status = o.status(name)
        self.assertFalse(status['closed_verified']); self.assertEqual(status['process_state'], 'unknown')
        self.assertIsNone(status['scores']); self.assertTrue(status['interruption_marker_present'])
        with self.assertRaises(ValueError): o.run(name, 'interval')
        RESULTS['controlled_post_claim_interruption'] = {'status': status, 'marker': marker}

    def test_11_existing_name_path_escape_live_flags_and_unverified_status_denied(self):
        with patch.object(o.g, 'fixture_enrollment', side_effect=AssertionError('No fixture should be entered')):
            with self.assertRaises(ValueError): o.run(NAMES['complete'])
            for name in ('../escape', '/tmp/escape', 'with space', ''):
                with self.assertRaises(ValueError): o.run(name)
            with self.assertRaises(ValueError): o.run('never-entered', 'live')
        for name in ('not-created', NAMES['complete']):
            status = o.status(name)
            self.assertEqual(status['verification'], 'not_verified'); self.assertIsNone(status['scores'])
            self.assertFalse(status['closed_verified']); self.assertEqual(status['process_state'], 'unknown')
        with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(['run', '--name', 'never-entered', '--model', 'real-model'])

    def test_12_current_ledgers_holds_protected_history_and_private_cleanup(self):
        self.assertEqual(o.preservation(), self.before)
        self.assertEqual(len(self.before['files']), 1422); self.assertEqual(len(self.before['ledgers']), 24)
        self.assertEqual(self.before['original_candidate_tree'][0], 1659)
        self.assertEqual(o.g._FIXTURES, {}); self.assertEqual(o.g.operator._ENROLLED, {})
        self.assertEqual(o.g.operator._EXECUTING, {})
        for scenario, result in self.outputs.items():
            receipt = o.p.read(o.directory(NAMES[scenario])/'receipt.json')
            self.assertEqual(receipt['boundaries']['network_or_credentials'], 0)
            self.assertGreater(receipt['boundaries']['private_fixture_sql'], 0)
            self.assertGreater(receipt['boundaries']['readonly_archive_sql'], 0)
            self.assertEqual(receipt['current_project_budget']['estimated_reserved_total_usd'], '39.923258')
            self.assertEqual(receipt['current_project_budget']['remaining_usd'], '10.076742')
            self.assertTrue(receipt['current_project_budget']['original_five_dollar_reservation_retained'])
            self.assertFalse(receipt['holds_released']); self.assertEqual(receipt['new_calls'], 0)
            self.assertTrue(self.reports[scenario]['historical_fixture_accounting']['not_current_project_budget'])


if __name__ == '__main__': unittest.main()
