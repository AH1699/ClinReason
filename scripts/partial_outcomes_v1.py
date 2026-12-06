"""Offline public saved-data report and isolated partial/failure rehearsal."""
import argparse
import json
import re
from datetime import datetime, timezone
from benchmark.partner_beta import partial_outcomes_v1 as p
from scripts import category_anchors_v1 as prior

RECEIPT = 'data/audit/partial_outcomes_v1_verified.json'
READOUT = 'data/audit/partial_outcomes_v1_readout.json'
LOG = 'data/audit/partial_outcomes_v1_tests.txt'
PRIOR = 'data/audit/category_anchors_v1_verified.json'
PRIOR_SHA = '4d1a29e7750b01d111c97225a1684045b1178e50731ba194a6816797fe0ebfc1'
ARTIFACTS = ('benchmark/partner_beta/partial_outcomes_v1.py', 'scripts/partial_outcomes_v1.py',
    'tests/test_partial_outcomes_v1.py', 'docs/PARTIAL_OUTCOMES_V1_EN.md', 'docs/PARTIAL_OUTCOMES_V1_ZH.md',
    'CURRENT_STATUS_PARTIAL_OUTCOMES_V1.md', READOUT, LOG)


def preserved():
    before = prior.preserved()
    p.require(p.r.digest(p.r.ROOT/PRIOR) == PRIOR_SHA, 'Prior category proposal receipt changed')
    receipt = p.r.read(p.r.ROOT/PRIOR)
    guards = {**before['artifact_sha256'], PRIOR: PRIOR_SHA, **receipt['artifact_sha256']}
    for path, expected in guards.items():
        p.require(p.r.digest(p.r.ROOT/path) == expected, 'Preserved artifact drift: '+path)
    return {**before, 'artifact_sha256': guards, 'prior_receipt_sha256': PRIOR_SHA}


def compact(view):
    d = view['mapping_diagnostic']
    return {k: view[k] for k in ('version', 'fixture_only', 'measured_model_scores', 'snapshot_sha256',
            'protocol', 'planned_conversations', 'planned_criterion_language_units', 'complete_conversations',
            'measurement_sources_sha256', 'mapping_sha256', 'missing_is_not_zero', 'new_provider_calls')} | {
        'canonical_headline': view['canonical_scorecard']['headline'],
        'canonical_categories': view['canonical_scorecard']['categories'],
        'mapping_coverage': d['coverage'], 'dimensions': d['dimensions'],
        'partial_overall': view['partial_policy_preview']['overall'], 'partial_policy_selected': False,
        'request_coverage': view['request_coverage'],
        'unassessed_stages': sum(x['state'].startswith('unassessed_') for x in view['stage_safety']),
        'rejected_attempts_preserved': view['rejected_attempts_preserved'], 'ranking': None}


def build():
    before = preserved()
    saved = p.load_saved(); actual = p.report(saved); old = p.saved_mapping.saved_inputs()
    exact_card = actual['canonical_scorecard'] == old['canonical_scorecard']
    exact_map = actual['mapping_diagnostic'] == p.dimensions.diagnostic(p.dimensions.build_mapping(), old['records'])
    p.require(exact_card and exact_map, 'Existing complete outputs changed')
    fixture = p.fixture(); rows = fixture['rows']
    judges = [x for x in rows if x['kind'] == 'judge_first' and x['stage'] == 'initial']
    states = {judges[i]['id']: state for i, state in enumerate(('rejected', 'unknown', 'not_dispatched'))}
    candidates = [x for x in rows if x['kind'] == 'candidate' and x['stage'] == 'initial']
    states[candidates[3]['id']] = 'rejected'
    partial = p.report(p.fixture(states=states))
    empty = p.report(p.fixture(states={x['id']: 'not_dispatched' for x in candidates}))
    intervals = p.report(p.fixture(unclear=True))
    after = preserved(); p.require(before == after, 'History or budget changed')
    return {'version': p.VERSION, 'actual_complete': compact(actual), 'partial_failure_fixture': compact(partial),
        'all_unsent_fixture': compact(empty), 'interval_fixture': compact(intervals),
        'complete_canonical_exact_equality': exact_card, 'complete_mapping_exact_equality': exact_map,
        'budget': after['budget'], 'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000',
        'preservation_sha256': p.r.sha(after), 'paid_calls': 0,
        'successor': 'Separate offline same-protocol matched-case comparison; no routine approval pause'}


def seal():
    before = preserved(); fresh = build()
    p.require(p.r.read(p.r.ROOT/READOUT) == fresh, 'Saved readout drift')
    text = (p.r.ROOT/LOG).read_text(); count = re.search(r'Ran (\d+) tests', text)
    p.require(count and text.rstrip().endswith('OK'), 'Passing test log required')
    after = preserved(); p.require(before == after, 'Protected inputs changed')
    return {'version': p.VERSION+'-verified', 'verified_at_utc': datetime.now(timezone.utc).isoformat(),
        'artifact_sha256': {x: p.r.digest(p.r.ROOT/x) for x in ARTIFACTS}, 'preservation': after,
        'tests': {'passed': int(count[1]), 'log': LOG, 'full_repository_suite_run': False},
        'complete_canonical_exact_equality': True, 'complete_mapping_exact_equality': True,
        'paid_calls': 0, 'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000',
        'budget': after['budget'], 'policy_adopted': False, 'production_activation': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('saved', 'rehearse', 'seal', 'verify'))
    parser.add_argument('--detail', action='store_true', help='Full saved report, including evidence references; no raw provider reasoning')
    args = parser.parse_args()
    if args.command == 'saved':
        report = p.report(p.load_saved()); value = report if args.detail else compact(report)
    elif args.command == 'rehearse':
        value = build()
    elif args.command == 'seal':
        value = seal()
    else:
        saved = p.r.read(p.r.ROOT/RECEIPT); fresh = seal()
        p.require({k: v for k, v in saved.items() if k != 'verified_at_utc'} ==
                  {k: v for k, v in fresh.items() if k != 'verified_at_utc'}, 'Receipt drift')
        value = {'verified': True, 'receipt_sha256': p.r.digest(p.r.ROOT/RECEIPT),
                 'tests': fresh['tests'], 'budget': fresh['budget'], 'paid_calls': 0}
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
