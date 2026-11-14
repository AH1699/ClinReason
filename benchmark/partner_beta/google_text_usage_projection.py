"""Offline accounting diagnosis for the saved corrected-report response.

This is not installed in a sender, decoder, ledger or budget gate. It preserves
raw metadata and classifies one finite text-only shape. A classified result is
an estimate, never settlement evidence or authority to release a hold.
"""
from copy import deepcopy
from datetime import date
from decimal import Decimal, ROUND_CEILING

VERSION = 'google-text-usage-projection-1'
MODEL = 'gemini-3.8-flash'
PRICE_URL = 'https://aistudio.google.com/docs/pricing#gemini-3.8-flash'
SCHEMA_URL = 'https://aistudio.google.com/api-reference/interactions-api'
COUNTERS = frozenset(('total_tokens', 'total_input_tokens', 'initial_input_tokens',
    'total_output_tokens', 'total_thought_tokens', 'total_cached_tokens',
    'total_tool_use_tokens'))
FIELDS = COUNTERS | {'input_tokens_by_modality'}
BODY_FIELDS = frozenset(('model', 'input', 'system_instruction', 'store', 'stream',
                         'generation_config', 'response_format'))


def project(usage, *, request_body, response_model, price_date, tier='standard'):
    """Classify supplied evidence; caller provenance remains unauthenticated.

Prices are the dated November 13–December 31, 2026 standard text scenario.
Positive cache/tool usage, another modality, missing fields or new fields need
their own treatment. They are not silently discarded or assigned zero cost.
"""
    out = {'version': VERSION, 'state': 'unclassified', 'raw_usage': deepcopy(usage),
        'reasons': [], 'estimate_usd': None, 'estimate_with_fee_room_usd': None,
        'invoice_verified': False, 'provenance_authenticated': False,
        'native_guard_changed': False, 'hold_release_authorized': False,
        'provider_calls': 0, 'price_source': PRICE_URL, 'schema_source': SCHEMA_URL}
    reasons = out['reasons']
    body = request_body
    if (type(body) is not dict or set(body) != BODY_FIELDS or
            body.get('model') != MODEL or response_model != MODEL or
            body.get('store') is not False or body.get('stream') is not False or
            type(body.get('input')) is not str or type(body.get('system_instruction')) is not str or
            body.get('generation_config') != {'max_output_tokens': 8192, 'thinking_level': 'low'} or
            type(body.get('response_format')) is not dict or
            set(body.get('response_format', {})) != {'type', 'mime_type', 'schema'} or
            body.get('response_format', {}).get('type') != 'text' or
            body.get('response_format', {}).get('mime_type') != 'application/json' or
            type(body.get('response_format', {}).get('schema')) is not dict or tier != 'standard'):
        reasons.append('request_or_model_outside_finite_text_scope')
    try:
        d = date.fromisoformat(price_date)
        if d.isoformat() != price_date or not date(2026, 11, 13) <= d <= date(2026, 12, 31):
            raise ValueError('outside saved price period')
    except (ValueError, TypeError):
        reasons.append('outside_dated_price_scope')
    if type(usage) is not dict:
        reasons.append('usage_object_required')
        return out
    if set(usage) != FIELDS:
        reasons.append('missing_or_unhandled_usage_fields')
    if any(type(usage.get(k)) is not int or usage[k] < 0 for k in COUNTERS):
        reasons.append('nonnegative_integer_counters_required')
        return out
    inp, output, thoughts = (usage[k] for k in
        ('total_input_tokens', 'total_output_tokens', 'total_thought_tokens'))
    if usage['total_tokens'] != inp + output + thoughts:
        reasons.append('inconsistent_total_tokens')
    if usage['initial_input_tokens'] != inp:
        reasons.append('initial_input_is_not_total_input')
    modalities = usage.get('input_tokens_by_modality')
    if (type(modalities) is not list or len(modalities) != 1 or
            type(modalities[0]) is not dict or set(modalities[0]) != {'modality', 'tokens'} or
            modalities[0].get('modality') != 'text' or
            type(modalities[0].get('tokens')) is not int or modalities[0]['tokens'] != inp):
        reasons.append('input_breakdown_is_not_one_matching_text_entry')
    if usage['total_cached_tokens'] != 0 or usage['total_tool_use_tokens'] != 0:
        reasons.append('cache_or_tool_usage_requires_separate_treatment')
    if inp > 32768 or output + thoughts > 8192:
        reasons.append('usage_outside_saved_planning_bounds')
    if reasons:
        return out
    estimate = (Decimal(inp) * Decimal('0.75') +
                Decimal(output + thoughts) * Decimal('3.75')) / Decimal(1_000_000)
    padded = (estimate * Decimal('1.30') + Decimal('0.01')).quantize(
        Decimal('0.000001'), rounding=ROUND_CEILING)
    out.update(state='classified_offline_estimate_only', estimate_usd=format(estimate, 'f'),
        estimate_with_fee_room_usd=format(padded, 'f'),
        price_date=price_date, input_tokens=inp, output_tokens_including_thoughts=output + thoughts,
        classified_metadata={
            'initial_input_tokens': 'same input count; not an additional input charge',
            'input_tokens_by_modality': 'matching text breakdown; not additive',
            'total_cached_tokens': 'reported zero; no cache discount assumed',
            'total_tool_use_tokens': 'reported zero; no tool-use token charge inferred'},
        fee_room='30% plus USD0.01, rounded upward to a microdollar; not a billing bound')
    return out
