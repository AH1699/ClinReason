"""Correct pre-install origin ordering; retain the sealed v1 plan and runner.

The v1 entry stopped at op.paths before installing its fixed catalogue. That
attempt made no origin, reservation, credential read or provider request. This
entry is not a retry transport and cannot resume an existing origin.
"""
import json
from . import semantic_live_v1 as live

SELF = 'benchmark/partner_beta/semantic_live_entry_v2.py'
VERIFIED = 'data/audit/semantic_live_entry_v2_verified.json'


def check():
    ready=live.accepted()
    # paths() deliberately requires installation; before installation use only
    # the two code-owned roots plus the already sealed fixed UID.
    live.p.require(all(not target.exists() for target in
        (live.op.BASE/live.UID,live.op.ORIGINS/live.UID)), 'Consumed run cannot resume or repeat')
    live.validate(ready)
    proof,_=live.scope.build()
    live.p.require(proof==ready['files']['scope'], 'Independent finite closure changed')
    return ready


def run():
    from .semantic_live_entry_v2_binding import VERIFIED_SHA
    proof=live.h.read(live.p.ROOT,VERIFIED,VERIFIED_SHA)
    live.p.require(proof['entry_sha256']==live.p.digest(live.p.ROOT/SELF) and
                   proof['ready_sha256']==live.p.digest(live.p.ROOT/live.READY) and
                   proof['status']=='offline_verified_no_admission','Exact entry acceptance required')
    ready=check()
    with live.installed(ready,live=True):
        # The maintained application entry is still the only sender.
        return live.op.run(live.PROJECT,live.UID)


if __name__=='__main__':
    value=run()
    print(json.dumps({k:value[k] for k in ('run_id','closed_verified','dispatches','planned_requests',
        'terminal_reason','request_states','missing_slots','budget','review_coverage')},indent=2))
