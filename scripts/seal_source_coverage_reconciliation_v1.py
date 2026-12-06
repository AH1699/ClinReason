"""Seal saved coverage outputs and bilingual docs; no extraction/test invocation."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/source_coverage_reconciliation_v1'
VERIFIED_SHA = '9d3750b8a9f764b67c99bfb15bb48ae54a505ec0b822b5e075b808fd7009ce7a'


def raw(name): return (ROOT / name).read_bytes()
def sha(name): return hashlib.sha256(raw(name)).hexdigest()
def read(name): return json.loads(raw(name))


def main():
    target = ROOT / (PREFIX + '_closeout.json')
    assert not target.exists(), 'Closeout already sealed'
    assert sha(PREFIX + '_verified.json') == VERIFIED_SHA
    verified = read(PREFIX + '_verified.json')
    assert verified['passed'] and len(verified['checks_passed']) == 10
    assert all(sha(n) == h for n, h in {**verified['source_sha256'], **verified['artifact_sha256']}.items())
    coverage, supplement = read(PREFIX + '_coverage.json'), read(PREFIX + '_exclusions.json')
    formats = Counter(r['context_only']['format'] for r in supplement['records'])
    gaps = Counter('/'.join(r['path'].split('/')[:2]) for r in coverage['reader_gaps'])
    kinds = {f['kind'] for f in supplement['typed_fingerprints']}
    docs = ['docs/SOURCE_COVERAGE_RECONCILIATION_V1_EN.md',
            'docs/SOURCE_COVERAGE_RECONCILIATION_V1_ZH.md', 'CURRENT_STATUS_SOURCE_COVERAGE_V1.md']
    files = list(verified['source_sha256']) + list(verified['artifact_sha256']) + docs
    files += [PREFIX + '_started.json', PREFIX + '_verified.json', 'scripts/seal_source_coverage_reconciliation_v1.py']
    result = {'native_turn': verified['native_turn'], 'sealed_at': datetime.now(timezone.utc).isoformat(),
              'status': 'SCOPED_COVERAGE_VERIFIED_GAPS_EXPLICIT_NO_RUNTIME_ADOPTION',
              'verification_invocations': 1, 'verification_checks_passed': 10,
              'seal_is_not_an_extraction_or_second_verification': True,
              'verification_receipt_sha256': VERIFIED_SHA,
              'artifact_sha256': {n: sha(n) for n in files}, 'counts': verified['counts'],
              'representation_formats': dict(formats), 'reader_gap_roots': dict(gaps),
              'typed_distinct_hashes_within_supplement_not_new_unique_calls': {
                  k: len({f['sha256'] for f in supplement['typed_fingerprints'] if f['kind'] == k}) for k in sorted(kinds)},
              'all_account_identities_unresolved': True, 'cross_account_exclusions_retained': True,
              'partial_contexts_without_global_request_id': sum('exact_global_request_id_unavailable_context_only' in r['gaps'] for r in supplement['records']),
              'representations_without_verified_full_payload': sum('full_request_payload_not_verified' in r['gaps'] for r in supplement['records']),
              'preservation': verified['preservation'], 'actual_budget_at_verification': verified['actual_budget'],
              'budget_refreshed_by_seal': False, 'project_history_complete': False, 'runtime_adopted': False,
              'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
              'historical_scores_changed': False, 'holds_released': False, 'automatic_successor': False,
              'exit': 'Offline beta score/category/missing reports remain usable. Before complete-history or live-recovery claims, separately map the named unsupported producer formats; no automatic rerun.'}
    with target.open('x', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, sort_keys=True, indent=2); f.write('\n')
    print(json.dumps({'closeout': str(target.relative_to(ROOT)), 'sha256': sha(str(target.relative_to(ROOT))),
                      'cost': verified['actual_budget']['cost']}))


if __name__ == '__main__': main()
