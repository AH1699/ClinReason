"""Prospective evidence predicate and deterministic one-shot request wrapper."""
import base64
from copy import deepcopy
from .common import digest, require, PROVIDERS, NAMED_SLOT
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from companions.bank_v2_pilot_c2.content_blocks import evidence as content_block

CAP = 10
COOLDOWN_SECONDS = 300
RECOVERY_DELAY_SECONDS = 900
WAITING = 'rate_limited_pending_recovery'
DEPENDENT = 'waiting_for_candidate_recovery'


def evidence(request, status, raw, complete):
    if complete is not True or type(status) is not int or status != 429:
        return None
    if content_block(request, status, raw, complete):
        return None
    try:
        body = wire.strict_json(raw, wire.LIMIT)
    except (ValueError, TypeError, UnicodeError, RecursionError):
        return None
    if not isinstance(body, dict) or not isinstance(body.get('error'), (dict, str)) or not body['error']:
        return None
    if body.get('model',request['model'])!=request['model'] or any(k in body for k in ('steps','choices','outputs','output','answer')):
        return None
    def usage(value):
        if isinstance(value, dict):
            return any('usage' in k.lower() or k.lower() in ('total_tokens','prompt_tokens','completion_tokens','input_tokens','output_tokens') or usage(v)
                       for k, v in value.items())
        return isinstance(value, list) and any(usage(v) for v in value)
    if usage(body):
        return None
    return {'classification': 'rate_limited', 'complete': True, 'status': 429,
            'json_error_body': True, 'usage_absent': True, 'retry_after_ignored': True}


def recovery_request(original):
    require(not original.get('recovery_of'), 'A recovery can never be recovered again')
    result = deepcopy(original)
    result.update(id=digest({'phase': 'batch2-r5-rate-recovery-v1', 'recovery_of': original['id']}),
                  recovery_of=original['id'])
    return result


def recovery_budget(specs, ordinary_ids):
    """At most nine recoverable slots per provider before reply ten stops.

    OpenRouter's named historical slot uses one of those nine positions. All
    candidate-dependent reviews already have first/E8 capacity in the base;
    the named candidate's two reviews receive their own additional allocation.
    No assumed average, slot trimming, or sent-call credit is used.
    """
    ordinary = set(ordinary_ids)
    extra = {NAMED_SLOT + '-' + p for p in ('google', 'minimax')}
    base = {p: sum(specs[i]['quote_micro'] * (2 if specs[i]['kind'] == 'judge' else 1)
                   for i in ordinary if specs[i]['provider'] == p) for p in PROVIDERS}
    named = {p: sum(2 * specs[i]['quote_micro'] for i in extra if specs[i]['provider'] == p)
             for p in PROVIDERS}
    named['openrouter'] = specs[NAMED_SLOT]['quote_micro']
    maxima = {p: max(specs[i]['quote_micro'] for i in ordinary | extra if specs[i]['provider'] == p)
              for p in PROVIDERS}
    counts = {'google': 9, 'minimax': 9, 'openrouter': 8}
    dynamic = {p: maxima[p] * counts[p] for p in PROVIDERS}
    total = {p: base[p] + named[p] + dynamic[p] for p in PROVIDERS}
    return {'ordinary_first_and_E8_micro': base, 'named_recovery_and_reviews_E8_micro': named,
            'new_slot_recovery_pool_micro': dynamic, 'new_slot_recovery_maximum_counts': counts,
            'maximum_single_recovery_quote_micro': maxima, 'provider_total_micro': total,
            'maximum_total_micro': sum(total.values()),
            'all_recovery_attempt_maximum_counts': {p: 9 for p in PROVIDERS},
            'dependent_reviews_already_fully_reserved': True}


def original_request_view(request):
    """Remove only the verified recovery envelope for frozen router validators.

    This does not modify wire bytes, routing, settings, response or accounting.
    The durable attempt and transport witness always retain the new attempt ID.
    """
    if not request.get('recovery_of'):
        return request
    original = deepcopy(request)
    original['id'] = original.pop('recovery_of')
    require(recovery_request(original) == request, 'Only deterministic recovery ID metadata may differ')
    return original


def router_capture(request, status, raw, complete):
    from companions.openrouter_candidate_v2 import bridge as router
    from companions.ling_candidate_v1 import bridge as ling
    original = original_request_view(request)
    result = (ling if request['model'].startswith('inclusionai/') else router).capture(
        {k:v for k,v in original.items() if k!='wire_base64'}, status, raw, complete)
    if request.get('recovery_of'):
        result['request_id'] = request['id']
        if result['answer'] is not None:
            result['answer']['candidate_request_id'] = request['id']
    return result
