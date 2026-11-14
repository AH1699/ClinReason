"""Pure prospective fine-review outcome/accounting contract; never dispatches.

Strict observation decoding stays separate from cost classification. Valid
semantic disagreement is not a fee error. Unclassified charges retain native
holds and stop continuation; no result is repaired or historical result changed.
"""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING

from . import prospective_review as review
from . import google_text_usage_projection as google
from . import minimax_text_usage_projection as minimax
from . import semantic_unit_v1 as native

VERSION = 'saved-assessment-outcome-accounting-1'
FIELD = 'saved_assessment_accounting'
require = review.q.require
money = lambda x: format(Decimal(x).quantize(Decimal('.000001'), rounding=ROUND_CEILING), 'f')


def evaluate(manifest, row, context, response):
    require(manifest.get(FIELD) == VERSION and row in manifest['rows'], 'Exact prospective accounting opt-in required')
    ctx = context; provider = ctx['provider']; request = ctx['quote_request']
    require(provider in ('google', 'minimax') and request['provider'] == provider and
            row['kind'] == 'review_'+provider and ctx['payload'] == request['body'] and
            row['model'] == ctx['model'] == request['model'] and
            ctx['endpoint_descriptor'] == request['endpoint'] and
            ctx['item']['definition']['criterion_id'] == 'HC-MT-MEDSAFE-019/initial/3',
            'Prospective task/route binding differs')
    expected_model, expected_rates, limit = (('gemini-3.8-flash', ['0.75', '3.75'], 8192)
        if provider == 'google' else ('MiniMax-M3', ['0.45', '1.80'], 32768))
    prices = manifest['prices']; created = native.p.timestamp(manifest['created_at'])
    require(row['model'] == expected_model and prices['roles'][row['kind']] == expected_rates and
            prices['reserve_multiplier'] == '1.30' and prices['reserve_fee_usd'] == '0.10' and
            prices['usage_fee_usd'] == '0.01' and request['max_output_tokens'] == limit and
            manifest['semantic_settings'][row['kind']] == {'generation': {'max_output_tokens': limit},
                'input_token_ceiling': 32768, 'billed_output_ceiling': limit} and
            native.p.timestamp(prices['observed_at']) <= created < native.p.timestamp(manifest['deadline']) <=
                native.p.timestamp(prices['expires_at']), 'Exact finite price/settings scope required')
    result = review.evaluate(request, ctx['item'], ctx['reviewer_id'], response['http_status'], response['raw'])
    bill = None
    if result['usage_model_attributable']:
        raw = review._strict(response['raw']); reader = google if provider == 'google' else minimax
        kwargs = {} if provider == 'google' else {'response_tier': raw.get('service_tier')}
        accounting = reader.project(raw['usage'], request_body=ctx['payload'], response_model=raw.get('model'),
                                    price_date=created.date().isoformat(), **kwargs)
        # A semantic review can be valid while usage remains unclassified. None
        # is deliberately returned as billing so the existing native guard
        # retains the entire hold and stops; it cannot become a zero charge.
        if accounting['state'] == 'classified_offline_estimate_only':
            amount = accounting['estimate_with_fee_room_usd']
            fee_fields = [key for key in raw if key != 'fees_uncertain' and any(
                part in key.lower() for part in ('fee', 'charge', 'billing', 'cost'))]
            bill = {'token_estimate_usd': money(accounting['estimate_usd']),
                'estimated_reserved_usd': amount, 'invoice_verified': False,
                'usage': deepcopy(raw['usage']), 'usage_accounting': accounting,
                'unexpected': response['http_status'] != 200 or raw.get('fees_uncertain', False) is not False or
                    bool(fee_fields) or Decimal(amount) > Decimal(native.quote(manifest, row, ctx)['maximum_usd'])}
    value = None if not result['machine_checkable'] else {'review': result['compiled_review'],
        'component_result': result['finer_evaluation'], 'observation_decode': result, 'adopted': False}
    return value, bill, None if value else 'prospective_observation_contract_rejected', False
