"""Focused maintained-path software integration, never an actual study rerun."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import time
import unittest
from unittest.mock import patch

from scripts.profile_semantic_readonly_v1 import ROOT, digest

PRIOR = 'data/audit/semantic_offline_reliability_v2_verified.json'
PRIOR_SHA = 'e6133250d9cb00bfc96ec0baa0398da88c0fdf7a8318261b25e670b0a8b99f57'
OUTPUT = 'data/audit/isolated_inventory_integration_v2_verified.json'


def main():
    target = ROOT/OUTPUT
    if target.exists(): raise ValueError('Preserve existing verification')
    if digest(ROOT/PRIOR) != PRIOR_SHA: raise ValueError('Accepted predecessor changed')
    prior = json.loads((ROOT/PRIOR).read_text())
    pins = {PRIOR:PRIOR_SHA, **prior['artifact_sha256'], **prior['preserved_sha256']}
    for name, sha in pins.items():
        if digest(ROOT/name) != sha: raise ValueError('Preserved source changed: '+name)
    from tests import test_isolated_inventory_binding_v2 as checks
    original_connect = sqlite3.connect; sql_count = [0]

    def isolated_sql(database, *args, **kwargs):
        name = str(database)
        if name.startswith('file:'): name = name[5:].split('?', 1)[0]
        path = Path(name).resolve()
        from tests.test_owned_coordinator_v1 import ROOTS
        if not any(path.is_relative_to(root) for root in ROOTS) or path.is_relative_to(ROOT):
            raise AssertionError('Only temporary isolated fixture SQLite')
        sql_count[0] += 1
        return original_connect(database, *args, **kwargs)

    start = time.perf_counter()
    with patch('sqlite3.connect', side_effect=isolated_sql):
        suite = unittest.TestLoader().loadTestsFromModule(checks)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    elapsed = time.perf_counter()-start
    if not result.wasSuccessful() or result.testsRun != 4: raise ValueError('Focused integrated tests failed')
    for name, sha in pins.items():
        if digest(ROOT/name) != sha: raise ValueError('Integration changed preserved file: '+name)
    for row in checks.RESULTS['integrated_comparison']:
        for name, sha in row['isolated_archive_sha256'].items():
            if digest(Path(name)) != sha: raise ValueError('Isolated archive changed')
    code = ['benchmark/partner_beta/isolated_inventory_binding_v2.py',
            'tests/test_isolated_inventory_binding_v2.py', 'scripts/verify_isolated_inventory_integration_v2.py']
    value = {'version':'isolated-inventory-integration-v2-verified',
        'verified_at':datetime.now(timezone.utc).isoformat(), 'tests_passed':result.testsRun,
        'seconds':elapsed, 'results':checks.RESULTS, 'isolated_sql_connections':sql_count[0],
        'source_sha256':{name:digest(ROOT/name) for name in code}, 'preserved_sha256':pins,
        'same_maintained_paths':['OwnedCoordinator._baseline','OwnedCoordinator._read',
            'atomic transaction/epoch guard','shared_operator_v1._execute',
            'gated_controller_v3.execute_unit','gated_http_v1.HTTPAttempt','shared_archive_v1.report'],
        'implementation':'Explicit temporary scanner/source binding only inside a registered synthetic root; extra source hashes and mode are bound before isolated admission.',
        'production_sources_changed':False, 'production_installation':False, 'real_ledger_mutations':0,
        'real_provider_calls':0, 'new_paid_units':0, 'new_spending_usd':'0.000000', 'new_reservations_usd':'0.000000',
        'historical_score_changes':0, 'rejected_google_salvaged':False,
        'budget_unchanged':{'new_epoch_held_usd':'2.000000','new_epoch_available_usd':'48.000000',
                            'old_liabilities_and_original_five_dollar_hold_retained':True},
        'limitations':['Synthetic local work-tree shape; not the real 34k-directory tree.',
            'One ordered pair, not statistical production performance or provider timing.',
            'Both full scans and all source/cutover/atomic/no-resend/financial checks remain.',
            'No provider output-contract work or schema-support claim in this increment.']}
    with target.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, sort_keys=True, indent=2); stream.write('\n')
    print(json.dumps({'receipt':OUTPUT,'sha256':digest(target),'tests':result.testsRun,
        'integrated':[{k:r[k] for k in ('mode','seconds','inventory_calls','inventory_seconds','inert_exchanges')}
                      for r in checks.RESULTS['integrated_comparison']],
        'real_provider_calls':0,'real_ledger_mutations':0,'preserved_pins':len(pins)},indent=2))


if __name__=='__main__':main()
