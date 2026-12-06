"""Prospective 429/qualified-5xx evidence and unchanged one-shot wire wrapper."""
import base64
from copy import deepcopy
from .common import digest, require, PROVIDERS, NAMED_EXCEPTIONS, NAMED_CHILDREN
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from companions.bank_v2_pilot_c2.content_blocks import evidence as content_block

CAP = 10
COOLDOWN_SECONDS = 300
RECOVERY_DELAY_SECONDS = 900
WAITING = 'rate_limited_pending_recovery'
DEPENDENT = 'waiting_for_candidate_recovery'
OUTCOMES = {'rate_limited', 'provider_unavailable'}


def evidence(request, status, raw, complete):
    if complete is not True or type(status) is not int or status not in (429,500,502,503,504):
        return None
    if content_block(request, status, raw, complete):
        return None
    try:
        body = wire.strict_json(raw, wire.LIMIT)
    except (ValueError, TypeError, UnicodeError, RecursionError):
        return None
    # 429 retains its original object contract; only the reviewed 5xx extension
    # admits a one-element array. Never unwrap a multi-item response.
    array_wrapped = isinstance(body, list)
    if array_wrapped:
        if status == 429 or len(body) != 1:return None
        body = body[0]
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
    if status != 429:
        def conflict(value):
            if isinstance(value, dict):
                return any(k in ('content','text','steps','choices','outputs','output','answer','candidates') or conflict(v)
                           for k,v in value.items())
            return isinstance(value, list) and any(conflict(v) for v in value)
        if conflict(body):return None
    return {'classification': 'rate_limited' if status == 429 else 'provider_unavailable',
            'complete': True, 'status': status, 'array_wrapped': array_wrapped,
            'json_error_body': True, 'usage_absent': True, 'retry_after_ignored': True}


def recovery_request(original):
    require(not original.get('recovery_of'), 'A recovery can never be recovered again')
    result = deepcopy(original)
    result.update(id=digest({'phase': 'batch2-r5-rate-recovery-v1', 'recovery_of': original['id']}),
                  recovery_of=original['id'])
    return result


def recovery_budget(specs, ordinary_ids):
    """Nine recoveries/provider total, including the four named historical ones.

    Three candidate recoveries each reserve two first/E8 reviews. The named
    judge recovery has no E8. All dynamic candidate reviews are already in base.
    """
    ordinary = set(ordinary_ids)
    extra = NAMED_CHILDREN
    base = {p: sum(specs[i]['quote_micro'] * (2 if specs[i]['kind'] == 'judge' else 1)
                   for i in ordinary if specs[i]['provider'] == p) for p in PROVIDERS}
    named = {p: sum(2 * specs[i]['quote_micro'] for i in extra if specs[i]['provider'] == p)
                + sum(specs[i]['quote_micro'] for i in NAMED_EXCEPTIONS if specs[i]['provider'] == p)
             for p in PROVIDERS}
    maxima = {p: max(specs[i]['quote_micro'] for i in ordinary | extra if specs[i]['provider'] == p)
              for p in PROVIDERS}
    counts = {p:9-sum(specs[i]['provider']==p for i in NAMED_EXCEPTIONS) for p in PROVIDERS}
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
