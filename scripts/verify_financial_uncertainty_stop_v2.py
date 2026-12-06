"""New test-expectation regression identity; product sources remain unchanged."""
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
PREFIX=ROOT/'data/audit/financial_uncertainty_stop_v2'
FILES=('benchmark/partner_beta/owned_coordinator_v1.py','benchmark/partner_beta/shared_operator_v1.py',
       'benchmark/partner_beta/experimental_slots_v1.py','scripts/beta_status_v1.py',
       'tests/test_financial_uncertainty_stop_v1.py','scripts/verify_financial_uncertainty_stop_v2.py')


def main():
    plan=json.loads(Path(str(PREFIX)+'_plan.json').read_text())
    start=Path(str(PREFIX)+'_started.json');receipt=Path(str(PREFIX)+'_verification.json')
    assert not start.exists() and not receipt.exists(),'One regression only, no retries'
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    sources={name:digest(ROOT/name) for name in FILES}
    with start.open('x') as stream:json.dump({'native_turn':plan['native_turn'],'source_sha256':sources,'no_rerun':True},stream)
    out={'native_turn':plan['native_turn'],'status':'started','passed':0,'failed':0,'unrun':4,
         'source_sha256':sources,'provider_calls':0,'new_cost_usd':'0.000000','real_financial_actions':0,
         'fresh_accounting':False,'production_activation':False,'preflight':[]}
    began=time.monotonic();log=io.StringIO();tests=None;callbacks={}
    def deadline(*_):raise TimeoutError('Declared targeted regression deadline')
    signal.signal(signal.SIGALRM,deadline);signal.alarm(plan['acceptance']['maximum_seconds'])
    try:
        for name in FILES:ast.parse((ROOT/name).read_text(),filename=name)
        out['preflight'].append('syntax')
        with ExitStack() as stack:
            for target in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting',
                           'benchmark.providers.http_json.post_json','benchmark.partner_beta.saved_extension_v1.secure_credential'):
                callbacks[target]=stack.enter_context(patch(target,side_effect=AssertionError('Forbidden live callback: '+target)))
            from tests import test_financial_uncertainty_stop_v1 as tests
            op=tests.op
            callbacks['real_https_connect']=stack.enter_context(patch.object(op._ORIGINAL_HTTPS,'connect',side_effect=AssertionError('No real HTTPS')))
            assert callable(op.http.HTTPAttempt.exchange) and callable(op.owned.OwnedCoordinator._advance)
            assert not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and not op.owned._APPLICATION_INSTALLATIONS
            out['preflight'].append('imports_interfaces_empty_actual_catalogues')
            old=json.loads((ROOT/'data/audit/financial_uncertainty_stop_v1_verification.json').read_text())
            pins={**old['preserved_source_sha256'],**plan['sealed_evidence'],**plan['product_source_sha256']}
            for name,sha in plan['prior_source_sha256'].items():pins[plan['prior_archive_root']+'/'+name]=sha
            assert {name:digest(ROOT/name) for name in pins}==pins,'Protected saved evidence changed'
            out['preflight'].append('unchanged_product_sealed_evidence_archives_and_24_ledger_hashes')
            suite=unittest.TestSuite(tests.FinancialStopTests(name) for name in plan['acceptance']['methods'])
            result=unittest.TextTestRunner(stream=log,verbosity=2,failfast=True).run(suite)
            out.update(passed=result.testsRun-len(result.failures)-len(result.errors),failed=len(result.failures)+len(result.errors),
                       unrun=4-result.testsRun,status='passed' if result.wasSuccessful() else 'stopped_first_failure')
            assert {name:digest(ROOT/name) for name in pins}==pins,'Protected bytes changed during regression'
            assert {name:digest(ROOT/name) for name in FILES}==sources,'Implementation changed during regression'
            assert not any(mock.call_count for mock in callbacks.values()),'Forbidden callback attempted'
            for kind in ('inert_http_calls','inert_supplier_calls'):
                assert sum(row[kind] for row in tests.RESULTS.values())<=plan['acceptance']['maximum_'+kind],'Declared callback limit exceeded'
            out['preserved_source_sha256']=pins
            out['product_implementation_unchanged']=True
    except BaseException as exc:
        out.update(status='stopped_first_failure',failure={'type':type(exc).__name__,'message':str(exc)})
    finally:
        signal.alarm(0)
        out.update(elapsed_seconds=round(time.monotonic()-began,6),log=log.getvalue(),
                   tests={} if tests is None else tests.RESULTS,forbidden_callback_counts={k:v.call_count for k,v in callbacks.items()},
                   artifact_sha256={name:digest(ROOT/name) for name in FILES},no_repair_or_rerun=True,no_automatic_successor=True)
        with receipt.open('x') as stream:json.dump(out,stream,indent=2)
    print(json.dumps({k:v for k,v in out.items() if k not in ('source_sha256','artifact_sha256','preserved_source_sha256','tests')},indent=2))
    return 0 if out['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
