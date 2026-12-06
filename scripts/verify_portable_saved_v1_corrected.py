"""One corrected acceptance run, preserving original failure and product bytes."""
from contextlib import ExitStack
import json
from pathlib import Path
import sqlite3
import time
import unittest
from unittest.mock import patch
from urllib.parse import unquote,urlparse

from scripts import verify_portable_saved_v1 as original
from scripts import recover_portable_saved_v1 as recovery
from tests import test_portable_saved_v1_corrected as tests

s=original.s;p=s.p
TURN='01a1bf7c-c1c8-7021-94f0-1675e780964b'
LOG='data/audit/portable_saved_v1_corrected_tests.txt'
EVIDENCE='data/audit/portable_saved_v1_corrected_evidence.json'
RECEIPT='data/audit/portable_saved_v1_corrected_verified.json'
READOUT='data/audit/portable_saved_v1_corrected_readout.json'
OUTPUT=p.ROOT/'reports/portable_saved_v1_corrected'
FILES=('tests/test_portable_saved_v1_corrected.py','scripts/verify_portable_saved_v1_corrected.py',
       'scripts/recover_portable_saved_v1.py')


def failed_evidence():
    p.require(p.digest(p.ROOT/recovery.FAILURE)==recovery.FAILURE_SHA,'Original failed closeout changed')
    proof=p.read(p.ROOT/recovery.FAILURE)
    p.require(all(p.digest(p.ROOT/f)==h for f,h in proof['failed_artifact_sha256'].items()),'Original failed source/log changed')
    p.require(p.digest(p.ROOT/recovery.PROOF)==tests.RECOVERY_SHA,'Relocation proof changed')
    moved=p.read(p.ROOT/recovery.PROOF)
    p.require(p.digest(p.ROOT/recovery.INTENT)==moved['intent_file_sha256'],'Relocation intent changed')
    p.require(recovery.marks(p.ROOT/moved['destination'],moved['relative_file_sha256'])==moved['destination_marks'],
              'Recovered package bytes or identities changed')
    return {**proof['failed_artifact_sha256'],recovery.FAILURE:recovery.FAILURE_SHA,
            recovery.PROOF:tests.RECOVERY_SHA,recovery.INTENT:moved['intent_file_sha256']}


def main():
    p.require(not OUTPUT.exists() and all(not(p.ROOT/f).exists() for f in (LOG,EVIDENCE,RECEIPT,READOUT)),
              'One corrected test set only; preserve any prior/partial output')
    failure_pins=failed_evidence();before=s.preservation();code={f:p.digest(p.ROOT/f) for f in FILES}
    allowed=set()
    for source in s.catalog()['inputs']:
        if source['kind']=='fixture_archive':
            for directory in (p.ROOT/source['original_input'],tests.BASE/('relocated-'+source['run_id'])):
                allowed.update(directory/'archive'/name for name in ('admission.sqlite','execution.sqlite'))
    connect=sqlite3.connect;sql_calls=0;callbacks={}
    def readonly(database,*args,**kwargs):
        nonlocal sql_calls
        raw=str(database);parsed=urlparse(raw);file=Path(unquote(parsed.path)).absolute()
        p.require(raw.startswith('file:') and parsed.query=='mode=ro&immutable=1' and kwargs.get('uri') is True
                  and file==file.resolve() and file in allowed,'Exact immutable saved archives only')
        sql_calls+=1;return connect(database,*args,**kwargs)
    with ExitStack() as stack:
        targets=('socket.socket','socket.create_connection','http.client.HTTPSConnection',
            'benchmark.local_settings.read_setting','benchmark.partner_beta.offline_operator_v1.run',
            'benchmark.partner_beta.generic_coverage_v1.run_fixture','benchmark.partner_beta.generic_coverage_v1.fixture_enrollment',
            'benchmark.partner_beta.generic_coverage_v1.resolve','benchmark.partner_beta.atomic_operator_v1.run_authorized',
            'benchmark.partner_beta.atomic_operator_v1.fixture_enrollment','benchmark.partner_beta.atomic_operator_v1.Registry.create',
            'benchmark.partner_beta.atomic_admission_v1.AdmissionWriter.__init__',
            'benchmark.partner_beta.gated_controller_v3.execute_unit','benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange',
            'benchmark.partner_beta.gated_http_v1.MockConnection.request','benchmark.partner_beta.saved_extension_report_v2.replay',
            'benchmark.partner_beta.saved_extension_live_v1.replay','benchmark.partner_beta.saved_extension_live_v1.prepare',
            'benchmark.partner_beta.saved_extension_live_v1.seal','benchmark.partner_beta.saved_extension_live_v1.configure',
            'benchmark.partner_beta.saved_extension_live_v1.preflight','benchmark.partner_beta.saved_extension_live_v1.run')
        for target in targets:callbacks[target]=stack.enter_context(patch(target,side_effect=AssertionError('Corrected saved-only boundary')))
        callbacks['secure_credential']=stack.enter_context(patch.object(original.handoff.report.e,'secure_credential',side_effect=AssertionError('No credentials')))
        stack.enter_context(patch.object(sqlite3,'connect',side_effect=readonly))
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.PortableSavedCorrectedTests)
        p.require(suite.countTestCases()==12,'Exactly the twelve previously unexecuted test methods')
        stream=original.Tee();start=time.monotonic();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        seconds=round(time.monotonic()-start,3);original.new_text(p.ROOT/LOG,stream.saved.getvalue())
        # Always preserve results even if a post-test invariant raises. No
        # second suite or repair path is entered from this verifier.
        preservation_error=None
        try:preserved=(before==s.preservation() and failure_pins==failed_evidence() and code=={f:p.digest(p.ROOT/f) for f in FILES})
        except Exception as exc:preserved=False;preservation_error=type(exc).__name__+': '+str(exc)
        counts={key:value.call_count for key,value in callbacks.items()}
        copied={str(f.relative_to(p.ROOT)):p.digest(f) for f in tests.BASE.rglob('*') if f.is_file() and not f.is_symlink()}
        evidence={'native_turn':TURN,'methods':result.testsRun,'passed':result.wasSuccessful(),
            'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'seconds':seconds,
            'corrected_source_sha256':code,'failed_attempt_sha256':failure_pins,'results':tests.RESULTS,
            'forbidden_callback_counts':counts,'immutable_artifact_sql_connections':sql_calls,
            'preserved':preserved,'preservation_error':preservation_error,
            'retained_portable_test_artifacts_sha256':copied,'cost':before['cost'],
            'original_failure':'0 methods / 1 setup error; 5.647 seconds, unchanged',
            'only_correction':'Artifact namespace/setup; same inherited twelve test bodies and unchanged product implementation',
            'new_fixture_or_provider_dispatches':0,'automatic_further_repair':False}
        original.write_new(p.ROOT/EVIDENCE,evidence)
        p.require(result.wasSuccessful() and result.testsRun==12 and not result.skipped and preserved and not any(counts.values()),
                  'Corrected finite set failed; evidence retained; STOP without further repair')
        readout={'measured':tests.PortableSavedCorrectedTests.measured,'comparison':tests.PortableSavedCorrectedTests.comparison}
        original.write_new(p.ROOT/READOUT,readout);OUTPUT.mkdir(mode=0o700);reports=[]
        for kind,value in readout.items():
            for language in ('en','zh'):
                file=OUTPUT/(kind.upper()+'_'+language.upper()+'.md');original.new_text(file,s.render(value,language))
                p.require(file.read_text()==s.render(p.read(p.ROOT/READOUT)[kind],language),'Saved display differs')
                reports.append(str(file.relative_to(p.ROOT)))
        p.require(before==s.preservation() and failure_pins==failed_evidence(),'History changed during export')
        receipt={'version':'portable-saved-evidence-v1-corrected-verified','native_turn':TURN,'as_of_date':'2026-11-09',
            'timezone':'America/Los_Angeles','parent':{'path':s.ANCHOR,'sha256':s.ANCHOR_SHA,
                'previous_qualified_history':before['previous_qualification']},
            'artifact_sha256':{**code,**{f:p.digest(p.ROOT/f) for f in (LOG,EVIDENCE,READOUT,*reports)}},
            'failed_attempt_sha256':failure_pins,'inherited_protected_sha256':before['files'],
            'actual_ledger_inventory_sha256':before['ledgers'],'relocation':{'path':recovery.PROOF,'sha256':tests.RECOVERY_SHA},
            'original_candidate_tree':{'files':before['original_candidate_tree'][0],'sha256':before['original_candidate_tree'][1]},
            'tests':{'methods':12,'passed':True,'seconds':seconds,'set_runs_this_correction':1,'unrelated_suites':False,
                'real_cli':'measured JSON; fixture language CLI formatting only; public archive/compare reads separately tested'},
            'results':tests.RESULTS,'forbidden_callback_counts':counts,'immutable_artifact_sql_connections':sql_calls,
            'cost':before['cost'],'new_provider_calls':0,'new_fixture_dispatches':0,'new_cost_usd':'0.000000',
            'new_reservations_usd':'0.000000','holds_released':False,'historical_regrade':False,
            'future_policy_applied_to_historical_measured':False,'automatic_successor':False,
            'limitations':['Previously authenticated inputs only; local pinned source dependencies still required.',
                'Measured readout is authenticated reproduction, not a new journal replay.',
                'Arbitrary new partner inputs need independent producer/source/protocol authority.'],
            'actual_blocker':None}
        original.write_new(p.ROOT/RECEIPT,receipt)
        print(json.dumps({'receipt':RECEIPT,'sha256':p.digest(p.ROOT/RECEIPT),'tests':receipt['tests'],
            'protected_files':len(before['files']),'ledgers':len(before['ledgers']),'results':tests.RESULTS,
            'zero_forbidden_callbacks':not any(counts.values()),'cost':before['cost']}))


if __name__=='__main__':main()
