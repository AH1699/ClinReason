"""One fixed source-review pass and finite suite; no model or network work."""
import io
import json
import sys
import time
import unittest

from benchmark.partner_beta.finer_pilot_live_v1 import write_new
from scripts.verify_saved_extension_report_v2 import new_text
from tests import test_unresolved_anchor_support_v1 as tests

a = tests.a; p = a.p
LOG = 'data/audit/unresolved_anchor_support_v1_tests.txt'
EVIDENCE = 'data/audit/unresolved_anchor_support_v1_evidence.json'
RECEIPT = 'data/audit/unresolved_anchor_support_v1_verified.json'
FIXTURES = 'data/proposals/unresolved_anchor_support_v1_fixtures.json'
FILES = (a.SELF, 'tests/test_unresolved_anchor_support_v1.py', 'scripts/verify_unresolved_anchor_support_v1.py')


class Tee:
    def __init__(self): self.saved = io.StringIO()
    def write(self, value): self.saved.write(value); sys.stdout.write(value); sys.stdout.flush()
    def flush(self): sys.stdout.flush()


def main():
    p.require(all(not (p.ROOT/path).exists() for path in (LOG, EVIDENCE, RECEIPT, a.PROPOSAL, FIXTURES)),
              'Preserve any previous attempt; no overwrite or automatic repair loop')
    before = a.preservation(); code = {path: p.digest(p.ROOT/path) for path in FILES}
    stream = Tee(); start = time.monotonic()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(tests.UnresolvedAnchorSupportTests))
    seconds = time.monotonic()-start; new_text(p.ROOT/LOG, stream.saved.getvalue())
    write_new(p.ROOT/EVIDENCE, {'tests_passed': result.wasSuccessful(), 'tests_run': result.testsRun,
        'seconds': round(seconds, 3), 'results': tests.RESULTS, 'original_code_sha256': code,
        'fixed_review_pass': True, 'no_calls_or_clinical_inference': True})
    if not result.wasSuccessful(): raise SystemExit('Finite suite stopped; failure evidence retained; no verified receipt or repair loop')
    p.require(result.testsRun == 10 and not result.skipped, 'Exact finite test inventory')
    proposal = tests.UnresolvedAnchorSupportTests.proposal; fixtures = tests.UnresolvedAnchorSupportTests.fixtures
    write_new(p.ROOT/a.PROPOSAL, proposal); write_new(p.ROOT/FIXTURES, {'version': a.VERSION,
        'purpose': 'Finite self-authored labelled textual fixtures, not measured answers or independent gold.', 'fixtures': fixtures})
    p.require(before == a.preservation() and code == {path: p.digest(p.ROOT/path) for path in FILES},
              'Protected history/current implementation changed during review')
    receipt = {'version': a.VERSION+'-verified', 'native_turn': '01a1b97c-ac5e-73c0-88a1-615d1c451f16',
        'parent': {'path': a.PARENT, 'sha256': a.PARENT_SHA, 'qualification': before['parent_qualification']},
        'artifact_sha256': {**code, **{path: p.digest(p.ROOT/path) for path in (LOG, EVIDENCE, a.PROPOSAL, FIXTURES)}},
        'inherited_protected_sha256': before['files'], 'actual_ledger_inventory_sha256': before['ledgers'],
        'source_sha256': proposal['source_sha256'], 'summary': proposal['summary'],
        'tests': {'methods': result.testsRun, 'seconds': round(seconds, 3), 'passed': True},
        'historical_ten_thirty_unchanged': True, 'clinical_semantic_validation': False, 'five_level_adoption': False,
        'canonical_regrade': False, 'real_calls': 0, 'production_enabled': False,
        'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000', 'holds_released': False, 'cost': before['cost'],
        'next_adoption_decision': 'Separate semantic/bilingual and clinical-methods adjudication of candidate descriptors and unresolved boundaries; no full five-level adoption inferred.'}
    write_new(p.ROOT/RECEIPT, receipt)
    print(json.dumps({'receipt': RECEIPT, 'sha256': p.digest(p.ROOT/RECEIPT), 'tests': receipt['tests'],
        'summary': receipt['summary'], 'artifacts': len(receipt['artifact_sha256']),
        'protected': len(before['files']), 'ledgers': len(before['ledgers']), 'cost': before['cost']}, ensure_ascii=False))


if __name__ == '__main__': main()
