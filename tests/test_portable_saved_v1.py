"""Finite saved-input acceptance; copies are artifacts, never new executions."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

from benchmark.partner_beta import portable_saved_v1 as s
from scripts import portable_saved_v1 as cli
from scripts.verify_saved_extension_report_v2 import new_text

BASE = s.p.ROOT/'work/portable-saved-v1-inputs'
RESULTS = {}


class PortableSavedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s.p.require(not BASE.exists(), 'Keep previous portable-test evidence; no overwrite')
        BASE.mkdir(mode=0o700)
        cls.catalog = s.catalog(); cls.sources = cls.catalog['inputs']
        cls.fixture_sources = [x for x in cls.sources if x['kind'] == 'fixture_archive']
        cls.measured_source = next(x for x in cls.sources if x['kind'] == 'measured_readout')
        cls.inputs = {}; cls.reports = {}
        for source in cls.fixture_sources:
            run = source['run_id']; original = s.p.ROOT/source['original_input']
            copy = BASE/('relocated-'+run); shutil.copytree(original, copy)
            cls.inputs[run] = copy
            cls.reports[run] = s.report(copy, source['receipt_file_sha256'])
        copy = BASE/'renamed-measured.json'
        shutil.copyfile(s.p.ROOT/cls.measured_source['original_input'], copy)
        cls.measured_path = copy
        cls.measured = s.report(copy, cls.measured_source['receipt_file_sha256'], 'measured_readout')
        a, b = cls.fixture_sources[1:]
        cls.comparison = s.compare(cls.inputs[a['run_id']], cls.inputs[b['run_id']],
                                   a['receipt_file_sha256'], b['receipt_file_sha256'])
        RESULTS.update(fixture_reports={run:{'complete':v['report']['aggregation']['complete'],
            'planned':v['report']['aggregation']['planned'], 'missing':v['report']['aggregation']['missing'],
            'request_states':v['report']['request_states']} for run,v in cls.reports.items()},
            measured_common=cls.measured['report']['cumulative']['common_complete_conversations'],
            measured_planned=cls.measured['report']['cumulative']['planned_conversations'],
            measured_new_replay=cls.measured['immutable_journal_replay'],
            common_complete=cls.comparison['report']['common']['common_complete'],
            overall_difference=cls.comparison['report']['common']['overall_difference'])

    def test_01_catalogue_authority_not_new_self_hashes(self):
        self.assertEqual(len(self.fixture_sources), 3)
        self.assertFalse(self.catalog['new_authority_from_caller_hash'])
        self.assertTrue(self.catalog['requires_local_pinned_sources'])
        with self.assertRaises(ValueError): s.report(BASE/'not-read', 'a'*64)
        with self.assertRaises(ValueError): s.report(self.measured_path, self.measured_source['input_file_sha256'], 'measured_readout')
        with self.assertRaises(ValueError): s.report(self.measured_path, self.measured_source['receipt_file_sha256'], 'fixture_archive')

    def test_02_relocated_packages_equal_original_scores_and_provenance(self):
        for source in self.fixture_sources:
            run = source['run_id']; value = self.reports[run]
            self.assertEqual(value['report'], s.p.read(s.p.ROOT/source['original_input']/'analysis.json'))
            self.assertTrue(value['immutable_journal_replay']); self.assertTrue(value['fixture_only'])
            self.assertFalse(value['runtime_reenrolled'])
            self.assertNotEqual(value['input_location'], str(s.p.ROOT/source['original_input']))
            for original, h in source['artifact_sha256'].items():
                relative = Path(original).relative_to(source['original_input'])
                self.assertEqual(s.p.digest(self.inputs[run]/relative), h)
        self.assertEqual(s.c.g._FIXTURES, {})

    def test_03_unknown_missing_intervals_and_original_floors(self):
        reports = {x['report']['scenario']:x['report'] for x in self.reports.values()}
        self.assertEqual(reports['complete']['aggregation']['complete'], 68)
        self.assertEqual(reports['unknown']['request_states'], {'accepted':5,'unknown':1})
        for name in ('unknown','interval'):
            self.assertEqual(reports[name]['aggregation']['missing'], 67)
            self.assertIsNone(reports[name]['aggregation']['overall'])
        row = next(x for x in reports['interval']['aggregation']['units'] if x['complete'])
        self.assertEqual(row['score']['criterion_score_interval'], [45.0,55.0])
        self.assertIsNone(row['score']['point_score'])
        for topic,n,floor in (('triage',7,7),('medication_safety',13,12),('clinical_reasoning',14,13)):
            for lang in ('en','zh-Hans'):
                group = reports['complete']['aggregation']['categories'][topic]['languages'][lang]
                self.assertEqual((group['planned'],group['minimum']), (n,floor))

    def test_04_portable_common_comparison_unchanged_and_duplicate_run_denied(self):
        view = self.comparison['report']; self.assertEqual(view['common']['common_complete'], 1)
        self.assertEqual(view['common']['planned'], 68)
        self.assertIsNone(view['common']['overall_difference'])
        self.assertTrue(all(v is None for v in view['common']['category_differences'].values()))
        source = self.fixture_sources[0]
        with self.assertRaises(ValueError):
            s.compare(self.inputs[source['run_id']], s.p.ROOT/source['original_input'],
                      source['receipt_file_sha256'], source['receipt_file_sha256'])
        with self.assertRaises(ValueError):
            s.compare(self.measured_path, self.measured_path,
                      self.measured_source['receipt_file_sha256'], self.measured_source['receipt_file_sha256'])

    def test_05_measured_copy_is_sealed_reproduction_not_future_policy_replay(self):
        value = self.measured; raw = s.p.read(s.p.ROOT/s.MEASURED_READOUT)
        self.assertEqual(value['report'], raw); self.assertFalse(value['fixture_only'])
        self.assertFalse(value['immutable_journal_replay'])
        self.assertFalse(value['future_policy_applied_to_historical_measured'])
        self.assertFalse(raw['coverage_policy_adopted'])
        self.assertEqual((raw['cumulative']['common_complete_conversations'],raw['cumulative']['planned_conversations']), (17,18))
        self.assertEqual(raw['execution_counts']['rejected'],1)
        self.assertIsNone(raw['full_panel']['headline']['point'])
        self.assertFalse(raw['comparison_conditions']['candidate_settings_identical'])
        self.assertTrue(raw['comparison_conditions']['model_specific_candidate_settings_compatible'])

    def test_06_byte_hashes_not_canonical_hashes_or_caller_metadata(self):
        raw = s.p.read(self.measured_path); copy = BASE/'reserialized.json'
        new_text(copy, json.dumps(raw,ensure_ascii=False,sort_keys=True,separators=(',',':')))
        self.assertEqual(s.p.read(copy),raw)
        self.assertNotEqual(s.p.digest(copy),self.measured_source['input_file_sha256'])
        with self.assertRaises(ValueError): s.report(copy,self.measured_source['receipt_file_sha256'],'measured_readout')
        malformed=BASE/'malformed.json';new_text(malformed,'{')
        with self.assertRaises(ValueError): s.report(malformed,self.measured_source['receipt_file_sha256'],'measured_readout')

    def test_07_partial_extra_and_linked_packages_denied(self):
        source=self.fixture_sources[2]; original=self.inputs[source['run_id']]
        partial=BASE/'partial';partial.mkdir()
        shutil.copyfile(original/'receipt.json',partial/'receipt.json')
        with self.assertRaises(ValueError):s.report(partial,source['receipt_file_sha256'])
        extra=BASE/'extra';shutil.copytree(original,extra);new_text(extra/'archive/execution.sqlite-wal','uncommitted')
        with self.assertRaises(ValueError):s.report(extra,source['receipt_file_sha256'])
        link=BASE/'linked';link.symlink_to(original,target_is_directory=True)
        with self.assertRaises(ValueError):s.report(link,source['receipt_file_sha256'])
        one=BASE/'hardlink-original';new_text(one,'not-an-authority')
        linked=BASE/'hardlink-copy';os.link(one,linked)
        with self.assertRaises(ValueError):s.report(linked,self.measured_source['receipt_file_sha256'],'measured_readout')

    def test_08_tampered_source_authority_and_provenance_rejected(self):
        digest=s.p.digest
        def changed(path):
            return '0'*64 if str(path).endswith('benchmark/scoring_s36.py') else digest(path)
        with patch.object(s.p,'digest',side_effect=changed), self.assertRaises(ValueError):s.catalog()
        source=self.fixture_sources[2];folder=self.inputs[source['run_id']]
        original=s.c.saved._analysis
        def changed_replay(*a,**kw):
            value=original(*a,**kw);value['request_outcomes'][0]['provenance']['archive_directory']='untrusted'
            return value
        with patch.object(s.c.saved,'_analysis',side_effect=changed_replay), self.assertRaises(ValueError):
            s.report(folder,source['receipt_file_sha256'])

    def test_09_measured_identity_protocol_settings_and_closure_rejected(self):
        _,pins=s.authority()
        for mutate in (lambda v:v['protocol'].update(candidate_model='unapproved-partner'),
                       lambda v:v['protocol'].update(judge='changed-judge'),
                       lambda v:v.update(registration_sha256=v['terminal_sha256']),
                       lambda v:v.update(coverage_policy_adopted=True),
                       lambda v:v.update(fixture_only=True)):
            view=deepcopy(self.measured['report']);mutate(view)
            with self.assertRaises(ValueError):s._measured_contract(view,pins)
        read=s.p.read
        def open_terminal(path):
            value=read(path)
            if str(path).endswith('saved_extension_v1_terminal.json'):value['snapshot']['unit']['closed']=False
            return value
        with patch.object(s.p,'read',side_effect=open_terminal),self.assertRaises(ValueError):
            s._measured_contract(self.measured['report'],pins)
        saved=s.c.g.saved; bundle=s.p.panel(); view=self.measured['report']
        base=s.p.read(s.p.ROOT/'data/audit/analysis_report_v1_readout.json')['reports']['measured']['protocol']
        left=saved.expected_candidate_settings(bundle,base['candidate_model'])
        right=saved.expected_candidate_settings(bundle,view['protocol']['candidate_model']);right['wire']='forged-equality'
        with self.assertRaises(ValueError):saved.comparison_conditions(base,view['protocol'],left,right,bundle)

    def test_10_fixture_strict_settings_unchanged(self):
        records=[s.p.read(self.inputs[x['run_id']]/'registration.json') for x in self.fixture_sources[:2]]
        for key in ('candidate_settings_sha256','judge_settings_sha256','scorer_sha256'):
            changed=deepcopy(records[1]);changed['policy_binding']['protocol'][key]='0'*64
            with self.assertRaises(ValueError):s.c._compatible(records[0],changed)
        changed=deepcopy(records[1]);changed['manifest']['config']['adapter']['model']='real-model'
        with self.assertRaises(ValueError):s.c._compatible(records[0],changed)

    def test_11_json_and_native_bilingual_outputs_preserve_originals(self):
        for value in [*self.reports.values(),self.measured,self.comparison]:
            restored=json.loads(json.dumps(value));self.assertEqual(restored,value)
            for language in ('en','zh'):
                text=s.render(restored,language)
                self.assertIn('$39.923258',text);self.assertIn('$10.076742',text)
                self.assertTrue(text.startswith('# '))
            altered=deepcopy(value);altered['fixture_only']=not altered['fixture_only']
            with self.assertRaises(ValueError):s.render(altered)

    def test_12_actual_measured_json_cli_and_fixture_display_routes(self):
        stream=io.StringIO()
        with redirect_stdout(stream):
            value=cli.main(['report','--input',str(self.measured_path),'--receipt-sha256',
                self.measured_source['receipt_file_sha256'],'--kind','measured_readout','--language','json'])
        self.assertEqual(json.loads(stream.getvalue()),self.measured);self.assertEqual(value,self.measured)
        # Formatter dispatch only; positive public package/compare loads already
        # occurred in setup. These mocks cannot create/approve saved evidence.
        for language in ('en','zh'):
            with patch.object(s,'compare',return_value=self.comparison),redirect_stdout(io.StringIO()) as output:
                cli.main(['compare','--left','display-only','--right','display-only',
                    '--left-receipt-sha256','display-only','--right-receipt-sha256','display-only','--language',language])
            self.assertIn(s.render(self.comparison,language),output.getvalue())
