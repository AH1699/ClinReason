"""Verify only the new maintained-path software integration and saved scores."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
PRIOR='data/audit/semantic_quote_provider_v3_verified.json'
PRIOR_SHA='20b074ab4000c7147628922be4066d64d27c74876c0c79aed310c480078cb1ed'
OUTPUT='data/audit/isolated_quote_integration_v3_verified.json'


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if (ROOT/OUTPUT).exists():raise ValueError('Preserve existing verification')
    if digest(ROOT/PRIOR)!=PRIOR_SHA:raise ValueError('Accepted codec receipt changed')
    prior=json.loads((ROOT/PRIOR).read_text())
    pins={PRIOR:PRIOR_SHA,**prior['preserved_sha256'],**prior['artifact_sha256']}
    for name,sha in pins.items():
        if digest(ROOT/name)!=sha:raise ValueError('Preserved file changed: '+name)
    from tests import test_isolated_quote_binding_v3 as checks
    connect=sqlite3.connect;connections=[0]
    def isolated_sql(database,*args,**kwargs):
        name=str(database)
        if name.startswith('file:'):name=name[5:].split('?',1)[0]
        path=Path(name).resolve()
        from tests.test_owned_coordinator_v1 import ROOTS
        if not any(path.is_relative_to(root) for root in ROOTS) or path.is_relative_to(ROOT):
            raise AssertionError('Only maintained temporary isolated SQLite')
        connections[0]+=1
        return connect(database,*args,**kwargs)
    with patch('sqlite3.connect',side_effect=isolated_sql):
        suite=unittest.TestLoader().loadTestsFromNames(['tests.test_isolated_quote_binding_v3','tests.test_beta_saved_scores_v1'])
        result=unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.testsRun!=9:raise ValueError('Focused integration failed; do not seal')
    for name,sha in pins.items():
        if digest(ROOT/name)!=sha:raise ValueError('Integration changed preserved file: '+name)
    for row in checks.RESULTS.values():
        for name,sha in row.get('archive_sha256',{}).items():
            if digest(Path(name))!=sha:raise ValueError('Isolated archive changed')
    artifacts=['benchmark/partner_beta/isolated_quote_binding_v3.py','tests/test_isolated_quote_binding_v3.py',
        'scripts/verify_isolated_quote_integration_v3.py','docs/ISOLATED_QUOTE_INTEGRATION_V3_EN.md',
        'docs/ISOLATED_QUOTE_INTEGRATION_V3_ZH.md','CURRENT_STATUS_ISOLATED_QUOTE_INTEGRATION_V3.md']
    value={'version':'isolated-quote-integration-v3-verified','verified_at':datetime.now(timezone.utc).isoformat(),
        'tests_passed':result.testsRun,'scope':'Six maintained-path software tests and three saved category/missing-score regressions',
        'results':checks.RESULTS,'temporary_sql_connections':connections[0],
        'inert_wire_exchanges':sum(v.get('inert_exchanges',0) for v in checks.RESULTS.values()),
        'http_attempts':sum(v.get('http_attempts',0) for v in checks.RESULTS.values()),
        'same_unchanged_paths':['HTTPAttempt.exchange','controller.execute_unit','OwnedCoordinator atomic claims/dispatch/send',
            'Runtime.observe_connection (test fault injection only)','authenticated archive loader/report'],
        'versioned_seams':['context','evaluate','validate','sources','Registry.capture_wire','archive.exchanges'],
        'header_policy':'Exact incoming sender headers; only pinned nonsecret headers added before same inert sender; archive rechecks.',
        'input_key_order':'Canonicalized before initial composition; no text/hash/semantic normalization.',
        'real_provider_calls':0,'new_paid_units':0,'new_spending_usd':'0.000000','new_reservations_usd':'0.000000',
        'actual_ledger_mutations':0,'historical_score_changes':0,'old_google_repaired':False,
        'production_installation':False,'live_scanner_changed':False,'semantic_accuracy_established':False,
        'budget_unchanged':{'new_epoch_held_usd':'2.000000','new_epoch_available_usd':'48.000000',
                            'old_liabilities_and_original_five_dollar_hold_retained':True},
        'preserved_sha256':pins,'artifact_sha256':{n:digest(ROOT/n) for n in artifacts},
        'limitations':['Only temporary registered synthetic routes/accounts and fabricated envelopes.',
            'No live provider/schema/semantic verification or production activation.',
            'Fixture price/token scenarios are not live billing bounds or invoices.',
            'Native archive replay needs this exact isolated binding active; no production replay migration.']}
    with (ROOT/OUTPUT).open('x',encoding='utf-8') as stream:
        json.dump(value,stream,ensure_ascii=False,sort_keys=True,indent=2);stream.write('\n')
    print(json.dumps({'receipt':OUTPUT,'sha256':digest(ROOT/OUTPUT),'tests_passed':result.testsRun,
                      'preserved_files':len(pins),'inert_wire_exchanges':value['inert_wire_exchanges'],
                      'http_attempts':value['http_attempts'],'real_provider_calls':0},indent=2))


if __name__=='__main__':main()
