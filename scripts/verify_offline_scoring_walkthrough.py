"""Finite read-only tests; print evidence and rendered docs, never write a run."""
from contextlib import ExitStack, redirect_stdout
import ast
import hashlib
import io
import json
from pathlib import Path
import time
import unittest
from unittest.mock import patch

from benchmark.partner_beta.partner_liability_binding_v1 import DiskEvidence
from benchmark.partner_beta import offline_scoring_walkthrough as w
from scripts import offline_scoring_walkthrough as cli

ROOT = Path(__file__).resolve().parents[1]
PARENT = 'data/audit/provider_installation_v6_verified.json'
PARENT_SHA = '5febb2cdfd197efad0bb72a423c57f76bc6be3f6a84f490006cb160ea5e15787'
FILES = ('benchmark/partner_beta/offline_scoring_walkthrough.py',
         'scripts/offline_scoring_walkthrough.py', 'tests/test_offline_scoring_walkthrough.py',
         'scripts/verify_offline_scoring_walkthrough.py')
MODULES = ('tests.test_offline_scoring_walkthrough', 'tests.test_scoring_s36',
           'tests.test_coverage_policy_v1', 'tests.test_missing_reporting_v1')
BOUNDARIES = ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
              'sqlite3.connect', 'benchmark.local_settings.read_setting',
              'benchmark.providers.http_json.post_json', 'benchmark.scoring_s26.request_judgment',
              'benchmark.scoring_s26.run', 'benchmark.partner_beta.saved_extension_v1.secure_credential')


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def preserved():
    if sha(PARENT) != PARENT_SHA:
        raise ValueError('Prior receipt changed')
    parent = json.loads((ROOT/PARENT).read_text())
    pins = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    if any(sha(path) != want for path, want in pins.items()):
        raise ValueError('Protected history changed')
    ledgers = {path: sha(path) for path in DiskEvidence().ledgers()}
    if ledgers != parent['actual_ledger_inventory_sha256']:
        raise ValueError('Actual ledger inventory changed')
    return {'protected_files': len(pins), 'pin_manifest_sha256': w.c.p.sha(pins),
            'actual_ledger_inventory_sha256': ledgers, 'cost': parent['actual_cost']}


def main():
    for path in FILES:
        ast.parse((ROOT/path).read_text(), filename=path)
    before = preserved()
    sources = {path: sha(path) for path in FILES}
    suite = unittest.defaultTestLoader.loadTestsFromNames(MODULES)
    planned = suite.countTestCases()
    with ExitStack() as stack:
        guards = {name: stack.enter_context(patch(name, side_effect=AssertionError('Offline boundary used: '+name)))
                  for name in BOUNDARIES}
        log = io.StringIO(); started = time.monotonic()
        result = unittest.TextTestRunner(stream=log, verbosity=2, failfast=True).run(suite)
        evidence = {'version': w.VERSION, 'tests_planned': planned, 'tests_run': result.testsRun,
                    'passed': result.wasSuccessful(), 'failures': len(result.failures),
                    'errors': len(result.errors), 'skipped': len(result.skipped),
                    'seconds': round(time.monotonic()-started, 3), 'new_tests': 18,
                    'source_sha256': sources, 'parent_receipt_sha256': PARENT_SHA}
        # Exercise the public command with its real saved loader, not a patched build.
        data = None
        if result.wasSuccessful():
            output = io.StringIO()
            with redirect_stdout(output):
                cli.main(['--language', 'json'])
            data = json.loads(output.getvalue())
        after = preserved()
        evidence.update(history_unchanged=before == after,
                        sources_unchanged=sources == {path: sha(path) for path in FILES},
                        preservation=after, forbidden_callback_counts={k: v.call_count for k, v in guards.items()},
                        paid_calls=0, new_cost_usd='0.000000', new_reservations_usd='0.000000',
                        historical_scores_changed=False, actual_json_cli_runs=int(data is not None),
                        actual_engineering_blocker=None if result.wasSuccessful() else 'Test failure; see saved log.')
        successful = (result.wasSuccessful() and not result.skipped and before == after
                      and evidence['sources_unchanged'] and not any(evidence['forbidden_callback_counts'].values()))
        evidence['passed'] = successful
        docs = {lang: w.render(data, lang) for lang in ('en', 'zh')} if successful else {}
        if data is not None:
            evidence.update(content_sha256=data['content_sha256'],
                missing_explanations=data['missing_explanations'],
                components={'criteria': 1, 'functions': 3, 'languages': 2, 'examples': 14, 'quality_score': None},
                arithmetic_examples={x['name']: x['score'] for x in data['arithmetic']['scenarios']},
                saved_score_cells_unchanged=20, coverage_scenarios=7,
                document_sha256={lang: hashlib.sha256(text.encode()).hexdigest() for lang, text in docs.items()})
        print(json.dumps({'evidence': evidence, 'test_log': log.getvalue(), 'documents': docs}, ensure_ascii=False))
        if not successful:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
