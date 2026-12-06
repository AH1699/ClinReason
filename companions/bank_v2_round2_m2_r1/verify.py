"""Saved-only independent reconstruction; no writer state or network required."""
import base64
import sqlite3
from pathlib import Path
from .common import read, digest, require, sha, FIELDS
from companions.bank_v2_pilot_c2.store import Store
from . import requests
from companions.bank_v2_pilot_c2 import inherited
from . import preflight
from companions.bank_v2_pilot_c2.policy import format_summary


def verify(directory, artifacts):
    directory=Path(directory);plan=artifacts['PLAN.json'];authority=artifacts['AUTHORITY_PROPOSAL.json']
    book=directory/'authority.sqlite'
    store=Store(book,authority,plan)
    store.db=sqlite3.connect('file:'+str(book)+'?mode=ro',uri=True)
    store.db.row_factory=sqlite3.Row
    try: audit=store.replay()
    finally:store.db.close()
    prior=inherited.load(artifacts.get('INHERITED.json'))
    slots={s['id']:s for s in plan['slots']};answers={**artifacts['ANCHOR_INPUTS.json'],**prior['answers']};accepted={};records=[]
    original={};prior_rows={};slot_attempts={};prices=artifacts['prices'];bank=artifacts['BANK.json']
    for row in audit['rows']:
        require(row['slot'] not in plan.get('never_dispatch_slots',[]),'Protected dependent dispatched')
        require(row['state']!='intent','Unresolved intent must be marked UNKNOWN before checkpoint')
        attempt=directory/'attempts'/row['id'];r=read(attempt/'REQUEST.json');cap=read(attempt/'CAPTURE.json');slot=slots[row['slot']]
        require(digest(attempt/'CAPTURE.json')==row['capture_hash'],'Immutable capture digest')
        require(all(r[k]==row[k] for k in FIELDS),'Ledger/request identity mismatch')
        require(all(r[k] not in authority['blocked'][k] for k in FIELDS),'Historical identity collision')
        require(row['quote']==slot['quote_micro']==r['quote_micro'] and row['provider']==slot['provider'],'Exact admitted reservation')
        if row['parent']:
            require(row['parent'] in original,'Replacement follows recorded original')
            first=prior_rows[row['parent']]
            require(slot_attempts.get(slot['id'])==[row['parent']] and first['state']=='rejected'
                and first['format_reject'] and first['cost'] is not None,'Independent replacement eligibility failed')
            expected=requests.replacement(original[row['parent']],row['parent'])
        elif slot['kind']=='candidate':
            expected=artifacts['CANDIDATE_REQUESTS.json'][slot['id']]
        else:
            require(slot['answer_slot'] in answers,'Review lacks accepted or authored source')
            family=next(f for f in bank['families'] if f['id']==slot['family'])
            expected=requests.review(slot,family,answers[slot['answer_slot']],prices,prices['observed_at'])
        require(r==expected,'Exact source-bound request reconstruction failed')
        if not row['parent']:require(slot['id'] not in slot_attempts,'Original slot repeated')
        for field in FIELDS:
            duplicates=[x['id'] for x in prior_rows.values() if x[field]==r[field]]
            require(not duplicates or field!='id' and duplicates==[row['parent']],'Independent duplicate check failed')
        slot_attempts.setdefault(slot['id'],[]).append(row['id']);prior_rows[row['id']]=row
        original[r['id']]=r
        raw=base64.b64decode(cap['wire']['raw_base64'],validate=True)
        result=requests.capture(r,cap['wire']['status'],raw,cap['wire']['complete'],cap['wire'].get('transport_evidence'))
        require(result==cap['result'],'Capture replay differs from saved evaluation')
        require(all(row[k]==result[v] for k,v in [('state','outcome'),('cost','cost'),('format_reject','format_reject'),('transport_error','transport_error')]),'Settlement differs from independent capture')
        if result['answer'] is not None:answers[slot['id']]=result['answer']
        if result['outcome']=='accepted':
            require(slot['id'] not in accepted,'Multiple selected results for one slot')
            accepted[slot['id']]={'request_id':r['id'],'answer':result['answer'],'review':result['review']}
        records.append({'slot':slot['id'],'request_id':r['id'],'provider':slot['provider'],'kind':slot['kind'],
            'lane':slot['lane'],'language':slot['language'],'model':slot['model'],'replacement':bool(row['parent']),
            **{k:result[k] for k in ('outcome','cost','format_reject','transport_error')}})
    planned={s['id'] for s in plan['slots']}
    balance_checks=[]
    if not artifacts.get('simulation_only',False):
        admission=read(directory/'ADMISSION_BALANCES.json')
        require(admission==preflight.admit_native_balances(admission['observations'],plan,admission['admitted_at']),
            'Owner admission observations drifted')
        for path in sorted(directory.glob('unit-*/BALANCES.json')):
            b=read(path);prefix=[r for r in audit['rows'] if slots[r['slot']]['unit']<b['unit']]
            require(b['attempt_ids']==[r['id'] for r in prefix] and b['input_rows_sha256']==sha(prefix),'Balance arithmetic input drift')
            require(b['plan_sha256']==sha(plan) and b['admission_balances_sha256']==digest(directory/'ADMISSION_BALANCES.json'),'Balance source binding drift')
            arithmetic=preflight.native_arithmetic(admission,plan,prefix)
            require(b['native_arithmetic']==arithmetic,'Native balance arithmetic drift')
            needed=preflight.remaining_capacity(plan,prefix)['openrouter']
            require(b['openrouter_required_micro']==needed,'OpenRouter reservation drift')
            # A failed boundary may be the recorded reason for stopping. Replay
            # its guard rather than requiring it to have passed retrospectively.
            allowed=all(v['allowed'] for v in arithmetic.values())
            try:preflight.guard(b['price_evidence'],b['openrouter'],needed,b['checked_at'])
            except ValueError:allowed=False
            require(allowed or audit['stop'] is not None,'Failed balance boundary must stop dispatch')
            if not allowed:require(not any(slots[r['slot']]['unit']>=b['unit'] for r in audit['rows']),'Dispatch after failed balance boundary')
            balance_checks.append({'unit':b['unit'],'allowed':allowed})
    combined={**prior['accepted'],**accepted}
    require(not set(prior['accepted'])&set(accepted),'Inherited accepted outcome counted twice')
    full_slots={s['id']:s for s in [*prior['slots'],*plan['slots']]}
    combined_records=prior['records']+records
    block_incidents=prior['block_incidents']+[{k:r[k] for k in ('slot','provider','model','language','kind','lane')} for r in records if r['outcome']=='provider_content_block']
    transport_incidents=prior['transport_incidents']+[{k:r[k] for k in ('slot','provider','model','language','kind','lane')} for r in records if r['outcome']=='transport_unknown']
    return {'verified':True,'book_sha256':digest(book),'plan_hash':sha(plan),
        'running_digest':audit['running_digest'],'events':audit['event_count'],
        'pilot_committed_micro':audit['pilot_committed_micro'],
        'protected_current_micro':audit['protected_current_micro'],'stop':audit['stop'],
        'planned_slots':len(planned),'physical_attempts':len(records),
        'accepted_slots':len(accepted),'missing_slots':sorted(planned-set(accepted)),
        'records':records,'accepted':accepted,'format_summary':format_summary(combined_records),
        'combined':{'planned_slots':len(full_slots),'accepted_slots':len(combined),'accepted':combined,
            'missing_slots':sorted(set(full_slots)-set(combined)),'records':combined_records,
            'known_conservative_cost_micro':sum(r['cost'] or 0 for r in combined_records)},
        'provider_content_block_incidents':block_incidents,
        'cumulative_provider_content_blocks':{p:plan.get('prior_content_blocks',{}).get(p,0)+sum(r['provider']==p for r in block_incidents) for p in ('google','minimax','openrouter')},
        'parent_unknown_reclassified':False,'transport_unknown_incidents':transport_incidents,
        'cumulative_transport_unknowns':{p:plan.get('prior_transport_unknowns',{}).get(p,0)+sum(r['provider']==p for r in transport_incidents) for p in ('google','minimax','openrouter')},
        'capacity_transfer':authority.get('capacity_transfer'),
        'balance_checks':balance_checks,'saved_only':True,'paid_calls_by_verifier':0}


def main():
    import argparse
    from .common import save
    from .runtime import load_artifacts
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('receipt',type=Path)
    args=p.parse_args();save(args.receipt,verify(args.directory,read(args.directory/'ADMISSION_ARTIFACTS.json')))


if __name__=='__main__':main()
