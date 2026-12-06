"""Offline public eligibility preview. Default UNSELECTED; never adopts policy."""
import argparse
from datetime import datetime, timezone
import json
import re

from benchmark.partner_beta import coverage_sensitivity_v1 as c
from scripts import finer_v3_schema_audit_v1 as prior
from scripts import archived_operator_report_v1 as saved_archive

PRIOR_SHA = '89a71ca9a420f15117dd21e80e8a5ea39d8074eb3a1f5683f20ffea94deecf81'
READOUT = 'data/audit/coverage_sensitivity_v1_readout.json'
LOG = 'data/audit/coverage_sensitivity_v1_tests.txt'
RECEIPT = 'data/audit/coverage_sensitivity_v1_verified.json'
ARTIFACTS = ('benchmark/partner_beta/coverage_sensitivity_v1.py', 'scripts/coverage_sensitivity_v1.py',
    'tests/test_coverage_sensitivity_v1.py', 'docs/COVERAGE_SENSITIVITY_V1_EN.md',
    'docs/COVERAGE_SENSITIVITY_V1_ZH.md', READOUT, LOG)


def preserved():
    before = prior.preserved();r = prior.a.checked(prior.RECEIPT, PRIOR_SHA)
    guards = {**before['artifact_sha256'], prior.RECEIPT: PRIOR_SHA, **r['artifact_sha256']}
    for path, expected in guards.items():
        c.p.require(c.p.r.digest(c.p.r.ROOT/path) == expected, 'Preserved source drift: '+path)
    # New preview imports existing mechanics unchanged; bind their current bytes
    # in the new seal, without rewriting older receipts or adoption registries.
    for path in ('benchmark/partner_beta/missing_reporting_v1.py',
                 'scripts/coverage_proposal_counts_v1.py', 'docs/proposals/coverage_eligibility_v1.json'):
        if path not in guards:
            guards[path] = c.p.r.digest(c.p.r.ROOT/path)
    c.p.require(c.p.missing.ADOPTED_POLICIES == {}, 'No adoption is permitted')
    return {**before, 'artifact_sha256': guards, 'prior_receipt_sha256': PRIOR_SHA}


def build():
    before = preserved()
    measured = c.p.report(c.p.load_saved())
    reference = c.p.r.read(c.p.r.ROOT/saved_archive.REFERENCE)
    c.p.require(c.p.r.digest(c.p.r.ROOT/saved_archive.REFERENCE) == before['artifact_sha256'][saved_archive.REFERENCE],
                'Interrupted archive reference changed')
    interrupted = c.archive.report_archive(reference)
    value = {'version': c.VERSION, 'default_policy': 'unselected', 'policy_adopted': False,
        'measured_reference': c._alternatives(measured), 'archived_interruption': c._alternatives(interrupted),
        'mechanical_examples': c.fixture_scenarios(),
        'decision_needed': 'For future separately versioned runs only: select exact per-category/per-language floors together with observed-within-language/equal-language/equal-category arithmetic, preserved intervals, and the same floors on common complete comparison cases. This preview chooses nothing and adds no routine-call approval gate.',
        'new_provider_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
        'budget': before['budget'], 'prospective_overall': None, 'formal_dimension_scores': None,
        'ranking': None, 'global_percentage_gate': None}
    after = preserved();c.p.require(before == after, 'History or budget changed during preview')
    return {**value, 'preservation_sha256': c.p.r.sha(after)}


def seal():
    before = preserved();fresh = build()
    c.p.require(c.p.r.read(c.p.r.ROOT/READOUT) == fresh, 'Saved decision readout differs')
    log = (c.p.r.ROOT/LOG).read_text();counts = re.findall(r'Ran (\d+) tests', log)
    c.p.require(len(counts) == 1 and log.rstrip().endswith('OK') and 'FAILED' not in log, 'Passing focused test log required')
    after = preserved();c.p.require(before == after, 'History changed while sealing')
    return {'version': c.VERSION+'-verified', 'verified_at_utc': datetime.now(timezone.utc).isoformat(),
        'artifact_sha256': {p: c.p.r.digest(c.p.r.ROOT/p) for p in ARTIFACTS}, 'preservation': after,
        'tests': {'new_focused_methods_passed': int(counts[0]), 'log': LOG,
            'old_suites_rerun': False, 'full_repository_suite_run': False},
        'budget': after['budget'], 'new_provider_calls': 0, 'new_cost_usd': '0.000000',
        'new_reservations_usd': '0.000000', 'default_policy': 'unselected', 'policy_adopted': False,
        'production_enrollment': False, 'canonical_reference_unchanged': True,
        'prospective_overall': None, 'formal_dimension_scores': None, 'ranking': None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', nargs='?', default='saved', choices=('saved', 'archive', 'scenarios', 'readout', 'seal', 'verify'))
    parser.add_argument('--policy', default='unselected', choices=c.POLICIES)
    parser.add_argument('--reference');parser.add_argument('--reference-sha256')
    args = parser.parse_args(argv)
    if args.command == 'saved':
        value = c.preview_saved(args.policy)
    elif args.command == 'archive':
        if not args.reference or not args.reference_sha256:
            parser.error('archive requires --reference and --reference-sha256')
        value = c.preview_archive(args.reference, args.reference_sha256, args.policy)
    elif args.command == 'scenarios':
        value = c.fixture_scenarios()
    elif args.command == 'readout':
        value = build()
    elif args.command == 'seal':
        value = seal()
    else:
        saved = c.p.r.read(c.p.r.ROOT/RECEIPT);fresh = seal()
        c.p.require({k: v for k, v in saved.items() if k != 'verified_at_utc'} ==
                    {k: v for k, v in fresh.items() if k != 'verified_at_utc'}, 'Receipt drift')
        value = {'verified': True, 'receipt_sha256': c.p.r.digest(c.p.r.ROOT/RECEIPT),
            'tests': fresh['tests'], 'budget': fresh['budget'], 'new_provider_calls': 0}
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
