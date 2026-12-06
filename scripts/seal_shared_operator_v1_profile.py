"""Closeout only: preservation and budget reads; no profile retry or execution."""
import json
from pathlib import Path
from scripts.profile_shared_operator_v1 import ROOT, HISTORY, RECEIPT, RECEIPT_SHA, digest, write_new
from scripts import verify_shared_operator_v1 as accepted


def main():
    output = ROOT / 'data/audit/shared_operator_v1_profile_closeout.json'
    assert not output.exists()
    failed = json.loads((ROOT / 'data/audit/shared_operator_v1_profile_before.json').read_text())
    assert not failed['passed'] and len(failed['errors']) == 1 and failed['results'] == []
    assert not (ROOT / 'data/audit/shared_operator_v1_profile_after_started.json').exists()
    assert not (ROOT / 'data/audit/shared_operator_v1_profile_after.json').exists()
    mapping = json.loads((HISTORY / 'manifest.json').read_text())
    assert digest(RECEIPT) == RECEIPT_SHA and len(mapping['entries']) == 37
    for item in mapping['entries']:
        assert digest(ROOT / item['original']) == digest(ROOT / item['archived']) == item['sha256']
    accepted.load_modules()
    with accepted.guards(reading=True) as (denied, sql):
        preservation = accepted.preservation()
        budget = accepted.op.owned.baseline.current_snapshot()
        assert preservation['actual_ledger_file_sha256'] == budget['actual_ledger_file_sha256']
        assert not any(x.call_count for x in denied.values()) and not any(sql.values())
        assert budget['cost']['estimated_reserved_total_usd'] == '39.923258'
        assert budget['cost']['remaining_usd'] == '10.076742'
        assert not any((accepted.op._PRODUCTION_OPERATORS, accepted.op._PRODUCTION_TRANSPORTS,
            accepted.op._RUNNING, accepted.op._SYNTHETIC_OPERATORS,
            accepted.op.owned._APPLICATION_INSTALLATIONS, accepted.op.owned._ISOLATED_INSTALLATIONS))
    files = ['data/audit/shared_operator_v1_profile_plan.json',
        'data/audit/shared_operator_v1_profile_before_started.json',
        'data/audit/shared_operator_v1_profile_before.json',
        'data/audit/shared_operator_v1_accepted_sources/manifest.json',
        'scripts/profile_shared_operator_v1.py', 'scripts/seal_shared_operator_v1_profile.py',
        'docs/SHARED_OPERATOR_V1_PROFILE_CLOSEOUT_EN.md', 'docs/SHARED_OPERATOR_V1_PROFILE_CLOSEOUT_ZH.md']
    result = {'native_turn': '01a1c115-7794-7693-b23f-bba78999f927',
        'status': 'STOPPED_FIRST_UNEXPECTED_PROFILE_FAILURE_NO_RETRY', 'optimization_implemented': False,
        'preflight_passed': failed['preflight'], 'completed_profile_targets': 0,
        'second_target_and_after_phase': 'not_run', 'regression': 'not_run_no_change',
        'failure': failed['errors'][0], 'denied_write_path_and_traceback_captured': False,
        'static_diagnosis': 'Possible first-use tempfile.gettempdir write probe; inferred, not captured call-stack proof',
        'new_profile_raw_function_measurements_available': False,
        'accepted_receipt_sha256': RECEIPT_SHA, 'accepted_artifacts_and_receipt_preserved': 37,
        'historical_mapping_sha256': digest(HISTORY / 'manifest.json'),
        'artifact_sha256': {name: digest(ROOT / name) for name in files},
        'preservation': preservation, 'actual_budget': budget,
        'preservation_and_budget_only_forbidden_callbacks': {n: m.call_count for n, m in denied.items()},
        'preservation_and_budget_only_sql_connections': dict(sql),
        'original_sources_and_archive_identities_unchanged': True,
        'historical_scores_changed': False, 'new_lifecycles': 0, 'provider_calls': 0,
        'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000', 'holds_released': False,
        'history_investigation': 'saved-record planning only; not complete real-history reconciliation',
        'actual_catalogues_empty': True, 'activation_performed': False,
        'automatic_successor_started': False, 'partner_ready_beta_complete': False}
    write_new(output, result)
    print(json.dumps({'receipt': str(output.relative_to(ROOT)), 'sha256': digest(output),
        'preserved': 37, 'protected': preservation['protected_files'],
        'ledgers': len(budget['actual_ledger_file_sha256']), 'budget_observed_at': budget['observed_at'],
        'cost': budget['cost'], 'new_cost_usd': '0.000000'}))


if __name__ == '__main__': main()
