"""One finite concrete shared-project acceptance, with no automatic successor."""
from contextlib import ExitStack, redirect_stdout
import ast
import json
import sys
import time
import unittest

from benchmark.partner_beta import canonical_runtime_v5 as c
from tests import test_canonical_runtime_v5 as tests
from scripts.verify_canonical_runtime_v1 import Tee, guards, REAL_BOUNDARIES, EXECUTION_BOUNDARIES

TURN = '01a1c036-5227-7a72-a649-da59aed9e9ea'
PREFIX = 'data/audit/canonical_runtime_v5'
FILES = (c.SELF, c.CLI, c.audit.SELF, c.audit.coordinator.SELF,
         'tests/test_canonical_runtime_v5.py', 'scripts/verify_canonical_runtime_v5.py')
DECLARED = [
    {'name': tests.NAMES[0], 'kind': 'full_original_plan_benchmark_lifecycle', 'transport': 'neutral',
     'envelope_usd': '2.000000', 'inert_send_ceiling': 4, 'expected': 'four accepted; fifth claim denied without insertion; closed partial'},
    {'name': tests.NAMES[1], 'kind': 'full_original_plan_benchmark_lifecycle', 'transport': 'interval-unknown',
     'envelope_usd': '2.000000', 'inert_send_ceiling': 6, 'expected': 'five accepted; one unknown; closed partial interval'},
    {'name': tests.TRANSACTION_NAMES[0], 'kind': 'transaction_fixture_only',
     'operation': 'admit_before_commit_rollback_then_reconcile_absent', 'envelope_usd': '1.000000', 'inert_send_ceiling': 0},
    {'name': tests.TRANSACTION_NAMES[1], 'kind': 'transaction_fixture_only',
     'operation': 'outer_commit_ack_loss_then_explicit_reconcile_and_seal', 'envelope_usd': '1.000000', 'inert_send_ceiling': 0},
    {'name': tests.TRANSACTION_NAMES[2], 'kind': 'transaction_fixture_only',
     'operation': 'admit_start_global_duplicate_denial_new_claim_ack_loss_reconcile_duplicate_denial_seal',
     'envelope_usd': '1.000000', 'inert_send_ceiling': 0},
    {'name': tests.TRANSACTION_NAMES[5], 'kind': 'transaction_fixture_only',
     'operation': 'admit_start_dependency_order_deadline_payload_quote_model_flag_denials_then_one_committed_claim_mirror_failure_duplicate_denial_seal',
     'envelope_usd': '2.000000', 'inert_send_ceiling': 0},
    {'name': tests.TRANSACTION_NAMES[4], 'kind': 'transaction_fixture_only',
     'operation': 'admit_start_two_competing_last_slot_writers_one_claim_one_busy_denial_next_slot_ceiling_denial_seal',
     'envelope_usd': '2.000000', 'inert_send_ceiling': 0},
    {'name': tests.TRANSACTION_NAMES[3], 'kind': 'negative_admission_fixture_only',
     'operation': 'shared_cap_rejection_and_five_contract_substitution_rejections', 'envelope_usd': '0.100000', 'inert_send_ceiling': 0},
]

READ_FORBIDDEN = REAL_BOUNDARIES + EXECUTION_BOUNDARIES + (
    'benchmark.partner_beta.canonical_runtime_v5.execute',
    'benchmark.partner_beta.project_bridge_v5.current_snapshot',
    'benchmark.partner_beta.project_bridge_v5.history',
    'benchmark.partner_beta.project_bridge_v5.project',
    'benchmark.partner_beta.project_bridge_v5.installed',
    'benchmark.partner_beta.project_store_v5.ProjectResolver.resolve',
    'benchmark.partner_beta.project_store_v5.isolated_project',
    'benchmark.partner_beta.project_store_v5.ProjectStore.admit_unit')


def state():
    result = {}
    for name in tests.NAMES:
        reg, _ = c.paths(name)
        result[name] = {'state': 'closed' if (reg / 'closed.json').exists() else
            'interrupted' if (reg / 'interrupted.json').exists() else 'not_entered_or_unclosed',
            'inert_send_entries': len(list((reg / 'dispatches').glob('*.json'))), 'resume': False}
    return result


def child_read(name):
    with ExitStack() as stack:
        denied = guards(stack, READ_FORBIDDEN)
        value = c.report(name); counts = {k: v.call_count for k, v in denied.items()}
        c.p.require(not any(counts.values()) and not c.audit.coordinator._INSTALLATIONS and
                    not c.audit.CURRENT and not c.g._FIXTURES, 'Reader activated execution/storage authority')
        print(json.dumps({'analysis_sha256': c.p.sha(value), 'fresh_interpreter': True, 'forbidden_callbacks': counts}))


def make_suite():
    from tests.test_scoring_s36 import S36Tests
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.ConcreteProjectTests)
    for name in ('test_fourth_criterion_has_equal_stage_credit', 'test_unclear_is_valid_interval_not_retry',
                 'test_arithmetic_or_version_change_rejected', 'test_critical_cap_and_independent_observations_unchanged'):
        suite.addTest(S36Tests(name))
    return suite


def main():
    p = c.p
    p.require(not c.BASE.exists() and not list((p.ROOT / 'data/audit').glob('canonical_runtime_v5_*')),
              'Prior attempt exists; preserve and stop, no rerun')
    for name in FILES: ast.parse((p.ROOT / name).read_text(), filename=name)
    p.require('run' not in tests.ConcreteProjectTests.__dict__, 'Do not shadow unittest.run')
    suite = make_suite(); p.require(suite.countTestCases() == 32, 'Exactly thirty-two declared checks')
    before = c.audit.history(); current = c.audit.current_snapshot()
    sources = {name: p.digest(p.ROOT / name) for name in FILES}
    write = lambda suffix, value: c.proven.write_new(p.ROOT / (PREFIX + suffix + '.json'), value)
    write('_acceptance_intent', {'version': c.VERSION, 'native_turn': TURN, 'suite_invocations': 1, 'tests': 32,
        'one_project_id': c.audit.PROJECT_ID, 'declared_units_and_operations': DECLARED,
        'benchmark_lifecycles': 2, 'full_original_conversations_each': 68, 'full_original_stage_rows_each': 272,
        'inert_send_ceiling': 10, 'transaction_fixtures_are_not_benchmark_executions': True,
        'additional_negative_probes': ['same_project_resolver_reopen', 'busy_flock', 'busy_sql_writer',
            'consumed_unit_denial', 'no_resolver_path_flag_authority', 'no_project_reset', 'fabricated_send_permit_denial'],
        'source_sha256': sources, 'actual_snapshot': current, 'no_actual_project_activation': True,
        'new_provider_calls': 0, 'no_repair_rerun_resume_or_successor': True,
        'pre_invocation_review': {'python39_future_annotations': True, 'atomic_eligibility_and_claim_same_write_transaction': True,
            'mechanical_copy_reviewed_before_invocation': True, 'ordinary_codecs_and_scorer_retained': True}})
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
                'seconds': elapsed, 'suite_invocations': 1, 'lifecycles': state(), 'forbidden_callbacks': counts,
                'preservation_passed': preserved, 'cost': current['cost'], 'source_sha256': sources}
            write('_evidence', evidence)
            p.require(result.wasSuccessful() and result.testsRun == 32 and not result.skipped and preserved and
                      not any(counts.values()) and not c.audit.coordinator._INSTALLATIONS,
                      'Acceptance failed; preserve and stop, no automatic retry')
            final = p.read(c.BASE / 'final-project-snapshot.json')
            p.require(final['accounting'] == c.audit.coordinator.ProjectStore.validate_snapshot(final), 'Final retained project differs')
            tests.RESULTS['final_project_accounting'] = final['accounting']
            write('_readout', tests.RESULTS)
            artifacts = {**sources, **{str(x.relative_to(p.ROOT)): p.digest(x) for x in c.BASE.rglob('*') if x.is_file()},
                **{PREFIX + suffix: p.digest(p.ROOT / (PREFIX + suffix)) for suffix in
                   ('_acceptance_intent.json', '_tests.txt', '_evidence.json', '_readout.json')}}
            write('_verified', {'version': c.VERSION + '-verified', 'native_turn': TURN, 'tests': evidence,
                'artifact_sha256': artifacts, 'inherited_protected_sha256': before['files'],
                'actual_ledger_inventory_sha256': before['ledgers'], 'original_candidate_tree': before['candidate_tree'],
                'canonical_v3_receipt': {'path': c.audit.RECEIPT, 'sha256': c.audit.RECEIPT_SHA},
                'sealed_v4_failure': {'path': c.audit.FAILURE, 'sha256': c.audit.FAILURE_SHA},
                'declared_units_and_operations': DECLARED, 'benchmark_lifecycles': 2, 'inert_send_entries': 10,
                'concrete_shared_project_store_and_resolver': True, 'same_store_in_isolated_tests': True,
                'historical_snapshots_immutable': True, 'provider_calls': 0, 'historical_scores_changed': False,
                'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
                'cost': current['cost'], 'trust_scope': c.TRUST, 'actual_installation_enabled': False,
                'automatic_successor': False, 'remaining_live_boundary':
                'Application-owned real installation/account/credential provisioning and an authorized network transport are absent. No path, flag, hash or synthetic factory can activate the actual project.'})
            print(json.dumps({'receipt': PREFIX + '_verified.json', 'sha256': p.digest(p.ROOT / (PREFIX + '_verified.json')),
                'tests': result.testsRun, 'seconds': elapsed, 'lifecycles': state(), 'cost': current['cost']}))
        except BaseException as exc:
            if not (p.ROOT / (PREFIX + '_tests.txt')).exists():
                c.proven.new_text(p.ROOT / (PREFIX + '_tests.txt'), stream.saved.getvalue())
            try: preserved = before == c.audit.history()
            except Exception: preserved = False
            write('_failed', {'native_turn': TURN, 'exception_type': type(exc).__name__, 'message': str(exc),
                'tests_run': None if result is None else result.testsRun, 'source_sha256': sources,
                'lifecycles': state(), 'preservation_passed': preserved,
                'forbidden_callbacks': {k: v.call_count for k, v in denied.items()}, 'cost': current['cost'],
                'automatic_repair_rerun_resume_or_successor': False})
            raise


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--child-read': child_read(sys.argv[2])
    else: main()
