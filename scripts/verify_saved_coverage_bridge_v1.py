"""One bounded offline bridge suite and current-history preservation receipt."""
import io
import json
import sys
import time
import unittest

from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from tests import test_saved_coverage_bridge_v1 as tests
from tests import saved_coverage_bridge_fixtures_v1 as fixture

b = tests.b; p = b.p
LOG = 'data/audit/saved_coverage_bridge_v1_tests.txt'
EVIDENCE = 'data/audit/saved_coverage_bridge_v1_evidence.json'
RECEIPT = 'data/audit/saved_coverage_bridge_v1_verified.json'
FILES = ('benchmark/partner_beta/saved_coverage_bridge_v1.py', 'tests/saved_coverage_bridge_fixtures_v1.py',
         'tests/test_saved_coverage_bridge_v1.py', 'scripts/verify_saved_coverage_bridge_v1.py')


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, value): self.saved.write(value); sys.stdout.write(value); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def main():
    p.require(all(not (p.ROOT/path).exists() for path in (LOG, EVIDENCE, RECEIPT)), 'Preserve any previous attempt; no overwrite')
    before = fixture.preservation(); code = {path: p.digest(p.ROOT/path) for path in FILES}
    stream = Tee(); start = time.monotonic()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(tests.SavedCoverageBridgeTests))
    seconds = time.monotonic()-start; new_text(p.ROOT/LOG, stream.saved.getvalue())
    boundary_counts = fixture.OBSERVATIONS
    evidence = {'fixture_only': True, 'results': tests.RESULTS, 'private_test_contexts': boundary_counts,
                'tests_passed': result.wasSuccessful(), 'real_calls': 0,
                'minimax_settings_fixture_is_profile_only': True, 'not_live_readiness': True}
    write_new(p.ROOT/EVIDENCE, evidence)
    if not result.wasSuccessful(): raise SystemExit('Bounded bridge verification stopped; failure evidence retained, no verified receipt')
    p.require(result.testsRun == 13 and not result.skipped and boundary_counts and
        all(not any(x['real_boundary_counts'].values()) for x in boundary_counts), 'Exact finite offline inventory required')
    p.require(b.TRUSTED_FIXTURES is None and b.timing.TRUSTED_BINDING is None and not b.PRODUCTION_ENABLED,
              'Private bindings leaked or production enabled')
    p.require(before == fixture.preservation() and code == {path: p.digest(p.ROOT/path) for path in FILES},
              'Protected/current source or ledger changed')
    receipt = {'version': b.VERSION+'-verified', 'native_turn': '01a1b95a-d63b-7683-8b19-544a962431d9',
        'parent_receipt': {'path': fixture.PARENT, 'sha256': fixture.PARENT_SHA},
        'artifact_sha256': {**code, LOG: p.digest(p.ROOT/LOG), EVIDENCE: p.digest(p.ROOT/EVIDENCE)},
        'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
        'policy_sha256': b.policy.POLICY_SHA256, 'bridge_sources_sha256': b.sources(),
        'tests': {'methods': result.testsRun, 'seconds': round(seconds, 3), 'passed': True},
        'actual_persisted_controller_path': True, 'model_specific_settings_authenticated': True,
        'minimax_controller_execution_tested': False, 'minimax_profile_only_fixture': True,
        'historical_scores_and_exclusions_unchanged': True, 'historical_22_ledger_fixture_not_current_budget': True,
        'actual_current_ledgers': len(before['ledgers']), 'real_calls': 0, 'real_enrollment': False,
        'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
        'cost': before['cost'], 'production_enabled': False,
        'remaining_live_requirements': ['Fresh never-dispatched plan and current consumed-identity/budget binding.',
            'Current account/pricing/time/request limits and verified secure transport/credential bridges.',
            'A separately authenticated result-bearing MiniMax controller adapter; profile compatibility is not execution.',
            'Trusted pre-dispatch registration/result-origin persistence for a real run; never rebind closed history.']}
    write_new(p.ROOT/RECEIPT, receipt); p.require(p.read(p.ROOT/RECEIPT) == receipt, 'Receipt readback differs')
    print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': result.testsRun,
        'seconds': round(seconds, 3), 'artifacts': len(receipt['artifact_sha256']),
        'protected_files': len(before['files']), 'ledgers': len(before['ledgers']),
        'private_fixture_contexts': len(boundary_counts), 'cost': before['cost'], 'real_calls': 0}))


if __name__ == '__main__': main()
