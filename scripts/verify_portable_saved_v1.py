"""One finite portable saved-input test set; no dispatch or source overwrite."""
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sqlite3
import sys
import time
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlparse

from benchmark.partner_beta import portable_saved_v1 as s
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from scripts import partner_beta_handoff_summary_v2 as handoff
from tests import test_portable_saved_v1 as tests

NATIVE_TURN = '01a1bf6e-f1c8-7fe0-8fa6-2f494451892e'
LOG = 'data/audit/portable_saved_v1_tests.txt'
EVIDENCE = 'data/audit/portable_saved_v1_evidence.json'
RECEIPT = 'data/audit/portable_saved_v1_verified.json'
READOUT = 'data/audit/portable_saved_v1_readout.json'
OUTPUT = s.p.ROOT/'reports/portable_saved_v1'
FILES = (s.SELF, 'scripts/portable_saved_v1.py', 'tests/test_portable_saved_v1.py', 'scripts/verify_portable_saved_v1.py')


class Tee:
    def __init__(self): self.saved=io.StringIO();self.destination=sys.stdout
    def write(self,text):self.saved.write(text);self.destination.write(text);self.destination.flush()
    def flush(self):self.destination.flush()


def main():
    p=s.p
    p.require(not OUTPUT.exists() and all(not (p.ROOT/f).exists() for f in (LOG,EVIDENCE,RECEIPT,READOUT)),
              'Preserve any previous/partial verification; no overwrite')
    catalog=s.catalog();allowed=set()
    for source in catalog['inputs']:
        if source['kind']=='fixture_archive':
            for directory in (p.ROOT/source['original_input'],tests.BASE/('relocated-'+source['run_id'])):
                allowed.update(directory/'archive'/n for n in ('admission.sqlite','execution.sqlite'))
    connect=sqlite3.connect;sql_calls=0;callbacks={}
    def readonly(database,*args,**kwargs):
        nonlocal sql_calls
        raw=str(database);parsed=urlparse(raw);file=Path(unquote(parsed.path)).absolute()
        p.require(raw.startswith('file:') and parsed.query=='mode=ro&immutable=1' and kwargs.get('uri') is True
                  and file==file.resolve() and file in allowed,'Only exact immutable saved artifact databases allowed')
        sql_calls+=1;return connect(database,*args,**kwargs)
    with ExitStack() as stack:
        targets=('socket.socket','socket.create_connection','http.client.HTTPSConnection',
            'benchmark.local_settings.read_setting','benchmark.partner_beta.offline_operator_v1.run',
            'benchmark.partner_beta.generic_coverage_v1.run_fixture',
            'benchmark.partner_beta.generic_coverage_v1.fixture_enrollment','benchmark.partner_beta.generic_coverage_v1.resolve',
            'benchmark.partner_beta.atomic_operator_v1.run_authorized','benchmark.partner_beta.atomic_operator_v1.fixture_enrollment',
            'benchmark.partner_beta.atomic_operator_v1.Registry.create',
            'benchmark.partner_beta.atomic_admission_v1.AdmissionWriter.__init__',
            'benchmark.partner_beta.gated_controller_v3.execute_unit',
            'benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange','benchmark.partner_beta.gated_http_v1.MockConnection.request',
            'benchmark.partner_beta.saved_extension_report_v2.replay',
            'benchmark.partner_beta.saved_extension_live_v1.replay',
            'benchmark.partner_beta.saved_extension_live_v1.prepare',
            'benchmark.partner_beta.saved_extension_live_v1.seal',
            'benchmark.partner_beta.saved_extension_live_v1.configure',
            'benchmark.partner_beta.saved_extension_live_v1.preflight',
            'benchmark.partner_beta.saved_extension_live_v1.run')
        for target in targets:callbacks[target]=stack.enter_context(patch(target,side_effect=AssertionError('Portable saved-only boundary')))
        callbacks['secure_credential']=stack.enter_context(patch.object(handoff.report.e,'secure_credential',side_effect=AssertionError('No credential access')))
        stack.enter_context(patch.object(sqlite3,'connect',side_effect=readonly))
        before=s.preservation();code={f:p.digest(p.ROOT/f) for f in FILES}
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.PortableSavedTests)
        p.require(suite.countTestCases()==12,'Exact bounded twelve-method plan')
        stream=Tee();start=time.monotonic();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        seconds=round(time.monotonic()-start,3);new_text(p.ROOT/LOG,stream.saved.getvalue())
        preserved=before==s.preservation() and code=={f:p.digest(p.ROOT/f) for f in FILES}
        counts={key:mock.call_count for key,mock in callbacks.items()}
        copied={str(f.relative_to(p.ROOT)):p.digest(f) for f in tests.BASE.rglob('*') if f.is_file() and not f.is_symlink()}
        evidence={'native_turn':NATIVE_TURN,'methods':result.testsRun,'passed':result.wasSuccessful(),
            'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'seconds':seconds,
            'source_sha256':code,'results':tests.RESULTS,'forbidden_callback_counts':counts,
            'immutable_artifact_sql_connections':sql_calls,'preservation_passed':preserved,
            'retained_portable_test_artifacts_sha256':copied,
            'test_input_copies_are_not_new_runs_or_ledgers':True,
            'previous_qualified_history':before['previous_qualification'],'cost':before['cost']}
        write_new(p.ROOT/EVIDENCE,evidence)
        p.require(result.wasSuccessful() and result.testsRun==12 and not result.skipped and preserved and not any(counts.values()),
                  'Portable validation failed; original log/evidence retained; no automatic repair loop')
        readout={'measured':tests.PortableSavedTests.measured,'comparison':tests.PortableSavedTests.comparison}
        write_new(p.ROOT/READOUT,readout);OUTPUT.mkdir(mode=0o700);reports=[]
        for kind,value in readout.items():
            for language in ('en','zh'):
                file=OUTPUT/(kind.upper()+'_'+language.upper()+'.md');new_text(file,s.render(value,language))
                p.require(file.read_text()==s.render(p.read(p.ROOT/READOUT)[kind],language),'Persisted display differs')
                reports.append(str(file.relative_to(p.ROOT)))
        p.require(before==s.preservation(),'History changed during export')
        receipt={'version':s.VERSION+'-verified','native_turn':NATIVE_TURN,'as_of_date':'2026-11-09',
            'timezone':'America/Los_Angeles','parent':{'path':s.ANCHOR,'file_sha256':s.ANCHOR_SHA,
                'qualified_history':before['previous_qualification'],'tests':before['previous_tests']},
            'artifact_sha256':{**code,**{f:p.digest(p.ROOT/f) for f in (LOG,EVIDENCE,READOUT,*reports)}},
            'inherited_protected_sha256':before['files'],'actual_ledger_inventory_sha256':before['ledgers'],
            'original_candidate_tree':{'files':before['original_candidate_tree'][0],'sha256':before['original_candidate_tree'][1]},
            'tests':{'methods':12,'passed':True,'seconds':seconds,'real_cli':'measured JSON',
                'fixture_cli_language_paths':'formatting only; package/compare public imports separately executed',
                'unrelated_suites':False},'results':tests.RESULTS,'forbidden_callback_counts':counts,
            'immutable_artifact_sql_connections':sql_calls,'cost':before['cost'],
            'new_provider_calls':0,'new_fixture_dispatches':0,'new_cost_usd':'0.000000',
            'new_reservations_usd':'0.000000','holds_released':False,'historical_regrade':False,
            'future_policy_applied_to_historical_measured':False,'automatic_successor':False,
            'limitations':['Independent existing local source authority still required.',
                'Measured portable readout is authenticated reproduction, not a new journal replay.',
                'New arbitrary partner archives need an independently admitted source/protocol contract.'],
            'actual_blocker':None}
        write_new(p.ROOT/RECEIPT,receipt)
        print(json.dumps({'receipt':RECEIPT,'sha256':p.digest(p.ROOT/RECEIPT),'tests':receipt['tests'],
            'protected_files':len(before['files']),'ledgers':len(before['ledgers']),
            'zero_forbidden_callbacks':not any(counts.values()),'cost':before['cost'],'results':tests.RESULTS}))


if __name__=='__main__':main()
