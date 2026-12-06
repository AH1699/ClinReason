"""Fixed-artifact preservation only. No project imports or report/SQL calls."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/saved_report_readonly_diagnosis_v1'
RESULT_SHA = 'b7e24c66a7129dd9649cba0fc7561d268994a49adfdb829a05f3ce1aa5356624'


def main():
    out = ROOT / (PREFIX + '_closeout.json')
    assert not out.exists(), 'Closeout already consumed'
    seen = {}; byte_count = 0; audit_active = [True]; violations = []
    begun = time.monotonic()

    def audit(event, args):
        if not audit_active[0]: return
        if event == 'open':
            name, mode, flags = args
            if isinstance(name, (str, bytes, os.PathLike)):
                p = Path(os.fsdecode(name)).absolute()
                if any(t.startswith('.env') or t in ('.codex', '.aws', '.ssh') for t in p.parts):
                    violations.append('restricted'); raise AssertionError('Restricted file')
                writing = (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (isinstance(flags, int) and flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
                if writing and (p != out or not isinstance(flags, int) or not flags & os.O_EXCL):
                    violations.append('write'); raise AssertionError('Only new closeout write')
        elif event.startswith('socket.') or event in ('sqlite3.connect', 'subprocess.Popen', 'os.system', 'os.mkdir', 'os.remove', 'os.rename', 'os.rmdir', 'os.chmod'):
            violations.append(event); raise AssertionError('Forbidden closeout operation')

    def blob(name):
        nonlocal byte_count
        p = ROOT / name
        assert not any(x.is_symlink() for x in (p, *p.parents)), 'Symlink identity changed'
        if name not in seen:
            assert len(seen) < 512 and time.monotonic() - begun < 60
            before = p.stat(); byte_count += before.st_size
            assert byte_count <= 192 * 1024 * 1024, 'Fixed closeout byte bound'
            data = p.read_bytes(); assert p.stat() == before
            seen[name] = (hashlib.sha256(data).hexdigest(), data)
        return seen[name][1]

    def sha(name): blob(name); return seen[name][0]
    def read(name): return json.loads(blob(name))
    def verify(mapping):
        for n, h in mapping.items(): assert sha(n) == h, 'Preserved hash mismatch: ' + n

    sys.addaudithook(audit)
    old_alarm = signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('60-second closeout bound')))
    signal.alarm(60)
    try:
        assert sha(PREFIX + '_result.json') == RESULT_SHA
        diagnostic = read(PREFIX + '_result.json')
        assert diagnostic['status'] == 'STOPPED_FIRST_DENIED_OPERATION_CAPTURED'
        assert not diagnostic['target_entered'] and not diagnostic['report_measurement_run']
        milestone = 'data/audit/s54_s57_format_mapping_v1_closeout.json'
        assert sha(milestone) == 'cbe70f5062e6f5d99f93cb3d8507452a4d6005816137d94fe9c18be4013299fb'
        closeout = read(milestone); verify(closeout['artifact_sha256'])
        budget = closeout['actual_budget_at_verification']
        verify(budget['actual_ledger_file_sha256']); verify(budget['evidence_sha256'])
        assert len(budget['actual_ledger_file_sha256']) == 24
        old_profile = 'data/audit/shared_operator_v1_profile_closeout.json'
        assert sha(old_profile) == '6b539ac6daabd865792c3df5e9f2054350908ffb6a54df20bf1123023effd174'
        profile = read(old_profile); verify(profile['artifact_sha256'])
        mapping = read('data/audit/shared_operator_v1_accepted_sources/manifest.json')
        for item in mapping['entries']:
            verify({item['original']: item['sha256'], item['archived']: item['sha256']})
        assert len(mapping['entries']) == 37
        marks_checked = []
        for uid in ('owned-shared-join-a', 'owned-shared-join-b'):
            origin = 'data/provenance/shared_operator_v1/' + uid
            package = 'data/fixtures/shared_operator_v1/' + uid
            registration, closed = read(origin + '/registration.json'), read(origin + '/closed.json')
            for n, want in ((origin, registration['origin_marks']), (package, registration['package_marks'])):
                st = (ROOT / n).stat(); assert [st.st_dev, st.st_ino, st.st_uid] == want; marks_checked.append(n)
            for n, want in closed['artifact_marks'].items():
                st = (ROOT / package / n).stat(); assert [st.st_dev, st.st_ino, st.st_uid] == want
                marks_checked.append(package + '/' + n)
        artifacts = [PREFIX + s for s in ('_plan.json','_started.json','_result.json')]
        artifacts += ['scripts/diagnose_saved_report_readonly_v1.py', 'scripts/seal_saved_report_readonly_diagnosis_v1.py',
                      'docs/SAVED_REPORT_READONLY_DIAGNOSIS_V1.md']
        hashes = {n: sha(n) for n in artifacts}
        assert not violations
        result = {'native_turn': diagnostic['native_turn'], 'status': 'DIAGNOSIS_DENIED_DURING_IMPORTS_NO_MEASUREMENT',
                  'observed_at': datetime.now(timezone.utc).isoformat(), 'artifact_sha256': hashes,
                  'diagnostic_result_sha256': RESULT_SHA, 'measurement_run': False, 'optimization_implemented': False,
                  'prior_profiler_files_and_37_original_archived_pairs_preserved': True,
                  'prior_s54_s57_milestone_preserved': True, 'known_actual_ledgers_verified': 24,
                  'archive_identity_paths_checked': marks_checked,
                  'fixed_preservation_hash_inputs': len(seen), 'fixed_preservation_bytes': byte_count,
                  'closeout_seconds': time.monotonic() - begun, 'audit_violations': violations,
                  'known_budget_evidence_unchanged': True, 'recorded_cost': budget['cost'],
                  'budget_original_observed_at': budget['observed_at'], 'fresh_runtime_budget_derived': False,
                  'whole_project_ledger_inventory_rescanned': False, 'new_financial_admission': False,
                  'project_modules_imported_for_closeout': False, 'sql_connections': 0,
                  'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
                  'holds_released': False, 'historical_scores_changed': False, 'automatic_successor': False}
        with out.open('x', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, sort_keys=True, indent=2); f.write('\n')
    finally:
        signal.alarm(0); signal.signal(signal.SIGALRM, old_alarm); audit_active[0] = False
    print(json.dumps({'closeout': str(out.relative_to(ROOT)), 'sha256': hashlib.sha256(out.read_bytes()).hexdigest(),
                      'files': len(seen), 'bytes': byte_count, 'known_ledgers': 24,
                      'recorded_cost': budget['cost'], 'fresh_runtime_budget_derived': False}))


if __name__ == '__main__': main()
