"""One preflight and one bounded metadata verification; never executes a runner."""
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timezone
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/s54_s57_format_mapping_v1'
COVERAGE = 'data/audit/source_coverage_reconciliation_v1'
ADAPTER = 'benchmark/partner_beta/saved_reservation_format_v1.py'
SELF = 'scripts/verify_s54_s57_format_mapping_v1.py'
PRODUCERS = ('scripts/mixed_live_s54.py', 'scripts/judge_live_s57.py',
             'scripts/mixed_capture_s52.py', 'benchmark/run_guard_s37.py',
             'scripts/mixed_transport_s53.py', 'scripts/judge_panel_s57.py',
             'scripts/judge_saved_bank_s56.py', 'scripts/mixed_panel_s51.py',
             'scripts/audit_mixed_live_s55.py')
GATES = ('benchmark/partner_beta/shared_operator_v1.py', 'benchmark/partner_beta/owned_coordinator_v1.py',
         'benchmark/partner_beta/provider_installation_v6.py', 'benchmark/partner_beta/project_store_v5.py',
         'benchmark/partner_beta/gated_policy_v1.py', 'benchmark/partner_beta/canonical_runtime_v5.py',
         'benchmark/partner_beta/direct_operator_v7.py', 'scripts/shared_operator_v1.py')
PREFLIGHT = ('syntax_and_forbidden_import_boundaries', 'parent_and_exact_path_selection',
             'original_writer_serialization_semantics', 'representative_metadata_and_static_gate')
CHECKS = ('exact_590_pinned_metadata_records', 'strict_format_parse', 'source_local_identity_preserved',
          'declared_hash_types_without_payload_read', 'null_rows_and_skips_not_dispatches',
          'negative_schema_and_scope_cases', 'conservative_safe_exclusions',
          'prior_artifacts_and_sources_preserved', 'ledgers_holds_and_current_budget_preserved',
          'finite_scope_and_zero_forbidden_activity')


def sha_bytes(value): return hashlib.sha256(value).hexdigest()
def raw(name): return (ROOT / name).read_bytes()
def read(name): return json.loads(raw(name))
def sha(name): return sha_bytes(raw(name))


def save(suffix, value):
    with (ROOT / (PREFIX + suffix)).open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, sort_keys=True, indent=2); f.write('\n')


def function(source, name):
    return next(x for x in ast.parse(source).body if isinstance(x, ast.FunctionDef) and x.name == name)


def main():
    assert all(not (ROOT / (PREFIX + s)).exists() for s in
               ('_preflight_started.json', '_preflight.json', '_started.json', '_verified.json', '_failed.json', '_supplement.json')), \
        'One-use preflight/verification already consumed'

    plan = read(PREFIX + '_plan.json')
    code = {n: sha(n) for n in (ADAPTER, SELF, PREFIX + '_plan.json', PREFIX + '_assessment.json', *PRODUCERS, *GATES)}
    save('_preflight_started.json', {'native_turn': plan['native_turn'], 'source_sha256': code,
                                    'checks': PREFLIGHT, 'one_use': True})
    preflight, checks, failure = [], [], None
    parents, parsed, originals, source_stats, representative_values = {}, [], {}, {}, {}
    selected, module, accepted, budget, preservation = [], None, None, None, None
    imports, blocked, sql = {}, {}, {}
    # Account conservatively for the thirteen interactive reads of six selected
    # representatives; this is bytes/read overhead, not thirteen extra sources.
    usage = {'reservation_unique_paths': 0, 'reservation_read_operations': 13,
             'reservation_bytes': 65536, 'producer_unique_files': len(PRODUCERS),
             'gate_unique_files': len(GATES), 'payload_body_reads': 0, 'ledger_sql_queries': 0}
    all_reads = set()
    audit_violations = []
    active = [True]
    exact_reservations = set()

    def audit(event, args):
        if not active[0]: return
        if event == 'open':
            name, mode, flags = args
            if not isinstance(name, (str, bytes, os.PathLike)): return
            p = Path(os.fsdecode(name)).absolute()
            if any(t.startswith('.env') or t in ('.aws', '.ssh') for t in p.parts):
                audit_violations.append('secret_open'); raise AssertionError('Credential/settings access denied')
            writing = ((isinstance(mode, str) and any(t in mode for t in 'wax+')) or
                       (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)))
            if writing:
                if not str(p).startswith(str(ROOT / PREFIX) + '_') or not isinstance(flags, int) or not flags & os.O_EXCL:
                    audit_violations.append('write_outside_additive_receipt'); raise AssertionError('Existing-file mutation denied')
            elif p.is_relative_to(ROOT / 'work/s54-runs') or p.is_relative_to(ROOT / 'work/s57-runs'):
                rel = str(p.relative_to(ROOT))
                if rel not in exact_reservations:
                    audit_violations.append('unselected_source_read'); raise AssertionError('Only exact reservation metadata allowed')
        elif event.startswith('socket.') or event in ('sqlite3.connect', 'subprocess.Popen', 'os.system',
                  'os.remove', 'os.rename', 'os.rmdir', 'os.mkdir', 'os.chmod'):
            audit_violations.append(event); raise AssertionError('Network, SQL, process or mutation denied')

    def metadata(name):
        p = ROOT / name
        assert name in exact_reservations and not any(x.is_symlink() for x in (p, *p.parents))
        st = p.stat(); assert st.st_size <= plan['budgets']['reservation_bytes_per_file']
        usage['reservation_read_operations'] += 1; usage['reservation_bytes'] += st.st_size
        assert usage['reservation_read_operations'] <= 609
        assert usage['reservation_bytes'] <= plan['budgets']['reservation_bytes_total']
        b = p.read_bytes(); assert st == p.stat()
        all_reads.add(name)
        source_stats[name] = (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
        assert sha_bytes(b) == parents['coverage']['evidence_files'][name]['sha256'], 'Previously observed reservation bytes changed'
        return b, json.loads(b)

    sys.addaudithook(audit)
    try:
        for n in (ADAPTER, SELF, *PRODUCERS, *GATES): ast.parse(raw(n), filename=n)
        usage['producer_definition_bytes'] = sum((ROOT / n).stat().st_size for n in PRODUCERS)
        usage['gate_definition_bytes'] = sum((ROOT / n).stat().st_size for n in GATES)
        assert usage['producer_definition_bytes'] < plan['budgets']['original_producer_definition_bytes']
        assert usage['gate_definition_bytes'] < plan['budgets']['production_gate_definition_bytes']
        with ExitStack() as stack:
            imports = {n: stack.enter_context(patch(n, side_effect=AssertionError('Forbidden import activity')))
                       for n in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect')}
            from benchmark.partner_beta import saved_reservation_format_v1 as module
            from scripts import verify_shared_operator_v1 as accepted
            accepted.load_modules()
            assert not any(x.call_count for x in imports.values())
            preflight.append(PREFLIGHT[0])
            with accepted.guards(reading=True) as (blocked, sql):
                assert sha(COVERAGE + '_verified.json') == plan['accepted_coverage_receipt_sha256']
                assert sha(COVERAGE + '_closeout.json') == '78c38a0557d11ca802eb477c90a7afed6ec856cd2f809b7bd19fee993754cbf4'
                parents['verified'] = read(COVERAGE + '_verified.json')
                parents['closeout'] = read(COVERAGE + '_closeout.json')
                parents['coverage'] = read(COVERAGE + '_coverage.json')
                assert sha(COVERAGE + '_coverage.json') == parents['verified']['artifact_sha256'][COVERAGE + '_coverage.json']
                for source, root in module.ROOTS.items():
                    paths = sorted(g['path'] for g in parents['coverage']['reader_gaps']
                                   if g['path'].startswith(root + '/') and g['reason'] == 'unrecognized_or_inconsistent_event_reservation')
                    assert paths == [root + f'/events/{i:04d}/reservation.json' for i in range(1, module.COUNTS[source] + 1)]
                    selected += paths
                assert len(selected) == len(set(selected)) == 590
                exact_reservations.update(selected)
                preflight.append(PREFLIGHT[1])

                freeze54, freeze57 = read('config/mixed_live_s54_frozen_v1.json'), read('config/judge_live_s57_frozen_v1.json')
                assert sha('config/mixed_live_s54_frozen_v1.json') == '1092ba74705adbc5960d611fad299b3390ffb3e2330e1de3000b4a9be97c34a1'
                assert sha('config/judge_live_s57_frozen_v1.json') == '80e2afdc3126caa6e4a5565099a17c324aebfa3d3515c7a11b6a36d0ee370c01'
                v6 = 'data/audit/provider_installation_v6_verified.json'
                assert sha(v6) == '5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787'
                pins = read(v6)['inherited_protected_sha256']
                assert code['scripts/mixed_live_s54.py'] == freeze54['files']['scripts/mixed_live_s54.py']
                assert code['scripts/judge_live_s57.py'] == freeze57['files']['scripts/judge_live_s57.py']
                for n in ('scripts/mixed_capture_s52.py', 'benchmark/run_guard_s37.py', 'scripts/mixed_transport_s53.py', 'scripts/mixed_panel_s51.py'):
                    assert code[n] == pins[n]
                assert code['scripts/mixed_capture_s52.py'] == freeze54['s53']['s52']['adapter_sha256']
                assert code['scripts/judge_panel_s57.py'] == freeze57['files']['scripts/judge_panel_s57.py']
                for n in ('scripts/judge_saved_bank_s56.py', 'scripts/audit_mixed_live_s55.py'):
                    assert code[n] == freeze57['s56_files'][n]
                guard = function(raw('benchmark/run_guard_s37.py'), '_json_bytes')
                expected = function("def _json_bytes(value):\n return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\\n').encode('utf-8')\n", '_json_bytes')
                assert ast.dump(guard) == ast.dump(expected), 'Serialized payload hash contract differs'
                wrapper = function(raw('scripts/mixed_live_s54.py'), 'reservation')
                expected = function("def reservation(core, before, request):\n value = journal.reservation(core, before, request)\n value.pop('live_calls')\n value['delivery'] = 'reserved_before_transport'\n return value\n", 'reservation')
                assert ast.dump(wrapper) == ast.dump(expected)
                factory = ast.unparse(function(raw('scripts/mixed_capture_s52.py'), 'reservation'))
                assert "digest(guard._json_bytes(request['payload'])) if request else None" in factory
                assert "panel.sha256_json(core.contexts[request['row']['sequence']]) if request else None" in factory
                assert "'row': request['row'] if request else None" in factory
                preflight.append(PREFLIGHT[2])

                for source, root in module.ROOTS.items():
                    paths = [n for n in selected if n.startswith(root + '/')]
                    for n in (paths[0], paths[len(paths) // 2], paths[-1]):
                        b, value = metadata(n)
                        representative_values[n] = module.parse(n, value, sha_bytes(b))
                assert sum(not r['qualifies_as_request'] for r in representative_values.values()) == 2
                gate = raw('benchmark/partner_beta/owned_coordinator_v1.py').decode()
                shared = raw('benchmark/partner_beta/shared_operator_v1.py').decode()
                install = raw('benchmark/partner_beta/provider_installation_v6.py').decode()
                assert "history['complete'] is True" in gate and "'blocked_semantic'" in gate
                assert '_PRODUCTION_OPERATORS = MappingProxyType({})' in shared and '_PRODUCTION_TRANSPORTS = MappingProxyType({})' in shared
                assert "raise PermissionError('No reviewed production installation implementation is enabled')" in install
                preflight.append(PREFLIGHT[3])
                save('_preflight.json', {'passed': True, 'checks_passed': preflight, 'source_sha256': code,
                    'representative_paths': list(representative_values), 'exact_paths': selected,
                    'local_freeze_binding_not_independent_wire_attestation': True,
                    'payload_serialization': 'UTF-8 sorted keys, indent 2, ensure_ascii=False, allow_nan=False, trailing newline',
                    'current_gate': 'production catalogues empty; complete authenticated history required; provider resolver always denies',
                    'project_history_complete': False, 'runtime_adopted': False})
                save('_started.json', {'native_turn': plan['native_turn'], 'checks': CHECKS, 'verification_invocations': 1,
                                      'preflight_sha256': sha(PREFIX + '_preflight.json'), 'source_sha256': code})
                print('preflight 4/4; single verification started', flush=True)

                for n in selected:
                    b, value = metadata(n); originals[n] = value
                    parsed.append(module.parse(n, value, sha_bytes(b)))
                assert len(parsed) == len(all_reads) == 590
                usage['reservation_unique_paths'] = len(all_reads)
                checks.append(CHECKS[0]); print(CHECKS[0], flush=True)
                assert Counter(r['source_version'] for r in parsed) == module.COUNTS
                result = module.supplement(parsed, sha(COVERAGE + '_coverage.json'))
                checks.append(CHECKS[1])
                for r in parsed:
                    d = originals[r['metadata_record_path']]
                    assert r['identity'] == d['row'] and r['original_delivery'] == d['delivery'] and r['original_retry'] == d['retry']
                    assert r['global_request_id'] is None and not r['new_aliases']
                checks.append(CHECKS[2])
                for r in parsed:
                    if r['qualifies_as_request']:
                        d = originals[r['metadata_record_path']]
                        assert r['fingerprints'][0]['sha256'] == d['payload_sha256']
                        assert r['fingerprints'][1]['sha256'] == d['context_sha256']
                        assert r['fingerprints'][0]['raw_saved_payload_sha256'] is None
                        assert r['fingerprints'][0]['canonical_request_payload_sha256'] is None
                checks.append(CHECKS[3])
                for r in parsed:
                    d = originals[r['metadata_record_path']]
                    assert [{k: s[k] for k in ('sequence', 'status', 'reason')} for s in r['reported_skips']] == d['skips']
                    assert not any(s['global_unsent_proven'] or s['real_send_eligible'] for s in r['reported_skips'])
                    if not r['qualifies_as_request']: assert not r['fingerprints'] and r['identity'] is None
                checks.append(CHECKS[4])
                valid_path = selected[0]; valid = originals[valid_path]
                negatives = []
                for kind in ('extra_field', 'retry', 'delivery', 'null_with_hash', 'missing_hash', 'account_in_row', 'skip_eligible', 'bad_sequence'):
                    d = deepcopy(valid)
                    if kind == 'extra_field': d['simulation_only'] = False
                    elif kind == 'retry': d['retry'] = True
                    elif kind == 'delivery': d['delivery'] = 'delivered'
                    elif kind == 'null_with_hash': d['row'] = None
                    elif kind == 'missing_hash': d['payload_sha256'] = None
                    elif kind == 'account_in_row': d['row']['account'] = 'invented'
                    elif kind == 'skip_eligible': d['skips'] = [{'sequence': 2, 'status': 'eligible', 'reason': 'guess'}]
                    elif kind == 'bad_sequence': d['row']['sequence'] = True
                    try: module.parse(valid_path, d, '0' * 64)
                    except ValueError: negatives.append(kind)
                    else: raise AssertionError('Negative schema accepted: ' + kind)
                try: module.parse('work/new-uuid/events/0001/reservation.json', valid, '0' * 64)
                except ValueError: negatives.append('new_namespace')
                else: raise AssertionError('New source namespace admitted')
                assert len(negatives) == 9
                checks.append(CHECKS[5])
                assert all(r['cross_account_block'] and r['account_id'] is None and not r['real_send_eligible'] for r in parsed)
                assert len(result['declared_typed_payload_blocks']) == result['declared_request_records']
                def safe(v):
                    if isinstance(v, dict):
                        assert not set(v) & {'prompt','answer','messages','authorization','headers','api_key','auth_value'}
                        for x in v.values(): safe(x)
                    elif isinstance(v, list):
                        for x in v: safe(x)
                safe(result); checks.append(CHECKS[6])

                # Rehash preserved saved artifacts only; no reader/extractor or old tests.
                assert all(sha(n) == h for n, h in parents['closeout']['artifact_sha256'].items())
                old_closeout = read('data/audit/real_history_protocol_lookup_v1_closeout.json')
                assert sha('data/audit/real_history_protocol_lookup_v1_closeout.json') == '1b229ffd3ade124a2ae778de224b8d60c209ff1a92cce46425ff702404acc063'
                assert all(sha(n) == h for n, h in old_closeout['artifact_sha256'].items())
                for mapping in ('data/audit/real_history_reconciliation_v1_failed_sources/manifest.json',
                                'data/audit/real_history_protocol_lookup_v1_prior_sources/manifest.json'):
                    assert all(sha(x['archived']) == x['sha256'] for x in read(mapping)['entries'])
                authority_names = [COVERAGE + s for s in ('_verified.json', '_closeout.json', '_coverage.json')]
                authority_names += ['config/mixed_live_s54_frozen_v1.json', 'config/judge_live_s57_frozen_v1.json',
                                    'data/audit/provider_installation_v6_verified.json',
                                    'data/audit/real_history_protocol_lookup_v1_closeout.json',
                                    'data/audit/real_history_reconciliation_v1_failed_sources/manifest.json',
                                    'data/audit/real_history_protocol_lookup_v1_prior_sources/manifest.json']
                usage['direct_prior_authority_receipt_files'] = len(authority_names)
                usage['direct_prior_authority_bytes'] = sum((ROOT / n).stat().st_size for n in authority_names)
                hash_names = set(parents['closeout']['artifact_sha256']) | set(old_closeout['artifact_sha256'])
                usage['additional_preservation_artifact_hash_bytes'] = sum((ROOT / n).stat().st_size for n in hash_names - set(authority_names))
                assert len(authority_names) <= plan['budgets']['prior_authority_and_receipt_files']
                assert usage['direct_prior_authority_bytes'] + usage['additional_preservation_artifact_hash_bytes'] <= plan['budgets']['prior_authority_and_receipt_bytes']
                assert code == {n: sha(n) for n in code}
                for n, want in source_stats.items():
                    st = (ROOT / n).stat(); assert want == (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
                checks.append(CHECKS[7]); print(CHECKS[7], flush=True)
                preservation = accepted.preservation(); budget = accepted.op.owned.baseline.current_snapshot()
                assert preservation == parents['verified']['preservation']
                assert budget['cost'] == parents['verified']['actual_budget']['cost']
                assert budget['actual_ledger_file_sha256'] == parents['verified']['actual_budget']['actual_ledger_file_sha256']
                assert len(budget['actual_ledger_file_sha256']) == 24
                checks.append(CHECKS[8])
                assert len(all_reads) == 590 and usage['reservation_read_operations'] == 609
                assert not any(x.call_count for x in imports.values()) and not any(x.call_count for x in blocked.values())
                assert not any(sql.values()) and not audit_violations
                checks.append(CHECKS[9])
                save('_supplement.json', result)
                print('verification 10/10', flush=True)
    except Exception as exc:
        failure = {'type': type(exc).__name__, 'message': str(exc)[:250],
                   'phase': 'preflight' if len(preflight) < 4 else 'verification',
                   'passed_preflight': len(preflight), 'passed_verification': len(checks)}
    finally:
        receipt = {'native_turn': plan['native_turn'], 'passed': failure is None, 'failure': failure,
                   'completed_at': datetime.now(timezone.utc).isoformat(), 'preflight_checks': preflight,
                   'checks_passed': checks, 'preflight_invocations': 1,
                   'verification_invocations': int((ROOT / (PREFIX + '_started.json')).exists()),
                   'source_sha256': code, 'usage': usage,
                   'imports': {n:m.call_count for n,m in imports.items()},
                   'forbidden_callbacks': {n:m.call_count for n,m in blocked.items()},
                   'sql_connections': dict(sql), 'audit_violations': audit_violations,
                   'preservation': preservation, 'actual_budget': budget,
                   'project_history_complete': False, 'runtime_adopted': False,
                   'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
                   'holds_released': False, 'historical_scores_changed': False, 'automatic_successor': False}
        if failure is None:
            receipt['artifact_sha256'] = {PREFIX + s: sha(PREFIX + s) for s in ('_preflight.json', '_supplement.json')}
            receipt['counts'] = {k: result[k] for k in ('source_counts','declared_request_records','null_row_markers','reported_skip_references')}
            receipt['negative_cases_rejected'] = negatives
        suffix = '_verified.json' if failure is None else '_failed.json'
        save(suffix, receipt); active[0] = False
        print(json.dumps({'receipt': PREFIX + suffix, 'sha256': sha(PREFIX + suffix),
                          'passed': failure is None, 'failure': failure, 'counts': receipt.get('counts')}), flush=True)


if __name__ == '__main__': main()
