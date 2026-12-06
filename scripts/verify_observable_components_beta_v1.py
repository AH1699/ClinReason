"""Bounded offline verification and additive component/report-card delivery."""
from contextlib import ExitStack, redirect_stdout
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
from benchmark.partner_beta import saved_extension_live_v1 as live
from benchmark.partner_beta import beta_scorecard_v1 as s
from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts import beta_scorecard_v1 as cli
from scripts.verify_saved_extension_report_v2 import new_text

p = s.p
LOG = 'data/audit/observable_components_beta_v1_tests.txt'
EVIDENCE = 'data/audit/observable_components_beta_v1_evidence.json'
RECEIPT = 'data/audit/observable_components_beta_v1_verified.json'
PROPOSAL = 'data/proposals/observable_components_v1.json'
READOUT = 'data/audit/beta_scorecard_v1_readout.json'
DEMO = 'data/audit/beta_scorecard_v1_coverage_demo.json'
DOCS = {lang: 'docs/BETA_TOPIC_SCORECARD_V1_'+lang.upper()+'.md' for lang in ('en', 'zh')}
FILES = ('benchmark/partner_beta/observable_components_v1.py', 'benchmark/partner_beta/beta_scorecard_v1.py',
         'scripts/beta_scorecard_v1.py', 'scripts/verify_observable_components_beta_v1.py',
         'tests/test_observable_components_v1.py', 'tests/test_beta_scorecard_v1.py',
         'docs/OBSERVABLE_COMPONENTS_BETA_V1_EN.md', 'docs/OBSERVABLE_COMPONENTS_BETA_V1_ZH.md')
TEST_MODULES = ('tests.test_observable_components_v1', 'tests.test_beta_scorecard_v1',
                'tests.test_coverage_policy_v1', 'tests.test_missing_reporting_v1')


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, text): self.saved.write(text); sys.stdout.write(text); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def main():
    outputs = (LOG, EVIDENCE, RECEIPT, PROPOSAL, READOUT, DEMO, *DOCS.values())
    p.require(all(not (p.ROOT/f).exists() for f in outputs), 'Preserve previous/partial delivery; never overwrite history')
    callbacks = {}
    with ExitStack() as stack:
        targets = [('socket', socket, 'socket'), ('create_connection', socket, 'create_connection'),
                   ('https', http.client, 'HTTPSConnection'), ('sqlite', sqlite3, 'connect'),
                   ('read_setting', local_settings, 'read_setting'), ('secure_credential', s.saved.report.e, 'secure_credential')]
        targets += [(name, live, name) for name in ('prepare', 'seal', 'configure', 'preflight', 'run')]
        for label, obj, name in targets:
            callbacks[label] = stack.enter_context(patch.object(obj, name, side_effect=AssertionError('Offline-only verification boundary')))
        before = s.components.preservation()
        code = {path: p.digest(p.ROOT/path) for path in FILES}
        suite = unittest.defaultTestLoader.loadTestsFromNames(TEST_MODULES)
        p.require(suite.countTestCases() == 61, 'Expected 18 new plus 43 existing bounded methods')
        stream = Tee(); start = time.monotonic()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        elapsed = round(time.monotonic()-start, 3)
        new_text(p.ROOT/LOG, stream.saved.getvalue())
        counts = {name: value.call_count for name, value in callbacks.items()}
        preserved = before == s.components.preservation() and code == {path: p.digest(p.ROOT/path) for path in FILES}
        evidence = {'tests_run': result.testsRun, 'passed': result.wasSuccessful(), 'failures': len(result.failures),
                    'errors': len(result.errors), 'skipped': len(result.skipped), 'seconds': elapsed,
                    'source_sha256': code, 'forbidden_callback_counts': counts, 'history_preserved': preserved,
                    'cost': before['cost'], 'new_cost_usd': '0.000000'}
        write_new(p.ROOT/EVIDENCE, evidence)
        p.require(result.wasSuccessful() and result.testsRun == 61 and not result.skipped
                  and preserved and not any(counts.values()), 'Verification failed; failure evidence preserved, no successful export')
        package = s.components.build()
        output = io.StringIO()
        with redirect_stdout(output): cli.main(['--language', 'json'])
        view = json.loads(output.getvalue())
        demo = s.coverage_demo()
        rendered = {lang: s.render(view, lang) for lang in DOCS}
        counts = {name: value.call_count for name, value in callbacks.items()}
        p.require(not any(counts.values()) and before == s.components.preservation(), 'Offline boundary or history changed during final CLI')
        for path, value in ((PROPOSAL, package), (READOUT, view), (DEMO, demo)):
            write_new(p.ROOT/path, value)
            p.require(p.read(p.ROOT/path) == value, 'Persisted result differs')
        for lang, path in DOCS.items():
            new_text(p.ROOT/path, rendered[lang])
            p.require(s.render(p.read(p.ROOT/READOUT), lang) == (p.ROOT/path).read_text(), 'Persisted bilingual render differs')
        p.require(before == s.components.preservation() and code == {path: p.digest(p.ROOT/path) for path in FILES}, 'Protected state changed')
        receipt = {'version': 'observable-components-beta-v1-verified', 'as_of_date': '2026-11-08',
            'parent': {'path': s.components.PARENT, 'sha256': s.components.PARENT_SHA,
                       'inherited_generic_qualification': before['parent_qualification']},
            'artifact_sha256': {**code, **{f: p.digest(p.ROOT/f) for f in (LOG, EVIDENCE, PROPOSAL, READOUT, DEMO, *DOCS.values())}},
            'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
            'tests': {'methods': 61, 'new_methods': 18, 'regression_methods': 43, 'passed': True,
                      'seconds': elapsed, 'actual_final_json_cli_runs': 1}, 'forbidden_callback_counts': counts,
            'component_example': {'criteria': 1, 'components': 3, 'languages': 2, 'synthetic_examples': 12,
                                  'component_count_is_quality': False, 'clinical_or_semantic_gold': False},
            'scorecards': {'preserved_score_cells': 20, 'real_score_recalculation': False,
                          'broader_gemini_complete': 17, 'broader_planned': 18,
                          'overall_and_triage_withheld': True, 'topic_and_quality_dimensions_distinct': True},
            'coverage_mechanics': {'synthetic_conversations': 18, 'scenarios': 7, 'policy_retroactive': False},
            'historical_ten_thirty_unchanged': True, 'paid_calls': 0, 'new_cost_usd': '0.000000',
            'new_reservations_usd': '0.000000', 'holds_released': False, 'cost': before['cost'],
            'clinical_signoff': False, 'bilingual_signoff': False, 'scoring_adoption': False,
            'partner_api_required_for_this_work': False, 'actual_blocker': None,
            'remaining_decision': 'Review component semantics and severity boundaries before any future numeric quality rule; independent beta reporting remains unblocked.'}
        write_new(p.ROOT/RECEIPT, receipt)
        print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': receipt['tests'],
                          'artifacts': len(receipt['artifact_sha256']), 'protected_files': len(before['files']),
                          'actual_ledgers': len(before['ledgers']), 'boundary_calls': counts, 'cost': before['cost']}))


if __name__ == '__main__': main()
