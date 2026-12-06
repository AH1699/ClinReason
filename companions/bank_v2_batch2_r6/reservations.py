"""Exact revision-5 allocation units; pure arithmetic, never a release action."""
from .common import *

def donor_units(plan):
    specs = {s['id']:s for s in plan['slots']}
    rows = []
    def add(sid, kind, amount, provider, allocation):
        key = {'donor_closed_book_sha256':DONOR_SHA, 'slot_id':sid, 'reservation_kind':kind}
        rows.append({**key, 'reservation_key_sha256':digest(key), 'amount_micro':amount,
                     'provider':provider, 'allocation':allocation})
    ordinary = set(plan['ordinary_sendable_slot_ids'])
    named = plan['named_recovery']['slot_id']
    require(named == NAMED_SLOT, 'Exact revision-5 named reserve')
    for sid in sorted(ordinary | {named, named+'-google', named+'-minimax'}):
        s = specs[sid]
        add(sid, 'first', s['quote_micro'], s['provider'], 'ordinary_first' if sid in ordinary else 'named_recovery_or_child_first')
        if s['kind']=='judge':add(sid, 'E8_replacement', s['quote_micro'], s['provider'], 'E8')
    budget = plan['recovery_budget']
    for provider, count in sorted(budget['new_slot_recovery_maximum_counts'].items()):
        require(count == {'google':9,'minimax':9,'openrouter':8}[provider], 'Exact donor dynamic pool count')
        amount = budget['maximum_single_recovery_quote_micro'][provider]
        require(count*amount == budget['new_slot_recovery_pool_micro'][provider], 'Exact donor dynamic pool amount')
        for n in range(1,count+1):
            add('recovery-pool/'+provider+'/'+str(n).zfill(2), 'first', amount, provider, 'dynamic_recovery_pool')
    require(len(rows)==1046 and len({r['reservation_key_sha256'] for r in rows})==1046, 'Exclusive original allocation units')
    require(sum(r['amount_micro'] for r in rows)==plan['maximum_hold_micro']==292860094, 'Full original donor allocation')
    return rows

def donor_unused(plan, attempts):
    require(len(attempts)==408 and all(a['outcome'] is not None for a in attempts), 'Exact drained donor')
    require(not any(a.get('recovery') for a in attempts), 'This reviewed donor issued no recovery')
    used={(a['slot_id'],'E8_replacement' if a['replacement'] else 'first') for a in attempts}
    require(len(used)==408, 'No duplicate attempt position')
    allrows=donor_units(plan)
    require(used <= {(r['slot_id'],r['reservation_kind']) for r in allrows}, 'Every sent attempt was allocated')
    rows=[r for r in allrows if (r['slot_id'],r['reservation_kind']) not in used]
    require(len(rows)==638 and sum(r['amount_micro'] for r in rows)==RELEASE, '638 never-sent units only, including unused recovery pool')
    return rows
