"""One declared four-lifecycle inert acceptance set; no live or stopped paths."""
from contextlib import ExitStack, redirect_stdout
import ast
import io
import json
import sys
import time
import unittest
from unittest.mock import patch

from benchmark.partner_beta import canonical_runtime_v1 as c
from tests import test_canonical_runtime_v1 as tests

TURN = '01a1bfc3-cf09-7b60-92d6-cf9c45556fe0'
PREFIX = 'data/audit/canonical_runtime_v1'
INTENT = PREFIX + '_acceptance_intent.json'
LOG = PREFIX + '_tests.txt'
EVIDENCE = PREFIX + '_evidence.json'
READOUT = PREFIX + '_readout.json'
RECEIPT = PREFIX + '_verified.json'
FAILURE = PREFIX + '_failed.json'
FILES = (c.SELF, c.CLI, c.audit.SELF, 'tests/test_canonical_runtime_v1.py', 'scripts/verify_canonical_runtime_v1.py')
REAL_BOUNDARIES = ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                  'benchmark.local_settings.read_setting', 'benchmark.partner_beta.saved_extension_v1.secure_credential',
                  'benchmark.partner_beta.saved_extension_live_v1.run',
                  'benchmark.partner_beta.saved_extension_live_v1.configure',
                  'benchmark.partner_beta.saved_extension_live_v1.prepare')
EXECUTION_BOUNDARIES = ('benchmark.partner_beta.canonical_runtime_v1.execute',
    'benchmark.partner_beta.generic_coverage_v1.run_fixture', 'benchmark.partner_beta.generic_coverage_v1.fixture_enrollment',
    'benchmark.partner_beta.atomic_operator_v1.run_authorized', 'benchmark.partner_beta.atomic_operator_v1.fixture_enrollment',
    'benchmark.partner_beta.atomic_admission_v1.AdmissionWriter.__init__',
    'benchmark.partner_beta.gated_controller_v3.execute_unit', 'benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange',
    'benchmark.partner_beta.gated_http_v1.MockConnection.request')
DECLARED = [
    {'name': 'canonical-a', 'transport': 'neutral', 'maximum_inert_request_entries': 272, 'expected': 'closed_full'},
    {'name': 'canonical-b', 'transport': 'unclear', 'maximum_inert_request_entries': 272, 'expected': 'closed_full_interval'},
    {'name': 'canonical-unknown', 'transport': 'timeout', 'maximum_inert_request_entries': 6, 'expected': 'closed_partial_unknown'},
    {'name': 'canonical-interrupted', 'transport': 'interrupt-before-dispatch', 'maximum_inert_request_entries': 0,
     'expected': 'unclosed_interrupted_consumed'},
]


class Tee:
    def __init__(self):
        self.saved = io.StringIO()
        self.destination = sys.stdout
    def write(self, text):
        self.saved.write(text)
        self.destination.write(text)
        self.destination.flush()
    def flush(self):
        self.destination.flush()


def guards(stack, names):
    return {name: stack.enter_context(patch(name, side_effect=AssertionError('Forbidden live/execution boundary')))
            for name in names}


def child_read(name):
    with ExitStack() as stack:
        denied = guards(stack, REAL_BOUNDARIES + EXECUTION_BOUNDARIES)
        value = c.report(name)
        counts = {key: mock.call_count for key, mock in denied.items()}
        c.p.require(not any(counts.values()) and not c.g._FIXTURES and not c.g.operator._ENROLLED,
                    'Saved reader attempted execution or retained private runtime')
        print(json.dumps({'analysis_sha256': c.p.sha(value), 'private_runtime_empty': True,
                          'fresh_interpreter': True, 'forbidden_callbacks': counts}))


def progress_snapshot():
    records = {}
    for declaration in DECLARED:
        directory, package = c.paths(declaration['name'])
        if not directory.exists():
            records[declaration['name']] = {'state': 'not_entered', 'inert_request_entries': 0}
            continue
        records[declaration['name']] = {
            'state': 'closed_published' if (directory / 'closed.json').is_file() else
                     'interrupted' if (directory / 'interrupted.json').is_file() else 'unclosed_or_uncertain',
            'inert_request_entries': len(list((directory / 'dispatches').glob('*.json'))),
            'saved_state_proves_process_liveness': False, 'resume_allowed': False}
    return records


def main():
    p = c.p
    p.require(not c.BASE.exists() and not any((p.ROOT / path).exists() for path in
              (INTENT, LOG, EVIDENCE, READOUT, RECEIPT, FAILURE)), 'Preserve any prior attempt; no automatic rerun')
    # Static source/framework/full-panel preflight, before execution admission.
    for name in FILES:
        ast.parse((p.ROOT / name).read_text(), filename=name)
    p.require('run' not in tests.CanonicalRuntimeTests.__dict__, 'Do not shadow unittest.TestCase.run')
    cells, rows, _, _, planned = c.g.archive.p.identities(p.panel(), 'fixture-canonical-canonical-a')
    p.require(len(cells) == len(planned) == 68 and len(rows) == 272, 'Full original plan only')
    before = c.audit.preservation()
    source = {name: p.digest(p.ROOT / name) for name in FILES}
    c.proven.write_new(p.ROOT / INTENT, {'version': c.VERSION, 'native_turn': TURN, 'suite_invocations_allowed': 1,
        'methods': 18, 'lifecycles': DECLARED, 'total_inert_request_entry_ceiling': 550,
        'original_conversations_each': 68, 'original_stage_rows_each': 272,
        'pure_mechanics_are_not_executed_outcomes': True, 'source_sha256': source,
        'actual_budget_anchor': c.audit.budget_anchor(before), 'new_provider_calls': 0,
        'no_automatic_repair_resume_or_successor': True})
    stream = Tee(); result = None
    with ExitStack() as stack:
        denied = guards(stack, REAL_BOUNDARIES)
        try:
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.CanonicalRuntimeTests)
            p.require(suite.countTestCases() == 18, 'Exactly eighteen finite acceptance methods')
            started = time.monotonic()
            with redirect_stdout(stream):
                result = unittest.TextTestRunner(stream=stream, verbosity=2, failfast=True).run(suite)
            elapsed = round(time.monotonic() - started, 3)
            c.proven.new_text(p.ROOT / LOG, stream.saved.getvalue())
            preserved = before == c.audit.preservation() and source == {name: p.digest(p.ROOT / name) for name in FILES}
            counts = {name: mock.call_count for name, mock in denied.items()}
            evidence = {'native_turn': TURN, 'methods': result.testsRun, 'passed': result.wasSuccessful(),
                'errors': len(result.errors), 'failures': len(result.failures), 'skipped': len(result.skipped),
                'seconds': elapsed, 'suite_invocations': 1, 'source_sha256': source,
                'lifecycle_states': progress_snapshot(), 'forbidden_real_callbacks': counts,
                'preservation_passed': preserved, 'actual_ledger_count': len(before['ledgers']), 'cost': before['cost']}
            c.proven.write_new(p.ROOT / EVIDENCE, evidence)
            p.require(result.wasSuccessful() and result.testsRun == 18 and not result.skipped and preserved and
                      not any(counts.values()), 'Finite canonical acceptance failed; preserve evidence and stop')
            c.proven.write_new(p.ROOT / READOUT, tests.RESULTS)
            artifacts = {**source, **{name: p.digest(p.ROOT / name) for name in (INTENT, LOG, EVIDENCE, READOUT)},
                         **{str(path.relative_to(p.ROOT)): p.digest(path) for path in c.BASE.rglob('*') if path.is_file()}}
            p.require(before == c.audit.preservation(), 'Original evidence changed during closeout')
            receipt = {'version': c.VERSION + '-verified', 'native_turn': TURN, 'tests': evidence,
                'artifact_sha256': artifacts, 'inherited_protected_sha256': before['files'],
                'actual_ledger_inventory_sha256': before['ledgers'], 'original_candidate_tree': before['candidate_tree'],
                'latest_successful_portable_receipt': {'path': c.audit.PARENT, 'sha256': c.audit.PARENT_SHA},
                'stopped_attempts_unaccepted_unimported_unchanged': True,
                'retained_local_registration_and_start_before_execution': True,
                'private_closure_observed_before_cleanup': True, 'independent_process_reopen': tests.RESULTS['independent_reader'],
                'two_distinct_registered_run_comparison': True, 'declared_lifecycle_count': 4, 'inert_request_entries': 550,
                'inert_request_entries_are_not_provider_calls': True,
                'coverage_boundaries_pure_not_executed': tests.RESULTS['coverage_mechanics'],
                'interrupted_run_not_closed': True, 'duplicate_sends_denied': True,
                'trust_scope': c.TRUST, 'partner_api_verified': False, 'production_admission_enabled': False,
                'real_model_comparability_established': False, 'historical_regrade': False,
                'new_provider_calls': 0, 'real_claims': 0, 'new_cost_usd': '0.000000',
                'new_reservations_usd': '0.000000', 'holds_released': False, 'cost': before['cost'],
                'automatic_successor': False, 'remaining_boundary': 'A genuine admitted live runtime and provider transport/credential integration remain disabled.'}
            c.proven.write_new(p.ROOT / RECEIPT, receipt)
            print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT / RECEIPT), 'methods': result.testsRun,
                'seconds': elapsed, 'lifecycle_states': evidence['lifecycle_states'], 'protected_files': len(before['files']),
                'actual_ledgers': len(before['ledgers']), 'cost': before['cost']}))
        except BaseException as exc:
            if not (p.ROOT / LOG).exists():
                c.proven.new_text(p.ROOT / LOG, stream.saved.getvalue())
            try:
                preserved = before == c.audit.preservation()
            except Exception:
                preserved = False
            c.proven.write_new(p.ROOT / FAILURE, {'native_turn': TURN, 'exception_type': type(exc).__name__,
                'message': str(exc), 'methods': None if result is None else result.testsRun,
                'source_sha256': source, 'lifecycle_states': progress_snapshot(),
                'preservation_passed': preserved, 'forbidden_real_callbacks': {n: m.call_count for n, m in denied.items()},
                'new_provider_calls': 0, 'cost': before['cost'], 'no_automatic_repair_resume_or_successor': True})
            raise


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--child-read':
        child_read(sys.argv[2])
    else:
        main()
