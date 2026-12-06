"""Carry a bounded definite 529 failure; never retry it or generalize to timeouts."""
import base64,json
from .practical_charge_carry_v1 import require,retained_exposure
from .adapter import strict_json


def definite_overload(c):
    if c['http_status']!=529 or not c['complete']:return False
    e=c['evaluation']
    if e['accounting'] is not None or e['review_receipt'] is not None or e['outcome']!='rejected':return False
    try:
        d=strict_json(base64.b64decode(c['raw_base64'],validate=True),10000)
        return (set(d)=={'type','error','request_id'} and d['type']=='error' and set(d['error'])=={'type','message','http_code'} and
            d['error']['type']=='overloaded_error' and d['error']['http_code']=='529' and type(d['error']['message']) is str and 0<len(d['error']['message'])<=2000 and
            type(d['request_id']) is str and 0<len(d['request_id'])<=128)
    except (ValueError,KeyError,TypeError):return False


class ReceivedOverloadCarry:
    def claim(self,unit):
        # Whole-run lease prevents another process changing the next row between
        # this reserve audit and the inherited atomic intent commit.
        with self.transaction() as db:
            exposure=retained_exposure(db);u=next(x for x in exposure['units'] if x['unit']==unit)
            row=db.execute("SELECT quote FROM requests WHERE unit=? AND state='pending' ORDER BY position LIMIT 1",(unit,)).fetchone()
            if row:require(u['known_estimate_micro']+u['unresolved_reserve_inside_hold_micro']+row['quote']<=u['retained_micro'],'Next request would spend protected unknown reserve')
        return super().claim(unit)
    def settle_received_overload(self,ident,capture,result_hash):
        require(definite_overload(capture) and capture['request_id']==ident,'Only exact complete received overload')
        require(any(r['id']==ident and r['provider']=='minimax' for b in self.m['bundles'] for r in b['requests']),'Only declared MiniMax request')
        require(type(result_hash) is str and len(result_hash)==64,'Saved receipt required')
        with self.transaction() as db:
            row=db.execute('SELECT * FROM requests WHERE id=?',(ident,)).fetchone()
            require(row and row['state']=='intent' and row['unit'] in self.active_units,'Only current unconsumed intent')
            db.execute("UPDATE requests SET state='unknown',cost=NULL,result_hash=? WHERE id=?",(result_hash,ident))
            # Full quote stays inside the retained hold. No unknown charge is
            # recorded as a known estimate or added on top of that hold.
            retained_exposure(db)
            self.event(db,'definite_overload_received_charge_unknown_full_quote_carried_no_retry')
