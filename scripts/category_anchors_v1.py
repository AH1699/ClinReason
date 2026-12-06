"""Build/inspect/verify this finite proposal offline; never dispatch or adopt it."""
import argparse
import json
import re
from datetime import datetime, timezone
from benchmark.partner_beta import category_anchors_v1 as c

REPORT = 'data/audit/category_anchors_v1_coverage.json'
LOG = 'data/audit/category_anchors_v1_tests.txt'
RECEIPT = 'data/audit/category_anchors_v1_verified.json'
PRIOR = 'data/audit/finer_production_v1_verified.json'
PRIOR_SHA = 'a92f3547b355244807655ee9f4f5f14040f29a9bfd401299441e75446b11d261'
REVIEW_SHA = 'd4b8017cf8d63cc32b152c54bc62f3886298e10df7de8a321de57fd0a32ace1a'
ARTIFACTS = (c.NOTES, c.PROPOSAL, REPORT, LOG,
    'benchmark/partner_beta/category_anchors_v1.py', 'scripts/category_anchors_v1.py',
    'tests/test_category_anchors_v1.py', 'docs/CATEGORY_ANCHORS_V1_EN.md',
    'docs/CATEGORY_ANCHORS_V1_ZH.md', 'CURRENT_STATUS_CATEGORY_ANCHORS_V1.md')


def preserved():
    c.require(c.digest(PRIOR) == PRIOR_SHA, 'Prior production-seam receipt changed')
    prior = c.read(PRIOR)
    guarded = {PRIOR: PRIOR_SHA}
    for key in ('artifact_sha256', 'unchanged_ledger_sha256'):
        guarded.update(prior[key])
    earlier = c.read('data/audit/finer_atomic_v3_verified_v1.json')
    c.require(c.digest('data/audit/finer_atomic_v3_verified_v1.json') == prior['prior_receipt_sha256'], 'Earlier receipt changed')
    guarded['data/audit/finer_atomic_v3_verified_v1.json'] = prior['prior_receipt_sha256']
    guarded.update(earlier['artifact_sha256'])
    for path, want in (('data/audit/full_panel_tracks_v1_verified.json', earlier['prior_receipt_sha256']),
                       ('data/audit/post_beta_existing_families_review_v1_verified.json', REVIEW_SHA)):
        c.require(c.digest(path) == want, 'Sealed mapping/shortlist receipt changed')
        receipt = c.read(path)
        guarded[path] = want
        guarded.update(receipt['artifact_sha256'])
    # Exact selected sources, original bank/rubric and existing mappings are
    # also guarded by the sealed post-beta review; no clinical content is altered.
    review = c.read(c.SHORTLIST)
    for path, want in review['source_sha256'].items():
        guarded[path] = want
    for path, want in guarded.items():
        c.require(c.digest(path) == want, 'Preserved input changed: ' + path)
    c.require(c.read('config/professional_rubric.json')['status'] == 'authoring_only_not_clinically_calibrated',
              'Professional scoring must remain authoring-only')
    return {'artifact_sha256': guarded, 'historical_ledger_count': len(prior['unchanged_ledger_sha256']),
            'budget': prior['budget'], 'prior_receipt_sha256': PRIOR_SHA}


def verify_saved():
    proposal = c.validate(c.read(c.PROPOSAL))
    coverage = c.inspect_observations(proposal, [])
    c.require(c.read(REPORT) == coverage, 'Saved coverage changed')
    registry = c.read('data/evidence/public_sources.json')
    for source in proposal['sources']:
        ref = source['saved_registry_pointer']
        if ref:
            path, ptr = ref.split('#')
            c.require(path == 'data/evidence/public_sources.json' and c.pointer(registry, ptr)['url'] == source['url'],
                      'Saved/public source pointer mismatch')
    for family in proposal['families']:
        for lang in c.LANGUAGES:
            variant = family['variants'][lang]
            c.require(variant['translation_method'] == ('original' if lang == 'en' else 'machine_translation_unreviewed'),
                      'Language validation must not be inferred')
    return proposal, coverage


def seal():
    before = preserved(); proposal, coverage = verify_saved()
    log = (c.ROOT / LOG).read_text()
    count = re.search(r'Ran (\d+) tests', log)
    c.require(count and log.rstrip().endswith('OK'), 'Passing focused regression log required')
    after = preserved(); c.require(before == after, 'Preserved inputs changed during verification')
    return {'version': 'category-anchors-v1-offline-verified', 'verified_at_utc': datetime.now(timezone.utc).isoformat(),
        'artifact_sha256': {p: c.digest(p) for p in ARTIFACTS}, 'preservation': after,
        'tests': {'passed': int(count[1]), 'log': LOG, 'full_repository_suite_run': False},
        'families': 3, 'existing_requirements': 11, 'planned_bilingual_units': coverage['planned'],
        'quality_candidate_units': 20, 'safety_gate_only_units': 2, 'five_band_proposed_units': 2,
        'five_band_validated_units': 0, 'hand_authored_illustrations': len(proposal['illustrations']),
        'new_cases': 0, 'adopted': False, 'professional_scoring_enabled': False,
        'overall_score': None, 'category_scores': None, 'minimum_coverage_threshold': None,
        'paid_calls': 0, 'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000',
        'production_enrollment_changed': False, 'automatic_successor': False,
        'remaining_decision': 'Review whether the single five-band follow-up ladder is defensible; retain coarse/unresolved boundaries elsewhere. No scoring adoption or 90% coverage cutoff is selected.',
        'deadline_utc': proposal['deadline_utc'], 'expansion_blocks_beta': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('build', 'coverage', 'seal', 'verify'))
    args = parser.parse_args()
    if args.command == 'build':
        result = c.build()
    elif args.command == 'coverage':
        result = c.inspect_observations(c.build(), [])
    elif args.command == 'seal':
        result = seal()
    else:
        saved = c.read(RECEIPT); fresh = seal()
        c.require({k: v for k, v in saved.items() if k != 'verified_at_utc'} ==
                  {k: v for k, v in fresh.items() if k != 'verified_at_utc'}, 'Receipt drift')
        result = {'verified': True, 'receipt_sha256': c.digest(RECEIPT), 'tests': fresh['tests'],
                  'budget': fresh['preservation']['budget'], 'paid_calls': 0, 'adopted': False}
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
