"""Preservation/budget-only closeout; never import or retry the failed reader."""
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/real_history_reconciliation_v1_correction'
FAILURE_SHA = '250835ea58df185e20ff016a6297e1ca5a1135b29516ff4c65cb29e3a80f488f'
CONTRAST = 'reports/offline_component_contrasts_v1/verification.json'
CONTRAST_SHA = 'c652d408a77a8bd69005a8d898e3fe21db7a3f2c87dcadbf8b4087c67090fbd4'
DOCS = ('docs/REAL_HISTORY_RECONCILIATION_V1_CORRECTION_EN.md',
        'docs/REAL_HISTORY_RECONCILIATION_V1_CORRECTION_ZH.md')


def sha(name): return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
def read(name): return json.loads((ROOT/name).read_bytes())


def main():
    out = ROOT/(PREFIX+'_closeout.json')
    assert not out.exists()
    failure_path = PREFIX+'_failed.json'
    assert sha(failure_path) == FAILURE_SHA
    failed = read(failure_path)
    preflight = read(PREFIX+'_preflight.json')
    partial = read(PREFIX+'_failed_partial.json')
    admission = read(PREFIX+'_admission.json')
    assert failed['passed'] is False and len(failed['checks_passed']) == 1
    assert len(preflight['checks_passed']) == 4 and preflight['passed'] is True
    assert partial['record_count_before_failure'] == 0
    assert all(not (ROOT/(PREFIX+suffix)).exists() for suffix in
               ('_verified.json', '_requests.json', '_sources.json', '_exclusions.json', '_summary.json'))
    assert all(sha(n) == h for n, h in admission['current_source_and_plan_sha256'].items())
    assert sha(CONTRAST) == CONTRAST_SHA
    contrast = read(CONTRAST)
    contrast_pins = {CONTRAST: CONTRAST_SHA, **contrast['source_sha256'], **contrast['artifacts_sha256'],
                     **contrast['preservation']['deferred_reader_files_sha256']}
    assert all(sha(n) == h for n, h in contrast_pins.items())
    failed_mapping = read('data/audit/real_history_reconciliation_v1_failed_sources/manifest.json')
    assert len(failed_mapping['entries']) == 12
    assert all(sha(row['archived']) == row['sha256'] for row in failed_mapping['entries'])
    with ExitStack() as stack:
        imports = {name: stack.enter_context(patch(name, side_effect=AssertionError('No closeout import I/O')))
                   for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect')}
        from scripts import verify_shared_operator_v1 as accepted
        accepted.load_modules()
        assert not any(x.call_count for x in imports.values())
    with accepted.guards(reading=True) as (denied, sql):
        preservation = accepted.preservation()
        budget = accepted.op.owned.baseline.current_snapshot()
        assert budget['actual_ledger_file_sha256'] == preservation['actual_ledger_file_sha256']
        assert len(budget['actual_ledger_file_sha256']) == 24
        assert budget['cost']['estimated_reserved_total_usd'] == '39.923258'
        assert budget['cost']['remaining_usd'] == '10.076742'
        receipt_path = 'data/audit/shared_operator_v1_correction_verified.json'
        assert sha(receipt_path) == 'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe'
        pins = read(receipt_path)['artifact_sha256']
        assert len(pins) == 36 and all(sha(n) == h for n, h in pins.items())
        assert sha('data/audit/shared_operator_v1_profile_closeout.json') == '6b539ac6daabd865792c3df5e9f2054350908ffb6a54df20bf1123023effd174'
        from benchmark.partner_beta import provider_installation_v6 as inherited
        original = inherited.history()
        writer = 'scripts/broad_envelope_s94.py'
        manifest_name = 'work/s94-runs/245b0cda-5396-4cb1-8261-c32848f74592/manifest.json'
        manifest = read(manifest_name)
        assert original['files'].get(writer) is None and manifest.get('snapshot', {}).get('files', {}).get(writer) is None
        assert all(sha(n) == h for n, h in contrast_pins.items())
        assert all(sha(n) == h for n, h in admission['current_source_and_plan_sha256'].items())
        assert not any(sql.values()) and not any(x.call_count for x in denied.values())
    artifacts = [str(p.relative_to(ROOT)) for p in sorted(ROOT.glob(PREFIX+'*.json'))]
    artifacts += ['scripts/real_history_reconciliation_v1.py', 'scripts/verify_real_history_reconciliation_v1_correction.py',
                  'scripts/seal_real_history_reconciliation_v1_correction.py', *DOCS]
    result = {
        'native_turn': admission['native_turn'], 'original_declared_turn': admission['original_declared_turn'],
        'status': 'STOPPED_FIRST_UNEXPECTED_FAILURE_SEALED_NO_REPAIR_RETRY_OR_SUCCESSOR',
        'artifact_sha256': {n: sha(n) for n in artifacts},
        'preflight': {'invocations': 1, 'checks_passed': 4, 'checks_planned': 4},
        'verification': {'invocations': 1, 'checks_passed': 1, 'failed_check': 'source_authorities_and_membership',
                         'checks_not_reached': 10, 'not_completed_including_failed_check': 11,
                         'failure_receipt_sha256': FAILURE_SHA, 'error': failed['error'],
                         'seconds': failed['seconds'], 'ledger_connections': 0, 'request_records_extracted': 0},
        'failure_counters_retained': read(PREFIX+'_verification_log.json'),
        'partial_source_binding_observations_not_certification': {
            'selected': len(partial['sources_bound_before_failure']),
            'byte_memberships_matched': sum(s['byte_membership_authenticated'] for s in partial['sources_bound_before_failure']),
            'unanchored': [s['path'] for s in partial['sources_bound_before_failure'] if not s['byte_membership_authenticated']]},
        'diagnosis': {'writer': writer, 'current_writer_sha256': sha(writer),
                      'looked_up_accepted_history_hash': None, 'looked_up_manifest_snapshot_hash': None,
                      'selected_manifest_sha256': sha(manifest_name),
                      'source_hash_mismatch_demonstrated': False,
                      'original_authority_binding_missing_in_consulted_maps': True,
                      'alternative_source_search_or_adoption_performed': False},
        'failed_archive_copies_unchanged': 12,
        'contrast_receipt_sha256': CONTRAST_SHA, 'contrast_and_deferred_files_preserved': contrast_pins,
        'accepted_shared_artifacts_unchanged': 36, 'preservation': preservation, 'actual_budget': budget,
        'closeout_import_forbidden_callbacks': {n: x.call_count for n, x in imports.items()},
        'closeout_forbidden_callbacks': {n: x.call_count for n, x in denied.items()},
        'closeout_sql_connections': dict(sql),
        'quarantine_duplicate_unknown470_and_v5_union_checks_reached': False,
        'original_exclusions_and_holds_unchanged': True, 'successful_manifest_emitted': False,
        'project_history_complete': False, 'runtime_adopted': False, 'new_send_eligible': False,
        'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
        'historical_scores_changed': False, 'automatic_successor': False}
    with out.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, sort_keys=True, indent=2); stream.write('\n')
    print(json.dumps({'receipt': str(out.relative_to(ROOT)), 'sha256': sha(str(out.relative_to(ROOT))),
                      'actual_budget_observed_at': budget['observed_at'], 'cost': budget['cost'],
                      'preserved_ledgers': 24, 'new_cost_usd': '0.000000'}))


if __name__ == '__main__': main()
