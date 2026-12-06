"""Save the single failed expectation; check its one-line correction without rerun.

This does NOT turn the failed full suite into a passed full suite. The closeout
records both the original result and the narrow saved-data assertion check.
"""
import ast
import json
import sys

from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from tests import generic_coverage_fixtures_v1 as fixture
from scripts import verify_generic_coverage_v1 as original

p = fixture.b.p
ATTEMPT = 'data/audit/generic_coverage_v1_original_attempt.json'
CLOSEOUT = 'data/audit/generic_coverage_v1_closeout.json'
SELF = 'scripts/close_generic_coverage_v1.py'
TEST = 'tests/test_generic_coverage_v1.py'
OLD = "self.assertEqual(r['overall']['point_exact'], b.policy.m.exact(Fraction(100)))"
NEW = "self.assertEqual(r['overall']['point_exact'], b.policy.m.exact(Fraction(50)))"


def failed_attempt():
    log = (p.ROOT/original.LOG).read_text(); evidence = p.read(p.ROOT/original.EVIDENCE)
    p.require('Ran 12 tests' in log and 'FAILED (failures=1)' in log and log.count(' ... ok') == 11,
              'Exactly the original bounded suite required')
    p.require("AssertionError: {'numerator': '50', 'denominator': '1'}" in log and not evidence['tests_passed'],
              'Unexpected failure; no generic repair')
    return log, evidence


def capture():
    _, evidence = failed_attempt(); before = fixture.preservation()
    source = (p.ROOT/TEST).read_text(); p.require(source.count(OLD) == 1, 'Expected one wrong fixture assertion')
    write_new(p.ROOT/ATTEMPT, {'version': 'generic-coverage-v1-original-failed-attempt',
        'original_test_source': source, 'artifact_sha256': {name: p.digest(p.ROOT/name) for name in
            (*original.FILES, original.LOG, original.EVIDENCE)}, 'current_history': before,
        'full_suite': {'methods': 12, 'passed': 11, 'failed': 1, 'seconds': 114.248},
        'reason': 'Test expected 100; unchanged fixture marks every criterion partial, scoring 50.',
        'no_controller_rerun': True, 'provider_calls': 0})


def close():
    old = p.read(p.ROOT/ATTEMPT); _, evidence = failed_attempt()
    p.require(fixture.preservation() == old['current_history'], 'Current history changed')
    for path, digest in old['artifact_sha256'].items():
        if path != TEST: p.require(p.digest(p.ROOT/path) == digest, 'Original execution artifact changed: '+path)
    current = (p.ROOT/TEST).read_text()
    p.require(current == old['original_test_source'].replace(OLD, NEW), 'Only the single assertion may change')
    ast.parse(current)
    # Apply the corrected assertion to the actual retained fresh-run output.
    result = evidence['results']['full']
    p.require(result['overall']['point_exact'] == {'numerator': '50', 'denominator': '1'}, 'Saved result differs')
    p.require((result['planned'], result['complete'], result['missing'], result['dispatches']) == (68, 68, 0, 272)
              and result['states'] == {'accepted': 272} and result['terminal_reason'] == 'complete_intent',
              'Fresh full-panel fixture did not complete')
    runner_source = (p.ROOT/'benchmark/partner_beta/runner.py').read_text()
    p.require("'status':'partial','response_evidence_ref'" in runner_source, 'Mechanical fixture semantics changed')
    p.require(not fixture.b._FIXTURES and not fixture.b.PRODUCTION_ENABLED, 'No fixture/production activation allowed')
    code = {path: p.digest(p.ROOT/path) for path in (*original.FILES, SELF, original.LOG, original.EVIDENCE, ATTEMPT)}
    value = {'version': 'generic-coverage-v1-offline-closeout',
        'native_turn': '01a1b96c-8371-7902-a8bc-68e1d339d5dd',
        'verification_status': 'original_suite_11_pass_1_expectation_failure_then_saved_data_assertion_checked',
        'full_suite_rerun': False, 'claim_all_12_methods_repassed': False,
        'original_suite': old['full_suite'], 'corrected_saved_data_assertion_passed': True,
        'new_controller_runs_after_failure': 0, 'artifact_sha256': code,
        'inherited_protected_sha256': old['current_history']['files'],
        'actual_ledger_inventory_sha256': old['current_history']['ledgers'],
        'cost': old['current_history']['cost'], 'policy_sha256': fixture.b.policy.POLICY_SHA256,
        'implementation_sha256': fixture.b.sources(), 'fresh_full_panel': result,
        'unknown': evidence['results']['unknown'], 'interval': evidence['results']['interval'],
        'mechanical_boundaries_separate_from_controller_runs': True,
        'model_specific_compatibility_profile_only': True, 'partner_endpoint_verified': False,
        'historical_fixture_accounting_not_current_budget': True,
        'private_artifacts_lifetime': 'Persisted and replayed during suite; temporary stores removed on cleanup; hashes and outcomes retained.',
        'production_enabled': False, 'real_enrollment': False, 'real_calls': 0,
        'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False,
        'remaining_live_requirements': ['Verified actual partner endpoint/model and secure credential/transport binding.',
            'Fresh real registration with current consumed identity, liability, price, account, request and time checks.',
            'No fictional generic result is measured Gemini/MiniMax compatibility or clinical validation.']}
    write_new(p.ROOT/CLOSEOUT, value)
    print(json.dumps({'closeout': CLOSEOUT, 'sha256': p.digest(p.ROOT/CLOSEOUT),
        'verification_status': value['verification_status'], 'protected': len(value['inherited_protected_sha256']),
        'ledgers': len(value['actual_ledger_inventory_sha256']), 'cost': value['cost'], 'real_calls': 0}))


if __name__ == '__main__':
    if sys.argv[1:] == ['capture']: capture()
    elif sys.argv[1:] == ['check-saved']: close()
    else: raise SystemExit('Only capture or check-saved; no controller execution command')
