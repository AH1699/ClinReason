"""Preservation-only seal of the passed scoped lookup; no extraction or replay."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/real_history_protocol_lookup_v1'
VERIFIED_SHA = '5bb22751a11cb57f66f62f0bef5e582bf56b2cd99b8a2a5ab71c25f853678973'
PREFLIGHT_SHA = '50124fd8499035405e7c2c042d21c40319326efeffd95b3fdb1cd960b57dc466'


def sha(name): return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
def read(name): return json.loads((ROOT/name).read_bytes())


def main():
    out = ROOT/(PREFIX+'_closeout.json'); assert not out.exists()
    assert sha(PREFIX+'_verified.json') == VERIFIED_SHA
    assert sha(PREFIX+'_preflight.json') == PREFLIGHT_SHA
    verified, preflight = read(PREFIX+'_verified.json'), read(PREFIX+'_preflight.json')
    assert verified['passed'] and len(verified['checks_passed']) == 12
    assert preflight['passed'] and len(preflight['closure']) == 19
    assert sum(len(x['writer_bindings']) for x in preflight['closure']) == 83
    assert len(preflight['negative_cases']) == 176
    assert all(sha(n) == h for n, h in verified['artifact_sha256'].items())
    assert all(sha(n) == h for n, h in preflight['source_sha256'].items())
    mapping_name = 'data/audit/real_history_protocol_lookup_v1_prior_sources/manifest.json'
    assert sha(mapping_name) == '385dee41192121142dfa46c0940b85642c731c2a7ee958f784076d14656a0388'
    mapping = read(mapping_name); assert len(mapping['entries']) == 18
    for row in mapping['entries']:
        assert sha(row['archived']) == row['sha256']
        if row['original'] != 'scripts/real_history_reconciliation_v1.py':
            assert sha(row['original']) == row['sha256']
    original_mapping = read('data/audit/real_history_reconciliation_v1_failed_sources/manifest.json')
    assert len(original_mapping['entries']) == 12
    assert all(sha(row['archived']) == row['sha256'] for row in original_mapping['entries'])
    contrast_name = 'reports/offline_component_contrasts_v1/verification.json'
    assert sha(contrast_name) == 'c652d408a77a8bd69005a8d898e3fe21db7a3f2c87dcadbf8b4087c67090fbd4'
    contrast = read(contrast_name)
    assert all(sha(n) == h for n, h in {**contrast['source_sha256'], **contrast['artifacts_sha256']}.items())
    with ExitStack() as stack:
        imports = {n: stack.enter_context(patch(n, side_effect=AssertionError('No import I/O')))
                   for n in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect')}
        from scripts import verify_shared_operator_v1 as accepted
        accepted.load_modules()
        assert not any(x.call_count for x in imports.values())
    with accepted.guards(reading=True) as (denied, sql):
        preservation = accepted.preservation()
        assert preservation == verified['preservation']
        budget = accepted.op.owned.baseline.current_snapshot()
        assert budget['actual_ledger_file_sha256'] == verified['actual_budget']['actual_ledger_file_sha256']
        assert budget['cost'] == verified['actual_budget']['cost']
        shared_name = 'data/audit/shared_operator_v1_correction_verified.json'
        assert sha(shared_name) == 'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe'
        shared = read(shared_name)['artifact_sha256']
        assert len(shared) == 36 and all(sha(n) == h for n, h in shared.items())
        assert not any(sql.values()) and not any(x.call_count for x in denied.values())
    artifacts = [str(p.relative_to(ROOT)) for p in sorted(ROOT.glob(PREFIX+'*.json'))]
    artifacts += ['scripts/real_history_reconciliation_v1.py', 'scripts/verify_real_history_protocol_lookup_v1.py',
                  'scripts/seal_real_history_protocol_lookup_v1.py', 'docs/REAL_HISTORY_PROTOCOL_LOOKUP_V1_EN.md',
                  'docs/REAL_HISTORY_PROTOCOL_LOOKUP_V1_ZH.md', 'CURRENT_STATUS_REAL_HISTORY_PROTOCOL_LOOKUP_V1.md']
    result = {'native_turn': '01a1c357-0210-7a83-b534-6641b63abfc8', 'status': 'SCOPED_LOOKUP_VERIFIED_NO_RUNTIME_ADOPTION',
        'preflight_invocations': 1, 'verification_invocations': 1, 'preflight_checks_passed': 7,
        'contracts_verified': 19, 'writer_bindings_verified': 83, 'negative_authority_cases_rejected': 176,
        'extraction_checks_passed': 12, 'verification_receipt_sha256': VERIFIED_SHA,
        'artifact_sha256': {n: sha(n) for n in artifacts}, 'scoped_summary': read(PREFIX+'_summary.json'),
        'previous_failed_source_copies': 18, 'earlier_failed_source_copies': 12,
        'contrast_receipt_sha256': sha(contrast_name), 'shared_artifacts_preserved': 36,
        'preservation': preservation, 'actual_budget': budget,
        'closeout_import_callbacks': {n:x.call_count for n,x in imports.items()},
        'closeout_forbidden_callbacks': {n:x.call_count for n,x in denied.items()}, 'closeout_sql_connections': dict(sql),
        'project_history_complete': False, 'runtime_adopted': False, 'real_send_eligible': False,
        'historical_scores_changed': False, 'old_failures_relabelled': False,
        'new_calls': 0, 'new_lifecycles': 0, 'new_cost_usd': '0.000000',
        'new_reservations_usd': '0.000000', 'holds_released': False, 'automatic_successor': False}
    with out.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, sort_keys=True, indent=2); stream.write('\n')
    print(json.dumps({'receipt': str(out.relative_to(ROOT)), 'sha256': sha(str(out.relative_to(ROOT))),
                      'cost': budget['cost'], 'observed_at': budget['observed_at'], 'preserved_ledgers': 24}))


if __name__ == '__main__': main()
