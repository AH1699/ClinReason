"""One finite synthetic integration set; stopped witness work is never imported."""
from contextlib import ExitStack
import io
import json
import sys
import time
import unittest
from unittest.mock import patch

from benchmark.partner_beta import closed_outcome_report_v1 as a
from benchmark.partner_beta.partner_liability_binding_v1 import DiskEvidence
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from scripts.partner_beta_evidence import tree_hash
from scripts.recover_portable_saved_v1 import marks
from tests import test_closed_outcome_report_v1 as tests

TURN = '01a1bfaf-eb36-76f2-b758-bb39c4f06f70'
PARENT = 'data/audit/portable_saved_v1_corrected_verified.json'
PARENT_SHA = 'df1c26015f8221e3a3185d0700317e607179cd9b581c3d801eb7e6f1871e6a79'
STOPPED = {
    'data/audit/local_producer_witness_v1_failed.json': 'd496d0021e2ace101b359054747c5ba0630facef5428067ecb38b04050ddb5b1',
    'data/audit/local_producer_witness_v1_failure_closeout.json': 'cb018a0482b7614cef5ccd980e9fe66a5ba0426ddb20824fc110eaa4702edcc6',
    'data/audit/local_producer_witness_v1_corrected_failed.json': 'ed2f8539e9f2e73462621fb7e2735d67ca8c62c3c3a8a7957ce21f1b586562a4',
}
BASE = 'data/audit/closed_outcome_report_v1'
LOG, EVIDENCE, RECEIPT, READOUT, FAILURE = (BASE + suffix for suffix in
    ('_tests.txt', '_evidence.json', '_verified.json', '_readout.json', '_failed.json'))
OUTPUT = a.r.ROOT / 'reports/closed_outcome_report_v1'
FILES = (a.SELF, 'scripts/closed_outcome_report_v1.py', 'tests/test_closed_outcome_report_v1.py',
         'scripts/verify_closed_outcome_report_v1.py')
BOUNDARIES = (
    'socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect',
    'benchmark.local_settings.read_setting', 'benchmark.partner_beta.generic_coverage_v1.run_fixture',
    'benchmark.partner_beta.generic_coverage_v1.fixture_enrollment', 'benchmark.partner_beta.generic_coverage_v1.resolve',
    'benchmark.partner_beta.atomic_operator_v1.run_authorized', 'benchmark.partner_beta.atomic_operator_v1.fixture_enrollment',
    'benchmark.partner_beta.atomic_admission_v1.AdmissionWriter.__init__',
    'benchmark.partner_beta.gated_controller_v3.execute_unit', 'benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange',
    'benchmark.partner_beta.gated_http_v1.MockConnection.request', 'benchmark.partner_beta.runner.FixtureTransport.exchange',
    'benchmark.partner_beta.runner.execute', 'benchmark.partner_beta.saved_extension_live_v1.run',
    'benchmark.partner_beta.saved_extension_live_v1.prepare', 'benchmark.partner_beta.saved_extension_live_v1.configure',
    'benchmark.partner_beta.saved_extension_v1.secure_credential',
)


def preservation():
    r = a.r
    a.require(r.digest(r.ROOT / PARENT) == PARENT_SHA, 'Existing delivery changed')
    proof = r.read(r.ROOT / PARENT)
    files = {**proof['inherited_protected_sha256'], **proof['artifact_sha256'], **proof['failed_attempt_sha256'],
             PARENT: PARENT_SHA, **STOPPED}
    for name, wanted in STOPPED.items():
        a.require(r.digest(r.ROOT / name) == wanted, 'Stopped witness history changed')
    stopped = r.read(r.ROOT / 'data/audit/local_producer_witness_v1_corrected_failed.json')
    files.update(stopped['artifact_sha256'])
    decision = 'data/audit/producer_authority_decision_v1.json'
    files[decision] = 'dd8eddce900debd63005262ee55eb9bca6c01e9c8ecaff1c56b570a91321bba3'
    a.require(all(r.digest(r.ROOT / name) == wanted for name, wanted in files.items()), 'Protected files changed')
    ledgers = {name: r.digest(r.ROOT / name) for name in DiskEvidence().ledgers()}
    a.require(len(ledgers) == 24 and ledgers == proof['actual_ledger_inventory_sha256'], 'Actual ledger inventory changed')
    tree = tree_hash(r.ROOT / 'work/partner-beta-gemini-v2/run-001')
    a.require(tree == (proof['original_candidate_tree']['files'], proof['original_candidate_tree']['sha256']), 'Candidate history changed')
    recovery = r.read(r.ROOT / proof['relocation']['path'])
    a.require(marks(r.ROOT / recovery['destination'], recovery['relative_file_sha256']) == recovery['destination_marks'],
              'Recovered 13-file package changed')
    a.require(not any('local_producer_witness' in name for name in sys.modules), 'Stopped witness imported')
    absent = ('data/provenance/local_producer_witness_v1', 'data/fixtures/local_producer_witness_v1/beta-witness-001',
              'data/audit/local_producer_witness_v1_execution_intent.json',
              'data/audit/local_producer_witness_v1_corrected_execution_intent.json')
    a.require(not any((r.ROOT / name).exists() for name in absent), 'Stopped lifecycle unexpectedly entered')
    return {'files': files, 'ledgers': ledgers, 'candidate_tree': tree, 'cost': proof['cost']}


class Tee:
    def __init__(self):
        self.saved = io.StringIO()
    def write(self, value):
        self.saved.write(value)
        sys.stdout.write(value)
        sys.stdout.flush()
    def flush(self):
        sys.stdout.flush()


def main():
    r = a.r
    a.require(not OUTPUT.exists() and not tests.BASE.exists() and
              not any((r.ROOT / path).exists() for path in (LOG, EVIDENCE, RECEIPT, READOUT, FAILURE)),
              'Preserve previous attempt; no automatic repeats')
    before = preservation()
    code = {name: r.digest(r.ROOT / name) for name in FILES}
    with ExitStack() as stack:
        guards = {name: stack.enter_context(patch(name, side_effect=AssertionError('No dispatch, registration, SQL or credentials')))
                  for name in BOUNDARIES}
        stream = Tee()
        result = None
        start = time.monotonic()
        try:
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.ClosedOutcomeReportTests)
            a.require(suite.countTestCases() == 18, 'Exact finite 18-method set required')
            result = unittest.TextTestRunner(stream=stream, verbosity=2, failfast=True).run(suite)
            seconds = round(time.monotonic() - start, 3)
            new_text(r.ROOT / LOG, stream.saved.getvalue())
            counts = {name: guard.call_count for name, guard in guards.items()}
            preserved = before == preservation() and code == {name: r.digest(r.ROOT / name) for name in FILES}
            evidence = {'native_turn': TURN, 'test_methods': result.testsRun, 'passed': result.wasSuccessful(),
                'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped),
                'suite_invocations': 1, 'seconds': seconds, 'source_sha256': code, 'forbidden_callbacks': counts,
                'preservation_passed': preserved, 'synthetic_records_are_not_execution': True,
                'new_requests': 0, 'new_registrations': 0, 'new_claims': 0, 'cost': before['cost']}
            write_new(r.ROOT / EVIDENCE, evidence)
            a.require(result.wasSuccessful() and result.testsRun == 18 and not result.skipped and
                      not any(counts.values()) and preserved, 'Bounded integration failed; no repair loop')
            write_new(r.ROOT / READOUT, tests.RESULTS)
            OUTPUT.mkdir(mode=0o700)
            reports = []
            for name, view in tests.RESULTS.items():
                if name == 'public_cli':
                    continue
                for language in ('en', 'zh'):
                    file = OUTPUT / (name + '_' + language.upper() + '.md')
                    new_text(file, a.render(view, language))
                    a.require(file.read_text() == a.render(view, language), 'Report display changed')
                    reports.append(str(file.relative_to(r.ROOT)))
            a.require(before == preservation(), 'History changed during report export')
            artifacts = {**code, **{name: r.digest(r.ROOT / name) for name in (LOG, EVIDENCE, READOUT, *reports)},
                         **{str(file.relative_to(r.ROOT)): r.digest(file) for file in tests.BASE.iterdir()}}
            receipt = {'version': a.VERSION + '-verified', 'native_turn': TURN, 'tests': evidence,
                'artifact_sha256': artifacts, 'inherited_protected_sha256': before['files'],
                'actual_ledger_inventory_sha256': before['ledgers'], 'candidate_tree': before['candidate_tree'],
                'stopped_witness_unimported_unchanged_unexecuted': True,
                'result_kind': a.SYNTHETIC, 'production_resolver': 'default_denied',
                'ordinary_codecs_scorer_and_existing_result_join_used': True,
                'historical_regrade': False, 'future_policy_on_old_runs': False,
                'new_provider_calls': 0, 'new_fixture_dispatches': 0, 'new_claims': 0,
                'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
                'cost': before['cost'], 'automatic_successor': False,
                'live_readiness': 'Not established: independent trusted runtime binding/closure reader, admission, credentials and provider execution remain absent.'}
            write_new(r.ROOT / RECEIPT, receipt)
            print(json.dumps({'receipt': RECEIPT, 'sha256': r.digest(r.ROOT / RECEIPT),
                'test_methods': result.testsRun, 'seconds': seconds, 'reports': reports,
                'protected_files': len(before['files']), 'ledgers': len(before['ledgers']), 'cost': before['cost']}))
        except BaseException as exc:
            if not (r.ROOT / LOG).exists():
                new_text(r.ROOT / LOG, stream.saved.getvalue())
            try:
                preserved = before == preservation()
            except Exception:
                preserved = False
            write_new(r.ROOT / FAILURE, {'native_turn': TURN, 'exception_type': type(exc).__name__, 'message': str(exc),
                'test_methods': None if result is None else result.testsRun, 'source_sha256': code,
                'preservation_passed': preserved, 'forbidden_callbacks': {n: g.call_count for n, g in guards.items()},
                'new_requests': 0, 'no_automatic_repair_or_successor': True, 'cost': before['cost']})
            raise


if __name__ == '__main__':
    main()
