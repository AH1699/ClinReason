"""One corrected ten-method source-binding suite; no calls or scoring adoption."""
import io
import json
import sys
import time
import unittest

from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from tests import test_unresolved_anchor_support_v2 as tests

a = tests.a
p = a.p
LOG = 'data/audit/unresolved_anchor_support_v2_tests.txt'
EVIDENCE = 'data/audit/unresolved_anchor_support_v2_evidence.json'
RECEIPT = 'data/audit/unresolved_anchor_support_v2_verified.json'
FIXTURES = 'data/proposals/unresolved_anchor_support_v2_fixtures.json'
PROOF = a.source_bindings.PROOF
PROOF_SHA = 'fd3cfde9cc5a594b54289e415bb14b1a858a374feb0a41ae94f3c01e47cd6f32'
NATIVE_TURN = '01a1b989-1769-7213-b065-c278a08daca0'
FILES = (
    a.SELF,
    'benchmark/partner_beta/unresolved_anchor_sources_v2.py',
    'tests/test_unresolved_anchor_support_v2.py',
    'scripts/verify_unresolved_anchor_support_v2.py',
    'docs/UNRESOLVED_ANCHOR_SUPPORT_V2_EN.md',
    'docs/UNRESOLVED_ANCHOR_SUPPORT_V2_ZH.md',
    PROOF,
)


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, value): self.saved.write(value); sys.stdout.write(value); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def main():
    p.require(all(not (p.ROOT/path).exists() for path in (LOG, EVIDENCE, RECEIPT, a.PROPOSAL, FIXTURES)),
              'Preserve any previous attempt; no overwrite or automatic repair loop')
    p.require(p.digest(p.ROOT/PROOF) == PROOF_SHA,
              'The exact twelve-chain proof must predate the corrected guard and suite')
    before = a.preservation()
    p.require(before['source_chains'] == p.read(p.ROOT/PROOF), 'Prechange chain proof differs')
    code = {path: p.digest(p.ROOT/path) for path in FILES}
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests.UnresolvedAnchorSupportTests)
    p.require(suite.countTestCases() == 10, 'Exactly ten methods authorized, no expanded suite')
    stream = Tee()
    start = time.monotonic()
    result = unittest.TextTestRunner(stream=stream, verbosity=2, failfast=True).run(suite)
    seconds = time.monotonic()-start
    new_text(p.ROOT/LOG, stream.saved.getvalue())
    preservation_error = None
    preserved = False
    try:
        preserved = before == a.preservation() and code == {path: p.digest(p.ROOT/path) for path in FILES}
        if not preserved:
            preservation_error = 'Protected history, chain proof or corrected implementation changed'
    except (ValueError, KeyError, OSError) as exc:
        preservation_error = type(exc).__name__+': '+str(exc)
    success = result.wasSuccessful() and result.testsRun == 10 and not result.skipped and preserved
    write_new(p.ROOT/EVIDENCE, {
        'version': a.VERSION+'-test-evidence', 'native_turn': NATIVE_TURN,
        'tests_passed': bool(success), 'tests_run': result.testsRun,
        'failure_count': len(result.failures), 'error_count': len(result.errors),
        'skipped_count': len(result.skipped), 'seconds': round(seconds, 3),
        'results': tests.RESULTS, 'original_code_sha256': code,
        'single_corrected_suite': True, 'failfast': True,
        'prechange_chain_proof': {'path': PROOF, 'sha256': PROOF_SHA},
        'protected_history_unchanged': preserved, 'preservation_error': preservation_error,
        'protected_files': len(before['files']), 'actual_ledgers': len(before['ledgers']),
        'parent_qualification_preserved': before['parent_qualification'],
        'no_calls_or_clinical_inference': True, 'cost': before['cost'],
    })
    if not success:
        raise SystemExit('Corrected finite suite stopped; evidence retained; no receipt, repair, rerun or alternate export')
    proposal = tests.UnresolvedAnchorSupportTests.proposal
    fixtures = tests.UnresolvedAnchorSupportTests.fixtures
    write_new(p.ROOT/a.PROPOSAL, proposal)
    write_new(p.ROOT/FIXTURES, {
        'version': a.VERSION,
        'purpose': 'Finite self-authored synthetic bilingual fixtures for prospective candidate definitions; not measured answers, independent gold or an arbitrary-answer grader.',
        'fixtures': fixtures,
    })
    p.require(before == a.preservation() and code == {path: p.digest(p.ROOT/path) for path in FILES},
              'Protected history/current implementation changed during export; no verified receipt')
    receipt = {
        'version': a.VERSION+'-verified', 'native_turn': NATIVE_TURN,
        'parent': {'path': a.PARENT, 'sha256': a.PARENT_SHA, 'qualification': before['parent_qualification']},
        'artifact_sha256': {**code, **{path: p.digest(p.ROOT/path) for path in (LOG, EVIDENCE, a.PROPOSAL, FIXTURES)}},
        'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
        'source_sha256': proposal['source_sha256'],
        'source_binding_correction': before['source_chains'],
        'prechange_chain_proof': {'path': PROOF, 'sha256': PROOF_SHA},
        'summary': proposal['summary'],
        'tests': {'methods': result.testsRun, 'seconds': round(seconds, 3), 'passed': True,
                  'single_run': True, 'boundary_calls': tests.RESULTS['boundary_calls']},
        'historical_ten_thirty_unchanged': True, 'clinical_semantic_validation': False,
        'five_level_adoption': False, 'canonical_regrade': False, 'real_calls': 0,
        'production_enabled': False, 'new_cost_usd': '0.000000',
        'new_reservations_usd': '0.000000', 'holds_released': False, 'cost': before['cost'],
        'next_adoption_decision': 'Separate semantic/bilingual and clinical-methods adjudication of candidate descriptors and unresolved boundaries; no full five-level adoption inferred.',
    }
    write_new(p.ROOT/RECEIPT, receipt)
    print(json.dumps({
        'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': receipt['tests'],
        'summary': receipt['summary'], 'artifacts': len(receipt['artifact_sha256']),
        'protected': len(before['files']), 'ledgers': len(before['ledgers']), 'cost': before['cost'],
    }, ensure_ascii=False))


if __name__ == '__main__': main()
