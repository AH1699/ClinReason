"""Revision-2 allocation proof: only never-sent units; all sent margins retained."""
from .common import *

def donor_unused(plan, attempts):
    rows=[];specs={s['id']:s for s in plan['slots']}
    def add(sid,kind,amount,provider,allocation):
        key={'donor_closed_book_sha256':DONOR_SHA,'slot_id':sid,'reservation_kind':kind}
        rows.append({**key,'reservation_key_sha256':digest(key),'amount_micro':amount,'provider':provider,'allocation':allocation})
    for sid in sorted(plan['ordinary_sendable_slot_ids']):
        s=specs[sid];add(sid,'first',s['quote_micro'],s['provider'],'ordinary_first')
        if s['kind']=='judge':add(sid,'E8_replacement',s['quote_micro'],s['provider'],'E8')
    for sid in sorted(set(plan['named_recoveries'])|NAMED_CHILDREN):
        s=specs[sid];add(sid,'first',s['quote_micro'],s['provider'],'named_recovery' if sid in plan['named_recoveries'] else 'named_dependent_review')
        if s['kind']=='judge':add(sid,'E8_replacement',s['quote_micro'],s['provider'],'named_dependent_E8')
    b=plan['recovery_budget']
    for route,n in sorted(b['new_slot_recovery_maximum_counts'].items()):
        require(n==9,'Unchanged per-route pool')
        provider=route if route in ('google','minimax') else 'openrouter'
        for i in range(1,n+1):add('recovery-pool/'+route+'/'+str(i).zfill(2),'first',b['maximum_single_recovery_quote_micro'][route],provider,'dynamic_recovery_pool')
    require(len(rows)==2212 and sum(x['amount_micro'] for x in rows)==plan['maximum_hold_micro']==638460280,'Exact donor admitted allocation')
    require(len(attempts)==76 and all(a['outcome'] is not None and not a.get('recovery') and not a.get('replacement') for a in attempts),'Exact drained donor; no E8/recovery sends')
    used={(a['slot_id'],'first') for a in attempts};require(len(used)==76,'Unique sent units')
    result=[r for r in rows if (r['slot_id'],r['reservation_kind']) not in used]
    require(len(result)==2136 and sum(x['amount_micro'] for x in result)==RELEASE,'Exact proven never-sent release')
    return result
