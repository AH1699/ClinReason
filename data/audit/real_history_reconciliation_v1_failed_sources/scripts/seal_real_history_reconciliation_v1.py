"""Preservation-only closeout. Does not import or retry the failed inspector."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/real_history_reconciliation_v1'


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = ROOT / (PREFIX + '_closeout.json'); assert not out.exists()
    failure = ROOT / (PREFIX + '_failed.json')
    assert digest(failure) == 'cdfeae5d31a81eec43e6b7d183fad48f8799e2b8964b861fc59ee04ef562aca6'
    failed = json.loads(failure.read_bytes()); partial = json.loads((ROOT / (PREFIX + '_failed_partial.json')).read_bytes())
    assert failed['passed'] is False and len(failed['checks_passed']) == 2
    assert all(not (ROOT / (PREFIX + suffix)).exists() for suffix in ('_verified.json', '_requests.json', '_exclusions.json', '_summary.json'))
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect'):
            stack.enter_context(patch(name, side_effect=AssertionError('No import I/O')))
        from scripts import verify_shared_operator_v1 as accepted
        accepted.load_modules()
    with accepted.guards(reading=True) as (denied, sql):
        preservation = accepted.preservation(); budget = accepted.op.owned.baseline.current_snapshot()
        assert budget['actual_ledger_file_sha256'] == preservation['actual_ledger_file_sha256']
        accepted_receipt = ROOT / 'data/audit/shared_operator_v1_correction_verified.json'
        assert digest(accepted_receipt) == 'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe'
        pins = json.loads(accepted_receipt.read_bytes())['artifact_sha256']
        assert len(pins) == 36 and all(digest(ROOT / n) == h for n, h in pins.items())
        profile = ROOT / 'data/audit/shared_operator_v1_profile_closeout.json'
        assert digest(profile) == '6b539ac6daabd865792c3df5e9f2054350908ffb6a54df20bf1123023effd174'
        assert not any(sql.values()) and not any(m.call_count for m in denied.values())
    evidence_path = ROOT / 'work/s94-runs/245b0cda-5396-4cb1-8261-c32848f74592/events/0001/payload.json'
    raw = evidence_path.read_bytes(); normalized = json.dumps(json.loads(raw), ensure_ascii=False,
        sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    reservation_path = evidence_path.parent / 'reservation.json'
    reservation = json.loads(reservation_path.read_bytes())
    canonical_hash = hashlib.sha256(normalized).hexdigest()
    assert canonical_hash == reservation['payload_sha256'] == '546e8381afaafb6e61e1aef54e4356530f335c8f531574268fcb70b87b50e85a'
    assert digest(evidence_path) == 'b52ba59c90f004a1cfcc576e070b14e4885e13ff2d10c99cef14cdd3ef067a82'
    files = [PREFIX + x for x in ('_plan.json', '_discovery.json', '_selection.json', '_verification_intent.json',
        '_started.json', '_failed.json', '_failed_partial.json')] + ['scripts/real_history_reconciliation_v1.py',
        'scripts/seal_real_history_reconciliation_v1.py', 'docs/REAL_HISTORY_RECONCILIATION_V1_EN.md',
        'docs/REAL_HISTORY_RECONCILIATION_V1_ZH.md']
    result = {'native_turn': '01a1c124-da4c-7e83-81fc-a18d9daa73e1',
        'status': 'STOPPED_FIRST_MATERIAL_FAILURE_SEALED_NO_REPAIR_OR_RETRY',
        'artifact_sha256': {n: digest(ROOT / n) for n in files},
        'checks_passed': failed['checks_passed'], 'checks_unrun': failed['checks_unrun'],
        'failure': failed['error'], 'failure_callback_counters': 'not retained on exceptional exit; do not interpret empty map as verified zero',
        'fixed_record_diagnosis': {'path': str(evidence_path.relative_to(ROOT)), 'file_bytes': len(raw),
            'file_sha256': digest(evidence_path), 'canonical_bytes': len(normalized), 'canonical_sha256': canonical_hash,
            'reservation_sha256': digest(reservation_path), 'reservation_hash_contract': 'canonical_json_not_saved_file_bytes',
            'cause': 'new inspection code incorrectly applied a single file-byte hash contract across original source versions',
            'old_source_corruption_demonstrated': False, 'extraction_retried': False},
        'source_domains_selected': len(partial['sources_bound_before_failure']),
        'authenticated_byte_memberships': sum(s['byte_membership_authenticated'] for s in partial['sources_bound_before_failure']),
        'unanchored_sources': [s['path'] for s in partial['sources_bound_before_failure'] if not s['byte_membership_authenticated']],
        'in_memory_event_representations_before_failure': partial['record_count_before_failure'],
        'request_register_emitted': False, 'exclusion_manifest_emitted': False,
        'in_memory_records_not_certified_or_exported': True, 'project_history_complete': False,
        'remaining_scope': '13 journals, six later job/attempt sources,24 ledger request tables,v5 content checks; other workspace history remains outside completed reconciliation',
        'preservation': preservation, 'actual_budget': budget, 'accepted_shared_artifacts_unchanged': 36,
        'profile_stop_receipt_unchanged': True,
        'closeout_only_forbidden_callbacks': {n: m.call_count for n, m in denied.items()},
        'closeout_only_sql_connections': dict(sql), 'runtime_adoption': False,
        'new_calls': 0, 'new_lifecycles': 0, 'new_cost_usd': '0.000000',
        'new_reservations_usd': '0.000000', 'holds_released': False, 'automatic_successor': False}
    with out.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, sort_keys=True, indent=2); stream.write('\n')
    print(json.dumps({'receipt': str(out.relative_to(ROOT)), 'sha256': digest(out),
        'budget_observed_at': budget['observed_at'], 'cost': budget['cost'], 'preserved_ledgers': 24,
        'accepted_shared_files': 36, 'new_cost_usd': '0.000000'}))


if __name__ == '__main__': main()
