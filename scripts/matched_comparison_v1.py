"""Offline matched-case comparison rehearsal, status and artifact verification."""
import argparse
import json
import re
from datetime import datetime, timezone
from benchmark.partner_beta import matched_comparison_v1 as c
from scripts import partial_outcomes_v1 as prior

p = c.p
RECEIPT = 'data/audit/matched_comparison_v1_verified.json'
READOUT = 'data/audit/matched_comparison_v1_readout.json'
LOG = 'data/audit/matched_comparison_v1_tests.txt'
PRIOR_SHA = '1a8e6508c98eba7393cc8830ead93c36d1602fe89b85bdb0a8571dfa1be28b44'
ARTIFACTS = ('benchmark/partner_beta/matched_comparison_v1.py', 'scripts/matched_comparison_v1.py',
    'tests/test_matched_comparison_v1.py', 'docs/MATCHED_COMPARISON_V1_EN.md', 'docs/MATCHED_COMPARISON_V1_ZH.md',
    'CURRENT_STATUS_MATCHED_COMPARISON_V1.md', READOUT, LOG)


def preserved():
    before = prior.preserved()
    p.require(p.r.digest(p.r.ROOT/prior.RECEIPT) == PRIOR_SHA, 'Partial report receipt changed')
    receipt = p.r.read(p.r.ROOT/prior.RECEIPT)
    guards = {**before['artifact_sha256'], prior.RECEIPT: PRIOR_SHA, **receipt['artifact_sha256']}
    for path, expected in guards.items():
        p.require(p.r.digest(p.r.ROOT/path) == expected, 'Preserved artifact drift: '+path)
    return {**before, 'artifact_sha256': guards, 'prior_receipt_sha256': PRIOR_SHA}


def compact(view):
    result = {k: view[k] for k in ('version', 'fixture_only', 'mode', 'same_subject',
        'left_snapshot_sha256', 'right_snapshot_sha256', 'coverage', 'mapping_sha256',
        'planned_conversations', 'planned_criterion_language_units', 'comparison_numeric_eligible',
        'overall_difference', 'dimension_differences', 'ranking', 'policy_adopted', 'new_provider_calls', 'limitations')}
    result['protocol_comparison'] = {k: view['protocol_comparison'][k] for k in
        ('left_protocol', 'right_protocol', 'protocol_compatible', 'planned', 'matched_complete',
         'left_complete', 'right_complete', 'matched_unit_ids', 'comparison_numeric_eligible', 'ranking', 'label', 'limitation')}
    for side in ('left', 'right'):
        result[side] = {'original': prior.compact(view[side+'_original']),
            'common_mapping_coverage': view[side+'_common']['mapping_diagnostic']['coverage'],
            'common_dimensions': view[side+'_common']['mapping_diagnostic']['dimensions'],
            'common_safety_stages': len(view[side+'_common']['stage_safety']),
            'common_partial_overall': view['protocol_comparison'][side+'_common_subset']['overall']}
    return result


def build():
    before = preserved()
    left = p.fixture(model='fixture-A'); right = p.fixture(model='fixture-B')
    lr = [r for r in left['rows'] if r['kind'] == 'judge_first' and r['stage'] == 'update']
    rr = [r for r in right['rows'] if r['kind'] == 'judge_first' and r['stage'] == 'initial']
    left = p.fixture(model='fixture-A', states={lr[0]['id']: 'unknown'})
    right = p.fixture(model='fixture-B', states={rr[1]['id']: 'rejected'})
    comparison = c.compare(left, right)
    status = c.saved_status()
    after = preserved(); p.require(before == after, 'Protected history changed')
    return {'version': c.VERSION, 'measured_status': status, 'partial_fixture_comparison': compact(comparison),
        'budget': after['budget'], 'paid_calls': 0, 'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000',
        'preservation_sha256': p.r.sha(after),
        'next_gap_review': 'Engineering route ready. A genuine second measured candidate and an adopted partial/dimension policy are not supplied by fixture success.'}


def seal():
    before = preserved(); fresh = build()
    p.require(p.r.read(p.r.ROOT/READOUT) == fresh, 'Saved comparison readout drift')
    log = (p.r.ROOT/LOG).read_text(); count = re.search(r'Ran (\d+) tests', log)
    p.require(count and log.rstrip().endswith('OK'), 'Passing comparison log required')
    after = preserved(); p.require(before == after, 'Preserved inputs changed')
    return {'version': c.VERSION+'-verified', 'verified_at_utc': datetime.now(timezone.utc).isoformat(),
        'artifact_sha256': {x: p.r.digest(p.r.ROOT/x) for x in ARTIFACTS}, 'preservation': after,
        'tests': {'passed': int(count[1]), 'log': LOG, 'full_repository_suite_run': False},
        'paid_calls': 0, 'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000',
        'budget': after['budget'], 'policy_adopted': False, 'production_activation': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('saved-status', 'rehearse', 'seal', 'verify'))
    args = parser.parse_args()
    if args.command == 'saved-status': value = c.saved_status()
    elif args.command == 'rehearse': value = build()
    elif args.command == 'seal': value = seal()
    else:
        saved = p.r.read(p.r.ROOT/RECEIPT); fresh = seal()
        p.require({k: v for k, v in saved.items() if k != 'verified_at_utc'} ==
                  {k: v for k, v in fresh.items() if k != 'verified_at_utc'}, 'Receipt drift')
        value = {'verified': True, 'receipt_sha256': p.r.digest(p.r.ROOT/RECEIPT),
                 'tests': fresh['tests'], 'budget': fresh['budget'], 'paid_calls': 0}
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
