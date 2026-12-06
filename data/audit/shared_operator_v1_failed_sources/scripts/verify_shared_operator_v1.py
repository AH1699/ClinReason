"""One predeclared shared operator acceptance; only two synthetic lifecycles.

--reopen is an independent read-only interpreter, not an execution or a rerun.
Any material failure consumes the acceptance; sources and failed output remain.
"""
from contextlib import ExitStack, contextmanager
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

from benchmark.partner_beta import shared_operator_v1 as op
from benchmark.partner_beta import shared_archive_v1 as archive
from scripts.verify_owned_coordinator_v1 import preservation as inherited_preservation

p=op.p
TURN='01a1c0bb-49f9-70d0-a974-4905d29df50a'
PREFIX='data/audit/shared_operator_v1'
FILES=(op.SELF,op.ARCHIVE,op.CLI,'tests/shared_operator_fixtures_v1.py',
    'tests/test_shared_operator_v1.py','scripts/verify_shared_operator_v1.py',
    'docs/SHARED_OPERATOR_V1_EN.md','docs/SHARED_OPERATOR_V1_ZH.md')
BOUNDARIES=('socket.socket','socket.create_connection','http.client.HTTPSConnection',
    'benchmark.local_settings.read_setting','benchmark.providers.http_json.post_json',
    'benchmark.partner_beta.saved_extension_v1.secure_credential',
    'benchmark.partner_beta.canonical_runtime_v5.execute','benchmark.partner_beta.project_store_v5.isolated_project',
    'benchmark.partner_beta.project_store_v5.ProjectResolver.resolve',
    'benchmark.partner_beta.generic_coverage_v1.run_fixture','benchmark.partner_beta.generic_coverage_v1.fixture_enrollment',
    'benchmark.partner_beta.atomic_operator_v1.run_authorized','benchmark.partner_beta.atomic_operator_v1.fixture_enrollment',
    'benchmark.partner_beta.atomic_admission_v1.AdmissionWriter.__init__',
    'benchmark.partner_beta.atomic_admission_v1.FixtureStore.__init__',
    'benchmark.partner_beta.shared_operator_v1.Runtime.credential_supplier',
    'benchmark.partner_beta.shared_operator_v1._ORIGINAL_HTTPS')
READ_BOUNDARIES=('benchmark.partner_beta.shared_operator_v1.execute_synthetic',
    'benchmark.partner_beta.shared_operator_v1._execute',
    'benchmark.partner_beta.shared_operator_v1.Runtime.admit',
    'benchmark.partner_beta.shared_operator_v1.JoinedStore.__init__',
    'benchmark.partner_beta.gated_controller_v3.execute_unit',
    'benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange',
    'benchmark.partner_beta.gated_http_v1.MockConnection.request',
    'benchmark.partner_beta.gated_http_v1.MockHTTPFactory.credential')


def preservation():
    result=inherited_preservation();parent=p.read(p.ROOT/op.PARENT)
    pins={**parent['artifact_sha256'],op.PARENT:op.PARENT_SHA}
    p.require(all(p.digest(p.ROOT/n)==h for n,h in pins.items()),'Accepted owned coordinator changed')
    return {**result,'owned_parent_sha256':op.PARENT_SHA,'owned_parent_artifact_sha256':pins}


@contextmanager
def guards(*,reading=False,roots=()):
    connect=sqlite3.connect;sql={'private_owned':0,'immutable_archive':0}
    def scoped_sql(database,*args,**kwargs):
        raw=str(database);parsed=urlparse(raw)
        path=Path(unquote(parsed.path) if raw.startswith('file:') else raw).absolute()
        p.require(path==path.resolve() and not path.is_symlink(),'SQL alias forbidden')
        archives={op.BASE/uid/'execution.sqlite' for uid in op.NAMES}
        immutable=raw.startswith('file:') and parsed.query=='mode=ro&immutable=1' and kwargs.get('uri') is True
        if path in archives:
            p.require(immutable,'Archive SQL must be immutable read-only');sql['immutable_archive']+=1
        else:
            p.require(not reading and not path.is_relative_to(p.ROOT) and
                      any(path==root/op.owned.OWNED for root in roots),'Only exact newly isolated owned SQL allowed')
            sql['private_owned']+=1
        return connect(database,*args,**kwargs)
    with ExitStack() as stack:
        denied={name:stack.enter_context(patch(name,side_effect=AssertionError('Forbidden boundary: '+name)))
                for name in BOUNDARIES+(READ_BOUNDARIES if reading else ())}
        stack.enter_context(patch.object(sqlite3,'connect',side_effect=scoped_sql))
        yield denied,sql


def reopen():
    p.require(not op._RUNNING and not op._SYNTHETIC_OPERATORS and not op._PRODUCTION_OPERATORS and
              not op._PRODUCTION_TRANSPORTS and not op.owned._ISOLATED_INSTALLATIONS and
              not op.owned._APPLICATION_INSTALLATIONS,'Reopen must not enroll runtime authority')
    with guards(reading=True) as (denied,sql):
        reports={uid:archive.report(uid) for uid in op.NAMES}
        comparison=archive.compare(*op.NAMES)
        rendered={uid:{lang:p.sha(archive.render(value,lang)) for lang in ('en','zh')} for uid,value in reports.items()}
        result={'report_sha256':{uid:p.sha(value) for uid,value in reports.items()},'render_sha256':rendered,
            'comparison_sha256':p.sha(comparison),'runtime_catalogues_empty':True,
            'forbidden_callbacks':{name:mock.call_count for name,mock in denied.items()},'sql_connections':dict(sql)}
        p.require(not any(result['forbidden_callbacks'].values()),'Read-only boundary invoked')
    print(json.dumps(result,ensure_ascii=False))


def main():
    for name in FILES:
        if name.endswith('.py'):ast.parse((p.ROOT/name).read_text(),filename=name)
    source={name:p.digest(p.ROOT/name) for name in FILES}
    intent=p.read(p.ROOT/(PREFIX+'_acceptance_intent.json'))
    p.require(intent['source_sha256']==source and intent['native_turn']==TURN and intent['tests_planned']==20 and
              intent['synthetic_attempts_maximum']==277 and intent['lifecycle_run_ids']==list(op.NAMES),
              'Finite acceptance/source mismatch')
    p.require(not any((p.ROOT/(PREFIX+suffix)).exists() for suffix in ('_started.json','_verified.json','_failed.json')),
              'Acceptance already consumed; no rerun')
    before=preservation();snapshot=op.owned.baseline.current_snapshot()
    p.require(snapshot['cost']['estimated_reserved_total_usd']=='39.923258' and snapshot['cost']['remaining_usd']=='10.076742',
              'Actual baseline changed; stop before new test lifecycle')
    from tests import test_shared_operator_v1 as tests
    foundation=tests.fixtures.foundation
    p.require(not foundation.ROOTS and 'run' not in tests.SharedOperatorTests.__dict__,'Fresh private installer; no test runner shadow')
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(tests.SharedOperatorTests)
    p.require([test._testMethodName for test in suite]==intent['test_names'] and suite.countTestCases()==20,
              'Exact declared tests required')
    op._new(p.ROOT/(PREFIX+'_started.json'),{'native_turn':TURN,'source_sha256':source,
        'intent_sha256':p.digest(p.ROOT/(PREFIX+'_acceptance_intent.json')),'tests_planned':20,
        'actual_snapshot':snapshot,'no_rerun':True,'synthetic_attempts_maximum':277})
    tests.CONTEXT={'snapshot':snapshot};log=io.StringIO();result=None;begun=time.monotonic();error=None
    fake=op.http.MockHTTPFactory.credential;fake_claims=[]
    def credential_after_claim(factory,profile):
        p.require(len(op._RUNNING)==1,'Exact running synthetic registry required')
        runtime=next(iter(op._RUNNING.values()));reg=runtime.registry
        claim=reg.store.snapshot()['tables']['requests'][reg.pending_request]
        p.require(runtime.mode=='mock_http' and claim['state']=='reserved' and claim['context']==factory.ctx and
                  profile==op.http.profile(reg.manifest,factory.row),'Fake supplier cannot precede durable exact claim')
        fake_claims.append(claim['id']);p.require(len(fake_claims)<=277 and len(set(fake_claims))==len(fake_claims),
                                                'No extra/duplicate synthetic supplier entry')
        return fake(factory,profile)
    counts={};sql={}
    try:
        with guards(roots=foundation.ROOTS) as (denied,sql):
            with patch.object(op.http.MockHTTPFactory,'credential',credential_after_claim):
                result=unittest.TextTestRunner(stream=log,verbosity=2,failfast=True).run(suite)
            counts={name:mock.call_count for name,mock in denied.items()}
    except BaseException as exc:error={'type':type(exc).__name__,'message':str(exc)}
    tests.CONTEXT=None
    try:
        after=preservation();fresh=op.owned.baseline.current_snapshot()
        preserved=before==after and source=={name:p.digest(p.ROOT/name) for name in FILES}
        p.require(fresh['cost']==snapshot['cost'] and fresh['actual_ledger_file_sha256']==snapshot['actual_ledger_file_sha256'],
                  'Actual financial state changed')
    except BaseException as exc:
        after=None;fresh=None;preserved=False;error={'type':type(exc).__name__,'message':str(exc)}
    empty=not (op._RUNNING or op._SYNTHETIC_OPERATORS or op._PRODUCTION_OPERATORS or op._PRODUCTION_TRANSPORTS or
               op.owned._ISOLATED_INSTALLATIONS or op.owned._APPLICATION_INSTALLATIONS)
    success=bool(result and result.wasSuccessful() and result.testsRun==20 and not result.skipped and preserved and empty and
                 len(fake_claims)==277 and len(foundation.ROOTS)==1 and not any(counts.values()) and error is None)
    evidence={'version':op.VERSION,'native_turn':TURN,'passed':success,'tests_planned':20,
        'tests_run':0 if result is None else result.testsRun,'failures':None if result is None else len(result.failures),
        'errors':None if result is None else len(result.errors),'skipped':None if result is None else len(result.skipped),
        'seconds':round(time.monotonic()-begun,3),'source_sha256':source,'one_acceptance_invocation':True,
        'forbidden_callback_counts':counts,'sql_connections':dict(sql),'preservation':after,'preservation_passed':preserved,
        'actual_budget':fresh,'error':error,'isolated_test_roots':[str(x) for x in foundation.ROOTS],
        'test_results':tests.RESULTS,'runtime_catalogues_empty':empty,'fake_supplier_after_claim_count':len(fake_claims),
        'real_installations':0,'credential_reads':0,'provider_calls':0,'actual_claims':0,'new_cost_usd':'0.000000',
        'new_reservations_usd':'0.000000','holds_released':False,'historical_scores_changed':False,
        'live_compatibility_verified':False,'real_report_archive_join_verified':False,
        'remaining_real_code':'Real-domain archive/report admission and live-origin rendering/comparison are not implemented or accepted.',
        'automatic_repair_rerun_resume_or_successor':False}
    print(json.dumps({'evidence':evidence,'test_log':log.getvalue()},ensure_ascii=False),flush=True)
    if not success:raise SystemExit(1)


if __name__=='__main__':
    if sys.argv[1:]==['--reopen']:reopen()
    elif not sys.argv[1:]:main()
    else:raise SystemExit('Only one declared acceptance or --reopen is supported')
