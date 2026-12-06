"""Pure proposal arithmetic: never-sent first/E8/pool units, never sent margins."""
from .common import *

def donor_unused(plan, attempts):
    rows=[]
    def add(sid,kind,amount,provider,allocation):
        key={'donor_closed_book_sha256':DONOR_SHA,'slot_id':sid,'reservation_kind':kind}
        rows.append({**key,'reservation_key_sha256':digest(key),'amount_micro':amount,'provider':provider,'allocation':allocation})
    for s in plan['slots']:
        add(s['id'],'first',s['quote_micro'],s['provider'],'ordinary_first')
        if s['kind']=='judge':add(s['id'],'E8_replacement',s['quote_micro'],s['provider'],'E8')
    b=plan['recovery_budget']
    for p,n in b['new_slot_recovery_maximum_counts'].items():
        require(n==9,'Original provider pool')
        for i in range(1,n+1):add('recovery-pool/'+p+'/'+str(i).zfill(2),'first',b['maximum_single_recovery_quote_micro'][p],p,'dynamic_recovery_pool')
    require(len(rows)==2547 and sum(x['amount_micro'] for x in rows)==745209423,'Original full allocation')
    require(len(attempts)==225 and all(a['outcome'] is not None and not a.get('recovery') for a in attempts),'Drained donor, no recovery sends')
    used={(a['slot_id'],'E8_replacement' if a['replacement'] else 'first') for a in attempts}
    require(len(used)==225,'Unique sent units')
    result=[r for r in rows if (r['slot_id'],r['reservation_kind']) not in used]
    require(len(result)==2322 and sum(x['amount_micro'] for x in result)==RELEASE,'Exact never-sent release')
    return result
