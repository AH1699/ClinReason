"""Native one-shot entry. No paid action on import, help or replay.

launch requires a documented owner/authorized-CC bounded authority, fresh price evidence and the
offline verification's source pins. It has no retry/resume/successor command.
"""
import argparse, fcntl, json, os, sys, time
from pathlib import Path
from benchmark.partner_beta import finer_clarification_runtime_v3 as r

READY=r.ROOT/'work/finer-clarification-v3/READY.json'


def launch_gate(approval,prices,now,ready):
    r.require(ready['offline_end_to_end_passed'] is True and ready['native_fault_tests_passed'] is True,'Offline readiness missing')
    r.verify_sources(ready['source_sha256'])
    r.require(ready['panel_sha256']==r.prep.SOURCE_SHA and ready['proposal_sha256']==r.PROPOSAL_SHA and ready['real_admissions']==0,'Exact fixed readiness required')
    r.require(approval.get('owner_message_reference') and approval['simulation_only'] is False,'Documented standing owner and authorized CC scope required')
    r.require(approval.get('ready_sha256')==r.sha(ready),'Approval must bind ready packet')
    return r.make_manifest(now,prices,approval,simulation=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=('replay','launch'))
    p.add_argument('--approval',type=Path);p.add_argument('--prices',type=Path)
    a=p.parse_args(argv)
    if a.command=='replay':
        print(json.dumps(r.replay(r.CANONICAL),ensure_ascii=False,indent=2));return
    # No defaults, account preflight or automatic approval creation.
    p.error('launch requires --approval and --prices with the verified bounded authority packet') if not (a.approval and a.prices) else None
    ready=json.loads(READY.read_text());approval=json.loads(a.approval.read_text());prices=json.loads(a.prices.read_text())
    manifest=launch_gate(approval,prices,time.time(),ready)
    r.require(r.file_sha(r.CANONICAL)==r.BASE_BYTE_SHA,'Authority changed or unit already consumed')
    # Old senders remain operationally retired. The same legacy/canonical locks
    # serialize cooperating entries, not arbitrary unrelated manual programs.
    with (r.LEGACY.parent/'aggregate.lock').open('rb') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        r.require(r.file_sha(r.LEGACY)==r.LEGACY_SHA,'Legacy authority changed')
        store=r.Store(r.CANONICAL,manifest,simulation=False)
        from benchmark.partner_beta.finer_clarification_transport_v3 import Transport
        import http.client
        from benchmark.local_settings import read_setting
        def key(provider):return read_setting(r.ROOT/'.env.local','GEMINI_API_KEY' if provider=='google' else 'MINIMAX_API_KEY',environ={},secret=True)
        def progress(event,request):
            if event=='after_settle':
                print(json.dumps({'phase':'settled','slot':request['original_slot'],
                    'judge':request['row']['judge'],'at':time.time()}),flush=True)
        result=r.execute(store,Transport(http.client.HTTPSConnection,key),hook=progress,admit=True)
        destination=r.CANONICAL.parent/'finer-clarification-v3-closeout.json'
        with destination.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2)
        print(json.dumps({k:v for k,v in result.items() if k!='results'},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
