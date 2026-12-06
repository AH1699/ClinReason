"""One bounded offline generic-controller suite, with immutable failure evidence."""
import io
import json
import sys
import time
import unittest

from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from tests import test_generic_coverage_v1 as tests
from tests import generic_coverage_fixtures_v1 as fixture

b = tests.b; p = b.p
LOG = 'data/audit/generic_coverage_v1_tests.txt'
EVIDENCE = 'data/audit/generic_coverage_v1_evidence.json'
RECEIPT = 'data/audit/generic_coverage_v1_verified.json'
FILES = ('benchmark/partner_beta/generic_coverage_v1.py', 'tests/generic_coverage_fixtures_v1.py',
         'tests/test_generic_coverage_v1.py', 'scripts/verify_generic_coverage_v1.py')


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, value): self.saved.write(value); sys.stdout.write(value); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def main():
    p.require(all(not (p.ROOT/path).exists() for path in (LOG, EVIDENCE, RECEIPT)), 'Never overwrite prior attempt evidence')
    before = fixture.preservation(); code = {path: p.digest(p.ROOT/path) for path in FILES}
    stream = Tee(); start = time.monotonic()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(tests.GenericCoverageTests))
    seconds = time.monotonic()-start; new_text(p.ROOT/LOG, stream.saved.getvalue())
    evidence = {'fixture_only': True, 'results': tests.RESULTS, 'boundaries': fixture.OBSERVATIONS,
                'tests_passed': result.wasSuccessful(), 'real_calls': 0, 'not_live_readiness': True,
                'model_specific_real_profiles_are_not_executed_models': True,
                'historical_fixture_accounting_is_not_current_budget': True}
    write_new(p.ROOT/EVIDENCE, evidence)
    if not result.wasSuccessful(): raise SystemExit('Bounded generic suite stopped; failure evidence retained, no verified receipt')
    p.require(result.testsRun == 12 and not result.skipped and fixture.OBSERVATIONS['real_network_or_credentials'] == 0,
              'Exact finite offline inventory required')
    p.require(b._FIXTURES == {} and not b.PRODUCTION_ENABLED and not b.operator.PRODUCTION_ENABLED,
              'Private bindings leaked or production enabled')
    p.require(before == fixture.preservation() and code == {path: p.digest(p.ROOT/path) for path in FILES},
              'Protected/current source or actual ledger changed')
    receipt = {'version': b.VERSION+'-verified', 'native_turn': '01a1b96c-8371-7902-a8bc-68e1d339d5dd',
        'parent_receipt': {'path': fixture.PARENT, 'sha256': fixture.PARENT_SHA},
        'artifact_sha256': {**code, LOG: p.digest(p.ROOT/LOG), EVIDENCE: p.digest(p.ROOT/EVIDENCE)},
        'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
        'policy_sha256': b.policy.POLICY_SHA256, 'implementation_sha256': b.sources(),
        'tests': {'methods': result.testsRun, 'seconds': round(seconds, 3), 'passed': True},
        'fresh_generic_controller_full_panel': {'families': 34, 'conversations': 68, 'inert_requests': 272},
        'actual_missing_tail_preserved': True, 'mechanical_boundaries_separate_from_controller_runs': True,
        'historical_scores_and_exclusions_unchanged': True, 'actual_current_ledgers': len(before['ledgers']),
        'real_calls': 0, 'real_enrollment': False, 'new_cost_usd': '0.000000',
        'new_reservations_usd': '0.000000', 'holds_released': False, 'cost': before['cost'], 'production_enabled': False,
        'remaining_live_requirements': ['Supplied and verified actual partner endpoint/model contract.',
            'Fresh trusted real registration and current identity/budget/account/price/time limits.',
            'Secure provider credential/transport binding; generic adapter is currently fictional-only.',
            'Real model-specific settings compatibility is not established by fictional generic reports.']}
    write_new(p.ROOT/RECEIPT, receipt)
    p.require(p.read(p.ROOT/RECEIPT) == receipt, 'Receipt readback differs')
    print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': result.testsRun,
        'seconds': round(seconds, 3), 'artifacts': len(receipt['artifact_sha256']),
        'protected_files': len(before['files']), 'ledgers': len(before['ledgers']), 'cost': before['cost'], 'real_calls': 0}))


if __name__ == '__main__': main()
