"""Finite prospective MiniMax text cost estimate; no invoice or hold release.

MiniMax documents the compatible interface, reasoning-inclusive generation
limit, token billing and cache metadata. The nested reasoning counter uses the
published compatible schema: it is a completion breakdown, not an added charge.
That compatibility interpretation is explicit, not provider invoice evidence.
"""
from copy import deepcopy
from datetime import date
from decimal import Decimal, ROUND_CEILING

VERSION = 'minimax-text-usage-projection-1'
MODEL = 'MiniMax-M3'
CORE = frozenset(('prompt_tokens', 'completion_tokens', 'total_tokens'))
OPTIONAL = frozenset(('total_characters', 'prompt_tokens_details', 'completion_tokens_details'))
BODY_FIELDS = frozenset(('model', 'messages', 'stream', 'reasoning_split', 'max_completion_tokens'))
SOURCES = [
    'https://platform.minimax.io/docs/pricing/overview',
    'https://platform.minimax.io/docs/api-reference/text-openai-api',
    'https://platform.minimax.io/docs/api-reference/text-chat-openai.md',
    'https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/retrieve',
]


def project(usage, *, request_body, response_model, price_date, response_tier=None):
    out = {'version': VERSION, 'state': 'unclassified', 'raw_usage': deepcopy(usage),
        'reasons': [], 'estimate_usd': None, 'estimate_with_fee_room_usd': None,
        'invoice_verified': False, 'provenance_authenticated': False,
        'hold_release_authorized': False, 'provider_calls': 0, 'sources': list(SOURCES),
        'reasoning_detail_basis': 'Explicit compatible-schema interpretation; not a MiniMax invoice.',
        'rates_usd_per_million': ['0.45', '1.80'],
        'rate_choice': 'Priority rates conservatively price standard text usage; no cache discount.'}
    reasons = out['reasons']; b = request_body
    if (type(b) is not dict or set(b) != BODY_FIELDS or b.get('model') != MODEL or
            response_model != MODEL or b.get('stream') is not False or b.get('reasoning_split') is not True or
            type(b.get('max_completion_tokens')) is not int or b.get('max_completion_tokens') != 32768 or
            type(b.get('messages')) is not list or len(b['messages']) != 2 or
            any(type(m) is not dict or set(m) != {'role', 'content'} or type(m['content']) is not str
                for m in b['messages']) or [m.get('role') for m in b['messages']] != ['system', 'user']):
        reasons.append('request_or_model_outside_finite_text_scope')
    if response_tier not in (None, 'standard'):
        reasons.append('unexpected_response_tier')
    try:
        d = date.fromisoformat(price_date)
        # Fresh primary prices must still be bound by the native manifest.
        if d.isoformat() != price_date or not date(2026, 11, 14) <= d <= date(2026, 11, 15):
            raise ValueError('outside finite observed period')
    except (ValueError, TypeError):
        reasons.append('outside_dated_price_scope')
    if type(usage) is not dict:
        reasons.append('usage_object_required'); return out
    if not CORE <= set(usage) <= CORE | OPTIONAL:
        reasons.append('missing_or_unhandled_usage_fields')
    if any(type(usage.get(k)) is not int or usage[k] < 0 for k in CORE):
        reasons.append('nonnegative_integer_counters_required'); return out
    inp, output = usage['prompt_tokens'], usage['completion_tokens']
    if usage['total_tokens'] != inp + output:
        reasons.append('inconsistent_total_tokens')
    if 'total_characters' in usage and (type(usage['total_characters']) is not int or usage['total_characters'] != 0):
        reasons.append('unclassified_character_metadata')
    for name, key, ceiling in (('prompt_tokens_details', 'cached_tokens', inp),
                                ('completion_tokens_details', 'reasoning_tokens', output)):
        if name in usage:
            details = usage[name]
            if (type(details) is not dict or set(details) != {key} or
                    type(details.get(key)) is not int or not 0 <= details[key] <= ceiling):
                reasons.append('inconsistent_or_unhandled_' + name)
    if inp > 32768 or output > 32768:
        reasons.append('usage_outside_planning_bounds')
    if reasons:
        return out
    estimate = (Decimal(inp)*Decimal('.45') + Decimal(output)*Decimal('1.80'))/1000000
    padded = (estimate*Decimal('1.30')+Decimal('.01')).quantize(Decimal('.000001'), rounding=ROUND_CEILING)
    out.update(state='classified_offline_estimate_only', estimate_usd=format(estimate, 'f'),
        estimate_with_fee_room_usd=format(padded, 'f'), input_tokens=inp,
        output_tokens_including_thoughts=output, price_date=price_date,
        fee_room='30% plus USD0.01; conservative estimate, not a billing bound',
        cached_tokens_discount_applied=False, reasoning_tokens_added_twice=False)
    return out
