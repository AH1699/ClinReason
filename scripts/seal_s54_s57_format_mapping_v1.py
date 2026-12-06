"""Saved-artifact closeout only; no parser verification, replay or dispatch."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/audit/s54_s57_format_mapping_v1'
VERIFIED_SHA = 'a37ff6b424a1205f7ba117d3c5498596aad75b5d00014b3405a450c87143fb41'


def sha(name): return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
def read(name): return json.loads((ROOT / name).read_bytes())


def main():
    target = ROOT / (PREFIX + '_closeout.json')
    assert not target.exists(), 'Already sealed'
    assert sha(PREFIX + '_verified.json') == VERIFIED_SHA
    receipt = read(PREFIX + '_verified.json')
    assert receipt['passed'] and len(receipt['preflight_checks']) == 4 and len(receipt['checks_passed']) == 10
    assert all(sha(n) == h for n, h in {**receipt['source_sha256'], **receipt['artifact_sha256']}.items())
    value = read(PREFIX + '_supplement.json')
    requests = [r for r in value['records'] if r['qualifies_as_request']]
    docs = ['docs/S54_S57_FORMAT_MAPPING_V1_EN.md', 'docs/S54_S57_FORMAT_MAPPING_V1_ZH.md',
            'CURRENT_STATUS_S54_S57_MAPPING_V1.md']
    files = list(receipt['source_sha256']) + list(receipt['artifact_sha256']) + docs
    files += [PREFIX + s for s in ('_preflight_started.json', '_started.json', '_verified.json')]
    files += ['scripts/seal_s54_s57_format_mapping_v1.py']
    out = {'native_turn': receipt['native_turn'], 'sealed_at': datetime.now(timezone.utc).isoformat(),
           'status': 'S54_S57_FORMAT_MAPPED_CONSERVATIVE_DECLARED_BLOCKS_ONLY',
           'verification_receipt_sha256': VERIFIED_SHA,
           'preflight_invocations': 1, 'preflight_checks_passed': 4,
           'verification_invocations': 1, 'verification_checks_passed': 10,
           'seal_is_not_a_second_verification_or_extraction': True,
           'counts': receipt['counts'], 'negative_cases_rejected': receipt['negative_cases_rejected'],
           'source_role_counts': dict(Counter(r['source_version'] + ':' + r['identity']['kind'] for r in requests)),
           'distinct_declared_payload_hashes_not_unique_paid_calls': len({r['fingerprints'][0]['sha256'] for r in requests}),
           'distinct_declared_context_hashes': len({r['fingerprints'][1]['sha256'] for r in requests}),
           'artifact_sha256': {n: sha(n) for n in files}, 'usage': receipt['usage'],
           'preservation': receipt['preservation'], 'actual_budget_at_verification': receipt['actual_budget'],
           'budget_refreshed_by_seal': False,
           'actual_remaining_blockers': ['partner route/model/account evidence unavailable',
             'relevant unresolved history/alias overlap must remain excluded',
             'code-owned production installation and scoped-novelty adoption are not enabled',
             'disclosure authority for unspecified third-party provider is not presumed'],
           'offline_beta_reporting_blocked': False,
           'project_history_complete': False, 'runtime_adopted': False,
           'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
           'holds_released': False, 'historical_scores_changed': False, 'automatic_successor': False}
    with target.open('x', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, sort_keys=True, indent=2); f.write('\n')
    print(json.dumps({'closeout': str(target.relative_to(ROOT)), 'sha256': sha(str(target.relative_to(ROOT))),
                      'counts': out['counts'], 'cost': receipt['actual_budget']['cost']}))


if __name__ == '__main__': main()
