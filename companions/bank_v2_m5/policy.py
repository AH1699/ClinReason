"""Prospective M5 policy, pure saved-state arithmetic; no network or live state.

Historical policies are untouched. All scopes and denominators are explicit.
"""
from collections import Counter, defaultdict
from fractions import Fraction

PROVIDERS = ('google', 'minimax', 'openrouter')
LIFETIME_CONTENT = {'google': 3, 'minimax': 0, 'openrouter': 0}
LIFETIME_TRANSPORT = {'google': 1, 'minimax': 0, 'openrouter': 0}
FINAL = {'accepted', 'lost'}
UNPROVEN = {'provider_content_block', 'transport_unknown', 'unknown'}


def lane_key(slot):
    """A judge lane retains candidate model and language, plus judge identity."""
    return '|'.join((slot['kind'], slot['model'], slot['language'],
                     slot['provider'] if slot['kind'] == 'judge' else '-'))


def coverage(slots, states, accepted_losses=None):
    accepted_losses = accepted_losses or {}
    groups = defaultdict(list)
    for slot in slots:
        groups[lane_key(slot)].append(slot)
    report = {}
    for key, items in sorted(groups.items()):
        lost = sum(states[x['id']]['state'] == 'lost' for x in items)
        planned = len(items)
        report[key] = {
            'planned': planned,
            'lost': lost,
            'pending': sum(states[x['id']]['state'] not in FINAL for x in items),
            'accepted': sum(states[x['id']]['state'] == 'accepted' for x in items),
            'loss_fraction': str(Fraction(lost, planned)),
            'above_threshold': lost * 10 > planned,
            'owner_accepted_losses': accepted_losses.get(key, 0),
            'pause_required': lost * 10 > planned and lost > accepted_losses.get(key, 0),
            'causes': dict(Counter(states[x['id']]['reason'] for x in items
                                   if states[x['id']]['state'] == 'lost')),
        }
    return report


def counters(records, prior=None):
    prior = prior or {'content_blocks': LIFETIME_CONTENT, 'transport_unknowns': LIFETIME_TRANSPORT}
    result = {}
    for provider in PROVIDERS:
        rs = [r for r in records if r['provider'] == provider]
        block = sum(r['outcome'] == 'provider_content_block' for r in rs)
        transport = sum(r['outcome'] == 'transport_unknown' for r in rs)
        result[provider] = {
            'batch_content_blocks': block,
            'lifetime_content_blocks': prior['content_blocks'][provider] + block,
            'batch_transport_unknowns': transport,
            'lifetime_transport_unknowns': prior['transport_unknowns'][provider] + transport,
            'transport_threshold_scope': 'new events in this batch, candidate and judge combined',
            'content_block_count_stop': None,
        }
    return result


def completed_reviews(records, provider):
    """Complete only after a terminal first result or its one E8 replacement.

An upstream candidate loss never enters the judge-completion window because no
judge request completed. A complete null review does. A pending first-format
reject does not. Terminal block/transport events match the inherited E7 scope.
"""
    seen = {}
    completed = []
    for r in records:
        if r['kind'] != 'judge' or r['provider'] != provider:
            continue
        old = seen.get(r['slot_id'])
        if r['replacement']:
            if old is None or old['replacement'] or old['outcome'] != 'format_reject':
                raise ValueError('E8 must follow one first known-charge format reject')
        elif old is not None:
            raise ValueError('Repeated first attempt')
        seen[r['slot_id']] = r
        if r['outcome'] == 'unknown':
            continue
        if r['outcome'] == 'format_reject' and not r['replacement']:
            continue
        completed.append({**r, 'residual_failure': bool(r['replacement'] and
                                                      r['outcome'] == 'format_reject')})
    return completed


def stop_reasons(records, forecast_micro):
    """Stop rules are cumulative within this new batch, never cleared by pause."""
    reasons = []
    if any(r['outcome'] == 'unknown' for r in records):
        reasons.append('UNKNOWN_delivery_or_accounting')
    cs = counters(records)
    for provider in PROVIDERS:
        if cs[provider]['batch_transport_unknowns'] >= 3:
            reasons.append('three_new_transport_unknowns:' + provider)
        stream = [r for r in records if r['provider'] == provider]
        # Once a threshold was crossed it remains a stop even while in-flight
        # responses drain. Evaluate every completion prefix, not just the tail.
        if any(all(r['transport_error'] for r in stream[i:i+3])
               for i in range(max(0, len(stream)-2))):
            reasons.append('three_consecutive_transport_errors:' + provider)
    for provider in ('google', 'minimax'):
        completed = completed_reviews(records, provider)
        if any(sum(r['residual_failure'] for r in completed[max(0, end-50):end]) >= 5
               for end in range(1, len(completed)+1)):
            reasons.append('five_residual_failures_latest_50_completed_slots:' + provider)
    if sum(r['cost_micro'] or 0 for r in records) * 2 > forecast_micro * 3:
        reasons.append('estimated_spend_above_1_5_forecast')
    return reasons


def completed_units(slots, states):
    by_unit = defaultdict(list)
    for s in slots:
        by_unit[s['unit']].append(s['id'])
    return sorted(u for u, ids in by_unit.items() if all(states[i]['state'] in FINAL for i in ids))


def readout(slots, states, records, accepted_losses=None, prior=None):
    """Fixed planned counts, numerical/null separation, all missingness explicit."""
    by_slot = defaultdict(list)
    for r in records:
        by_slot[r['slot_id']].append(r)
    lanes = coverage(slots, states, accepted_losses)
    for key, row in lanes.items():
        items = [s for s in slots if lane_key(s) == key]
        ids = {s['id'] for s in items}
        rows = [r for r in records if r['slot_id'] in ids]
        numeric = [states[s['id']]['level'] for s in items
                   if s['kind'] == 'judge' and states[s['id']]['state'] == 'accepted'
                   and states[s['id']]['level'] is not None]
        row.update(sent=sum(bool(by_slot[s['id']]) or states[s['id']]['state'] == 'inflight' for s in items),
                   never_sent=sum(not by_slot[s['id']] and states[s['id']]['state'] != 'inflight' for s in items),
                   numeric=len(numeric),
                   reviewed_null=sum(s['kind'] == 'judge' and states[s['id']]['state'] == 'accepted'
                                     and states[s['id']]['level'] is None for s in items),
                   terminal=sum(r['outcome'] in UNPROVEN for r in rows),
                   first_format_rejects=sum(r['outcome'] == 'format_reject' and not r['replacement'] for r in rows),
                   E8_attempts=sum(r['replacement'] for r in rows),
                   E8_accepted=sum(r['replacement'] and r['outcome'] == 'accepted' for r in rows),
                   descriptive_mean=None if not numeric else sum(numeric)/len(numeric),
                   category_counts=dict(Counter(s['category'] for s in items)))
    return {'lanes': lanes, 'counters': counters(records, prior),
            'completed_units': completed_units(slots, states),
            'mean_is_stop_rule': False, 'ceiling_accepted': True}
