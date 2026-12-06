"""Owner-authorized conservative carry, additive to the frozen epoch primitive.

Old blocked_reason and all old rows remain untouched. Admission still takes the
shared exclusive lease and atomic transaction. Holds, not holds plus estimates,
are the cap denominator; unresolved quote reserves are reported inside holds.
"""
import hashlib,json,math
from pathlib import Path
from .unified_epoch_store_v1 import EpochStore,FIELDS,require,sha
POLICY_PATH=Path(__file__).resolve().parents[2]/'config/practical_charge_carry_v1.json'
POLICY_SHA=hashlib.sha256(POLICY_PATH.read_bytes()).hexdigest()


def retained_exposure(db):
    units=[dict(r) for r in db.execute('SELECT * FROM units')]
    rows=[dict(r) for r in db.execute('SELECT * FROM requests')]
    details=[]
    for unit in units:
        unresolved=[r for r in rows if r['unit']==unit['id'] and r['state'] in ('unknown','intent')]
        reserve=0
        for row in unresolved:
            require(type(row['quote']) is int and row['quote']>0,'No bounded unresolved quote')
            require(row['cost'] is None or type(row['cost']) is int and row['cost']>=0,'Invalid unresolved amount')
            reserve+=max(row['quote'],row['cost'] or 0)
        terminal=sum(r['cost'] or 0 for r in rows if r['unit']==unit['id'] and r['state'] in ('accepted','rejected'))
        unknown_recorded=sum(r['cost'] or 0 for r in unresolved)
        require(terminal<=unit['known']<=terminal+unknown_recorded,'Known estimate cannot be reconciled to saved amounts')
        reserve=max(0,reserve-(unit['known']-terminal))
        require(unit['known']+reserve<=unit['held'],'Known costs plus unresolved reserves exceed retained hold')
        details.append({'unit':unit['id'],'retained_micro':unit['held'],'known_estimate_micro':unit['known'],'unresolved_reserve_inside_hold_micro':reserve,'unresolved_attempts':len(unresolved)})
    retained=sum(u['held'] for u in units)
    require(retained<=100000000,'Existing exposure exceeds cap')
    return {'retained_micro':retained,'available_micro':100000000-retained,'units':details,'double_counted_estimates':False}


def delivery_state(capture):
    if capture is None:return 'not_dispatched'
    if not capture['complete']:return 'delivery_or_result_uncertain'
    if capture['http_status']!=200:return 'failed_with_provider_response'
    if capture['evaluation']['review_receipt'] is not None:return 'review_received'
    return 'response_received_but_invalid'


class CarryEpochStore(EpochStore):
    def admit(self,spec,requests,*,before_commit=lambda:None):
        with self.transaction() as db:
            require(spec.get('charge_carry_policy_sha256')==POLICY_SHA,'Owner carry policy not bound')
            exposure=retained_exposure(db)
            reason=db.execute('SELECT blocked_reason FROM epoch').fetchone()[0]
            require(reason in (None,'uncertain_delivery_or_accounting'),'Non-accounting cap/overrun block')
            require(not db.execute("SELECT 1 FROM units WHERE state='running'").fetchone(),'A writer is active; no competing admission')
            require(type(spec['hold_micro']) is int and spec['hold_micro']>0 and requests and spec['maximum_calls']==len(requests),'Fixed bounded scope')
            now=self.clock()
            require(all(type(v) in (int,float) and math.isfinite(v) for v in (now,spec['deadline'],spec['evidence_expires_at'],spec['window_seconds'])),'Finite time/evidence bounds')
            require(0<spec['window_seconds']<=28800 and now<spec['deadline']<=spec['evidence_expires_at'] and spec['deadline']-now<=spec['window_seconds'],'Time/evidence bound')
            require(type(spec['plan_sha256']) is str and len(spec['plan_sha256'])==64,'Frozen plan required')
            require(spec['requests_sha256']==sha(requests),'Fixed request manifest changed')
            require(sum(r['quote_micro'] for r in requests)<=spec['hold_micro'] and all(type(r['quote_micro']) is int and r['quote_micro']>0 for r in requests),'All requests must fit full reservation')
            total=db.execute('SELECT COALESCE(sum(held),0) FROM units').fetchone()[0]
            require(total+spec['hold_micro']<=self.a['fresh_cap_micro'],'Fresh allowance exhausted; old unused balances do not roll over')
            for field in FIELDS:
                values=[r[field] for r in requests]
                require(all(type(v) is str and len(v)==64 and all(c in '0123456789abcdef' for c in v) for v in values),'Exact identity hashes required')
                require(len(set(values))==len(values) and not set(values)&set(self.a['blocked'][field]),'Consumed or uncertain inherited identity')
            db.execute('INSERT INTO units VALUES(?,?,?,?,?,NULL)',(spec['unit'],json.dumps(spec,sort_keys=True),'running',spec['hold_micro'],0))
            for i,r in enumerate(requests):
                db.execute('INSERT INTO requests VALUES(?,?,?,?,?,?,?,?,NULL,NULL)',(r['id'],spec['unit'],i,r['logical'],r['semantic'],r['payload_sha256'],r['quote_micro'],'pending'))
            self.event(db,'admitted_with_retained_unknown_charge_policy');before_commit()
        self.active_units.add(spec['unit'])

