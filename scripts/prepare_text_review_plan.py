"""Prepare/check four inert review payloads. No sender, ledger or credential API.

This is a proposal, not native admission or a proof of semantic novelty. The
existing prospective codec and quote contract remain unchanged.
"""
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from pathlib import Path

from benchmark.partner_beta import prospective_review as review

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'data/examples/finer_triage_contrasts.json'
PRICE = 'data/proposals/independent_text_review_prices.json'
MODEL = 'gemini-3.8-flash'
REVIEWER = 'google::' + MODEL
SELECTION = (('concise_equivalent', 'en'), ('concise_equivalent', 'zh-Hans'),
             ('ambiguous_faintness', 'en'), ('ambiguous_faintness', 'zh-Hans'))
INPUT_SCENARIO = 32768
OUTPUT_LIMIT = 8192
ENVELOPE = Decimal('0.720000')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def money(value):
    return str(value.quantize(Decimal('.000001'), rounding=ROUND_CEILING))


def build():
    authored = json.loads((ROOT / SOURCE).read_bytes())
    prices = json.loads((ROOT / PRICE).read_bytes())
    review.q.require(prices['model'] == MODEL and prices['provider'] == 'google'
        and prices['standard_usd_per_million'] == ['0.75', '3.75'], 'Price/model drift')
    ri, ro = map(Decimal, prices['standard_usd_per_million'])
    raw_scenario = (INPUT_SCENARIO * ri + OUTPUT_LIMIT * ro) / 1000000
    per_call = Decimal(money(raw_scenario * Decimal('1.30') + Decimal('.10')))
    rows = []
    for name, language in SELECTION:
        answer = authored['examples'][name][language]['answer']
        item = review.q.anchors.template(authored['criterion_id'], language, answer)
        request = review.compose(item, REVIEWER, 'google', MODEL,
                                 max_output_tokens=OUTPUT_LIMIT)
        raw = review.wire.encoded(request['body'])
        review.q.require(len(raw) <= INPUT_SCENARIO, 'Conservative input scenario exceeded')
        # Deliberately no UID, nonce, filename, instructions or price in this
        # descriptor. A native resolver must still join actual historic tasks.
        content = {'task': 'observe_existing_feature_meaning_in_authored_answer',
            'criterion_id': authored['criterion_id'], 'language': language,
            'context': item['definition']['context'], 'features': item['definition']['features'],
            'answer_sha256': item['answer']['sha256'], 'reviewer': REVIEWER}
        rows.append({'slot': len(rows), 'substantive_descriptor': content,
            'proposed_content_key': digest(review.wire.encoded(content)),
            'native_identity_verified': False, 'request_bytes': len(raw),
            'request': request, 'conservative_request_exposure_usd': money(per_call)})
    review.q.require(len({r['proposed_content_key'] for r in rows}) == 4 and
                     per_call * 4 <= ENVELOPE, 'Duplicate proposal or insufficient envelope')
    sources = {p: digest((ROOT / p).read_bytes()) for p in (
        SOURCE, PRICE, 'scripts/prepare_text_review_plan.py',
        'benchmark/partner_beta/prospective_review.py')}
    sources.update(review.SOURCES)
    return {'version': 'independent-text-review-offline-proposal-1',
        'status': 'offline_checked_not_native_admitted', 'sources_sha256': sources,
        'public_price_evidence': prices, 'planned_reviews': 4, 'rows': rows,
        'author_selection_local_only': [list(x) for x in SELECTION],
        'payload_blinding': 'Only request.body and its non-auth headers are provider payload; '
            'no author notes, annotations, contrast names or expected item grades.',
        'budget': {'input_token_scenario_per_request': INPUT_SCENARIO,
            'maximum_output_including_thinking_tokens': OUTPUT_LIMIT,
            'raw_token_scenario_usd_per_request': money(raw_scenario),
            'reserve_multiplier': '1.30', 'reserve_fee_usd_per_request': '0.10',
            'usage_fee_usd_per_request': '0.01', 'four_request_scenarios_usd': money(per_call * 4),
            'proposed_outer_envelope_usd': money(ENVELOPE),
            'existing_estimated_reserved_snapshot_usd': '4.460000',
            'estimated_reserved_if_later_admitted_usd': '5.180000',
            'remaining_if_later_admitted_usd': '44.820000',
            'project_cap_usd': '50.000000', 'new_reserved_usd': '0.000000',
            'interpretation': 'Conservative scenario plus fee room, not an invoice or billing guarantee; '
                'live totals must be rechecked atomically. Do not add child quotes to their outer hold.'},
        'execution_limits': {'calls': 4, 'retries': 0, 'fallback': False, 'resume': False,
            'refill': False, 'unit_seconds': 3600, 'request_timeout_seconds': 240,
            'max_response_bytes': 2097152, 'stop_on_first_rejection_or_unknown': True,
            'new_unknown_keeps_full_request_exposure_and_outer_hold': True,
            'fee_usage_anomaly_stops': True, 'recheck_public_prices_before_activation': True},
        'activation_remaining': [
            'Lift the explicit offline-only held-risk integration boundary; standing provider budget remains valid.',
            'Bind these exact authored answer/context/feature/reviewer identities to finite actual history; '
            'retain every old logical, semantic and payload exclusion. A new hash is not novelty.',
            'Add a task-specific installed plan/identity/context/decoder route to the existing coordinator, '
            'without treating authored answers as a newly generated candidate model.',
            'Install the narrowly named held-risk assessment at the existing epoch hook; '
            'check all four identities and admit the outer envelope in the same coordinator transaction, '
            'then check no-resend and '
            'claim child exposure in one transaction. Recheck at dispatch and send-token consumption.',
            'Verify this exact route offline against concurrent duplicate claims, parent/hold drift, '
            'new unknowns, fee/budget anomalies and crash-after-commit; preserve single-use capabilities.'
        ],
        'results': {'received': 0, 'missing': 4, 'canonical_scores': None,
            'category_scores': None, 'clinical_validation': False, 'fresh_holdout': False},
        'provider_calls': 0, 'live_activation': False, 'credentials_read': False,
        'ledger_mutated': False, 'historical_scores_changed': False}


def verify(value):
    review.q.require(value == build(), 'Proposal differs from the current exact offline design')
    return {'offline_proposal_verified': True, 'planned': 4, 'missing': 4,
            'provider_calls': 0, 'new_reserved_usd': '0.000000', 'native_admission': False}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', type=Path)
    args = parser.parse_args()
    value = verify(json.loads(args.check.read_bytes())) if args.check else build()
    print(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False))
