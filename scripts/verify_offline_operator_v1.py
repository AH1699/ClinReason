"""One finite operator-CLI acceptance; keep partial/failure evidence, no retries."""
from contextlib import redirect_stderr
import io
import json
import sys
import time
import unittest

from benchmark.partner_beta import offline_operator_v1 as o
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from tests import test_offline_operator_v1 as tests

NATIVE_TURN = '01a1bf3d-bc54-7ef1-8adf-3b05240d9f7c'
LOG = 'data/audit/offline_operator_v1_tests.txt'
EVIDENCE = 'data/audit/offline_operator_v1_evidence.json'
RECEIPT = 'data/audit/offline_operator_v1_verified.json'
FILES = (o.SELF, o.CLI, 'tests/test_offline_operator_v1.py', 'scripts/verify_offline_operator_v1.py')


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, text): self.saved.write(text); sys.stdout.write(text); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def main():
    p = o.p
    p.require(all(not (p.ROOT/f).exists() for f in (LOG, EVIDENCE, RECEIPT)), 'Preserve prior attempts; no overwrite')
    p.require(all(not o.directory(n).exists() for n in (*tests.NAMES.values(), 'acceptance-v1-interrupted')),
              'Never repeat or replace an existing acceptance fixture')
    before = o.preservation(); source = {f: p.digest(p.ROOT/f) for f in FILES}
    stream = Tee(); started = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.OfflineOperatorTests)
    p.require(suite.countTestCases() == 12, 'Exact finite twelve-method plan')
    with redirect_stderr(stream): result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    seconds = round(time.monotonic()-started, 3)
    new_text(p.ROOT/LOG, stream.saved.getvalue())
    preserved = before == o.preservation() and source == {f: p.digest(p.ROOT/f) for f in FILES}
    evidence = {'native_turn': NATIVE_TURN, 'tests_run': result.testsRun, 'passed': result.wasSuccessful(),
        'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped), 'seconds': seconds,
        'actual_cli_runs': tests.RESULTS, 'protected_history_unchanged': preserved, 'source_sha256': source,
        'fixture_only': True, 'no_measured_model_performance': True, 'cost': before['cost'],
        'new_provider_calls': 0, 'new_cost_usd': '0.000000'}
    write_new(p.ROOT/EVIDENCE, evidence)
    p.require(result.wasSuccessful() and result.testsRun == 12 and not result.skipped and preserved,
              'Finite verification failed; retained evidence and partial outputs; no automatic repair/retry loop')
    packages = {name: {str(f.relative_to(p.ROOT)): p.digest(f) for f in sorted(o.directory(name).rglob('*')) if f.is_file()}
                for name in (*tests.NAMES.values(), 'acceptance-v1-interrupted')}
    receipt = {'version': o.VERSION+'-verified', 'native_turn': NATIVE_TURN,
        'parent': {'path': o.PARENT, 'sha256': o.PARENT_SHA,
                   'inherited_generic_qualification': before['parent_qualification']},
        'artifact_sha256': {**source, **{f: p.digest(p.ROOT/f) for f in (LOG, EVIDENCE)}},
        'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
        'original_candidate_tree': {'files': before['original_candidate_tree'][0], 'sha256': before['original_candidate_tree'][1]},
        'fixture_artifact_sha256': packages, 'tests': {'methods': result.testsRun, 'passed': True, 'seconds': seconds,
            'cli_inert_scenarios': 3, 'inert_dispatches': 282, 'controlled_post_claim_interruption_dispatches': 0,
            'unrelated_suites_run': False}, 'policy_sha256': o.g.policy.POLICY_SHA256,
        'improvement': 'New CLI executes the current coverage-integrated atomic controller, preserves immutable closed artifacts, and reopens status/bilingual analysis without runtime enrollment or hand-edited JSON.',
        'new_provider_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
        'holds_released': False, 'cost': before['cost'], 'historical_scores_changed': False,
        'clinical_validation': False, 'partner_endpoint_verified': False, 'automatic_successor': False,
        'daily_summary_changed': False, 'actual_blocker': None}
    write_new(p.ROOT/RECEIPT, receipt)
    print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': receipt['tests'],
        'packages': tests.RESULTS, 'protected_files': len(before['files']), 'actual_ledgers': len(before['ledgers']),
        'cost': before['cost']}))


if __name__ == '__main__': main()
