"""Verify maintained qv3 seams and one saved-review assessment OFFLINE.

Default reruns tests without writing artifacts. --seal creates one receipt and
the targeted assessment only, never a runtime installation or paid unit.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]
PRIOR='data/audit/quote_saved_readout_v1_verified.json'
PRIOR_SHA='801ab7336c6db66a9193021b0885657a30ca96ea1ba5839e57efc9429c0d1041'
OUTPUT='data/audit/quote_runner_v1_verified.json'
ASSESSMENT='data/audit/saved_minimax_review_assessment_v1.json'


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def check(pins):
    for name,want in pins.items():
        if digest(ROOT/name)!=want:raise ValueError('Preserved evidence changed: '+name)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--seal',action='store_true');args=parser.parse_args()
    if args.seal and any((ROOT/n).exists() for n in (OUTPUT,ASSESSMENT)):raise ValueError('Preserve existing artifacts')
    if digest(ROOT/PRIOR)!=PRIOR_SHA:raise ValueError('Independent prior verification changed')
    prior=json.loads((ROOT/PRIOR).read_text())
    pins={PRIOR:PRIOR_SHA,**prior['preserved_sha256'],**prior['artifact_sha256'],**prior['copy_sha256']}
    check(pins)
    if (ROOT/OUTPUT).exists():check(json.loads((ROOT/OUTPUT).read_text())['artifact_sha256'])
    from tests import test_quote_runner_v1 as checks
    from tests.test_owned_coordinator_v1 import ROOTS
    from scripts import assess_saved_minimax_review_v1 as assessment
    connect=sqlite3.connect;sql={'isolated':0,'saved_source_readonly':0};network=[0];path_open=Path.open
    allowed_archive=ROOT/'data/fixtures/shared_operator_v1/semantic-development-unit-v1-001/execution.sqlite'
    def scoped_sql(database,*a,**kw):
        name=str(database);path=Path(unquote(name[5:].split('?',1)[0]) if name.startswith('file:') else name).resolve()
        if path==allowed_archive and name.endswith('?mode=ro&immutable=1') and kw.get('uri'):
            sql['saved_source_readonly']+=1
        elif not path.is_relative_to(ROOT) and any(path.is_relative_to(root) for root in ROOTS):sql['isolated']+=1
        else:raise AssertionError('No actual project ledger SQL or unscoped database')
        return connect(database,*a,**kw)
    def forbidden(*a,**kw):network[0]+=1;raise AssertionError('No network/credential access')
    def safe_open(path,*a,**kw):
        if any(p.startswith('.env') or p in ('.aws','.ssh') for p in Path(path).parts):raise AssertionError('No secret file access')
        return path_open(path,*a,**kw)
    with patch('sqlite3.connect',side_effect=scoped_sql),patch('socket.socket',side_effect=forbidden), \
         patch('socket.create_connection',side_effect=forbidden),patch('socket.getaddrinfo',side_effect=forbidden), \
         patch('benchmark.local_settings.read_setting',side_effect=forbidden),patch.object(Path,'open',safe_open):
        suite=unittest.TestLoader().loadTestsFromNames(['tests.test_quote_runner_v1',
            'tests.test_saved_minimax_review_assessment_v1','tests.test_beta_saved_scores_v1','tests.test_semantic_terminal_readout_v1'])
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful() or result.testsRun!=16:raise ValueError('Focused verification failed; no seal or admission')
        source=assessment.build()
    check(pins)
    if network[0]:raise AssertionError('Unexpected provider/credential attempt')
    if args.seal:
        with (ROOT/ASSESSMENT).open('x',encoding='utf-8') as stream:
            json.dump(source,stream,ensure_ascii=False,sort_keys=True,indent=2);stream.write('\n')
        artifacts=['benchmark/partner_beta/quote_runner_v1.py','tests/test_quote_runner_v1.py',
            'scripts/assess_saved_minimax_review_v1.py','tests/test_saved_minimax_review_assessment_v1.py',
            'scripts/verify_quote_runner_v1.py','docs/QUOTE_RUNNER_AND_SAVED_REVIEW_V1_EN.md',
            'docs/QUOTE_RUNNER_AND_SAVED_REVIEW_V1_ZH.md','CURRENT_STATUS_QUOTE_RUNNER_V1.md',ASSESSMENT]
        value={'version':'maintained-quote-runner-v1-offline-verified','verified_at':datetime.now(timezone.utc).isoformat(),
            'tests_passed':result.testsRun,'runner_tests':5,'saved_source_assessment_tests':3,'old_readout_regressions':8,
            'results':checks.RESULTS,'sql_connections':sql,
            'same_maintained_paths':['controller.execute_unit','HTTPAttempt.exchange','OwnedCoordinator atomic lifecycle',
                'Runtime.observe_connection','Registry capture and authenticated archive projection'],
            'versioned_seams':['context','evaluate','validate','source bindings','Registry.capture_wire','archive.exchanges','archive.report'],
            'production_shaped_seams_not_installer':True,'actual_admission':False,'new_paid_units':0,
            'real_provider_calls':0,'credential_reads':0,'actual_ledger_mutations':0,
            'new_spending_usd':'0.000000','new_reservations_usd':'0.000000',
            'source_generations_and_old_plans_preserved':True,'cutover_not_latest_parent':True,
            'saved_review_assessment':{'artifact':ASSESSMENT,'dispatch_eligible':False,
                'original_minimax_claims':0,'original_minimax_exchange_events':0,
                'exact_exclusion_intersections':source['retained_exclusion_check']['exact_intersections'],
                'policy_boundary':source['concrete_policy_conflicts']},
            'budget_unchanged':{'new_epoch_held_usd':'2.000000','new_epoch_available_usd':'48.000000',
                'old_liabilities_and_original_five_dollar_hold_retained':True},
            'initial_fixture_corrections':['Reuse immutable cutover instead of trying to create it again.',
                'Include required MiniMax object field in newly authored inert response; never repair old responses.'],
            'historical_scores_changed':False,'old_google_repaired':False,'scanner_or_holdout_changed':False,
            'preserved_sha256':pins,'artifact_sha256':{n:digest(ROOT/n) for n in artifacts},
            'limitations':['No live schema/provider or clinical/general reliability claim.',
                'Standard HTTPS check uses supplied test claim and inert lower request spy, not actual admission.',
                'Single saved-answer review needs a separately versioned source/allowance/history/supplier contract.',
                'Exact exclusion nonintersection is not new-scope/global history clearance.',
                'No current price or credential admission was sought because no eligible unit was constructed.']}
        with (ROOT/OUTPUT).open('x',encoding='utf-8') as stream:
            json.dump(value,stream,ensure_ascii=False,sort_keys=True,indent=2);stream.write('\n')
    print(json.dumps({'tests_passed':result.testsRun,'preserved_files':len(pins),'provider_calls':0,
        'single_saved_review_dispatch_eligible':False,'wrote_receipt':args.seal,
        'receipt_sha256':digest(ROOT/OUTPUT) if (ROOT/OUTPUT).exists() else None},indent=2))


if __name__=='__main__':main()
