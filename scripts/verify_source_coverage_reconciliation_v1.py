"""Exactly one offline extraction/verification of the fixed inventory supplement.

Does not invoke the accepted extractor, any stopped suite, a replay or a runner.
"""
from contextlib import ExitStack
from datetime import datetime, timezone
import ast
import hashlib
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/source_coverage_reconciliation_v1'
CHECKS = ('syntax_and_guarded_imports', 'accepted_inputs_and_fixed_inventory',
          'fixed_partition_and_explicit_delta', 'positive_classification_evidence',
          'supported_identities_and_typed_fingerprints', 'safe_exports_and_no_eligibility',
          'accepted_outputs_and_failed_archives_preserved', 'finite_budgets_and_source_stability',
          'historical_scores_ledgers_and_budget_preserved', 'zero_forbidden_activity')


def sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def read(name):
    return json.loads((ROOT / name).read_bytes())


def write(name, value):
    with (ROOT / name).open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, sort_keys=True, indent=2); f.write('\n')


def main():
    for suffix in ('_started.json', '_verified.json', '_failed.json', '_coverage.json', '_exclusions.json'):
        assert not (ROOT / (PREFIX + suffix)).exists(), 'Allowance already consumed; no repeat'
    plan = read(PREFIX + '_plan.json')
    files = ['scripts/source_coverage_reconciliation_v1.py', __file__.removeprefix(str(ROOT) + '/'), PREFIX + '_plan.json']
    source_hashes = {name: sha(name) for name in files}
    write(PREFIX + '_started.json', {'native_turn': plan['native_turn'], 'source_sha256': source_hashes,
          'checks': CHECKS, 'verification_invocations': 1, 'no_retry_or_successor': True})
    completed, error, reader, coverage, supplement, budget, preserved = [], None, None, None, None, None, None
    violations = []
    imports = {}; denied = {}; sql = {}
    active = [True]

    def audit(event, args):
        if not active[0]: return
        if event == 'open':
            name, mode, flags = args
            if isinstance(name, (str, bytes, os.PathLike)):
                path = Path(os.fsdecode(name)).absolute()
                if any(p.startswith('.env') or p in ('.aws', '.ssh') for p in path.parts):
                    violations.append('secret_or_settings_open'); raise AssertionError('Secret/settings access forbidden')
                writing = ((isinstance(mode, str) and any(c in mode for c in 'wax+'))
                           or (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)))
                if writing and (not str(path).startswith(str(ROOT / PREFIX) + '_')
                                or not isinstance(flags, int) or not flags & os.O_EXCL):
                    violations.append('nonexclusive_or_out_of_scope_write'); raise AssertionError('Only fresh additive audit outputs')
        elif event.startswith('socket.') or event in ('sqlite3.connect', 'subprocess.Popen', 'os.system',
                  'os.remove', 'os.rename', 'os.rmdir', 'os.mkdir', 'os.chmod'):
            violations.append(event); raise AssertionError('No network, SQL, processes or existing-file mutation')

    sys.addaudithook(audit)
    try:
        for name in files:
            if name.endswith('.py'): ast.parse((ROOT / name).read_text(), filename=name)
        with ExitStack() as stack:
            imports = {n: stack.enter_context(patch(n, side_effect=AssertionError('Forbidden import boundary')))
                       for n in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect')}
            from scripts import source_coverage_reconciliation_v1 as module
            from scripts import verify_shared_operator_v1 as accepted
            accepted.load_modules()
            assert not any(x.call_count for x in imports.values())
            completed.append(CHECKS[0]); print(CHECKS[0], flush=True)
            with accepted.guards(reading=True) as (denied, sql):
                reader = module.Reader(plan)
                old_closeout = reader.read(module.ACCEPTED + '_closeout.json', accepted=True)
                assert reader.evidence[module.ACCEPTED + '_closeout.json']['sha256'] == plan['accepted_closeout_sha256']
                selected = reader.read('data/audit/real_history_reconciliation_v1_selection.json', accepted=True)
                assert reader.evidence['data/audit/real_history_reconciliation_v1_selection.json']['sha256'] == '4476044b66080094bc99ed306a6dd3ad3ee4d07cb8d63c7c8403965d6905c6a3'
                discovery = reader.read(plan['fixed_inventory'], accepted=True)
                sources = reader.read(module.ACCEPTED + '_sources.json', accepted=True)
                exclusions = reader.read(module.ACCEPTED + '_exclusions.json', accepted=True)
                assert reader.evidence[plan['fixed_inventory']]['sha256'] == selected['discovery_sha256']
                for suffix in ('_sources.json', '_exclusions.json'):
                    name = module.ACCEPTED + suffix
                    assert reader.evidence[name]['sha256'] == old_closeout['artifact_sha256'][name]
                assert len(discovery['work_inventory']) == 289 and len(sources['sources']) == 50
                completed.append(CHECKS[1]); print(CHECKS[1], flush=True)

                coverage, supplement = reader.collect(discovery, sources, exclusions)
                entries = coverage['entries']
                assert len(entries) == len({x['path'] for x in entries}) == 289
                assert {x['path'] for x in entries} == {x['path'] for x in discovery['work_inventory']}
                assert all(x['classification'] in module.CLASSES for x in entries)
                assert all(x['path'] not in {r['path'] for r in entries} for x in coverage['top_level_delta_uninspected'])
                assert not any(n == d['path'] or n.startswith(d['path'] + '/') for n in reader.cache
                               for d in coverage['top_level_delta_uninspected'])
                completed.append(CHECKS[2]); print(CHECKS[2], flush=True)

                source_paths = {x['path'] for x in sources['sources']}
                for e in entries:
                    assert all(x in source_paths for x in e['covered_sources'])
                    if e['classification'] == 'covered':
                        assert e['covered_sources'] and not e.get('child_delta') and not e.get('missing_original_children')
                    if e['classification'] == 'positively_evidenced_synthetic_fixture':
                        manifests = [x for x in e['evidence'] if x.endswith('/manifest.json')]
                        assert manifests and all(module.fixture(reader.cache[x][1], reader.cache[x.replace('/manifest.json', '/report.json')][1]) for x in manifests)
                    if e['classification'] == 'unrepresented_real_request_source':
                        assert e['evidence']
                # Positive evidence and field typing, not fixture-name heuristics.
                assert not module.fixture({'mode': 'offline_fixture'}, {'mode': 'offline_fixture', 'live_calls': 0})
                assert not module.fixture({'mode': 'live'}, {'mode': 'offline_fixture', 'simulation_only': True, 'live_calls': 0, 'measured_model_scores': False})
                assert module.identity({'id': 'exact-id', 'answer': 'do not export', 'api_key': 'hidden'}) == {'id': 'exact-id'}
                completed.append(CHECKS[3]); print(CHECKS[3], flush=True)

                for rec in supplement['records']:
                    raw, obj = reader.cache[rec['metadata_file']]
                    assert module.digest(raw) == rec['metadata_sha256']
                    observed = {**module.identity(obj), **module.identity(obj.get('row', {}))}
                    cases = obj.get('case_revisions', [])
                    for key, value in rec['identity'].items():
                        assert observed.get(key) == value or any(isinstance(c, dict) and module.identity(c).get(key) == value for c in cases)
                    for fp in rec['fingerprints']:
                        data, value = reader.cache[fp['evidence']]
                        if fp['kind'] == 'raw_saved_request_payload_bytes': assert fp['sha256'] == module.digest(data)
                        elif fp['kind'] == 'canonical_request_payload_utf8_sorted_compact_ensure_ascii_false': assert fp['sha256'] == module.digest(module.canonical(value))
                        else:
                            key = fp['kind'].removeprefix('declared_').removesuffix('_serialization_unverified')
                            assert value[key] == fp['sha256']
                for b in supplement['blocked_exact_ids_source_qualified']:
                    assert b['value'] == supplement['records'][b['record_index']]['identity'][b['field']] and b['aliases_added'] == []
                completed.append(CHECKS[4]); print(CHECKS[4], flush=True)

                def safe_export(value):
                    if isinstance(value, dict):
                        assert not set(value) & {'prompt', 'answer', 'messages', 'system_instruction', 'Authorization', 'api_key', 'headers', 'auth_value'}
                        for v in value.values(): safe_export(v)
                    elif isinstance(value, list):
                        for v in value: safe_export(v)
                safe_export(coverage); safe_export(supplement)
                assert all(r['account_id'] is None and r['cross_account_block'] and not r['eligible'] for r in supplement['records'])
                assert not coverage['project_history_complete'] and not supplement['runtime_adopted']
                completed.append(CHECKS[5]); print(CHECKS[5], flush=True)

                # Rehash accepted artifacts, never re-extract their request records.
                # Previously cached metadata are reused. Request JSON is hash-only.
                for name, want in old_closeout['artifact_sha256'].items():
                    if name in reader.cache:
                        actual = module.digest(reader.cache[name][0])
                    else:
                        size = (ROOT / name).stat().st_size
                        assert reader.charge('accepted_artifact_bytes', size, name), 'Accepted preservation byte budget'
                        actual = sha(name)
                    assert actual == want, 'Accepted artifact changed'
                for mapping in ('data/audit/real_history_reconciliation_v1_failed_sources/manifest.json',
                                'data/audit/real_history_protocol_lookup_v1_prior_sources/manifest.json'):
                    saved = read(mapping)
                    assert all(sha(x['archived']) == x['sha256'] for x in saved['entries'])
                contrast = 'reports/offline_component_contrasts_v1/verification.json'
                assert sha(contrast) == 'c652d408a77a8bd69005a8d898e3fe21db7a3f2c87dcadbf8b4087c67090fbd4'
                contrast_data = read(contrast)
                assert all(sha(n) == h for n, h in {**contrast_data['source_sha256'], **contrast_data['artifacts_sha256']}.items())
                completed.append(CHECKS[6]); print(CHECKS[6], flush=True)

                assert all(reader.counts[k] <= limit for k, limit in reader.cap.items())
                for name, st in reader.stats.items():
                    s = (ROOT / name).stat()
                    assert st == (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns), 'Inspected source changed'
                assert source_hashes == {n: sha(n) for n in files}
                completed.append(CHECKS[7]); print(CHECKS[7], flush=True)

                # These are read-only preservation helpers, not their suites/main.
                preserved = accepted.preservation()
                budget = accepted.op.owned.baseline.current_snapshot()
                assert preserved == old_closeout['preservation']
                assert budget['cost'] == old_closeout['actual_budget']['cost']
                assert budget['actual_ledger_file_sha256'] == old_closeout['actual_budget']['actual_ledger_file_sha256']
                assert len(budget['actual_ledger_file_sha256']) == 24
                completed.append(CHECKS[8]); print(CHECKS[8], flush=True)

                assert not any(x.call_count for x in imports.values()) and not any(x.call_count for x in denied.values())
                assert not any(sql.values()) and not violations
                assert not any((accepted.op._RUNNING, accepted.op._PRODUCTION_OPERATORS, accepted.op._PRODUCTION_TRANSPORTS,
                                accepted.op.owned._APPLICATION_INSTALLATIONS, accepted.op.owned._ISOLATED_INSTALLATIONS))
                completed.append(CHECKS[9]); print(CHECKS[9], flush=True)
    except Exception as exc:
        error = {'type': type(exc).__name__, 'message': str(exc)[:300],
                 'failed_check': CHECKS[len(completed)] if len(completed) < len(CHECKS) else 'output_seal'}
    finally:
        # Keep write/network audit active while sealing the new result.
        receipt = {'native_turn': plan['native_turn'], 'source_sha256': source_hashes,
                   'completed_at': datetime.now(timezone.utc).isoformat(), 'verification_invocations': 1,
                   'checks_passed': completed, 'checks_not_completed': list(CHECKS[len(completed):]),
                   'passed': error is None, 'failure': error,
                   'import_callbacks': {k:v.call_count for k,v in imports.items()},
                   'forbidden_callbacks': {k:v.call_count for k,v in denied.items()},
                   'sql_connections': dict(sql), 'audit_violations': violations,
                   'usage': dict(reader.counts) if reader else {},
                   'preservation': preserved, 'actual_budget': budget,
                   'project_history_complete': False, 'runtime_adopted': False,
                   'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
                   'historical_scores_changed': False, 'holds_released': False, 'automatic_successor': False}
        if error is None:
            coverage['usage'] = dict(reader.counts)
            write(PREFIX + '_coverage.json', coverage); write(PREFIX + '_exclusions.json', supplement)
            receipt['artifact_sha256'] = {PREFIX + s: sha(PREFIX + s) for s in ('_coverage.json', '_exclusions.json')}
            receipt['counts'] = {'inventory': len(coverage['entries']), 'classification': coverage['classification_counts'],
                                 'new_top_level_delta': len(coverage['top_level_delta_uninspected']),
                                 'supplement_representations': len(supplement['records']),
                                 'exact_id_references': len(supplement['blocked_exact_ids_source_qualified']),
                                 'typed_fingerprint_references': len(supplement['typed_fingerprints'])}
        suffix = '_verified.json' if error is None else '_failed.json'
        write(PREFIX + suffix, receipt)
        active[0] = False
        print(json.dumps({'receipt': PREFIX + suffix, 'sha256': sha(PREFIX + suffix),
                          'passed': receipt['passed'], 'checks': len(completed),
                          'counts': receipt.get('counts'), 'failure': error}), flush=True)


if __name__ == '__main__': main()
