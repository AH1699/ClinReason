"""One predeclared shared operator acceptance; only two synthetic lifecycles.

--reopen is an independent read-only interpreter, not an execution or a rerun.
Any material failure consumes the acceptance; sources and failed output remain.
"""
from contextlib import ExitStack, contextmanager
import ast
import hashlib
import http.client as stdlib_http_client
import inspect
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlparse, unquote

op=archive=p=None
ROOT=Path(__file__).resolve().parents[1]
TURN='01a1c0dd-7a4c-7601-bc33-b35e10d8ed4e'
PREFIX='data/audit/shared_operator_v1_correction'
HISTORY='data/audit/shared_operator_v1_failed_sources/manifest.json'
HISTORY_SHA='f7835bb635caa9ec539d15de445046b8a6a97796bd0d76a310270585566bf11f'
FILES=('benchmark/partner_beta/shared_operator_v1.py','benchmark/partner_beta/shared_archive_v1.py',
    'scripts/shared_operator_v1.py','tests/shared_operator_fixtures_v1.py',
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


def load_modules():
    global op,archive,p
    from benchmark.partner_beta import shared_operator_v1,shared_archive_v1
    op,archive=shared_operator_v1,shared_archive_v1;p=op.p


def preservation():
    from scripts.verify_owned_coordinator_v1 import preservation as inherited_preservation
    result=inherited_preservation();parent=p.read(p.ROOT/op.PARENT)
    pins={**parent['artifact_sha256'],op.PARENT:op.PARENT_SHA}
    p.require(all(p.digest(p.ROOT/n)==h for n,h in pins.items()),'Accepted owned coordinator changed')
    p.require(p.digest(ROOT/HISTORY)==HISTORY_SHA,'Failed-source historical mapping changed')
    history=p.read(ROOT/HISTORY)
    p.require(p.digest(ROOT/history['failed_receipt'])==history['failed_receipt_sha256'],'Failed invocation receipt changed')
    for e in history['entries']:
        p.require(p.digest(ROOT/e['archived'])==e['sha256'],'Failed-source historical bytes changed')
        if e['original'] not in FILES:p.require(p.digest(ROOT/e['original'])==e['sha256'],'Original failure record changed')
    return {**result,'owned_parent_sha256':op.PARENT_SHA,'owned_parent_artifact_sha256':pins,
            'failed_source_history_sha256':HISTORY_SHA,'failed_source_copies_verified':len(history['entries'])}


PREFLIGHT_CHECKS=('syntax','guarded_module_imports','stdlib_alias_binding','controller_http_interfaces',
    'empty_actual_catalogues','public_entry_refusal','caller_real_archive_refusal','preserved_history',
    'original_run_identity_reconciliation','read_only_budget')


def preflight():
    """One bounded startup check before any lifecycle, with I/O denied."""
    source={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in FILES}
    intent=json.loads((ROOT/(PREFIX+'_preflight_intent.json')).read_text())
    assert intent['source_sha256']==source and intent['checks']==list(PREFLIGHT_CHECKS) and intent['native_turn']==TURN
    for suffix in ('_preflight_started.json','_preflight.json','_preflight_failed.json','_started.json'):
        assert not (ROOT/(PREFIX+suffix)).exists(),'Preflight/acceptance already consumed'
    with (ROOT/(PREFIX+'_preflight_started.json')).open('x') as f:
        json.dump({'native_turn':TURN,'source_sha256':source,'checks':list(PREFLIGHT_CHECKS),'no_rerun':True},f)
    completed=[];denied_counts={};error=None;historical=None;snapshot=None;reconciled=None
    audit_active=[True];audit_violations=[]
    def audit(event,args):
        if not audit_active[0]:return
        if event=='open':
            name,mode,flags=args
            if isinstance(name,(str,bytes,os.PathLike)):
                path=Path(os.fsdecode(name))
                assert not any(s.startswith('.env') or s in ('.aws','.ssh','.codex') for s in path.parts),'Secret/settings path denied'
            if (isinstance(mode,str) and any(x in mode for x in 'wax+')) or (isinstance(flags,int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND)):
                audit_violations.append('write_open');raise AssertionError('Preflight file writes forbidden')
        elif event in ('os.mkdir','os.remove','os.rename','os.rmdir','os.chmod','subprocess.Popen'):
            audit_violations.append(event);raise AssertionError('Preflight mutation/process forbidden')
        elif event.startswith('socket.'):
            audit_violations.append(event);raise AssertionError('Preflight socket activity forbidden')
    sys.addaudithook(audit)
    try:
        with ExitStack() as stack:
            denied={}
            # Install stdlib guards BEFORE importing any project module.
            for target in ('socket.socket','socket.create_connection','http.client.HTTPSConnection','sqlite3.connect'):
                denied[target]=stack.enter_context(patch(target,side_effect=AssertionError('Preflight forbidden: '+target)))
            for target in ('benchmark.local_settings.read_setting','benchmark.providers.http_json.post_json'):
                denied[target]=stack.enter_context(patch(target,side_effect=AssertionError('Preflight forbidden: '+target)))
            for name in FILES:
                if name.endswith('.py'):compile((ROOT/name).read_text(),str(ROOT/name),'exec')
            completed.append('syntax')
            load_modules()
            controller_parameters=list(inspect.signature(op.controller.execute_unit).parameters)
            http_parameters=list(inspect.signature(op.http.HTTPAttempt.exchange).parameters)
            for target in tuple(dict.fromkeys(BOUNDARIES+READ_BOUNDARIES)):
                if target in denied or target.endswith('._ORIGINAL_HTTPS'):continue
                denied[target]=stack.enter_context(patch(target,side_effect=AssertionError('Preflight forbidden: '+target)))
            # Imports only; neither suite nor private installer is invoked.
            from scripts import shared_operator_v1 as cli
            from tests import test_shared_operator_v1 as tests
            completed.append('guarded_module_imports')
            import http.client as stdlib
            assert op.stdlib_http_client is stdlib and op._ORIGINAL_HTTPS is stdlib.HTTPSConnection
            tree=ast.parse((ROOT/op.SELF).read_text())
            assert not any(isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=='http' and x.attr=='client' for x in ast.walk(tree))
            completed.append('stdlib_alias_binding')
            expected=('get_manifest','start_unit','next_slot','connection','context','reserve','dispatch','complete','uncertain','not_sent','snapshot','close_unit')
            assert all(callable(getattr(op.Registry,n,None)) for n in expected)
            assert list(inspect.signature(op.Registry.reserve).parameters)==['self','iid','uid','slot','attempt','ctx']
            assert list(inspect.signature(op.Registry.context).parameters)==['self','m','slot','snap']
            assert controller_parameters==['reg','iid','uid','faults','credential_supplier']
            assert http_parameters==['self','iid','uid','slot','attempt','ctx']
            assert callable(cli.main) and len(unittest.defaultTestLoader.getTestCaseNames(tests.SharedOperatorTests))==20
            completed.append('controller_http_interfaces')
            assert not any((op._PRODUCTION_OPERATORS,op._PRODUCTION_TRANSPORTS,op._SYNTHETIC_OPERATORS,op._RUNNING,
                            op.owned._APPLICATION_INSTALLATIONS,op.owned._ISOLATED_INSTALLATIONS))
            completed.append('empty_actual_catalogues')
            try:op.run('ClinReason','uninstalled')
            except PermissionError:pass
            else:raise AssertionError('Public run was not refused')
            completed.append('public_entry_refusal')
            try:archive.producer_domain({'domain':'real-project','run_id':'caller-real','project_id':'ClinReason',
                'root':str(ROOT),'fixture_transport_only':False})
            except ValueError as exc:assert 'No authenticated actual' in str(exc)
            else:raise AssertionError('Caller real-domain flag accepted')
            completed.append('caller_real_archive_refusal')
            historical=preservation();completed.append('preserved_history')
            # Independently scan exact hash-pinned authoritative ledger bytes,
            # including UTF-16 representations; no SQLite connection or claim.
            ledgers=historical['actual_ledger_file_sha256'];assert len(ledgers)==24
            for name,want in ledgers.items():
                raw=(ROOT/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==want
                assert not any(uid.encode(enc) in raw for uid in op.NAMES for enc in ('utf-8','utf-16-le','utf-16-be'))
            absent=('data/audit/shared_operator_v1_started.json',str(op.BASE.relative_to(ROOT)),str(op.ORIGINS.relative_to(ROOT)))
            assert all(not (ROOT/n).exists() for n in absent)
            old=p.read(ROOT/'data/audit/shared_operator_v1_failed.json')
            assert old['tests_run']==old['synthetic_stores_created']==old['synthetic_attempts']==0 and old['guard_counters_installed'] is False
            reconciled={'run_ids':list(op.NAMES),'known_ledger_byte_inventories':24,'encodings':['utf-8','utf-16-le','utf-16-be'],
                'identity_matches':0,'absent_paths':list(absent),'prior_import_failure_receipt_preserved':True,'run_ids_available':True}
            completed.append('original_run_identity_reconciliation')
            snapshot=op.owned.baseline.current_snapshot()
            assert snapshot['cost']==old['actual_budget']['cost'] and snapshot['actual_ledger_file_sha256']==ledgers
            completed.append('read_only_budget')
            denied_counts={k:v.call_count for k,v in denied.items()}
            assert not any(denied_counts.values()) and not audit_violations
    except BaseException as exc:
        error={'type':type(exc).__name__,'message':str(exc)}
        if 'denied' in locals():denied_counts={k:v.call_count for k,v in denied.items()}
    finally:audit_active[0]=False
    success=completed==list(PREFLIGHT_CHECKS) and error is None
    print(json.dumps({'native_turn':TURN,'passed':success,'checks_planned':list(PREFLIGHT_CHECKS),'checks_passed':completed,
        'source_sha256':source,'forbidden_callbacks':denied_counts,'audit_violations':audit_violations,'preservation':historical,
        'identity_reconciliation':reconciled,'actual_budget':snapshot,'error':error,'lifecycles':0,'provider_calls':0,
        'new_cost_usd':'0.000000','no_automatic_repair_or_rerun':True},ensure_ascii=False),flush=True)
    if not success:raise SystemExit(1)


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
    load_modules()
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
    # Validate the passed guarded-import preflight BEFORE any product import.
    current={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in FILES}
    pre=json.loads((ROOT/(PREFIX+'_preflight.json')).read_text())
    assert pre['passed'] is True and pre['source_sha256']==current and pre['identity_reconciliation']['run_ids_available'] is True
    load_modules()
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
        'remaining_actual_prerequisites':'Complete real-history exclusions and authenticated actual installation/account/transport/price evidence; no actual supplier or provider compatibility tested.',
        'automatic_repair_rerun_resume_or_successor':False}
    print(json.dumps({'evidence':evidence,'test_log':log.getvalue()},ensure_ascii=False),flush=True)
    if not success:raise SystemExit(1)


if __name__=='__main__':
    if sys.argv[1:]==['--preflight']:preflight()
    elif sys.argv[1:]==['--reopen']:reopen()
    elif not sys.argv[1:]:main()
    else:raise SystemExit('Only one declared acceptance or --reopen is supported')
