"""One finite non-activated route/installation preparation acceptance."""
from contextlib import ExitStack, redirect_stdout
import ast
import json
from pathlib import Path
import sqlite3
import time
import unittest
from urllib.parse import urlparse, unquote
from unittest.mock import patch

from benchmark.partner_beta import provider_installation_v6 as seam
from tests import test_provider_installation_v6 as tests
from scripts.verify_canonical_runtime_v1 import Tee, guards, REAL_BOUNDARIES, EXECUTION_BOUNDARIES

TURN = '01a1c051-c7d3-7950-aaa1-d46718bd1ec4'
PREFIX = 'data/audit/provider_installation_v6'
FILES = (seam.SELF, seam.CLI, 'tests/test_provider_installation_v6.py', 'scripts/verify_provider_installation_v6.py')
FORBIDDEN = REAL_BOUNDARIES + EXECUTION_BOUNDARIES + (
    'benchmark.partner_beta.canonical_runtime_v5.execute',
    'benchmark.partner_beta.project_store_v5.isolated_project',
    'benchmark.partner_beta.project_store_v5.ProjectStore.admit_unit',
    'benchmark.partner_beta.project_store_v5.ProjectResolver.resolve',
    'benchmark.partner_beta.project_bridge_v5.installed')


def main():
    p = seam.p
    p.require(not list((p.ROOT / 'data/audit').glob('provider_installation_v6_*')), 'Prior attempt exists; no repair/rerun')
    for name in FILES: ast.parse((p.ROOT / name).read_text(), filename=name)
    p.require('run' not in tests.InstallationSeamTests.__dict__, 'No framework method shadowing')
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.InstallationSeamTests)
    p.require(suite.countTestCases() == 16, 'Exactly sixteen declared checks')
    before = seam.history(); snapshot = seam.canonical.audit.current_snapshot()
    source = {name: p.digest(p.ROOT / name) for name in FILES}
    write = lambda suffix, value: seam.canonical.proven.write_new(p.ROOT / (PREFIX + suffix + '.json'), value)
    write('_acceptance_intent', {'version': seam.VERSION, 'native_turn': TURN, 'suite_invocations': 1, 'checks': 16,
        'draft_plan_ids': seam.PLAN_IDS, 'plans_are_not_installation_or_execution_identities': True,
        'read_only_existing_run': tests.READ_ONLY_RUN, 'existing_request_selector': 'saved dispatches 0000 and 0001, immutable inspection only',
        'new_canonical_lifecycles': 0, 'new_transaction_fixtures': 0, 'inert_send_ceiling': 0,
        'actual_and_synthetic_installations': 0, 'new_claims': 0, 'provider_calls': 0,
        'allowed_operations': ['pure_nonsecret_drafts', 'pure_structural_preflight_negatives',
            'immutable_saved_project_claim_wire_join', 'default_denied_activation_checks', 'saved_canonical_reader'],
        'source_sha256': source, 'actual_snapshot': snapshot, 'no_repair_rerun_resume_or_successor': True})
    tests.CONTEXT = {'snapshot': snapshot, 'history': before}
    stream = Tee(); result = None; sql_reads = []
    connect = sqlite3.connect
    _, folder = seam.canonical.paths(tests.READ_ONLY_RUN)
    def immutable_only(database, *args, **kwargs):
        raw = str(database); parsed = urlparse(raw)
        file = Path(unquote(parsed.path)).absolute()
        p.require(raw.startswith('file:') and parsed.query == 'mode=ro&immutable=1' and kwargs.get('uri') is True and
                  file == file.resolve() and file.parent == folder / 'archive' and
                  file.name in ('admission.sqlite', 'execution.sqlite'), 'Only exact accepted v5 immutable journals allowed')
        sql_reads.append(file.name)
        return connect(database, *args, **kwargs)
    with ExitStack() as stack:
        denied = guards(stack, FORBIDDEN)
        stack.enter_context(patch.object(sqlite3, 'connect', side_effect=immutable_only))
        try:
            start = time.monotonic()
            with redirect_stdout(stream): result = unittest.TextTestRunner(stream=stream, verbosity=2, failfast=True).run(suite)
            seconds = round(time.monotonic() - start, 3)
            seam.canonical.proven.new_text(p.ROOT / (PREFIX + '_tests.txt'), stream.saved.getvalue())
            preserved = before == seam.history() and source == {name: p.digest(p.ROOT / name) for name in FILES}
            counts = {key: value.call_count for key, value in denied.items()}
            evidence = {'native_turn': TURN, 'tests_run': result.testsRun, 'passed': result.wasSuccessful(),
                'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped),
                'unrun': 16 - result.testsRun, 'seconds': seconds, 'suite_invocations': 1,
                'forbidden_callbacks': counts, 'immutable_sql_reads': len(sql_reads), 'preservation_passed': preserved,
                'new_canonical_lifecycles': 0, 'inert_sends': 0, 'provider_calls': 0, 'installations': 0, 'claims': 0,
                'actual_cost': snapshot['cost'], 'source_sha256': source}
            write('_evidence', evidence)
            p.require(result.wasSuccessful() and result.testsRun == 16 and not result.skipped and preserved and
                      not any(counts.values()), 'Acceptance failed; preserve and stop, no automatic retry')
            write('_readout', tests.RESULTS)
            artifacts = {**source, **{PREFIX + suffix: p.digest(p.ROOT / (PREFIX + suffix)) for suffix in
                ('_acceptance_intent.json', '_tests.txt', '_evidence.json', '_readout.json')}}
            write('_verified', {'version': seam.VERSION + '-verified', 'native_turn': TURN, 'tests': evidence,
                'artifact_sha256': artifacts, 'inherited_protected_sha256': before['files'],
                'actual_ledger_inventory_sha256': before['ledgers'], 'original_candidate_tree': before['candidate_tree'],
                'v5_receipt': {'path': seam.RECEIPT, 'sha256': seam.RECEIPT_SHA},
                'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
                'actual_cost': snapshot['cost'], 'actual_installation_enabled': False,
                'secure_credentials_bound': False, 'live_provider_compatibility_verified': False,
                'historical_scores_changed': False, 'automatic_successor': False,
                'delivery_scope': 'Non-activated account/claim/wire preparation and exact operator checklist; NOT live installation/transport readiness'})
            print(json.dumps({'receipt': PREFIX + '_verified.json', 'sha256': p.digest(p.ROOT / (PREFIX + '_verified.json')),
                              'checks': result.testsRun, 'seconds': seconds, 'new_sends': 0, 'cost': snapshot['cost']}))
        except BaseException as exc:
            if not (p.ROOT / (PREFIX + '_tests.txt')).exists():
                seam.canonical.proven.new_text(p.ROOT / (PREFIX + '_tests.txt'), stream.saved.getvalue())
            try: preserved = before == seam.history()
            except Exception: preserved = False
            write('_failed', {'native_turn': TURN, 'exception_type': type(exc).__name__, 'message': str(exc),
                'tests_run': None if result is None else result.testsRun, 'source_sha256': source,
                'preservation_passed': preserved, 'forbidden_callbacks': {k: v.call_count for k, v in denied.items()},
                'actual_cost': snapshot['cost'], 'new_sends': 0, 'new_installations': 0,
                'automatic_repair_rerun_resume_or_successor': False})
            raise
        finally: tests.CONTEXT = None


if __name__ == '__main__': main()
