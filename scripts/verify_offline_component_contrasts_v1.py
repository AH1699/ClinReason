"""Test only the new offline contrast increment; preserve all prior attempts."""
from contextlib import ExitStack, redirect_stdout
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import time
import traceback
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'reports/offline_component_contrasts_v1'
PARENT = 'data/audit/offline_scoring_walkthrough_verified.json'
PARENT_SHA = '05b331f39dadb027603130366f1ba404fae3acea67eed893d3bbb704b9e4e67d'
SHARED = 'data/audit/shared_operator_v1_correction_verified.json'
SHARED_SHA = 'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe'
FILES = ('benchmark/partner_beta/offline_component_contrasts_v1.py',
         'scripts/offline_component_contrasts_v1.py',
         'scripts/verify_offline_component_contrasts_v1.py',
         'tests/test_offline_component_contrasts_v1.py')
BOUNDARIES = ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect',
              'benchmark.local_settings.read_setting', 'benchmark.providers.http_json.post_json',
              'benchmark.scoring_s26.request_judgment', 'benchmark.scoring_s26.run',
              'benchmark.partner_beta.saved_extension_v1.secure_credential')


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def preservation():
    # Reuse only the earlier read-only preservation function, never its old suite.
    from scripts.verify_offline_scoring_walkthrough import preserved
    base = preserved()
    if sha(PARENT) != PARENT_SHA or sha(SHARED) != SHARED_SHA:
        raise ValueError('Accepted report/operator receipt changed')
    parent = json.loads((ROOT/PARENT).read_text())
    shared = json.loads((ROOT/SHARED).read_text())
    pins = {PARENT: PARENT_SHA, SHARED: SHARED_SHA,
            **parent['source_sha256'], **shared['artifact_sha256']}
    for path, want in pins.items():
        if sha(path) != want:
            raise ValueError('Prior source/artifact changed: '+path)
    pending = [*ROOT.glob('data/audit/real_history_reconciliation_v1*.json'),
               ROOT/'scripts/real_history_reconciliation_v1.py',
               ROOT/'scripts/verify_real_history_reconciliation_v1_correction.py']
    mapping_path = 'data/audit/real_history_reconciliation_v1_failed_sources/manifest.json'
    mapping = json.loads((ROOT/mapping_path).read_text())
    for row in mapping['entries']:
        if sha(row['archived']) != row['sha256']:
            raise ValueError('Historical failed-reader copy changed')
    pending += [ROOT/mapping_path, *(ROOT/x['archived'] for x in mapping['entries'])]
    return {'baseline': base, 'additional_accepted_pins': pins,
            'deferred_reader_files_sha256': {str(p.relative_to(ROOT)): sha(str(p.relative_to(ROOT))) for p in pending},
            'deferred_reader_archive_copies': len(mapping['entries']),
            'deferred_reader_status': 'incomplete_not_executed_by_this_increment',
            'budget_is_estimate_not_invoice': True}


def write_new(name, text):
    with (OUT/name).open('x', encoding='utf-8') as handle:
        handle.write(text)


def main():
    if OUT.exists():
        raise SystemExit('Preserve the existing report/attempt; this command never overwrites it.')
    for path in FILES:
        ast.parse((ROOT/path).read_text(), filename=path)
    sources = {path: sha(path) for path in FILES}
    audit = {'active': False, 'violations': []}

    def audit_hook(event, args):
        if not audit['active']:
            return
        violation = None
        if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.fsdecode(args[0]))
            mode, flags = args[1], args[2]
            if path.name.startswith('.env') or any(x in path.parts for x in ('.codex', '.aws', 'purchasedAssets')):
                violation = 'private_or_credential_file_read'
            elif (isinstance(mode, str) and any(x in mode for x in 'wax+')) or (
                    isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)):
                violation = 'write_during_readonly_tests'
        elif event.startswith(('socket.', 'subprocess.')) or event in ('os.system', 'os.mkdir', 'os.remove', 'os.rename', 'os.rmdir'):
            violation = event
        if violation:
            audit['violations'].append(violation)
            raise AssertionError('Offline-only boundary: '+violation)

    sys.addaudithook(audit_hook)
    log = io.StringIO()
    evidence = {'version': 'offline-component-contrasts-v1-verification', 'source_sha256': sources,
                'passed': False, 'tests_planned': 23, 'tests_run': 0,
                'old_acceptance_suites_rerun': False, 'historical_reader_verification_run': False,
                'paid_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
                'holds_released': False, 'historical_scores_changed': False}
    callbacks, data, docs = {}, None, {}
    started = time.monotonic()
    try:
        with ExitStack() as stack:
            # Standard library boundaries are installed before project imports.
            for name in BOUNDARIES[:4]:
                callbacks[name] = stack.enter_context(patch(name, side_effect=AssertionError('Offline boundary: '+name)))
            audit['active'] = True
            from benchmark.partner_beta import offline_component_contrasts_v1 as report
            from scripts import offline_component_contrasts_v1 as cli
            for name in BOUNDARIES[4:]:
                callbacks[name] = stack.enter_context(patch(name, side_effect=AssertionError('Offline boundary: '+name)))
            before = preservation()
            suite = unittest.defaultTestLoader.loadTestsFromName('tests.test_offline_component_contrasts_v1')
            if suite.countTestCases() != evidence['tests_planned']:
                raise AssertionError('Unexpected new test count')
            result = unittest.TextTestRunner(stream=log, verbosity=2, failfast=True).run(suite)
            evidence.update(tests_run=result.testsRun, failures=len(result.failures),
                            errors=len(result.errors), skipped=len(result.skipped))
            if not result.wasSuccessful() or result.skipped:
                raise AssertionError('New contrast tests failed; see saved log')
            output = io.StringIO()
            with redirect_stdout(output):
                cli.main(['--language', 'json'])
            data = json.loads(output.getvalue())
            docs = {language: report.render(data, language) for language in ('en', 'zh')}
            after = preservation()
            evidence.update(preservation=after, history_unchanged=before == after,
                            sources_unchanged=sources == {p: sha(p) for p in FILES},
                            actual_json_cli_runs=1, content_sha256=data['content_sha256'],
                            examples=len(data['contrasts']['examples']), contrast_pairs=len(data['contrasts']['pairs']),
                            saved_score_cells=20, synthetic_availability_scenarios=len(data['synthetic_availability']))
            if before != after or not evidence['sources_unchanged']:
                raise AssertionError('Preservation check failed')
            if any(x.call_count for x in callbacks.values()) or audit['violations']:
                raise AssertionError('Forbidden callback used')
            evidence['passed'] = True
    except Exception as exc:
        evidence['error'] = {'type': type(exc).__name__, 'message': str(exc)}
        log.write(traceback.format_exc())
    finally:
        audit['active'] = False
        evidence.update(seconds=round(time.monotonic()-started, 3),
                        forbidden_callback_counts={k: x.call_count for k, x in callbacks.items()},
                        audit_violations=audit['violations'])
    OUT.mkdir(parents=True, exist_ok=False)
    write_new('tests.txt', log.getvalue())
    if evidence['passed']:
        write_new('report.json', json.dumps(data, ensure_ascii=False, indent=2)+'\n')
        for language, document in docs.items():
            write_new('README_'+language.upper()+'.md', document+'\n')
    evidence['artifacts_sha256'] = {str(p.relative_to(ROOT)): sha(str(p.relative_to(ROOT))) for p in OUT.iterdir() if p.is_file()}
    write_new('verification.json', json.dumps(evidence, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k: v for k, v in evidence.items() if k not in ('source_sha256', 'preservation', 'artifacts_sha256')}, indent=2))
    if not evidence['passed']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
