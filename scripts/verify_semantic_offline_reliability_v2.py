"""Verify new offline software prototypes only; no closed study/runner suite."""
from contextlib import ExitStack
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from scripts.profile_semantic_readonly_v1 import ROOT, CLOSEOUT, CLOSEOUT_SHA, digest
from benchmark.partner_beta import semantic_quote_contract_v2 as contract

RECEIPT = 'data/audit/semantic_offline_reliability_v2_verified.json'
EXAMPLE = 'data/proposals/semantic_quote_contract_v2_example.json'
SCHEMA = 'data/proposals/semantic_quote_contract_v2_schema.json'


def write_new(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2); stream.write('\n')


def main():
    if any((ROOT/n).exists() for n in (RECEIPT, EXAMPLE, SCHEMA)):
        raise ValueError('Preserve existing verification and examples')
    if digest(ROOT/CLOSEOUT) != CLOSEOUT_SHA: raise ValueError('Closed run changed')
    closed = json.loads((ROOT/CLOSEOUT).read_text())
    profile_path = 'data/audit/semantic_readonly_profile_v1.json'
    measure_path = 'data/audit/inventory_scan_v2_measurement.json'
    profile = json.loads((ROOT/profile_path).read_text()); measured = json.loads((ROOT/measure_path).read_text())
    if not profile['passed'] or not measured['passed'] or profile['errors'] or measured['errors']:
        raise ValueError('Measurements incomplete')
    for measurement in (profile, measured):
        if measurement['violations'] or any(measurement['denied_calls'].values()):
            raise ValueError('Measurement violated read-only bounds')
    if digest(ROOT/'scripts/profile_semantic_readonly_v1.py') != profile['source_sha256'] or \
            digest(ROOT/'scripts/measure_inventory_scan_v2.py') != measured['script_sha256'] or \
            digest(ROOT/'benchmark/partner_beta/inventory_scan_prototype_v2.py') != measured['prototype_sha256']:
        raise ValueError('Measured source changed')
    pins = {**measured['preserved_sha256'], **closed['archive']['source_sha256'], CLOSEOUT: CLOSEOUT_SHA}
    for name, sha in pins.items():
        if digest(ROOT/name) != sha: raise ValueError('Sealed file changed: '+name)
    original_connect = sqlite3.connect; connections = []
    allowed_db = str(Path(closed['archive']['directory'])/'execution.sqlite')

    def readonly(database, *args, **kwargs):
        wanted = Path(allowed_db).as_uri()+'?mode=ro&immutable=1'
        if database != wanted or kwargs.get('uri') is not True: raise AssertionError('Only disclosed immutable failure fixture SQLite')
        connections.append(database)
        return original_connect(database, *args, **kwargs)

    denied = {}
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator._write'):
            denied[name] = stack.enter_context(patch(name, side_effect=AssertionError('Offline-only prototypes')))
        stack.enter_context(patch('sqlite3.connect', side_effect=readonly))
        names = ('tests.test_semantic_quote_contract_v2', 'tests.test_inventory_scan_prototype_v2')
        tests = unittest.TextTestRunner(verbosity=2).run(unittest.TestLoader().loadTestsFromNames(names))
        if not tests.wasSuccessful() or tests.testsRun != 20: raise ValueError('New prototype tests failed')
        from tests.test_semantic_quote_contract_v2 import authored, encoded
        item, proposed = authored()
        example = {'fixture_kind': 'authored_software_example_not_provider_result_or_clinical_gold',
                   'input': item, 'reviewer_id': 'authored-software-fixture', 'proposed_output': proposed,
                   'compiled': contract.compile_proposal(item, 'authored-software-fixture', encoded(proposed)),
                   'paid_calls': 0, 'adopted': False, 'historical_score_changed': False}
        schema = contract.schema(item, 'authored-software-fixture')
    if any(m.call_count for m in denied.values()): raise ValueError('Forbidden call during validation')
    for name, sha in pins.items():
        if digest(ROOT/name) != sha: raise ValueError('Offline tests changed sealed file: '+name)
    write_new(ROOT/EXAMPLE, example); write_new(ROOT/SCHEMA, schema)
    names = ['benchmark/partner_beta/semantic_quote_contract_v2.py', 'benchmark/partner_beta/inventory_scan_prototype_v2.py',
             'tests/test_semantic_quote_contract_v2.py', 'tests/test_inventory_scan_prototype_v2.py',
             'scripts/profile_semantic_readonly_v1.py', 'scripts/measure_inventory_scan_v2.py',
             'scripts/verify_semantic_offline_reliability_v2.py',
             'docs/SEMANTIC_OFFLINE_RELIABILITY_V2_EN.md', 'docs/SEMANTIC_OFFLINE_RELIABILITY_V2_ZH.md',
             'CURRENT_STATUS_SEMANTIC_OFFLINE_RELIABILITY_V2.md', profile_path, measure_path, EXAMPLE, SCHEMA]
    totals = {scanner: sum(v['seconds'] for v in measured['results'] if v['scanner']==scanner)
              for scanner in ('original', 'prototype_not_adopted')}
    value = {'version': 'semantic-offline-reliability-v2-verified',
             'verified_at': datetime.now(timezone.utc).isoformat(), 'tests_passed': tests.testsRun,
             'test_scope': 'new software contracts and isolated directory mechanics only',
             'read_only_profile_seconds': profile['seconds'], 'inventory_measurement_totals': totals,
             'inventory_comparison_equal': all(r['inventory']==measured['results'][0]['inventory'] for r in measured['results']),
             'provider_calls': 0, 'new_paid_units': 0, 'benchmark_lifecycles': 0,
             'ledger_mutations': 0, 'score_changes': 0, 'old_failure_repaired': False,
             'runtime_installed': False, 'original_protocol_or_evaluator_modified': False,
             'new_estimated_spending_usd': '0.000000', 'new_reservations_usd': '0.000000',
             'unchanged_closeout_budget': {'retained_new_epoch_usd': '2.000000', 'available_new_epoch_usd': '48.000000',
                                          'original_five_dollar_hold_retained': True, 'invoice_claim': False},
             'preserved_sha256': pins, 'artifact_sha256': {n:digest(ROOT/n) for n in names},
             'disclosed_saved_failure': {'run_id': closed['run_id'], 'slot': 1,
                  'output_text_sha256': '581f2b4f89cafbaece5254bfbdf066dfee9e3cbf2c2109ffd9e9a6651bd93027',
                  'purpose': 'negative software fixture only; not clinical gold or prospective validation'},
             'denied_calls': {n:m.call_count for n,m in denied.items()},
             'immutable_failure_fixture_reads': len(connections),
             'remaining_boundary': 'No provider compliance evidence or source-bound runner integration; both prototypes remain unadopted.'}
    write_new(ROOT/RECEIPT, value)
    print(json.dumps({'receipt': RECEIPT, 'sha256': digest(ROOT/RECEIPT), 'tests': tests.testsRun,
                      'new_cost_usd': '0.000000', 'inventory_totals': totals,
                      'preserved_files_checked': len(pins)}, indent=2))


if __name__ == '__main__': main()
