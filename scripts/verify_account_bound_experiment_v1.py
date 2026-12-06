"""One finite offline acceptance; fail-fast, no repair/rerun/live admission."""
import ast
from contextlib import ExitStack
import hashlib
import io
import json
from pathlib import Path
import signal
import socket
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
PREFIX=ROOT/'data/audit/account_bound_experiment_v1'
FILES=('benchmark/partner_beta/owned_coordinator_v1.py','benchmark/partner_beta/shared_operator_v1.py',
       'benchmark/partner_beta/shared_archive_v1.py','benchmark/partner_beta/experimental_slots_v1.py',
       'scripts/beta_status_v1.py','tests/test_account_bound_experiment_v1.py','scripts/verify_account_bound_experiment_v1.py')


def main():
    plan=json.loads((ROOT/'data/audit/account_bound_experiment_v1_plan.json').read_text())
    started=Path(str(PREFIX)+'_started.json');receipt=Path(str(PREFIX)+'_verification.json')
    assert not started.exists() and not receipt.exists(),'One invocation only; stopped units are not rerunnable'
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    sources={n:digest(ROOT/n) for n in FILES}
    with started.open('x') as stream:json.dump({'native_turn':plan['native_turn'],'source_sha256':sources,'no_rerun':True},stream)
    began=time.monotonic();output={'native_turn':plan['native_turn'],'source_sha256':sources,'status':'started',
        'provider_calls':0,'new_cost_usd':'0.000000','real_financial_actions':0,'production_activation':False,
        'fresh_accounting':False,'preflight':[],'passed':0,'failed':0,'unrun':len(plan['acceptance']['methods'])}
    log=io.StringIO();tests=None;before={}
    def deadline(*_):raise TimeoutError('Declared 300-second acceptance limit')
    signal.signal(signal.SIGALRM,deadline);signal.alarm(plan['acceptance']['maximum_seconds'])
    try:
        for name in FILES:ast.parse((ROOT/name).read_text(),filename=name)
        output['preflight'].append('syntax')
        with ExitStack() as stack:
            for target in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting',
                           'benchmark.providers.http_json.post_json','benchmark.partner_beta.saved_extension_v1.secure_credential'):
                stack.enter_context(patch(target,side_effect=AssertionError('No live callback: '+target)))
            from tests import test_account_bound_experiment_v1 as tests
            from benchmark.partner_beta import shared_operator_v1 as op
            stack.enter_context(patch.object(op._ORIGINAL_HTTPS,'connect',side_effect=AssertionError('No real HTTPS')))
            assert callable(op.controller.execute_unit) and callable(op.http.HTTPAttempt.exchange)
            assert not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS and not op.owned._APPLICATION_INSTALLATIONS
            output['preflight'].append('guarded_imports_interfaces_closed_catalogues')
            baseline=json.loads((ROOT/'data/audit/owned_coordinator_v1_verified.json').read_text())['actual_budget']
            protected={**baseline['actual_ledger_file_sha256'],**baseline['evidence_sha256'],
                'data/audit/owned_coordinator_v1_verified.json':op.PARENT_SHA,
                'data/audit/shared_operator_v1_correction_verified.json':'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe',
                'benchmark/scoring_s36.py':'c6bf345cadd1afd9aea25ecb89069159cd084fdb6b540f9dd25f4299495dbe03'}
            before={n:digest(ROOT/n) for n in protected};assert before==protected,'Protected saved bytes changed'
            output['preflight'].append('protected_saved_bytes')
            suite=unittest.TestSuite(tests.IntegrationTests(name) for name in plan['acceptance']['methods'])
            result=unittest.TextTestRunner(stream=log,verbosity=2,failfast=True).run(suite)
            output.update(passed=result.testsRun-len(result.failures)-len(result.errors),failed=len(result.failures)+len(result.errors),
                          unrun=len(plan['acceptance']['methods'])-result.testsRun,status='passed' if result.wasSuccessful() else 'stopped_first_failure')
            assert {n:digest(ROOT/n) for n in before}==before,'Protected bytes changed during acceptance'
            assert {n:digest(ROOT/n) for n in FILES}==sources,'Implementation changed during acceptance'
            output['preserved_source_sha256']=before
    except BaseException as exc:
        output.update(status='stopped_first_failure',failure={'type':type(exc).__name__,'message':str(exc)})
    finally:
        signal.alarm(0);output.update(elapsed_seconds=round(time.monotonic()-began,6),log=log.getvalue(),
            tests={} if tests is None else tests.RESULTS,artifact_sha256={n:digest(ROOT/n) for n in FILES},
            no_repair_or_rerun=True,no_automatic_successor=True)
        with receipt.open('x') as stream:json.dump(output,stream,indent=2)
    print(json.dumps({k:v for k,v in output.items() if k not in ('source_sha256','preserved_source_sha256','artifact_sha256','tests')},indent=2))
    return 0 if output['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
