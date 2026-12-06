"""One mechanics set then, only if passing, ONE fresh four-request inert run."""
from contextlib import ExitStack,redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from benchmark.partner_beta import local_producer_witness_v1 as w
from tests import test_local_producer_witness_v1_corrected as tests
from scripts.verify_portable_saved_v1 import Tee

p=w.p
TURN='01a1bf92-da36-7b92-91f2-41f735d7e831'
CONTINUATION='local-producer-witness-v1-corrected'
SEAL='data/audit/local_producer_witness_v1_failure_closeout.json'
SEAL_SHA='cb018a0482b7614cef5ccd980e9fe66a5ba0426ddb20824fc110eaa4702edcc6'
RUN='beta-witness-001'
LOG='data/audit/local_producer_witness_v1_corrected_tests.txt'
EVIDENCE='data/audit/local_producer_witness_v1_corrected_evidence.json'
INTENT='data/audit/local_producer_witness_v1_corrected_execution_intent.json'
RECEIPT='data/audit/local_producer_witness_v1_corrected_verified.json'
READOUT='data/audit/local_producer_witness_v1_corrected_readout.json'
FAILURE='data/audit/local_producer_witness_v1_corrected_failed.json'
OUTPUT=p.ROOT/'reports/local_producer_witness_v1_corrected'
FILES=(w.SELF,w.CLI,w.SOURCE_POLICY,'tests/test_local_producer_witness_v1_corrected.py','scripts/verify_local_producer_witness_v1_corrected.py',SEAL,
       *p.read(p.ROOT/SEAL)['artifact_sha256']))
REAL_BOUNDARIES=('socket.socket','socket.create_connection','http.client.HTTPSConnection',
                 'benchmark.local_settings.read_setting','benchmark.partner_beta.saved_extension_live_v1.run',
                 'benchmark.partner_beta.saved_extension_live_v1.prepare','benchmark.partner_beta.saved_extension_live_v1.configure',
                 'benchmark.partner_beta.saved_extension_v1.secure_credential')
EXECUTION_BOUNDARIES=('benchmark.partner_beta.generic_coverage_v1.run_fixture',
    'benchmark.partner_beta.generic_coverage_v1.fixture_enrollment','benchmark.partner_beta.atomic_operator_v1.run_authorized',
    'benchmark.partner_beta.atomic_operator_v1.fixture_enrollment','benchmark.partner_beta.atomic_admission_v1.AdmissionWriter.__init__',
    'benchmark.partner_beta.gated_controller_v3.execute_unit','benchmark.partner_beta.gated_http_v1.MockConnection.request')


def guards(stack,targets):
    return {name:stack.enter_context(patch(name,side_effect=AssertionError('Forbidden execution/credential/provider boundary')))
            for name in targets}


def child_read():
    # New interpreter, empty private registries, no producer execution allowed.
    from scripts import local_producer_witness_v1 as cli
    with ExitStack() as stack:
        calls=guards(stack,REAL_BOUNDARIES+EXECUTION_BOUNDARIES)
        capture=io.StringIO()
        with redirect_stdout(capture):value=cli.main(['report','--name',RUN,'--language','json'])
        p.require(json.loads(capture.getvalue())==value and not w.g._FIXTURES,'Public CLI result or cleanup differs')
        counts={n:m.call_count for n,m in calls.items()};p.require(not any(counts.values()),'Reader activated producer')
        print(json.dumps({'view':value,'forbidden_callbacks':counts,'fresh_interpreter':True}))


def main():
    p.require(p.digest(p.ROOT/SEAL)==SEAL_SHA,'Original failure closeout changed')
    sealed=p.read(p.ROOT/SEAL)
    p.require(all(p.digest(p.ROOT/f)==h for f,h in sealed['artifact_sha256'].items())
              and all(not(p.ROOT/f).exists() for f in sealed['confirmed_absent_before_continuation'])
              and not w.g._FIXTURES,'Original failure/execution reconciliation changed; stop without replay')
    p.require(all(not(p.ROOT/f).exists() for f in (LOG,EVIDENCE,INTENT,RECEIPT,READOUT,FAILURE))
              and not OUTPUT.exists() and not w.AUTHORITY.exists() and not w.directory(RUN).exists(),
              'One bounded attempt only; preserve any existing/uncertain state')
    before=w.preservation();code={f:p.digest(p.ROOT/f) for f in FILES};w.sources()
    real_counts={};execution_counts={};observed_requests=0;fresh_entered=False;phase='mechanics'
    with ExitStack() as stack:
        real=guards(stack,REAL_BOUNDARIES)
        try:
            with ExitStack() as mechanics:
                blocked=guards(mechanics,EXECUTION_BOUNDARIES)
                suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.WitnessMechanicsTests)
                p.require(suite.countTestCases()==12,'Exactly twelve bounded mechanics methods')
                stream=Tee();start=time.monotonic();result=unittest.TextTestRunner(stream=stream,verbosity=2,failfast=True).run(suite)
                seconds=round(time.monotonic()-start,3);w.new_text(p.ROOT/LOG,stream.saved.getvalue())
                execution_counts={name:m.call_count for name,m in blocked.items()}
            evidence={'native_turn':TURN,'continuation_id':CONTINUATION,'mechanics_methods':result.testsRun,'passed':result.wasSuccessful(),
                'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'seconds':seconds,
                'source_sha256':code,'mechanics_execution_callback_counts':execution_counts,
                'mechanics_are_not_executed_run_evidence':True,'predeclared_fresh_scope':{'run_id':RUN,'max_inert_requests':4,
                    'candidate_requests':2,'judge_requests':2,'original_plan_conversations':68,'first_judge':'unclear fixture'},
                'prior_histories_preserved':w.preservation()==before,'real_budget':before['cost']}
            w.write_new(p.ROOT/EVIDENCE,evidence)
            p.require(result.wasSuccessful() and result.testsRun==12 and not result.skipped
                      and not any(execution_counts.values()) and w.preservation()==before,'Mechanics failed; fresh run NOT permitted')
            p.require(code=={f:p.digest(p.ROOT/f) for f in FILES},'Reviewed implementation changed during tests')
            phase='fresh_inert_lifecycle'
            w.write_new(p.ROOT/INTENT,{'native_turn':TURN,'continuation_id':CONTINUATION,'run_id':RUN,'source_sha256':code,
                'max_inert_requests':4,'fresh_runs_authorized':1,'no_retry_resume_or_successor':True,
                'fixture_only':True,'real_provider_calls':0,'real_cost_usd':'0.000000','real_reservations_usd':'0.000000'})
            original_request=w.prior.c.saved.MockConnection.request
            def observe(connection,*args,**kwargs):
                nonlocal observed_requests
                p.require(observed_requests<4,'Inert request ceiling reached; no fifth dispatch')
                observed_requests+=1
                return original_request(connection,*args,**kwargs)
            with patch.object(w.prior.c.saved.MockConnection,'request',observe):
                fresh_entered=True
                view=w.run_inert(RUN)
            p.require(observed_requests==4 and not view['runtime_active'] and not view['runtime_reenrolled']
                      and not w.g._FIXTURES,'Expected single four-request lifecycle/cleanup')
            agg=view['aggregation'];score=next(x['score'] for x in agg['units'] if x['complete'])
            p.require((agg['complete'],agg['planned'],agg['missing'])==(1,68,67) and agg['overall'] is None
                      and score['point_score'] is None and score['criterion_score_interval']==[45.0,55.0],
                      'Original interval/coverage arithmetic differs; do not tune')
            phase='independent_saved_reader'
            child=subprocess.run([sys.executable,'-B','-m','scripts.verify_local_producer_witness_v1_corrected','--child-read'],
                cwd=p.ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},capture_output=True,text=True,timeout=180)
            if child.returncode!=0:
                w.new_text(p.ROOT/'data/audit/local_producer_witness_v1_corrected_child_failure.txt',child.stderr)
            p.require(child.returncode==0,'Independent saved reader failed; no repeat execution')
            independent=json.loads(child.stdout);p.require(independent['view']==view,'Fresh-process saved report differs')
            phase='saved_copy_identity'
            copy=p.ROOT/'data/fixtures/local_producer_witness_v1_corrected_saved_copy'
            p.require(not copy.exists(),'Preserve existing copied evidence')
            shutil.copytree(w.directory(RUN),copy)
            with ExitStack() as reading:
                no_execution=guards(reading,EXECUTION_BOUNDARIES)
                copied=w.report(RUN,copy)
                expected={**view,'archive_read_location':str(copy)}
                p.require(copied==expected,'Byte-identical copied run gained another identity')
                try:w.compare(RUN,RUN)
                except ValueError:pass
                else:raise ValueError('Same-run copies accepted as separate observations')
                reader_counts={n:m.call_count for n,m in no_execution.items()}
                p.require(not any(reader_counts.values()),'Copied reader activated runtime')
            phase='export'
            p.require(before==w.preservation() and code=={f:p.digest(p.ROOT/f) for f in FILES},'History/implementation changed')
            w.write_new(p.ROOT/READOUT,view);OUTPUT.mkdir(mode=0o700);reports=[]
            for language in ('en','zh'):
                file=OUTPUT/('REPORT_'+language.upper()+'.md');w.new_text(file,w.render(view,language))
                p.require(file.read_text()==w.render(p.read(p.ROOT/READOUT),language),'Report persistence differs')
                reports.append(str(file.relative_to(p.ROOT)))
            real_counts={name:m.call_count for name,m in real.items()};p.require(not any(real_counts.values()),'Real boundary accessed')
            events={str(f.relative_to(p.ROOT)):p.digest(f) for f in (w.AUTHORITY/'events').iterdir()}
            archive_files={str(f.relative_to(p.ROOT)):p.digest(f) for f in w.directory(RUN).rglob('*') if f.is_file()}
            copy_files={str(f.relative_to(p.ROOT)):p.digest(f) for f in copy.rglob('*') if f.is_file()}
            receipt={'version':w.VERSION+'-verified','native_turn':TURN,'continuation_id':CONTINUATION,'as_of_date':'2026-11-09','timezone':'America/Los_Angeles',
                'parent':{'path':w.PARENT,'sha256':w.PARENT_SHA,'prior_qualified_history':before['prior_qualified_history']},
                'artifact_sha256':{**code,**{f:p.digest(p.ROOT/f) for f in (LOG,EVIDENCE,INTENT,READOUT,*reports)}},
                'inherited_protected_sha256':before['files'],'actual_ledger_inventory_sha256':before['ledgers'],
                'original_candidate_tree':{'files':before['candidate_tree'][0],'sha256':before['candidate_tree'][1]},
                'immutable_witness_event_sha256':events,
                'checkpoint_snapshot':{'value':view['witness_checkpoint'],'file_sha256':p.digest(w.AUTHORITY/'checkpoint.json'),
                    'note':'Observed mutable high-water file; a future authorized append changes it. Immutable event prefix remains protected.'},
                'fresh_archive_sha256':archive_files,'copied_archive_sha256':copy_files,
                'mechanics_tests':{'methods':12,'passed':True,'seconds':seconds,'runs':1},
                'fresh_lifecycle':{'executions':1,'run_id':RUN,'inert_requests':observed_requests,
                    'complete':agg['complete'],'planned':agg['planned'],'missing':agg['missing'],'interval':[45,55],
                    'overall':None,'observed_start_and_close_before_cleanup':True,'fresh_interpreter_read_equal':True,
                    'copied_run_identity_preserved':True,'same_run_comparison_denied':True,
                    'two_independent_run_comparison_executed':False,'cross_version_comparison_adopted':False},
                'forbidden_real_callbacks':real_counts,'mechanics_execution_callbacks':execution_counts,
                'saved_reader_execution_callbacks':reader_counts,'fresh_process_forbidden_callbacks':independent['forbidden_callbacks'],
                'trust_scope':w.LIMITS,'no_new_keys_credentials_permissions_or_external_service':True,
                'cost':before['cost'],'new_provider_calls':0,'new_cost_usd':'0.000000','new_reservations_usd':'0.000000',
                'holds_released':False,'private_inert_accounting_is_not_real_budget':True,
                'historical_regrade':False,'automatic_successor':False,'actual_blocker':None}
            w.write_new(p.ROOT/RECEIPT,receipt)
            print(json.dumps({'receipt':RECEIPT,'sha256':p.digest(p.ROOT/RECEIPT),'mechanics':receipt['mechanics_tests'],
                'fresh_lifecycle':receipt['fresh_lifecycle'],'protected_files':len(before['files']),'ledgers':len(before['ledgers']),
                'cost':before['cost']}))
        except BaseException as exc:
            # Never rerun the mechanics or fresh producer after this marker.
            try:preserved=w.preservation()==before
            except Exception:preserved=False
            w.write_new(p.ROOT/FAILURE,{'native_turn':TURN,'continuation_id':CONTINUATION,'phase':phase,'exception_type':type(exc).__name__,'message':str(exc),
                'fresh_run_entered':fresh_entered,'observed_inert_requests':observed_requests,
                'sources_sha256':code,'historical_preservation_passed':preserved,
                'forbidden_real_callbacks':{name:m.call_count for name,m in real.items()},
                'no_retry_resume_or_further_repair':True,'no_successor':True,'real_cost_usd':'0.000000'})
            raise


if __name__=='__main__':
    if sys.argv[1:]==['--child-read']:child_read()
    else:main()
