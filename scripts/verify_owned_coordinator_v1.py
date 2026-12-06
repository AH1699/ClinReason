"""One finite shared-mode storage acceptance; no transport or installation."""
from contextlib import ExitStack
import ast
import io
import json
from pathlib import Path
import sqlite3
import sys
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlparse, unquote

from benchmark.partner_beta import provider_installation_v6 as inherited
from benchmark.partner_beta import owned_coordinator_v1 as c

TURN = '01a1c0a4-7321-7831-869b-e83f65b49c55'
PREFIX = 'data/audit/owned_coordinator_v1'
FILES = (c.SELF, 'tests/test_owned_coordinator_v1.py', 'scripts/verify_owned_coordinator_v1.py',
         'docs/OWNED_COORDINATOR_V1_EN.md', 'docs/OWNED_COORDINATOR_V1_ZH.md')
STOP = 'data/audit/direct_operator_v7_design_stop.json'
STOP_SHA = '2f795033d7b8e7cdd46df6aaccc38e449a8eb62c025a18f65fcc3eacc6466330'
V6 = 'data/audit/provider_installation_v6_verified.json'
V6_SHA = '5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787'
BOUNDARIES = ('socket.socket','socket.create_connection','http.client.HTTPSConnection',
    'benchmark.local_settings.read_setting','benchmark.providers.http_json.post_json',
    'benchmark.partner_beta.saved_extension_v1.secure_credential',
    'benchmark.partner_beta.canonical_runtime_v5.execute','benchmark.partner_beta.project_store_v5.isolated_project',
    'benchmark.partner_beta.project_store_v5.ProjectResolver.resolve',
    'benchmark.partner_beta.generic_coverage_v1.run_fixture','benchmark.partner_beta.generic_coverage_v1.fixture_enrollment',
    'benchmark.partner_beta.atomic_operator_v1.run_authorized','benchmark.partner_beta.atomic_operator_v1.fixture_enrollment',
    'benchmark.partner_beta.atomic_admission_v1.AdmissionWriter.__init__',
    'benchmark.partner_beta.gated_controller_v3.execute_unit','benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange',
    'benchmark.partner_beta.gated_http_v1.MockConnection.request')


def preservation():
    # Existing SOURCE-SPECIFIC reader: do not broaden its path policy.
    before = inherited.history()
    c.p.require(c.p.digest(c.p.ROOT/V6)==V6_SHA and c.p.digest(c.p.ROOT/STOP)==STOP_SHA,'Accepted receipts changed')
    v6=c.p.read(c.p.ROOT/V6); stop=c.p.read(c.p.ROOT/STOP)
    pins={**before['files'],**v6['artifact_sha256'],V6:V6_SHA,STOP:STOP_SHA,
          **stop['prototype_source_sha256'],**stop['preservation']['extra_sha256']}
    c.p.require(all(c.p.digest(c.p.ROOT/name)==want for name,want in pins.items()),'Inherited/stopped bytes changed')
    c.p.require(not any(any(bad in name for bad in ('m3_import_compatibility_v1','local_producer_witness','closed_outcome_report','direct_operator_v7'))
                        for name in sys.modules),'Stopped implementation imported')
    for name in ('data/audit/m3_import_compatibility_v1_readout.json','data/audit/m3_legacy_exclusion_v1_manifest.json','data/fixtures/direct_operator_v7'):
        c.p.require(not (c.p.ROOT/name).exists(),'Stopped work unexpectedly activated')
    return {'protected_files':len(pins),'pin_manifest_sha256':c.p.sha(pins),'actual_ledger_file_sha256':before['ledgers'],
            'original_candidate_tree':list(before['candidate_tree']),'stopped_implementations_imported':[],
            'source_specific_reader':'provider_installation_v6.history -> canonical_runtime_audit_v1.preservation',
            'design_stop_receipt_sha256':STOP_SHA,'provider_v6_receipt_sha256':V6_SHA}


def main():
    p=c.p
    for name in FILES:
        if name.endswith('.py'):ast.parse((p.ROOT/name).read_text(),filename=name)
    source={name:p.digest(p.ROOT/name) for name in FILES}
    intent=p.read(p.ROOT/(PREFIX+'_acceptance_intent.json'))
    p.require(intent['source_sha256']==source and intent['tests_planned']==30 and intent['native_turn']==TURN,'Finite intent/source mismatch')
    p.require(not any((p.ROOT/(PREFIX+suffix)).exists() for suffix in ('_verified.json','_failed.json','_started.json')),'Attempt exists; no rerun')
    before=preservation(); snapshot=c.baseline.current_snapshot()
    from tests import test_owned_coordinator_v1 as tests
    p.require('run' not in tests.OwnedCoordinatorTests.__dict__,'No test-runner shadowing')
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.OwnedCoordinatorTests)
    names=[test._testMethodName for test in suite]
    p.require(names==intent['test_names'] and suite.countTestCases()==30,'Exact declared test identities required')
    with (p.ROOT/(PREFIX+'_started.json')).open('x',encoding='utf-8') as stream:
        stream.write(p.encoded({'native_turn':TURN,'source_sha256':source,'intent_sha256':p.digest(p.ROOT/(PREFIX+'_acceptance_intent.json')),
                               'tests_planned':30,'actual_snapshot':snapshot,'no_rerun':True}))
    tests.CONTEXT={'snapshot':snapshot}
    log=io.StringIO(); result=None; sql_count=0; begun=time.monotonic(); error=None
    connect=sqlite3.connect
    def private_sql(database,*args,**kwargs):
        nonlocal sql_count
        raw=str(database);parsed=urlparse(raw)
        path=Path(unquote(parsed.path) if raw.startswith('file:') else raw).absolute()
        p.require(path==path.resolve() and any(path==root/c.OWNED for root in tests.ROOTS) and not path.is_relative_to(p.ROOT),
                  'SQL outside exact private test coordinator forbidden')
        sql_count+=1;return connect(database,*args,**kwargs)
    with ExitStack() as stack:
        denied={name:stack.enter_context(patch(name,side_effect=AssertionError('Forbidden boundary: '+name))) for name in BOUNDARIES}
        stack.enter_context(patch.object(sqlite3,'connect',side_effect=private_sql))
        try:
            result=unittest.TextTestRunner(stream=log,verbosity=2,failfast=True).run(suite)
        except BaseException as exc:error={'type':type(exc).__name__,'message':str(exc)}
        counts={name:mock.call_count for name,mock in denied.items()}
    tests.CONTEXT=None
    try:
        after=preservation();fresh=c.baseline.current_snapshot()
        preserved=before==after and source=={name:p.digest(p.ROOT/name) for name in FILES}
        p.require(fresh['cost']==snapshot['cost'] and fresh['actual_ledger_file_sha256']==snapshot['actual_ledger_file_sha256'],'Actual budget changed')
    except BaseException as exc:
        after=None;fresh=None;preserved=False;error={'type':type(exc).__name__,'message':str(exc)}
    success=bool(result and result.wasSuccessful() and result.testsRun==30 and not result.skipped and preserved and
                 not any(counts.values()) and not c._APPLICATION_INSTALLATIONS and not c._ISOLATED_INSTALLATIONS and error is None)
    evidence={'version':c.VERSION,'native_turn':TURN,'passed':success,'tests_planned':30,'tests_run':0 if result is None else result.testsRun,
        'failures':None if result is None else len(result.failures),'errors':None if result is None else len(result.errors),
        'skipped':None if result is None else len(result.skipped),'seconds':round(time.monotonic()-begun,3),
        'source_sha256':source,'one_acceptance_invocation':True,'forbidden_callback_counts':counts,'private_sql_connections':sql_count,
        'preservation':after,'preservation_passed':preserved,'actual_budget':fresh,'error':error,
        'isolated_test_roots':[str(x) for x in tests.ROOTS],'test_results':tests.RESULTS,
        'production_catalogue_empty':not c._APPLICATION_INSTALLATIONS,'real_installations':0,'credential_reads':0,
        'provider_calls':0,'synthetic_transport_dispatches':0,'actual_claims':0,'new_cost_usd':'0.000000',
        'new_reservations_usd':'0.000000','holds_released':False,'historical_scores_changed':False,
        'live_compatibility_verified':False,'real_report_archive_join_verified':False,
        'automatic_repair_rerun_resume_or_successor':False}
    print(json.dumps({'evidence':evidence,'test_log':log.getvalue()},ensure_ascii=False))
    if not success:raise SystemExit(1)


if __name__=='__main__':main()
