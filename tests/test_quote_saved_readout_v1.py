"""Read the already-sealed six archives; never create a new execution/study."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import quote_saved_readout_v1 as r


class QuoteSavedReadoutTests(unittest.TestCase):
    def test_fresh_process_has_no_runtime_binding_or_network(self):
        # A fresh interpreter, not the producer's patched context. Fail on even
        # importing the runtime, credentials/sender, binding or archive runner.
        code="""
import importlib.abc, sys, socket
class NoRuntime(importlib.abc.MetaPathFinder):
 def find_spec(self, fullname, path=None, target=None):
  if fullname.startswith('benchmark.partner_beta.') and any(x in fullname for x in ('shared_', 'owned_', 'isolated_', 'semantic_unit_v1')):
   raise AssertionError('Runtime dependency: '+fullname)
sys.meta_path.insert(0,NoRuntime())
def no_network(*a,**k): raise AssertionError('Network forbidden')
socket.socket=no_network
from benchmark.partner_beta import quote_saved_readout_v1 as r
for scenario in r.SCENARIOS:
 v=r.build(scenario)
 assert not v['runtime_restored'] and not v['provider_execution_established']
print('six_saved_archives_without_runner')
"""
        done=subprocess.run([sys.executable,'-B','-c',code],cwd=str(r.ROOT),capture_output=True,text=True,timeout=30)
        self.assertEqual(done.returncode,0,done.stderr)
        self.assertEqual(done.stdout.strip(),'six_saved_archives_without_runner')

    def test_only_durable_read_only_sql_no_original_temp_dependency(self):
        original=r.checked; connect=sqlite3.connect; seen=[]
        def durable(path,digest):
            self.assertTrue(Path(path).is_relative_to(r.ROOT),'Original temporary root dependency')
            return original(path,digest)
        def read_only(database,*args,**kwargs):
            self.assertTrue(kwargs.get('uri'))
            self.assertTrue(str(database).endswith('?mode=ro&immutable=1'))
            self.assertTrue(str(database).startswith(r.COPY_ROOT.as_uri()+'/'))
            seen.append(str(database));return connect(database,*args,**kwargs)
        with patch.object(r,'checked',side_effect=durable),patch('socket.socket',side_effect=AssertionError('No network')), \
             patch('sqlite3.connect',side_effect=read_only):
            for scenario in r.SCENARIOS:r.build(scenario)
        self.assertEqual(len(seen),6)

    def test_unclear_and_unreviewed_observations_not_promoted(self):
        value=r.build('unclear');comparison=value['observation']['comparison']
        self.assertEqual(comparison['review_coverage'],{'planned':2,'accepted_records':2,'reviews_present':2,
                                                      'determinate_ordinal':0,'unresolved_or_missing':2})
        features={f['feature']:f for f in comparison['features']}
        self.assertEqual(len(features),8)
        self.assertTrue(all(f['observations']['review_google']['state']=='not_reviewed' for f in features.values()))
        renal=features['renal_monitoring']['observations']['review_minimax']
        self.assertEqual(renal['state'],'unclear');self.assertEqual(renal['possible_states'],['supported','not_observed'])
        self.assertEqual(features['renal_monitoring']['comparison'],'unresolved')
        self.assertEqual(renal['evidence'][0]['stance'],'unclear')
        for key in ('overall_score','category_scores','ranking'):self.assertIsNone(value[key])
        self.assertFalse(value['adopted']);self.assertFalse(value['semantic_accuracy_established'])

    def test_rejected_unknown_usage_delivery_and_unsent_are_distinct(self):
        expected={'rejected':('rejected','attributable_inert_fixture_not_invoice',True),
                  'usage-unknown':('rejected','unknown_usage',True),
                  'timeout':('unknown','unknown_delivery',True),
                  'inject_header':('unknown','unknown_delivery',False),
                  'wrong_route':('unknown','unknown_delivery',False)}
        for scenario,(state,usage,wire) in expected.items():
            with self.subTest(scenario=scenario):
                value=r.build(scenario);rows=value['observation']['records'];row=rows['review_google']
                self.assertEqual((row['record_state'],row['usage_state'],row['wire_entered']),(state,usage,wire))
                self.assertEqual(rows['review_minimax']['record_state'],'not_dispatched')
                self.assertIsNone(rows['review_minimax']['raw_outcome'])
                self.assertIsNone(rows['review_minimax']['saved_exposure_ticks'])
                self.assertEqual(value['coverage'],{'planned_requests':3,'planned_reviews':2,'records_present':2,
                                                   'not_dispatched':1,'missing_is_zero':False,'denominator_shrunk':False})
                self.assertEqual(value['observation']['comparison']['review_coverage']['unresolved_or_missing'],2)
                if usage.startswith('unknown'):self.assertIsNone(row['reported_usage'])
                else:self.assertIsNotNone(row['reported_usage'])
                if state=='unknown':
                    self.assertIsNone(row['decode']);self.assertIsNone(row['raw_outcome'])
                    self.assertGreater(row['saved_exposure_ticks'],0)

    def test_raw_bytes_context_and_compiled_reviews_preserved(self):
        for scenario in r.SCENARIOS:
            proof,reg,rows,observations=r.authenticate(scenario);value=r.build(scenario)
            for row in rows:
                role=reg['plan']['manifest']['rows'][row['slot']]['kind']
                detail=value['observation']['records'][role]
                self.assertEqual(detail['raw_outcome'],row['outcome']);self.assertEqual(detail['request_context'],row['context'])
                self.assertEqual(detail['wire'],observations[row['id']]['wire'])
                self.assertEqual(detail['capture'],observations[row['id']]['capture'])
                if row['slot'] and row['state']=='accepted':
                    review=value['observation']['comparison']['reviews'][role]
                    self.assertEqual(review['source_item']['review'],row['value']['review'])
                    self.assertEqual(review['evaluation'],row['value']['component_result'])
            self.assertTrue(value['fixture_only']);self.assertFalse(value['provider_execution_established'])

    def test_copy_tamper_cannot_be_self_certified(self):
        for name in ('registration.json','origin-registration.json','manifest.json','execution.sqlite',
                     'exchange-events.jsonl','closure.json','closed.json'):
            with self.subTest(file=name),tempfile.TemporaryDirectory(prefix='clinreason-readout-tamper-') as tmp:
                root=Path(tmp).resolve();folder=root/'unclear';shutil.copytree(r.COPY_ROOT/'unclear',folder)
                target=folder/name;target.write_bytes(target.read_bytes()+b'\n')
                # A rewritten local closure is not an independent trust root.
                if name not in ('closure.json','closed.json'):
                    closed=json.loads((folder/'closed.json').read_text())
                    if name in closed['artifact_sha256']:closed['artifact_sha256'][name]=r.sha(target.read_bytes())
                    (folder/'closed.json').write_bytes(r.codec.encoded(closed))
                with patch.object(r,'COPY_ROOT',root),patch.object(r.codec,'decode',side_effect=AssertionError('Interpreted unauthenticated data')):
                    with self.assertRaisesRegex(ValueError,'hash mismatch'):r.build('unclear')

    def test_source_and_independent_receipt_checked_before_decode(self):
        for key in ('RECEIPT_SHA','PAIR_SHA'):
            with self.subTest(pin=key),patch.object(r,key,'0'*64), \
                 patch.object(r.codec,'decode',side_effect=AssertionError('Unverified codec use')):
                with self.assertRaisesRegex(ValueError,'hash mismatch'):r.build()

    def test_links_sidecars_missing_and_foreign_archives_refused(self):
        for variant in ('symlink','hardlink','sidecar','missing'):
            with self.subTest(variant=variant),tempfile.TemporaryDirectory(prefix='clinreason-readout-path-') as tmp:
                root=Path(tmp).resolve();folder=root/'unclear';shutil.copytree(r.COPY_ROOT/'unclear',folder)
                target=folder/'manifest.json'
                if variant in ('symlink','hardlink'):
                    moved=root/'original.json';target.rename(moved)
                    if variant=='symlink':target.symlink_to(moved)
                    else:
                        import os
                        os.link(moved,target)
                elif variant=='sidecar':(folder/'execution.sqlite-wal').write_bytes(b'')
                else:target.unlink()
                with patch.object(r,'COPY_ROOT',root),self.assertRaises(ValueError):r.build()
        for name in ('../unclear','/tmp/foreign','guards','semantic-development-unit-v1-001'):
            with self.subTest(scenario=name),self.assertRaisesRegex(ValueError,'Unknown sealed scenario'):r.build(name)

    def test_old_protocol_historical_categories_and_missing_scores_unchanged(self):
        protocol=deepcopy(r.pair.PROTOCOL);old=r.saved.build();value=r.build()
        self.assertEqual(r.pair.PROTOCOL,protocol)
        self.assertEqual(value['historical'],old['historical']);self.assertEqual(value['missing_scores'],old['missing_scores'])
        self.assertEqual(value['provenance']['historical_source_sha256'],r.saved.SOURCE_SHA)
        self.assertEqual(value['observation']['protocol']['version'],'supplied-quote-observations-v3')
        self.assertNotEqual(value['observation']['protocol'],protocol)
        self.assertEqual(value['missing_scores']['missing_criteria'],3)
        self.assertEqual(value['missing_scores']['criterion_denominator'],108)
        self.assertFalse(value['current_project_balance_claimed'])

    def test_bilingual_report_and_cli_keep_fixture_boundary(self):
        value=r.build();en=r.render(value);zh=r.render(value,'zh-Hans')
        self.assertIn('not real model or clinical results',en);self.assertIn('不是真实模型或临床结果',zh)
        self.assertIn('Withheld',en);self.assertIn('暂不显示',zh)
        self.assertIn('105/108',en);self.assertIn('105/108',zh)
        self.assertIn('determinate levels 0/2',en);self.assertIn('明确等级 0/2',zh)
        done=subprocess.run([sys.executable,'-B','-m','scripts.beta_quote_saved_v1','--scenario','timeout','--json'],
                            cwd=str(r.ROOT),capture_output=True,text=True,timeout=30)
        self.assertEqual(done.returncode,0,done.stderr)
        loaded=json.loads(done.stdout)
        self.assertEqual(loaded['observation']['records']['review_google']['record_state'],'unknown')
        self.assertIsNone(loaded['overall_score']);self.assertEqual(loaded['provider_calls'],0)


if __name__=='__main__':unittest.main()
