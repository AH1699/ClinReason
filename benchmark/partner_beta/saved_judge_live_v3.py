"""One fixed corrected comparison enrollment; no retry, resume or successor.

Independent leaf -> frozen bootstrap/catalog -> record/ready -> trusted metadata.
No ready hash occurs in any source that the ready record itself hashes.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timedelta
import hashlib
import json
import sqlite3
from types import SimpleNamespace

from . import saved_judge_v2 as v
from . import exact_file_metadata_v1 as exact
from .finer_pilot_live_v1 import write_new

p = v.p
SOURCE = 'benchmark/partner_beta/saved_judge_live_v3.py'
LEAF = 'data/audit/saved_judge_live_v3_leaf.json'
LEAF_SHA = 'bee8df0d8cbb82376769a9344497850666c01a8a2e25f5e57ac243d6d8c15feb'
READY = 'data/audit/saved_judge_live_v3_ready.json'
TERMINAL = 'data/audit/saved_judge_live_v3_terminal.json'
UNIT_ID = 'bccc8246-66ab-4898-8016-d198a37294b0'
NATIVE_TURN = '01a1b817-b54d-7733-b3eb-00b1edee635d'
BASE_SOURCES = ('benchmark/partner_beta/saved_judge_v2.py','scripts/saved_judge_v2.py','benchmark/local_settings.py')
OFFLINE_SHA = 'ec64c1f766c6b1f744def11eceb6b37949cdce41b3d058a575e0670a089008c8'


def material(*, live):
    p.require(v.SOURCES == BASE_SOURCES and v.TRUSTED_BINDING is None, 'One configuration only; no replacement')
    v.prior.file_identity(p.ROOT/LEAF)
    p.require(p.digest(p.ROOT/LEAF) == LEAF_SHA, 'Independent leaf changed')
    leaf = p.read(p.ROOT/LEAF)
    p.require(leaf['unit_id'] == UNIT_ID and leaf['native_successor_turn'] == NATIVE_TURN and
              leaf['standing_owner_message_id'] == '01a1b203-989b-7821-a990-d52b9f431a29' and
              leaf['offline_proof_sha256'] == OFFLINE_SHA and leaf['base_runtime_sources'] == v.sources(),
              'Exact owner, unit and preserved runtime binding required')
    proof_path = p.ROOT/leaf['offline_proof_path']
    p.require(p.digest(proof_path) == OFFLINE_SHA, 'Corrected offline receipt changed')
    proof = p.read(proof_path)
    for rel,want in {**proof['artifact_sha256'],**proof['preserved_intermediate_sha256']}.items():
        p.require(p.digest(p.ROOT/rel) == want, 'Preserved correction artifact changed: '+rel)
    exact_proof_path = p.ROOT/leaf['exact_metadata_proof_path']
    p.require(p.digest(exact_proof_path) == leaf['exact_metadata_proof_sha256'] ==
              '0ed7925a9fc9dd523576c0796313be63910ec3200a76e2134fd258ccfcc63b4e',
              'Exact integer correction proof changed')
    exact_proof = p.read(exact_proof_path)
    for rel,want in exact_proof['artifact_sha256'].items():
        p.require(p.digest(p.ROOT/rel) == want, 'Exact metadata correction artifact changed: '+rel)
    p.require(p.digest(p.ROOT/leaf['preparation_source']) == leaf['preparation_source_sha256'] and
              p.digest(p.ROOT/leaf['failed_v2_leaf_path']) == leaf['failed_v2_leaf_sha256'] ==
              '54405b25141a266a1dbb716237a4c02f41f13baf3d18ee8f95d381fa11428277',
              'Preparation or preserved failed leaf changed')
    failed_leaf = p.read(p.ROOT/leaf['failed_v2_leaf_path'])
    p.require(not list(v.canonical_path(failed_leaf['storage']['directory']).iterdir()) and
              not (p.ROOT/'data/audit/saved_judge_live_v2_ready.json').exists() and
              not (p.ROOT/'data/audit/saved_judge_live_v2_terminal.json').exists(),
              'Failed v2 preparation cannot be reused')
    _,original = v.sealed_inputs()
    copy_path = v.canonical_path(str(p.ROOT/leaf['plan_path']))
    v.prior.file_identity(copy_path)
    p.require(p.digest(copy_path) == leaf['plan_file_sha256'] == leaf['original_plan_file_sha256'] ==
              p.digest(p.ROOT/leaf['original_plan_path']) and p.read(copy_path) == original,
              'Private delivery copy must be byte-identical to frozen original')
    p.require([j['prospective_request_id'] for j in original['requests']] == leaf['request_ids'] and
              [j['payload_sha256'] for j in original['requests']] == leaf['payload_sha256'], 'Frozen request selection changed')
    price_path = p.ROOT/leaf['price_path']
    p.require(p.digest(price_path) == leaf['price_sha256'], 'Refreshed public evidence changed')
    price = p.read(price_path)
    for key in ('model','endpoint','service_tier','tools','output_includes_thinking',
                'input_usd_per_million','output_usd_per_million'):
        p.require(price[key] == original['price'][key], 'Refreshed rates/scope differ from frozen plan')
    a = leaf['authorization']
    p.require(a['native_turn'] == NATIVE_TURN and a['max_calls'] == 12 and a['candidate_calls'] == 0 and
              a['reserve_usd'] == '2.000000' and a['cap_usd'] == '50.000000' and
              a['unit_seconds'] == 3600 and a['local_work_room_seconds'] == 180 and
              all(a[k] is True for k in ('no_successor','no_retry','no_resume','no_refill','no_fallback','no_replacement')),
              'Exact finite unit limits required')
    start,end = datetime.fromisoformat(a['not_before']),datetime.fromisoformat(a['valid_until'])
    p.require(end-start == timedelta(hours=1) and end <= datetime.fromisoformat(price['valid_until']) and
              end <= datetime.fromisoformat(original['price']['valid_until']), 'Fixed deadline cannot extend either evidence window')
    p.require(leaf['storage']['directory'] == str(p.ROOT/('work/saved-judge-v3-'+UNIT_ID)) and
              leaf['storage']['lock_path'] == str(p.ROOT/'work/finer-stage-v3-coordinator/project.lock') and
              leaf['credential_file']['path'] == str(p.ROOT/'.env.local'), 'Exact store/lock/existing credential route required')
    if live:
        v.prior.price_guard(price,v.now);v.prior.price_guard(original['price'],v.now)
        p.require(start <= v.now() and v.now()+timedelta(seconds=420) <= end, 'Insufficient fixed unit room')
        p.require(exact.verify(leaf['credential_file']['path'],exact.dumps(leaf['credential_file'])) ==
                  leaf['credential_file'], 'Existing secure credential metadata changed')
        directory = v.canonical_path(leaf['storage']['directory'])
        p.require(not list(directory.iterdir()) and not (p.ROOT/TERMINAL).exists(), 'Consumed/partial unit; never restart')
    # Configuration-only extension: preserve every original catalog entry and
    # bind this bootstrap plus independent leaves. Ready/terminal are NOT here.
    extras = {SOURCE,LEAF,leaf['price_path'],leaf['plan_path'],leaf['offline_proof_path'],
              *proof['artifact_sha256'],*proof['preserved_intermediate_sha256'],
              leaf['exact_metadata_proof_path'],*exact_proof['artifact_sha256'],
              leaf['preparation_source'],leaf['failed_v2_leaf_path'],
              'benchmark/partner_beta/saved_judge_live_v2.py',
              'data/audit/saved_judge_live_v2_preparation_verified.json'}
    extras -= set(v.sources())
    v.SOURCES = BASE_SOURCES+tuple(sorted(extras))
    record = {'version':v.VERSION,'plan':original,'unit_id':UNIT_ID,'implementation':v.sources(),
              'test_only':False,'storage':deepcopy(leaf['storage']),
              'authorization':deepcopy(a),'account':deepcopy(leaf['account'])}
    ready = {'record':record,'plan_file_sha256':leaf['plan_file_sha256']}
    ready_sha = hashlib.sha256((p.encoded(ready)+'\n').encode()).hexdigest()
    binding = {'registration_sha256':p.sha(record),'ready_path':str(p.ROOT/READY),'ready_sha256':ready_sha,
        'plan_path':str(copy_path),'plan_sha256':leaf['plan_file_sha256'],'unit_id':UNIT_ID,
        'storage':deepcopy(record['storage']),'account':deepcopy(record['account']),
        'authorization':deepcopy(a),'credential_file':deepcopy(leaf['credential_file']),'test_only':False}
    return leaf,ready,binding


def checked_ready(ready,binding):
    v.prior.file_identity(p.ROOT/READY)
    p.require(p.digest(p.ROOT/READY) == binding['ready_sha256'] and p.read(p.ROOT/READY) == ready,
              'Exact frozen ready bytes required')


def seal():
    leaf,ready,binding = material(live=True)
    write_new(p.ROOT/READY,ready)
    checked_ready(ready,binding)
    return {'event':'enrollment_sealed_not_paid_admission','unit_id':UNIT_ID,
        'registration':binding['registration_sha256'],'ready_sha256':binding['ready_sha256'],
        'bootstrap_sha256':p.digest(p.ROOT/SOURCE),'fixed_deadline':leaf['authorization']['valid_until'],
        'claims_created':0,'provider_requests':0}


def configure():
    leaf,ready,binding = material(live=True);checked_ready(ready,binding)
    v.TRUSTED_BINDING = deepcopy(binding)
    return leaf,ready,binding


def preflight():
    leaf,ready,binding = configure()
    rt = v.ProductionResolver().resolve(binding['registration_sha256'])
    p.require(rt.anchor['budget'] == leaf['starting_derived_budget'] and not rt.active and
              not list(rt.store.directory.iterdir()), 'Preflight must derive current state without a claim')
    return {'event':'read_only_real_registration_preflight_passed','unit_id':UNIT_ID,
        'registration':rt.identity,'ready_sha256':binding['ready_sha256'],
        'bootstrap_sha256':p.digest(p.ROOT/SOURCE),'deadline':rt.deadline.isoformat(),
        'derived_current_budget':rt.anchor['budget'],'unused_request_check_passed':True,
        'request_count':len(rt.plan['requests']),'reconstitution':rt.reconstitution,
        'implementation':rt.implementation,'claims_created':0,'provider_requests':0}


def run():
    leaf,ready,binding = configure()
    print(p.encoded({'event':'executor_starting_not_admitted','unit_id':UNIT_ID,
        'fixed_deadline':leaf['authorization']['valid_until']}),flush=True)
    result = v.run_authorized(binding['registration_sha256'])
    write_new(p.ROOT/TERMINAL,result)
    snap = result['snapshot']
    return {'event':'closed','unit_id':UNIT_ID,'reason':result['terminal_reason'],
        'terminal':TERMINAL,'recorded':len(snap['requests']),'dispatch_intents':snap['dispatches'],
        'accepted':sum(x['state']=='accepted' for x in snap['requests']),
        'estimated_reserved_total_usd':snap['estimated_reserved_total_usd'],'remaining_usd':snap['remaining_usd']}


def replay():
    leaf,ready,binding = material(live=False);checked_ready(ready,binding)
    record=ready['record'];terminal_path=p.ROOT/TERMINAL;before=p.digest(terminal_path);terminal=p.read(terminal_path)
    p.require(terminal['test_only'] is False and terminal['unit_id']==UNIT_ID and terminal['no_resume'] is True,
              'Exact real closed unit required')
    store=v.prior.Store(record,replay_inodes=terminal['store_inodes'])
    anchor,_=v.prior.history.inspect(v.prior.history.DiskHistory(),v.now,store.own())
    with sqlite3.connect(store.path.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.row_factory=sqlite3.Row
        audited,claims=v.prior.atomic.AdmissionWriter.audit(SimpleNamespace(store=store),db)
    p.require(audited==anchor and len(claims)==1 and claims[UNIT_ID]['reserve']==v.prior.OUTER and
              claims[UNIT_ID]['state'] in ('uncertain','fixture_completed'),'Exact retained terminal claim required')
    rt=SimpleNamespace(record=record,identity=binding['registration_sha256'],store=store,
        path=store.directory/'judge-execution.sqlite',plan=record['plan'],inode=store.inodes['judge-execution.sqlite'],
        outer=v.prior.OUTER,outer_total=v.prior.BASE+v.prior.OUTER)
    rt.storage_guard=lambda:v.prior.Runtime.storage_guard(rt)
    snapshot=v.prior.Unit(rt).snapshot()
    p.require(snapshot['unit']['closed'] is True and snapshot==terminal['snapshot'] and
              p.digest(terminal_path)==before,'Active, changed or inconsistent terminal')
    from . import saved_judge_report_v1 as report
    baseline=v.prior.saved.partial.report(v.prior.saved.partial.load_saved())
    view=report.analyze(record['plan'],terminal,baseline)
    view['execution_counts']={state:sum(x['state']==state for x in snapshot['requests'])
        for state in ('accepted','rejected','unknown','not_sent','reserved','dispatched')}
    view['execution_counts']['unreached']=12-len(snapshot['requests'])
    view['execution_counts']['dispatch_intents']=snapshot['dispatches']
    view['terminal_reason']=terminal['terminal_reason'];view['terminal_sha256']=before
    view['registration_sha256']=binding['registration_sha256'];view['unit_id']=UNIT_ID
    return view


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('seal','preflight','run','replay'))
    parser.add_argument('--language',choices=('json','en','zh'),default='json')
    args=parser.parse_args();value=globals()[args.command]()
    if args.command=='replay' and args.language!='json':
        from .saved_judge_report_v1 import render
        print(render(value,args.language))
    else:print(p.encoded(value),flush=True)


if __name__=='__main__':main()
