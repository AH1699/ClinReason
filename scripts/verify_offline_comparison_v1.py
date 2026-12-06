"""One finite saved-only comparison suite; every execution/writer seam forbidden."""
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sqlite3
import sys
import time
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urlparse

from benchmark.partner_beta import offline_comparison_v1 as c
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from scripts import partner_beta_handoff_summary_v2 as handoff
from tests import test_offline_comparison_v1 as tests

NATIVE_TURN = '01a1bf56-ee65-7253-9f62-39438e38a5f1'
LOG = 'data/audit/offline_comparison_v1_tests.txt'
EVIDENCE = 'data/audit/offline_comparison_v1_evidence.json'
RECEIPT = 'data/audit/offline_comparison_v1_verified.json'
READOUT = 'data/audit/offline_comparison_v1_readout.json'
REPORT_DIR = c.p.ROOT/'reports/offline_comparison_v1'
FILES = (c.SELF, 'scripts/offline_comparison_v1.py', 'tests/test_offline_comparison_v1.py',
         'scripts/verify_offline_comparison_v1.py')


class Tee:
    def __init__(self): self.saved = io.StringIO(); self.destination = sys.stdout
    def write(self, text): self.saved.write(text); self.destination.write(text); self.destination.flush()
    def flush(self): self.destination.flush()


def main():
    p = c.p
    p.require(all(not (p.ROOT/f).exists() for f in (LOG, EVIDENCE, RECEIPT, READOUT)) and not REPORT_DIR.exists(),
              'Preserve any prior attempt/partial output; no overwrite')
    callbacks = {}; sql_calls = 0; connect = sqlite3.connect
    allowed = {c.saved.directory('acceptance-v1-'+alias)/'archive'/file
               for alias in c.ALIASES for file in ('admission.sqlite', 'execution.sqlite')}
    def readonly(database, *args, **kwargs):
        nonlocal sql_calls
        raw = str(database); parsed = urlparse(raw); file = Path(unquote(parsed.path)).absolute()
        p.require(raw.startswith('file:') and parsed.query == 'mode=ro&immutable=1' and kwargs.get('uri') is True
                  and file == file.resolve() and file in allowed, 'Only exact existing immutable fixture archives may be opened')
        sql_calls += 1
        return connect(database, *args, **kwargs)
    with ExitStack() as stack:
        targets = ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                   'benchmark.local_settings.read_setting',
                   'benchmark.partner_beta.offline_operator_v1.run',
                   'benchmark.partner_beta.generic_coverage_v1.run_fixture',
                   'benchmark.partner_beta.generic_coverage_v1.fixture_enrollment',
                   'benchmark.partner_beta.generic_coverage_v1.resolve',
                   'benchmark.partner_beta.atomic_operator_v1.run_authorized',
                   'benchmark.partner_beta.atomic_operator_v1.fixture_enrollment',
                   'benchmark.partner_beta.atomic_operator_v1.Registry.create',
                   'benchmark.partner_beta.atomic_admission_v1.AdmissionWriter.__init__',
                   'benchmark.partner_beta.gated_controller_v3.execute_unit',
                   'benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange',
                   'benchmark.partner_beta.gated_http_v1.MockConnection.request')
        for target in targets:
            callbacks[target] = stack.enter_context(patch(target, side_effect=AssertionError('Saved comparison only; execution/credentials forbidden')))
        callbacks['secure_credential'] = stack.enter_context(patch.object(handoff.report.e, 'secure_credential',
                                                              side_effect=AssertionError('No credentials')))
        stack.enter_context(patch.object(sqlite3, 'connect', side_effect=readonly))
        before = c.preservation(); code = {f: p.digest(p.ROOT/f) for f in FILES}
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.OfflineComparisonTests)
        p.require(suite.countTestCases() == 12, 'Exact finite twelve-method plan')
        stream = Tee(); started = time.monotonic()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        seconds = round(time.monotonic()-started, 3)
        new_text(p.ROOT/LOG, stream.saved.getvalue())
        counts = {key: value.call_count for key, value in callbacks.items()}
        preserved = before == c.preservation() and code == {f: p.digest(p.ROOT/f) for f in FILES}
        write_new(p.ROOT/EVIDENCE, {'native_turn': NATIVE_TURN, 'methods': result.testsRun, 'passed': result.wasSuccessful(),
            'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped), 'seconds': seconds,
            'source_sha256': code, 'saved_comparisons': tests.RESULTS, 'mechanical_not_executed_results': tests.MECHANICAL,
            'forbidden_callback_counts': counts, 'immutable_existing_archive_sql_connections': sql_calls,
            'history_preserved': preserved, 'original_parent_test_qualification': before['prior_tests'],
            'cost': before['cost'], 'new_provider_or_fixture_dispatches': 0})
        p.require(result.wasSuccessful() and result.testsRun == 12 and not result.skipped and preserved and not any(counts.values()),
                  'Finite comparison verification failed; retained evidence; no automatic execution or repair loop')
        value = tests.OfflineComparisonTests.comparisons['complete', 'interval']
        write_new(p.ROOT/READOUT, value)
        p.require(p.read(p.ROOT/READOUT) == value, 'Persisted JSON changed')
        REPORT_DIR.mkdir(mode=0o700)
        reports = []
        for language in ('en', 'zh'):
            file = REPORT_DIR/('COMPARISON_'+language.upper()+'.md'); reports.append(str(file.relative_to(p.ROOT)))
            new_text(file, c.render(value, language))
            p.require(file.read_text() == c.render(p.read(p.ROOT/READOUT), language), 'Bilingual persistence mismatch')
        p.require(before == c.preservation() and code == {f: p.digest(p.ROOT/f) for f in FILES}, 'Source/history changed during export')
        counts = {key: value.call_count for key, value in callbacks.items()}
        p.require(not any(counts.values()), 'Forbidden execution boundary called')
        receipt = {'version': c.VERSION+'-verified', 'native_turn': NATIVE_TURN, 'as_of_date': '2026-11-09',
            'timezone': 'America/Los_Angeles', 'parent': {'path': c.PARENT, 'sha256': c.PARENT_SHA,
                'original_test_qualification': before['prior_tests'], 'inherited_generic_qualification': before['parent_qualification']},
            'artifact_sha256': {**code, **{f: p.digest(p.ROOT/f) for f in (LOG, EVIDENCE, READOUT, *reports)}},
            'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
            'original_candidate_tree': {'files': before['original_candidate_tree'][0], 'sha256': before['original_candidate_tree'][1]},
            'tests': {'methods': result.testsRun, 'passed': True, 'seconds': seconds, 'existing_archives_loaded': 3,
                'actual_fresh_json_cli': 1, 'language_cli_paths': 'formatting with authenticated result; no further dispatch',
                'unrelated_suites_run': False},
            'saved_comparisons': tests.RESULTS, 'mechanical_variants_are_not_archive_outcomes': True,
            'forbidden_callback_counts': counts, 'immutable_existing_archive_sql_connections': sql_calls,
            'new_provider_calls': 0, 'new_fixture_dispatches': 0, 'new_cost_usd': '0.000000',
            'new_reservations_usd': '0.000000', 'holds_released': False, 'cost': before['cost'],
            'real_model_compatibility_verified': False, 'historical_regrade': False, 'clinical_validation': False,
            'new_policy_adoption': False, 'automatic_successor': False, 'daily_summary_changed': False,
            'actual_blocker': None}
        write_new(p.ROOT/RECEIPT, receipt)
        print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': receipt['tests'],
            'protected_files': len(before['files']), 'preserved_fixture_files': len(before['fixture_files']),
            'actual_ledgers': len(before['ledgers']), 'boundary_calls': counts, 'cost': before['cost']}))


if __name__ == '__main__': main()
