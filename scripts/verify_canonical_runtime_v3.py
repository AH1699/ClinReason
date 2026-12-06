"""One finite synthetic boundary acceptance; no automatic repair or successor."""
from contextlib import ExitStack, redirect_stdout
import ast
import json
import sys
import time
import unittest

from benchmark.partner_beta import canonical_runtime_v3 as c
from tests import test_canonical_runtime_v3 as tests
from scripts.verify_canonical_runtime_v1 import Tee, guards, REAL_BOUNDARIES, EXECUTION_BOUNDARIES

TURN = '01a1bff6-6973-7b91-9c30-e1e4a635cb9e'
PREFIX = 'data/audit/canonical_runtime_v3'
FILES = (c.SELF, c.CLI, c.audit.SELF, 'tests/test_canonical_runtime_v3.py', 'scripts/verify_canonical_runtime_v3.py')
DECLARED = [
    {'name': tests.NAMES[0], 'transport': 'neutral', 'maximum_inert_request_entries': 4, 'expected': 'closed_partial'},
    {'name': tests.NAMES[1], 'transport': 'interval-unknown', 'maximum_inert_request_entries': 6, 'expected': 'closed_partial_interval_unknown'},
    {'name': tests.NAMES[2], 'transport': 'outer-commit-ack', 'maximum_inert_request_entries': 0, 'expected': 'durable_outer_claim_unacknowledged_unclosed'},
    {'name': tests.NAMES[3], 'transport': 'request-commit-ack', 'maximum_inert_request_entries': 0, 'expected': 'durable_request_claim_unacknowledged_closed_unsent'},
]
READ_FORBIDDEN = REAL_BOUNDARIES + EXECUTION_BOUNDARIES + (
    'benchmark.partner_beta.canonical_runtime_v3.execute',
    'benchmark.partner_beta.canonical_storage_v3.current_snapshot',
    'benchmark.partner_beta.canonical_storage_v3.history',
    'benchmark.partner_beta.canonical_storage_v3.installed',
    'benchmark.partner_beta.canonical_storage_v3.BoundWriter.__init__',
    'benchmark.partner_beta.canonical_storage_v3.BoundRegistry.reserve',
    'benchmark.partner_beta.canonical_storage_v3.before_send')


def state():
    result = {}
    for item in DECLARED:
        reg, _ = c.paths(item['name'])
        result[item['name']] = {'state': 'closed' if (reg / 'closed.json').exists() else
            'interrupted' if (reg / 'interrupted.json').exists() else 'not_entered_or_unclosed',
            'inert_request_entries': len(list((reg / 'dispatches').glob('*.json'))), 'resume': False}
    return result


def child_read(name):
    with ExitStack() as stack:
        denied = guards(stack, READ_FORBIDDEN)
        view = c.report(name)
        counts = {k: v.call_count for k, v in denied.items()}
        c.p.require(not any(counts.values()) and not c.g._FIXTURES and not c.g.operator._ENROLLED and not c.audit.ACTIVE,
                    'Historical reader attempted execution or current-budget refresh')
        print(json.dumps({'analysis_sha256': c.p.sha(view), 'fresh_interpreter': True,
                          'forbidden_callbacks': counts, 'private_runtime_empty': True}))


def make_suite():
    from tests.test_scoring_s36 import S36Tests
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.StorageIntegrationTests)
    for name in ('test_fourth_criterion_has_equal_stage_credit', 'test_unclear_is_valid_interval_not_retry',
                 'test_arithmetic_or_version_change_rejected', 'test_critical_cap_and_independent_observations_unchanged'):
        suite.addTest(S36Tests(name))
    return suite


def main():
    p = c.p
    p.require(not c.BASE.exists() and not list((p.ROOT / 'data/audit').glob('canonical_runtime_v3_*')),
              'Prior attempt exists; no repair/rerun or consumed identity reuse')
    for name in FILES: ast.parse((p.ROOT / name).read_text(), filename=name)
    p.require('run' not in tests.StorageIntegrationTests.__dict__, 'Framework method shadowing forbidden')
    suite = make_suite(); p.require(suite.countTestCases() == 26, 'Exactly twenty-six declared checks')
    _, rows, _, _, plan = c.g.archive.p.identities(p.panel(), 'fixture-canonical-' + tests.NAMES[0])
    p.require(len(plan) == 68 and len(rows) == 272, 'Original full plan only')
    before = c.audit.history(); current = c.audit.current_snapshot()
    sources = {name: p.digest(p.ROOT / name) for name in FILES}
    write = lambda suffix, value: c.proven.write_new(p.ROOT / (PREFIX + suffix + '.json'), value)
    write('_acceptance_intent', {'version': c.VERSION, 'native_turn': TURN, 'suite_invocations': 1, 'tests': 26,
        'lifecycles': DECLARED, 'total_inert_request_entry_ceiling': 10, 'original_conversations_each': 68,
        'original_stage_rows_each': 272, 'source_sha256': sources, 'actual_snapshot': current,
        'synthetic_claims_not_financial_events': True, 'no_repair_resume_or_successor': True, 'new_provider_calls': 0,
        'pre_invocation_review': {'static_parse_and_suite_loading_required': True,
            'accepted_v1_v2_sources_frozen': True, 'real_account_enrollment': False}})
    stream = Tee(); result = None
    with ExitStack() as stack:
        denied = guards(stack, REAL_BOUNDARIES)
        try:
            start = time.monotonic()
            with redirect_stdout(stream):
                result = unittest.TextTestRunner(stream=stream, verbosity=2, failfast=True).run(suite)
            elapsed = round(time.monotonic() - start, 3)
            c.proven.new_text(p.ROOT / (PREFIX + '_tests.txt'), stream.saved.getvalue())
            preserved = before == c.audit.history() and sources == {name: p.digest(p.ROOT / name) for name in FILES}
            counts = {k: v.call_count for k, v in denied.items()}
            evidence = {'native_turn': TURN, 'tests_run': result.testsRun, 'passed': result.wasSuccessful(),
                'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped),
                'seconds': elapsed, 'suite_invocations': 1, 'lifecycle_states': state(), 'forbidden_real_callbacks': counts,
                'preservation_passed': preserved, 'cost': current['cost'], 'source_sha256': sources}
            write('_evidence', evidence)
            p.require(result.wasSuccessful() and result.testsRun == 26 and not result.skipped and preserved and
                      not any(counts.values()), 'Acceptance failed; preserve and stop, no automatic retry')
            write('_readout', tests.RESULTS)
            artifacts = {**sources, **{str(x.relative_to(p.ROOT)): p.digest(x) for x in c.BASE.rglob('*') if x.is_file()},
                **{PREFIX + suffix: p.digest(p.ROOT / (PREFIX + suffix)) for suffix in
                   ('_acceptance_intent.json', '_tests.txt', '_evidence.json', '_readout.json')}}
            write('_verified', {'version': c.VERSION + '-verified', 'native_turn': TURN, 'tests': evidence,
                'artifact_sha256': artifacts, 'inherited_protected_sha256': before['files'],
                'actual_ledger_inventory_sha256': before['ledgers'], 'original_candidate_tree': before['candidate_tree'],
                'canonical_v2_receipt': {'path': c.audit.RECEIPT, 'sha256': c.audit.RECEIPT_SHA},
                'declared_lifecycles': DECLARED, 'inert_request_entries': 10, 'provider_calls': 0,
                'historical_snapshots_immutable': True, 'current_snapshot_read_before_new_inert_admission': True,
                'synthetic_storage_is_not_real_admission_or_financial_grant': True, 'historical_scores_changed': False,
                'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
                'cost': current['cost'], 'trust_scope': c.TRUST, 'production_enabled': False,
                'real_model_compatibility_verified': False, 'automatic_successor': False,
                'remaining_live_boundary': 'Production storage authority and shared project coordination plus secure provider/account/credential binding; only isolated registered FixtureStore integration is implemented.'})
            print(json.dumps({'receipt': PREFIX + '_verified.json', 'sha256': p.digest(p.ROOT / (PREFIX + '_verified.json')),
                'tests': result.testsRun, 'seconds': elapsed, 'lifecycle_states': state(), 'cost': current['cost']}))
        except BaseException as exc:
            if not (p.ROOT / (PREFIX + '_tests.txt')).exists():
                c.proven.new_text(p.ROOT / (PREFIX + '_tests.txt'), stream.saved.getvalue())
            try: preserved = before == c.audit.history()
            except Exception: preserved = False
            write('_failed', {'native_turn': TURN, 'exception_type': type(exc).__name__, 'message': str(exc),
                'tests_run': None if result is None else result.testsRun, 'source_sha256': sources,
                'lifecycle_states': state(), 'preservation_passed': preserved,
                'forbidden_real_callbacks': {k: v.call_count for k, v in denied.items()}, 'cost': current['cost'],
                'automatic_repair_resume_or_successor': False})
            raise


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--child-read': child_read(sys.argv[2])
    else: main()

