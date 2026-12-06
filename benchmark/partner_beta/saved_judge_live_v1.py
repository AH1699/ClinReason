"""One sealed saved-judge unit; no generic enrollment, fallback or resume."""
from copy import deepcopy
from datetime import datetime, timedelta
import json
import os
import sqlite3
from types import SimpleNamespace

from . import saved_judge_v1 as s
from . import saved_judge_binding_v1 as binding
from .finer_pilot_live_v1 import write_new

READY = 'data/audit/saved_judge_v1_ready.json'
DIRECTORY = 'work/saved-judge-v1-coordinator'
TERMINAL = 'data/audit/saved_judge_v1_terminal.json'
SHARED_LOCK = 'work/finer-stage-v3-coordinator/project.lock'


def checked_ready():
    # Default denial precedes ALL file, storage and credential I/O.
    if binding.PINNED_READY_SHA is None:
        raise PermissionError('Saved-judge unit is not enrolled; no I/O permitted')
    s.p.require(type(binding.PINNED_READY_SHA) is str and len(binding.PINNED_READY_SHA)==64,
                'Exact ready binding required')
    s.p.require(s.p.digest(s.p.ROOT/READY)==binding.PINNED_READY_SHA,'Ready packet changed')
    ready=s.p.read(s.p.ROOT/READY)
    s.p.require(ready['offline_verified'] is True and ready['one_unit_only'] is True and
                ready['record']['test_only'] is False and ready['record']['version']==s.VERSION,
                'Verified real one-unit packet required')
    for path,want in ready['verification_sha256'].items():
        s.p.require(s.p.digest(s.p.ROOT/path)==want,'Verification artifact changed')
    s.p.require(ready['record']['implementation']==s.sources(),'Frozen implementation changed')
    st=ready['record']['storage']
    s.p.require(st['directory']==str(s.p.ROOT/DIRECTORY) and st['lock_path']==str(s.p.ROOT/SHARED_LOCK),
                'Exact new own store and existing project lock required')
    return ready


def registration(identity):
    ready=checked_ready();record=ready['record']
    s.p.require(identity==s.p.sha(record),'Wrong one-unit identity')
    a=record['authorization'];at=s.now()
    s.p.require(datetime.fromisoformat(a['not_before'])<=at<datetime.fromisoformat(a['valid_until']),
                'One-unit authority expired/not active')
    s.p.require(a['native_turn']=='01a1b7c5-9fab-7063-8691-0971583d6fa1' and
                a['standing_human_budget_usd']=='50.000000' and a['cc_coordination_authorized'] is True,
                'Native/standing project authority binding missing')
    return deepcopy(record)


def credential_identity():
    path=s.p.ROOT/'.env.local';inode=s.file_identity(path);st=path.stat()
    return {'path':str(path),'device':inode[0],'inode':inode[1],'owner_uid':st.st_uid,
            'mtime_ns':st.st_mtime_ns,'size':st.st_size}


def credential(profile):
    ready=checked_ready();record=registration(s.p.sha(ready['record']))
    s.p.require(profile=={k:record['account'][k] for k in ('endpoint','auth_style','model')} and
                credential_identity()==ready['existing_credential_file'],'Existing credential route changed')
    from benchmark.local_settings import read_setting
    return read_setting(s.p.ROOT/'.env.local','GEMINI_API_KEY',environ={},secret=True)


def run():
    ready=checked_ready();result=s.run_authorized(s.p.sha(ready['record']))
    # Exclusive terminal creation. An uncertain write is never followed by a rerun.
    write_new(s.p.ROOT/TERMINAL,result)
    return {'terminal_reason':result['terminal_reason'],'dispatches':result['snapshot']['dispatches'],
            'terminal':TERMINAL,'estimated_reserved_usd':result['snapshot']['estimated_reserved_total_usd'],
            'remaining_usd':result['snapshot']['remaining_usd']}


def replay():
    """No runtime resolution, credential lookup, current-price gate or writes."""
    ready=checked_ready();record=ready['record'];identity=s.p.sha(record)
    path=s.p.ROOT/TERMINAL;before=s.p.digest(path);terminal=s.p.read(path)
    s.p.require(terminal['test_only'] is False and terminal['no_resume'] is True and
                terminal['unit_id']==record['unit_id'],'Exact closed terminal required')
    store=s.Store(record,replay_inodes=terminal['store_inodes'])
    own=store.own();anchor,_=s.history.inspect(s.history.DiskHistory(),s.now,own)
    with sqlite3.connect(store.path.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.row_factory=sqlite3.Row
        audited,claims=s.atomic.AdmissionWriter.audit(SimpleNamespace(store=store),db)
    s.p.require(audited==anchor and len(claims)==1,'Historical/own accounting changed')
    claim=claims[record['unit_id']]
    s.p.require(claim['state'] in ('uncertain','fixture_completed') and claim['reserve']==s.OUTER,
                'Outer claim not terminal or amount changed')
    rt=SimpleNamespace(record=record,identity=identity,store=store,path=store.directory/'judge-execution.sqlite',
        plan=record['plan'],inode=store.inodes['judge-execution.sqlite'],outer=s.OUTER,outer_total=s.BASE+s.OUTER)
    rt.storage_guard=lambda:s.Runtime.storage_guard(rt)
    snapshot=s.Unit(rt).snapshot()
    s.p.require(snapshot['unit']['closed'] is True and snapshot==terminal['snapshot'] and
                s.p.digest(path)==before,'Active, changed or inconsistent terminal')
    from . import saved_judge_report_v1 as report
    baseline=s.saved.partial.report(s.saved.partial.load_saved())
    view=report.analyze(record['plan'],terminal,baseline)
    return view
