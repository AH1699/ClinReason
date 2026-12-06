"""One separately assigned extension: enroll, verify, execute once, replay.

Preparation fixes the two-hour deadline. No command extends it. An independent
leaf hash is pinned before sealing; ready/terminal never enter their own catalog.
"""
import argparse
from copy import deepcopy
from datetime import datetime,timedelta
import hashlib,sqlite3
from types import SimpleNamespace
from . import saved_extension_v1 as e
from .finer_pilot_live_v1 import write_new

p=e.p
SOURCE='benchmark/partner_beta/saved_extension_live_v1.py'
UNIT='994c6dc0-1543-4f50-9371-29569368c0bf'
NATIVE_TURN='01a1b887-69ba-7122-a3ac-b6b87194ef72'
DIRECTORY='work/saved-extension-v1-'+UNIT
LEAF='data/audit/saved_extension_v1_leaf.json'
LEAF_SHA='9f8410de5bb19d6979b393386eb7aa1ff9e18f7d85eaf3df82e316737746441f'
PROOF='data/audit/saved_extension_v1_offline_verified.json'
READY='data/audit/saved_extension_v1_ready.json'
TERMINAL='data/audit/saved_extension_v1_terminal.json'
BASE_FILES=e.FILES


def proof():
    item=p.read(p.ROOT/PROOF)
    p.require(item['offline_only'] is True and item['provider_calls']==0 and
        item['tests_passed'] is True,'Passing offline proof required')
    for path,digest in {**item['artifact_sha256'],**item['protected_sha256']}.items():
        p.require(p.digest(p.ROOT/path)==digest,'Offline bound file changed: '+path)
    return item


def prepare():
    p.require(e.TRUSTED_BINDING is None and e.FILES==BASE_FILES,'Pristine preparation required')
    for path in (LEAF,READY,TERMINAL,DIRECTORY):
        p.require(not (p.ROOT/path).exists(),'Existing preparation cannot be replaced')
    evidence=proof();guard=e.source.protected();plan=p.read(p.ROOT/e.PLAN)
    anchor,_=e.history.inspect(e.history.DiskHistory(),e.now)
    e.history.check_jobs(anchor,plan['requests'])
    p.require(anchor['budget']==guard['budget']==evidence['budget'] and
        e.CAP-e.old.ticks(anchor['budget']['estimated_reserved_total_usd'])-e.OUTER>=e.HEADROOM,
        'Current liabilities or protected headroom changed')
    e.old.price_guard(plan['price'],e.now)
    metadata=e.exact.capture(p.ROOT/'.env.local');credential=e.exact.verify(p.ROOT/'.env.local',metadata)
    lock=e.persisted.canonical_path(str(p.ROOT/'work/finer-stage-v3-coordinator/project.lock'))
    old_leaf=p.read(p.ROOT/'data/audit/saved_judge_live_v3_leaf.json')
    p.require(list(e.old.file_identity(lock))==old_leaf['storage']['lock_inode'] and
        old_leaf['account']=={'endpoint':e.old.ENDPOINT,'auth_style':'google_api_key','model':e.old.refs.MODEL},
        'Existing shared lock or account route changed')
    start=e.now();end=start+timedelta(hours=2)
    p.require(end<=datetime.fromisoformat(plan['price']['valid_until']),'Public evidence cannot cover fixed unit')
    directory=p.ROOT/DIRECTORY;directory.mkdir(mode=0o700);st=directory.stat()
    authorization={'native_turn':NATIVE_TURN,'max_calls':len(plan['requests']),'candidate_calls':0,
        'reserve_usd':'2.000000','cap_usd':'50.000000','minimum_remaining_usd':'10.000000',
        'unit_seconds':7200,'local_work_room_seconds':180,'not_before':start.isoformat(),'valid_until':end.isoformat(),
        **{k:True for k in ('no_successor','no_retry','no_resume','no_refill','no_fallback','no_replacement')}}
    leaf={'version':'saved-extension-v1-independent-leaf','unit_id':UNIT,'native_turn':NATIVE_TURN,
        'standing_owner_message_id':'01a1b203-989b-7821-a990-d52b9f431a29',
        'offline_proof_path':PROOF,'offline_proof_sha256':p.digest(p.ROOT/PROOF),
        'base_runtime_sources':e.sources(),'plan_path':e.PLAN,'plan_sha256':p.digest(p.ROOT/e.PLAN),
        'price_path':e.PRICE,'price_sha256':p.digest(p.ROOT/e.PRICE),
        'request_ids':[x['prospective_request_id'] for x in plan['requests']],
        'payload_sha256':[x['payload_sha256'] for x in plan['requests']],
        'starting_derived_budget':anchor['budget'],'credential_file':credential,'authorization':authorization,
        'account':old_leaf['account'],'storage':{'directory':str(directory),'device':st.st_dev,'inode':st.st_ino,
            'owner_uid':st.st_uid,'lock_path':str(lock),'lock_inode':list(e.old.file_identity(lock))}}
    write_new(p.ROOT/LEAF,leaf)
    p.require(p.read(p.ROOT/LEAF)==leaf and e.exact.verify(p.ROOT/'.env.local',metadata)==credential,
        'Exact persisted leaf differs')
    return {'event':'fixed_enrollment_prepared_not_paid','unit_id':UNIT,'leaf_sha256':p.digest(p.ROOT/LEAF),
        'not_before':start.isoformat(),'deadline':end.isoformat(),'provider_calls':0,'claims':0,
        'starting_budget':anchor['budget'],'after_retained_envelope_usd':'39.923258','remaining_usd':'10.076742'}


def material(*,live):
    p.require(e.TRUSTED_BINDING is None and e.FILES==BASE_FILES,'One bootstrap configuration only')
    p.require(type(LEAF_SHA) is str and p.digest(p.ROOT/LEAF)==LEAF_SHA,'Independent leaf not pinned or changed')
    leaf=p.read(p.ROOT/LEAF);checked=proof();plan=p.read(p.ROOT/e.PLAN)
    p.require(leaf['unit_id']==UNIT and leaf['native_turn']==NATIVE_TURN and
        leaf['standing_owner_message_id']=='01a1b203-989b-7821-a990-d52b9f431a29' and
        leaf['offline_proof_path']==PROOF and leaf['offline_proof_sha256']==p.digest(p.ROOT/PROOF) and
        leaf['base_runtime_sources']==e.sources(),'Exact finite assignment and tested runtime required')
    p.require(leaf['plan_path']==e.PLAN and leaf['plan_sha256']==p.digest(p.ROOT/e.PLAN) and
        leaf['price_path']==e.PRICE and leaf['price_sha256']==p.digest(p.ROOT/e.PRICE) and
        plan['price']==p.read(p.ROOT/e.PRICE) and
        leaf['request_ids']==[x['prospective_request_id'] for x in plan['requests']] and
        leaf['payload_sha256']==[x['payload_sha256'] for x in plan['requests']], 'Frozen scope changed')
    a=leaf['authorization'];start,end=map(datetime.fromisoformat,(a['not_before'],a['valid_until']))
    p.require(a['native_turn']==NATIVE_TURN and a['max_calls']==24 and a['candidate_calls']==0 and
        a['reserve_usd']=='2.000000' and a['cap_usd']=='50.000000' and a['minimum_remaining_usd']=='10.000000' and
        a['unit_seconds']==7200 and a['local_work_room_seconds']==180 and end-start==timedelta(hours=2) and
        end<=datetime.fromisoformat(plan['price']['valid_until']) and all(a[k] is True for k in
        ('no_successor','no_retry','no_resume','no_refill','no_fallback','no_replacement')),'Frozen limits changed')
    p.require(leaf['storage']['directory']==str(p.ROOT/DIRECTORY) and
        leaf['storage']['lock_path']==str(p.ROOT/'work/finer-stage-v3-coordinator/project.lock') and
        leaf['credential_file']['path']==str(p.ROOT/'.env.local'),'Exact existing credential/store/lock route required')
    if live:
        e.old.price_guard(plan['price'],e.now)
        p.require(start<=e.now() and e.now()+timedelta(seconds=420)<=end,'Insufficient fixed deadline room')
        e.exact.verify(leaf['credential_file']['path'],e.exact.dumps(leaf['credential_file']))
        p.require(not list(e.persisted.canonical_path(leaf['storage']['directory']).iterdir()) and
            not (p.ROOT/TERMINAL).exists(),'Consumed/partial unit; no restart')
    e.FILES=BASE_FILES+tuple(sorted({SOURCE,LEAF,PROOF,*checked['artifact_sha256']}-set(e.sources())))
    record={'version':e.VERSION,'plan':plan,'unit_id':UNIT,'implementation':e.sources(),'test_only':False,
        'storage':deepcopy(leaf['storage']),'authorization':deepcopy(a),'account':deepcopy(leaf['account'])}
    ready={'record':record,'plan_file_sha256':leaf['plan_sha256']}
    binding={'registration_sha256':p.sha(record),'ready_path':str(p.ROOT/READY),
        'ready_sha256':hashlib.sha256((p.encoded(ready)+'\n').encode()).hexdigest(),
        'plan_path':str(p.ROOT/e.PLAN),'plan_sha256':leaf['plan_sha256'],'unit_id':UNIT,
        'storage':deepcopy(record['storage']),'authorization':deepcopy(a),'account':deepcopy(record['account']),
        'credential_file':deepcopy(leaf['credential_file']),'test_only':False}
    return leaf,ready,binding


def checked_ready(ready,binding):
    e.old.file_identity(p.ROOT/READY)
    p.require(p.digest(p.ROOT/READY)==binding['ready_sha256'] and p.read(p.ROOT/READY)==ready,'Frozen ready bytes differ')


def seal():
    leaf,ready,binding=material(live=True);write_new(p.ROOT/READY,ready);checked_ready(ready,binding)
    return {'event':'ready_sealed_not_paid','unit_id':UNIT,'registration':binding['registration_sha256'],
        'ready_sha256':binding['ready_sha256'],'deadline':leaf['authorization']['valid_until'],'claims':0,'provider_calls':0}


def configure():
    leaf,ready,binding=material(live=True);checked_ready(ready,binding);e.TRUSTED_BINDING=deepcopy(binding)
    return leaf,ready,binding


def preflight():
    leaf,ready,binding=configure();rt=e.Runtime(binding['registration_sha256'])
    p.require(rt.anchor['budget']==leaf['starting_derived_budget'] and not rt.active and
        not list(rt.store.directory.iterdir()),'Read-only preflight cannot claim')
    return {'event':'persisted_ready_preflight_passed','unit_id':UNIT,'registration':rt.identity,
        'ready_sha256':binding['ready_sha256'],'deadline':rt.deadline.isoformat(),
        'budget':rt.anchor['budget'],'request_count':len(rt.plan['requests']),'reconstitution':rt.reconstitution,
        'implementation':rt.implementation,'claims':0,'provider_calls':0}


def run():
    leaf,ready,binding=configure()
    print(p.encoded({'event':'executor_starting_not_paid_admitted','unit_id':UNIT,
        'deadline':leaf['authorization']['valid_until']}),flush=True)
    result=e.run_authorized(binding['registration_sha256']);write_new(p.ROOT/TERMINAL,result);snap=result['snapshot']
    return {'event':'closed','unit_id':UNIT,'reason':result['terminal_reason'],'terminal':TERMINAL,
        'recorded':len(snap['requests']),'dispatch_intents':snap['dispatches'],
        'accepted':sum(x['state']=='accepted' for x in snap['requests']),
        'estimated_reserved_total_usd':snap['estimated_reserved_total_usd'],'remaining_usd':snap['remaining_usd']}


def replay():
    leaf,ready,binding=material(live=False);checked_ready(ready,binding)
    record=ready['record'];path=p.ROOT/TERMINAL;before=p.digest(path);terminal=p.read(path)
    p.require(terminal['test_only'] is False and terminal['unit_id']==UNIT and terminal['no_resume'] is True,
        'Exact closed real unit required')
    store=e.old.Store(record,replay_inodes=terminal['store_inodes'])
    anchor,_=e.history.inspect(e.history.DiskHistory(),e.now,store.own())
    with sqlite3.connect(store.path.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.row_factory=sqlite3.Row
        audited,claims=e.old.atomic.AdmissionWriter.audit(SimpleNamespace(store=store),db)
    p.require(audited==anchor and len(claims)==1 and claims[UNIT]['reserve']==e.OUTER and
        claims[UNIT]['state'] in ('uncertain','fixture_completed'),'Exact retained final claim required')
    rt=SimpleNamespace(record=record,identity=binding['registration_sha256'],store=store,
        path=store.directory/'judge-execution.sqlite',plan=record['plan'],inode=store.inodes['judge-execution.sqlite'],
        outer=e.OUTER,outer_total=e.BASE+e.OUTER)
    rt.storage_guard=lambda:e.old.Runtime.storage_guard(rt)
    snapshot=e.Unit(rt).snapshot()
    p.require(snapshot['unit']['closed'] is True and snapshot==terminal['snapshot'] and p.digest(path)==before,
        'Active or inconsistent final record')
    from . import saved_extension_report_v1 as report
    baseline=e.old.saved.partial.report(e.old.saved.partial.load_saved())
    old_ready=p.read(p.ROOT/'data/audit/saved_judge_live_v3_ready.json')
    old_terminal=p.read(p.ROOT/'data/audit/saved_judge_live_v3_terminal.json')
    view=report.analyze(record['plan'],terminal,baseline,old_ready['record']['plan'],old_terminal)
    view.update(registration_sha256=binding['registration_sha256'],terminal_sha256=before)
    return view


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('prepare','seal','preflight','run','replay'))
    args=parser.parse_args();print(p.encoded(globals()[args.command]()),flush=True)


if __name__=='__main__':main()
