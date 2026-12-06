"""Finite offline adoption verification; preserve historical outputs verbatim."""
from contextlib import ExitStack
import http.client
import io
import json
import socket
import sqlite3
import sys
import time
import unittest
from unittest.mock import patch

from benchmark import local_settings
from benchmark.partner_beta import finer_pilot_v1 as p
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from tests import test_coverage_policy_v1 as tests
from tests.saved_answer_timing_fixtures_v1 import preservation as prior_preservation

c = tests.c
PARENT = 'data/audit/saved_answer_timing_v1_verified.json'
PARENT_SHA = '40be05710e9c9800f4838102aa9e1db08954579e397bd1ddb290cbe852266cd2'
LOG = 'data/audit/coverage_policy_v1_tests.txt'
EVIDENCE = 'data/audit/coverage_policy_v1_test_evidence.json'
RECEIPT = 'data/audit/coverage_policy_v1_verified.json'
FILES = ('benchmark/partner_beta/coverage_policy_v1.py', 'tests/test_coverage_policy_v1.py',
         'scripts/verify_coverage_policy_v1.py')


def preserved():
    value = prior_preservation()
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Latest timing seal changed')
    parent = p.read(p.ROOT/PARENT)
    p.require(value['files'] == parent['inherited_protected_sha256'] and
              value['ledgers'] == parent['actual_ledger_inventory_sha256'] and value['cost'] == parent['cost'],
              'Current real history/budget changed')
    pins = {**value['files'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/name) == sha for name, sha in pins.items()), 'Sealed artifact drift')
    p.require(c.m.ADOPTED_POLICIES == {}, 'Historical adoption table must stay unchanged')
    return {**value, 'files': pins}


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, value): self.saved.write(value); sys.stdout.write(value); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def main():
    p.require(all(not (p.ROOT/path).exists() for path in (LOG, EVIDENCE, RECEIPT)),
              'Existing verification must not be overwritten')
    before = preserved(); code = {name: p.digest(p.ROOT/name) for name in FILES}
    stream = Tee(); start = time.monotonic()
    with ExitStack() as stack:
        forbidden = {name: stack.enter_context(patch.object(obj, name, side_effect=AssertionError('Offline policy only')))
                     for obj, name in ((socket, 'socket'), (socket, 'create_connection'),
                                       (http.client, 'HTTPSConnection'), (sqlite3, 'connect'),
                                       (local_settings, 'read_setting'))}
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(tests.CoveragePolicyTests))
        counts = {name: mock.call_count for name, mock in forbidden.items()}
    seconds = time.monotonic()-start
    new_text(p.ROOT/LOG, stream.saved.getvalue())
    if not result.wasSuccessful(): raise SystemExit('Policy verification failed; log retained, no verified receipt')
    p.require(result.testsRun == 19 and not result.skipped and not any(counts.values()), 'Finite offline suite mismatch')
    p.require(before == preserved() and code == {name: p.digest(p.ROOT/name) for name in FILES},
              'Historical/new source drift during verification')
    try: c.resolve_future_binding('not-enrolled')
    except PermissionError: pass
    else: raise ValueError('No real enrollment allowed')
    evidence = {'fixture_only': True, 'policy_adopted_for_future_runs': True, **tests.RESULTS,
                'historical_scores_or_reports_rewritten': False, 'real_enrollment': False,
                'real_calls': 0, 'forbidden_callback_counts': counts}
    write_new(p.ROOT/EVIDENCE, evidence)
    receipt = {'version': c.VERSION+'-verified', 'authority': c.AUTHORITY, 'policy': c.POLICY,
               'policy_sha256': c.POLICY_SHA256, 'native_turn': '01a1b935-3728-7613-a236-6be37c8dace5',
               'separate_increment_after_timing_seal': True,
               'parent_receipt': {'path': PARENT, 'sha256': PARENT_SHA},
               'artifact_sha256': {**code, LOG: p.digest(p.ROOT/LOG), EVIDENCE: p.digest(p.ROOT/EVIDENCE)},
               'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
               'tests': {'methods': result.testsRun, 'seconds': round(seconds, 3), 'passed': True},
               'forbidden_callback_counts': counts, 'historical_adoption_table_unchanged': True,
               'historical_scores_and_withholding_unchanged': True, 'policy_adopted_for_future_runs': True,
               'future_pre_dispatch_binding_required': True, 'real_enrollment': False,
               'stage_scoring_or_critical_error_rules_changed': False, 'five_level_rubric_adopted': False,
               'formal_quality_score_adopted': False, 'real_calls': 0, 'new_cost_usd': '0.000000',
               'new_reservations_usd': '0.000000', 'holds_released': False, 'cost': before['cost']}
    write_new(p.ROOT/RECEIPT, receipt)
    p.require(p.read(p.ROOT/RECEIPT) == receipt, 'Receipt readback differs')
    print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'policy_sha256': c.POLICY_SHA256,
                      'tests': result.testsRun, 'seconds': round(seconds, 3), 'artifacts': len(receipt['artifact_sha256']),
                      'protected_files': len(before['files']), 'ledgers': len(before['ledgers']),
                      'new_calls': 0, 'cost': before['cost']}))


if __name__ == '__main__': main()
