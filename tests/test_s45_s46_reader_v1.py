"""Two actual saved banks through the maintained reader; no runner replay."""
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
import hashlib
import json
import unittest
from unittest.mock import patch

from scripts import source_coverage_reconciliation_v1 as history

ROOT = history.ROOT
READOUT = {}
CALLBACK_COUNTS = {}


class IndependentReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = ExitStack()
        cls.callbacks = {}
        for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                       'sqlite3.connect', 'benchmark.local_settings.read_setting',
                       'benchmark.providers.http_json.post_json',
                       'benchmark.partner_beta.canonical_contract_v2.current_snapshot',
                       'benchmark.partner_beta.saved_extension_v1.secure_credential',
                       'benchmark.partner_beta.saved_judge_v2.secure_credential'):
            cls.callbacks[target] = cls.stack.enter_context(patch(target, side_effect=AssertionError('Forbidden callback')))
        cls.callbacks['Reader.collect'] = cls.stack.enter_context(patch.object(
            history.Reader,'collect',side_effect=AssertionError('No broad or consumed extraction')))
        for module in ('scripts.independent_eval_s45','scripts.independent_eval_s46','scripts.judge_observation_s47'):
            for method in ('audit','replay') if module != 'scripts.judge_observation_s47' else ('audit','source'):
                target = module+'.'+method
                cls.callbacks[target] = cls.stack.enter_context(patch(target,side_effect=AssertionError('No original runner execution')))
        cls.plan = json.loads((ROOT/'data/audit/s45_s46_reader_v1_plan.json').read_bytes())
        cls.pins = dict(cls.plan['protected_sha256'])
        inherited = json.loads((ROOT/cls.plan['inherited_protection_plan']).read_bytes())
        cls.pins.update(inherited['protected_sha256'])
        cls.check_preserved()
        cls.budgets = json.loads((ROOT/'data/audit/source_coverage_reconciliation_v1_plan.json').read_bytes())['budgets']

    @classmethod
    def check_preserved(cls):
        assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in cls.pins.items()), 'Protected bytes changed'
        assert hashlib.sha256((ROOT/cls.plan['prior_archive_path']).read_bytes()).hexdigest()==cls.plan['prior_source_sha256']

    @classmethod
    def tearDownClass(cls):
        try:
            CALLBACK_COUNTS.update({n:m.call_count for n,m in cls.callbacks.items()})
            assert not any(CALLBACK_COUNTS.values())
            cls.check_preserved()
        finally:
            cls.stack.close()

    def reader(self):
        return history.Reader({'budgets':deepcopy(self.budgets)})

    def inputs(self, source):
        spec = history.INDEPENDENT_SOURCES[source]
        root = ROOT/source
        files = {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
        authorities = {spec[k]:(ROOT/spec[k]).read_bytes() for k in
                       ('freeze','writer','anchor_freeze','anchor_plan','anchor_writer')}
        return files,authorities

    def test_01_actual_maintained_reader_two_sources(self):
        r = self.reader()
        for source in history.INDEPENDENT_SOURCES:
            state, _ = r.run_directory(str(Path(source).parent), source)
            self.assertEqual(state,'unrepresented_real_request_source')
        self.assertEqual(r.gaps,[])
        self.assertEqual(len(r.records),68)
        requests = [v for v in r.records if v['qualifies_as_request']]
        skips = [v for v in r.records if not v['qualifies_as_request']]
        self.assertEqual(len(requests),23); self.assertEqual(len(skips),45)
        self.assertEqual(sum(v['original_state']=='accepted' for v in requests),21)
        self.assertEqual(sum(v['original_state']=='rejected' for v in requests),2)
        self.assertEqual(len(r.independent_source_bindings),2)
        self.assertEqual([v['files'] for v in r.independent_source_bindings],[67,193])
        self.assertEqual([v['original_attempt_records'] for v in r.independent_source_bindings],[7,16])
        self.assertEqual([v['inherited_attempts_not_counted_again'] for v in r.independent_source_bindings],[0,7])
        self.assertTrue(all(not v['eligible'] and not v['runtime_adopted'] and
                            not v['project_history_complete'] and v['account_id'] is None for v in r.records))
        READOUT.update(version='s45-s46-reader-v1-scoped-result', source_bindings=r.independent_source_bindings,
                       records=r.records, request_records=23,accepted_metadata=21,rejected_metadata=2,
                       source_local_skips=45,new_calls=0,new_cost_usd='0.000000',
                       source_format_gaps=[],global_history_complete=False,runtime_adopted=False,
                       raw_responses_decoded=False,source_contexts_reconstructed=False,
                       historical_scores_changed=False,old_register_rewritten=False)

    def test_02_existing_tree_and_frozen_authority_are_required(self):
        for source in history.INDEPENDENT_SOURCES:
            files,authorities = self.inputs(source)
            for bad in ({**files,'extra.json':b'{}'}, {k:v for k,v in files.items() if k!='report.json'},
                        {**files,'manifest.json':files['manifest.json']+b' '}):
                with self.assertRaises(ValueError): history.independent_records(source,bad,authorities)
            for name in authorities:
                bad = {**authorities,name:authorities[name]+b' '}
                # The original freeze is a canonical-content link. Whitespace
                # alone is allowed there; altered content is not.
                if name == history.INDEPENDENT_SOURCES[source]['freeze']:
                    obj = json.loads(authorities[name]); obj['version']='wrong'
                    bad[name] = json.dumps(obj).encode()
                with self.assertRaises(ValueError): history.independent_records(source,files,bad)

    def test_03_original_uncertainty_and_source_local_skips_stay_distinct(self):
        records=[]
        for source in history.INDEPENDENT_SOURCES:
            files,authorities=self.inputs(source)
            mapped,_=history.independent_records(source,files,authorities); records+=mapped
        unknown=[v for v in records if v.get('original_unit_unknown_charge')]
        self.assertEqual(len(unknown),1)
        self.assertEqual(unknown[0]['identity']['sequence'],7)
        self.assertEqual(unknown[0]['original_state'],'rejected')
        self.assertEqual(unknown[0]['original_category'],'usage_accounting')
        self.assertFalse(unknown[0]['real_send_eligible'])
        self.assertTrue(all(v['global_unsent_proven'] is False and v['fingerprints']==[] and
                            v['source_local_skip_reason']=='model_lane_closed'
                            for v in records if not v['qualifies_as_request']))
        for v in records:
            if v['qualifies_as_request']:
                self.assertEqual(len(v['fingerprints']),3)
                self.assertNotEqual(v['fingerprints'][0]['sha256'],v['fingerprints'][1]['sha256'])
                self.assertEqual(v['fingerprints'][2]['kind'],'declared_context_sha256_not_reconstructed')

    def test_04_bad_source_cannot_append_partial_exclusions(self):
        r=self.reader(); source=next(iter(history.INDEPENDENT_SOURCES))
        r.records.append({'prior':'retained'})
        with patch.object(history,'independent_records',side_effect=ValueError('Exact anchor mismatch')):
            state,_=r.run_directory(str(Path(source).parent),source)
        self.assertEqual(state,'unresolved'); self.assertEqual(r.records,[{'prior':'retained'}])
        self.assertIn('Exact anchor mismatch',r.gaps[-1]['reason'])

    def test_05_finite_read_budget_fails_closed(self):
        r=self.reader(); r.cap['new_metadata_files_read']=r.counts['new_metadata_files_read']
        source=next(iter(history.INDEPENDENT_SOURCES))
        state,_=r.run_directory(str(Path(source).parent),source)
        self.assertEqual(state,'unresolved'); self.assertEqual(r.records,[])
        self.assertTrue(any('budget' in g['reason'] for g in r.gaps))

    def test_06_saved_scores_and_missingness_unchanged(self):
        from scripts.beta_status_v1 import status
        v=status()['domains']['saved_measured']
        self.assertIsNone(v['overall']['gemini']['point'])
        self.assertIsNone(v['categories']['triage']['gemini']['point'])
        self.assertEqual(v['unavailable_update']['criterion_positions'],3)
        self.assertFalse(v['eligible_ranking'])
        self.check_preserved()


if __name__=='__main__': unittest.main()
