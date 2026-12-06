"""One finite source/request policy check. Never a live readiness or spend test."""
import ast
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path
import signal
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
PREFIX=ROOT/'data/audit/source_data_reuse_v1'
FILES=('benchmark/partner_beta/owned_coordinator_v1.py','benchmark/partner_beta/experimental_slots_v1.py',
       'scripts/beta_status_v1.py','tests/test_source_data_reuse_v1.py','scripts/verify_source_data_reuse_v1.py')


def main():
    plan=json.loads(Path(str(PREFIX)+'_plan.json').read_text())
    start=Path(str(PREFIX)+'_started.json');receipt=Path(str(PREFIX)+'_verification.json')
    assert not start.exists() and not receipt.exists(),'One focused pass only; no retry'
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    sources={name:digest(ROOT/name) for name in FILES}
    with start.open('x') as f:json.dump({'native_turn':plan['native_turn'],'source_sha256':sources,'no_rerun':True},f)
    out={'native_turn':plan['native_turn'],'status':'started','passed':0,'failed':0,'unrun':4,
         'source_sha256':sources,'provider_calls':0,'new_cost_usd':'0.000000','real_financial_actions':0,
         'fresh_accounting':False,'production_activation':False}
    began=time.monotonic();log=io.StringIO();tests=None;callbacks={}
    def deadline(*_):raise TimeoutError('Focused policy check deadline')
    signal.signal(signal.SIGALRM,deadline);signal.alarm(plan['acceptance']['maximum_seconds'])
    try:
        for name in FILES:ast.parse((ROOT/name).read_text(),filename=name)
        old=json.loads((ROOT/'data/audit/financial_uncertainty_stop_v2_verification.json').read_text())
        pins={n:h for n,h in old['preserved_source_sha256'].items() if n not in plan['prior_source_sha256']}
        pins.update(plan['sealed_evidence'])
        for name,sha in plan['prior_source_sha256'].items():pins[plan['prior_archive_root']+'/'+name]=sha
        assert {n:digest(ROOT/n) for n in pins}==pins,'Prior evidence/ledger changed'
        with ExitStack() as stack:
            for target in ('socket.socket','socket.create_connection','http.client.HTTPSConnection',
                           'benchmark.local_settings.read_setting','benchmark.providers.http_json.post_json',
                           'benchmark.partner_beta.saved_extension_v1.secure_credential',
                           'benchmark.partner_beta.saved_judge_v2.secure_credential',
                           'benchmark.partner_beta.canonical_contract_v2.current_snapshot'):
                callbacks[target]=stack.enter_context(patch(target,side_effect=AssertionError('Forbidden callback: '+target)))
            from tests import test_source_data_reuse_v1 as tests
            op=tests.op
            callbacks['maintained_http_exchange']=stack.enter_context(patch.object(op.http.HTTPAttempt,'exchange',side_effect=AssertionError('No HTTP in policy test')))
            callbacks['runtime_supplier']=stack.enter_context(patch.object(op.Runtime,'credential_supplier',side_effect=AssertionError('No supplier in policy test')))
            assert not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and not op.owned._APPLICATION_INSTALLATIONS
            suite=unittest.TestSuite(tests.SourceDataTests(name) for name in plan['acceptance']['methods'])
            result=unittest.TextTestRunner(stream=log,verbosity=2,failfast=True).run(suite)
            out.update(passed=result.testsRun-len(result.failures)-len(result.errors),failed=len(result.failures)+len(result.errors),
                       unrun=4-result.testsRun,status='passed' if result.wasSuccessful() else 'stopped_first_failure')
            assert {n:digest(ROOT/n) for n in pins}==pins,'Historical evidence changed during focused pass'
            assert {n:digest(ROOT/n) for n in FILES}==sources,'Source changed during focused pass'
            assert not any(mock.call_count for mock in callbacks.values()),'Forbidden callback attempted'
            assert all(v['inert_http_calls']==v['inert_supplier_calls']==0 for v in tests.RESULTS.values()),'Unexpected fixture send'
            assert not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and not op.owned._APPLICATION_INSTALLATIONS
            out['preserved_source_sha256']=pins
    except BaseException as exc:
        out.update(status='stopped_first_failure',failure={'type':type(exc).__name__,'message':str(exc)})
    finally:
        signal.alarm(0)
        out.update(elapsed_seconds=round(time.monotonic()-began,6),log=log.getvalue(),
                   tests={} if tests is None else tests.RESULTS,forbidden_callback_counts={k:v.call_count for k,v in callbacks.items()},
                   artifact_sha256={n:digest(ROOT/n) for n in FILES},no_repair_or_rerun=True,no_automatic_successor=True)
        with receipt.open('x') as f:json.dump(out,f,indent=2)
    print(json.dumps({k:v for k,v in out.items() if k not in ('source_sha256','artifact_sha256','preserved_source_sha256','tests')},indent=2))
    return 0 if out['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
