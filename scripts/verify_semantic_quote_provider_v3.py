"""Seal one new offline codec verification; no runner lifecycle or provider call."""
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PRIOR = 'data/audit/isolated_inventory_integration_v2_verified.json'
PRIOR_SHA = 'ffe2cec425c4b395116b2da6f5fe2262e520a543d6cff8a6f224e85e24aea635'
RECEIPT = 'data/audit/semantic_quote_provider_v3_verified.json'
EXAMPLE = 'data/proposals/semantic_quote_provider_v3_example.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2); stream.write('\n')


def main():
    if any((ROOT/n).exists() for n in (RECEIPT, EXAMPLE)):
        raise ValueError('Do not overwrite existing verification or example')
    if digest(ROOT/PRIOR) != PRIOR_SHA:
        raise ValueError('Sealed predecessor changed')
    prior = json.loads((ROOT/PRIOR).read_text())
    pins = {PRIOR: PRIOR_SHA, **prior['preserved_sha256'], **prior['source_sha256'],
            'reports/beta_observations_v2/report.json': '650f58d1bc3c66f6888e033ddf6f24fb463a9c9abd2d7ff0144ed4e342515155'}
    for name, sha in pins.items():
        if digest(ROOT/name) != sha: raise ValueError('Preserved file changed: '+name)
    denied = {}
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                     'sqlite3.connect', 'benchmark.local_settings.read_setting'):
            denied[name] = stack.enter_context(patch(name, side_effect=AssertionError('Pure offline codec verification')))
        suite = unittest.TestLoader().loadTestsFromNames([
            'tests.test_semantic_quote_provider_v3', 'tests.test_beta_saved_scores_v1'])
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful() or result.testsRun != 16: raise ValueError('Offline checks failed')
        from scripts.semantic_quote_provider_example_v3 import build
        example = build()
        if any(r['decoded']['state'] != 'compiled_observations_unadopted' for r in example['cases']):
            raise ValueError('Inert example did not compose/decode')
    if any(mock.call_count for mock in denied.values()): raise ValueError('Forbidden operation')
    for name, sha in pins.items():
        if digest(ROOT/name) != sha: raise ValueError('Verification changed preserved file: '+name)
    write_new(ROOT/EXAMPLE, example)
    artifacts = ['benchmark/partner_beta/semantic_quote_provider_v3.py',
        'tests/test_semantic_quote_provider_v3.py', 'scripts/semantic_quote_provider_example_v3.py',
        'scripts/verify_semantic_quote_provider_v3.py',
        'data/audit/semantic_quote_provider_v3_official_evidence.json', EXAMPLE,
        'docs/SEMANTIC_QUOTE_PROVIDER_V3_EN.md', 'docs/SEMANTIC_QUOTE_PROVIDER_V3_ZH.md',
        'CURRENT_STATUS_SEMANTIC_QUOTE_PROVIDER_V3.md']
    value = {'version': 'semantic-quote-provider-v3-verified', 'verified_at': datetime.now(timezone.utc).isoformat(),
        'tests_passed': result.testsRun, 'test_scope': '13 pure codec tests plus 3 saved category/missing-score regressions',
        'example_kind': example['fixture_kind'], 'inert_api_shapes_checked': len(example['cases']),
        'provider_calls': 0, 'new_paid_units': 0, 'real_ledger_mutations': 0,
        'historical_scores_changed': False, 'rejected_google_repaired': False,
        'original_protocol_or_evaluator_modified': False, 'clinical_or_semantic_validation': False,
        'new_estimated_spending_usd': '0.000000', 'new_reservations_usd': '0.000000',
        'budget_unchanged': {'held_usd': '2.000000', 'available_usd': '48.000000',
                             'old_liabilities_and_original_five_dollar_hold_retained': True, 'invoice_claim': False},
        'provider_support': {'google': 'documented schema subset; this payload not live-verified',
            'minimax': 'schema mode refused; explicit prompt_only; no response_format or fallback'},
        'remaining_boundaries': ['No live compliance or semantic reliability evidence.',
            'No installation in maintained runner; pure compose/decode only.',
            'Input token count and server schema-complexity acceptance not verified offline.'],
        'runtime_installed': False, 'canonical_score': None, 'category_score': None,
        'preserved_sha256': pins, 'artifact_sha256': {n:digest(ROOT/n) for n in artifacts},
        'denied_calls': {name:mock.call_count for name,mock in denied.items()}}
    write_new(ROOT/RECEIPT, value)
    print(json.dumps({'receipt': RECEIPT, 'sha256': digest(ROOT/RECEIPT), 'tests_passed': result.testsRun,
                      'preserved_files': len(pins), 'provider_calls': 0, 'new_cost_usd': '0.000000'}, indent=2))


if __name__ == '__main__': main()
