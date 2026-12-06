"""Single corrected finite acceptance, retaining the first failed harness attempt."""
from contextlib import redirect_stderr
import io
import json
import sys
import time
import unittest

from benchmark.partner_beta import offline_operator_v1 as o
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from scripts import verify_offline_operator_v1 as first
from tests import test_offline_operator_v1_acceptance_v2 as tests

LOG = 'data/audit/offline_operator_v1_corrected_tests.txt'
EVIDENCE = 'data/audit/offline_operator_v1_corrected_evidence.json'
FILES = (*first.FILES, first.LOG, first.EVIDENCE,
         'tests/test_offline_operator_v1_acceptance_v2.py', 'scripts/verify_offline_operator_v1_acceptance_v2.py')


class Tee:
    def __init__(self): self.saved = io.StringIO(); self.destination = sys.stdout
    def write(self, text): self.saved.write(text); self.destination.write(text); self.destination.flush()
    def flush(self): self.destination.flush()


def main():
    p = o.p
    p.require(all(not (p.ROOT/f).exists() for f in (LOG, EVIDENCE, first.RECEIPT)), 'One correction only; no overwrite or retry')
    p.require(all(not o.directory(n).exists() for n in (tests.original.NAMES['unknown'], tests.original.NAMES['interval'], 'acceptance-v1-interrupted')),
              'Only never-started small fixtures are eligible; do not regenerate anything')
    before = o.preservation(); source = {f: p.digest(p.ROOT/f) for f in FILES}
    stream = Tee(); started = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.RecoveredOfflineOperatorTests)
    p.require(suite.countTestCases() == 12, 'Same finite twelve acceptance methods')
    with redirect_stderr(stream): result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    seconds = round(time.monotonic()-started, 3)
    new_text(p.ROOT/LOG, stream.saved.getvalue())
    preserved = before == o.preservation() and source == {f: p.digest(p.ROOT/f) for f in FILES}
    evidence = {'native_turn': first.NATIVE_TURN, 'methods': result.testsRun, 'passed': result.wasSuccessful(),
        'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped), 'seconds': seconds,
        'original_failure': {'log': first.LOG, 'evidence': first.EVIDENCE, 'methods': 0, 'errors': 1,
            'cause': 'Verifier stderr Tee wrote into redirected stdout; full CLI fixture closed before JSON capture assertion failed.'},
        'correction': 'Separate stdout/stderr capture, Tee destination fixed at construction; original product/test/verifier unchanged.',
        'full_fixture_reexecuted': False, 'original_full_cli_stdout_check_passed': False,
        'reused_full_receipt_sha256': tests.FULL_RECEIPT_SHA,
        'results': tests.original.RESULTS, 'source_sha256': source, 'history_preserved': preserved,
        'supplementary_denied_diagnostic': {'command': 'ps -axo pid,etime,pcpu,comm', 'reason': 'operation not permitted',
            'retried_or_bypassed': False, 'process_liveness_inferred': False},
        'cost': before['cost'], 'new_provider_calls': 0}
    write_new(p.ROOT/EVIDENCE, evidence)
    p.require(result.wasSuccessful() and result.testsRun == 12 and not result.skipped and preserved,
              'Corrected finite acceptance failed; retain evidence and stop, no further repair or execution')
    packages = {name: {str(f.relative_to(p.ROOT)): p.digest(f) for f in sorted(o.directory(name).rglob('*')) if f.is_file()}
                for name in (*tests.original.NAMES.values(), 'acceptance-v1-interrupted')}
    receipt = {'version': o.VERSION+'-verified', 'native_turn': first.NATIVE_TURN,
        'parent': {'path': o.PARENT, 'sha256': o.PARENT_SHA, 'inherited_generic_qualification': before['parent_qualification']},
        'artifact_sha256': {**source, **{f: p.digest(p.ROOT/f) for f in (LOG, EVIDENCE)}},
        'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
        'original_candidate_tree': {'files': before['original_candidate_tree'][0], 'sha256': before['original_candidate_tree'][1]},
        'fixture_artifact_sha256': packages,
        'tests': {'methods': result.testsRun, 'passed': True, 'seconds': seconds, 'original_attempt_methods': 0,
            'original_attempt_setup_errors': 1, 'original_full_cli_stdout_check_passed': False,
            'full_fixture_executions_total': 1, 'small_scenarios_executed': 2, 'inert_dispatches_total': 282,
            'controlled_post_claim_interruption_dispatches': 0, 'unrelated_suites_run': False},
        'policy_sha256': o.g.policy.POLICY_SHA256,
        'improvement': 'Executable inert CLI through current coverage-integrated atomic controller; retained archive and source-bound analysis; later read-only status/report without runtime enrollment or JSON editing.',
        'new_provider_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
        'holds_released': False, 'cost': before['cost'], 'historical_scores_changed': False,
        'partner_endpoint_verified': False, 'clinical_validation': False, 'daily_summary_changed': False,
        'actual_blocker': None, 'automatic_successor': False}
    write_new(p.ROOT/first.RECEIPT, receipt)
    print(json.dumps({'receipt': first.RECEIPT, 'sha256': p.digest(p.ROOT/first.RECEIPT), 'tests': receipt['tests'],
        'packages': tests.original.RESULTS, 'protected_files': len(before['files']), 'actual_ledgers': len(before['ledgers']),
        'cost': before['cost']}))


if __name__ == '__main__': main()
