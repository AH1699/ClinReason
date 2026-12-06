"""Focused OFFLINE verification; --seal freezes a proposal, never sends it."""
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
PRIOR='data/audit/quote_runner_v1_verified.json'
PRIOR_SHA='ade1e2af34c7f0bfd9728595bb22925f59ea6c7e3dfefe5c6066cf74b8475536'


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--seal',action='store_true');args=parser.parse_args()
    from benchmark.partner_beta import accepted_review_live_v1 as live
    from tests import test_accepted_review_runner_v1 as tests
    from tests.test_owned_coordinator_v1 import ROOTS
    if args.seal and any((ROOT/n).exists() for n in (live.READY,live.VERIFIED)):raise ValueError('No overwrite/reprepare')
    if digest(ROOT/PRIOR)!=PRIOR_SHA:raise ValueError('Prior independent receipt changed')
    prior=json.loads((ROOT/PRIOR).read_text());pins={PRIOR:PRIOR_SHA,**prior['preserved_sha256'],**prior['artifact_sha256']}
    def check():
        for n,h in pins.items():
            if digest(ROOT/n)!=h:raise ValueError('Preserved evidence changed: '+n)
    check();connect=sqlite3.connect;path_open=Path.open;sql={'isolated':0,'immutable_source':0,'actual_ledger_readonly':0};attempts=[0]
    source_db=ROOT/'data/fixtures/shared_operator_v1/semantic-development-unit-v1-001/execution.sqlite'
    actual=ROOT/live.c.OWNED
    def scoped_sql(database,*a,**kw):
        value=str(database);path=Path(unquote(value[5:].split('?',1)[0]) if value.startswith('file:') else value).resolve()
        if path in (source_db,actual) and value.endswith('?mode=ro&immutable=1') and kw.get('uri'):
            sql['immutable_source' if path==source_db else 'actual_ledger_readonly']+=1
        elif not path.is_relative_to(ROOT) and any(path.is_relative_to(root) for root in ROOTS):sql['isolated']+=1
        else:raise AssertionError('Unscoped/writable actual SQL forbidden')
        return connect(database,*a,**kw)
    def forbidden(*a,**kw):attempts[0]+=1;raise AssertionError('Offline verification: no network or credentials')
    def safe_open(path,*a,**kw):
        if any(part.startswith('.env') or part in ('.aws','.ssh') for part in Path(path).parts):raise AssertionError('No credential file reads')
        return path_open(path,*a,**kw)
    with patch('sqlite3.connect',side_effect=scoped_sql),patch('socket.socket',side_effect=forbidden), \
         patch('socket.create_connection',side_effect=forbidden),patch('socket.getaddrinfo',side_effect=forbidden), \
         patch('benchmark.local_settings.read_setting',side_effect=forbidden),patch.object(Path,'open',safe_open):
        suite=unittest.TestLoader().loadTestsFromNames(['tests.test_accepted_review_runner_v1','tests.test_quote_runner_v1',
            'tests.test_beta_saved_scores_v1','tests.test_semantic_terminal_readout_v1'])
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful() or result.testsRun!=20:raise ValueError('Focused tests failed; no seal/admission')
        with live.r.active():
            ready=live.prepare() if args.seal else live.build()
            if args.seal:live.validate(ready)
    check()
    if attempts[0]:raise AssertionError('Forbidden network/key attempt')
    if args.seal:
        artifacts=[live.SELF,live.r.SELF,live.r.source.SELF,live.supplier.SELF,live.PRICES,
            'tests/test_accepted_review_runner_v1.py','scripts/verify_accepted_review_v1.py',
            'docs/ACCEPTED_REVIEW_V1_EN.md','docs/ACCEPTED_REVIEW_V1_ZH.md','CURRENT_STATUS_ACCEPTED_REVIEW_V1.md',
            live.READY]+[live.ref(n,v)['path'] for n,v in ready['files'].items()]
        value={'version':'accepted-single-review-offline-acceptance-v1','status':'offline_verified_no_admission',
            'verified_at':datetime.now(timezone.utc).isoformat(),'tests_passed':result.testsRun,
            'single_review_tests':7,'maintained_quote_tests':5,'legacy_readout_tests':8,
            'test_results':tests.RESULTS,'sql_connections':sql,'ready_sha256':digest(ROOT/live.READY),
            'original_identity_preserved':True,'closed_unit_preserved':True,'separate_review_denominators':True,
            'cutover_distinct_from_latest_parent':ready['latest_parent_not_original_cutover'],
            'quote':ready['quote'],'outer_reservation_proposal_usd':'0.230000','admission_not_yet_made':True,
            'actual_ledger_writes':0,'provider_calls':0,'credential_reads':0,'new_spending_usd':'0.000000','new_reservations_usd':'0.000000',
            'current_held_usd':'2.000000','current_available_usd':'48.000000','old_five_dollar_hold_retained':True,
            'preserved_sha256':pins,'artifact_sha256':{n:digest(ROOT/n) for n in artifacts},
            'not_claimed':['clinical validation','independent two-review validation','new patient response',
                           'score adoption','model ranking','provider contract acceptance before live outcome']}
        live.op._new(ROOT/live.VERIFIED,value)
    print(json.dumps({'tests_passed':result.testsRun,'preserved_files':len(pins),'sql':sql,
        'paid_calls':0,'proposal_written':args.seal,'ready_sha256':digest(ROOT/live.READY) if args.seal else None,
        'receipt_sha256':digest(ROOT/live.VERIFIED) if args.seal else None},indent=2))


if __name__=='__main__':main()
