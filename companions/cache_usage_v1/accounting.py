"""Validate Google's optional cache breakdown, retaining full input pricing.

Only the validated accounting projection omits the redundant breakdown before
delegation to the preserved parser. Raw response, review and usage are retained.
No global monkeypatch, transport, settlement, grade repair or cache discount.
"""
from copy import deepcopy
from benchmark.partner_beta import broader_response as original

VERSION = 'validated-text-cache-breakdown-v1'


def account(row, data):
    usage = data.get('usage')
    if row['judge'] != 'google' or not isinstance(usage, dict) or 'cached_tokens_by_modality' not in usage:
        return original.account(row, data)
    original.counters(usage, ['total_cached_tokens', 'total_input_tokens'])
    original.require(usage['total_cached_tokens'] <= usage['total_input_tokens'], 'cache_exceeds_input')
    original.text_modality(usage['cached_tokens_by_modality'], usage['total_cached_tokens'])
    projected = deepcopy(data)
    del projected['usage']['cached_tokens_by_modality']
    result = original.account(row, projected)
    result['raw_usage'] = deepcopy(usage)
    result['cache_breakdown_validation'] = VERSION
    return result
