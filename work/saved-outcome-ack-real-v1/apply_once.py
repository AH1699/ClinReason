"""Explicit one-shot REAL bookkeeping recovery of one committed acknowledgement.

Original coordinator acknowledgement only. No original runtime edit, outcome
write, permit, execution, supplier, reservation release, unit close or archive.
"""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import time
import traceback
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from benchmark.partner_beta import saved_assessment_live as b
c,p,op=b.c,b.p,b.op
RID='eaa4e5ec2ab008b3a2e1b191ffbe73de9dce36ea8322680acac44ef7702a1d4a'
OP='outcome:'+RID
BEFORE_SHA='b312b35847a1d1ec7119166c9fb89f61f9139bffe595c20a08c2d8a617dd7e15'
PRIOR=ROOT/'data/fixtures/saved_outcome_ack_copy_v1/interrupted_before.sqlite'
PROOF=ROOT/'data/audit/saved_outcome_ack_copy_v1.json'
START=ROOT/'data/audit/saved_outcome_ack_real_v1_started.json'
RESULT=ROOT/'data/audit/saved_outcome_ack_real_v1.json'
ARTIFACTS=ROOT/'data/fixtures/saved_outcome_ack_real_v1'


def now():return datetime.now(timezone.utc).isoformat()

def save(path,value):
    with path.open('x') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())


def snapshot(path):
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.execute('PRAGMA query_only=ON');db.execute('PRAGMA trusted_schema=OFF')
        tables={n:{k:json.loads(v) for k,v in db.execute('SELECT id,data FROM '+n)} for n in ('units','requests','operations')}
        events=list(db.execute('SELECT seq,CAST(body AS BLOB),hash FROM events ORDER BY seq'))
        meta=list(db.execute('SELECT key,value FROM meta ORDER BY key'))
    return tables,events,meta


def worker_stopped():
    state=p.read(ROOT/'work/saved-assessment-readiness/pipeline_v1_STATUS.json')
    assert state['pid']==98055 and state['state']=='stopped_requires_saved_metadata_review'
    assert (ROOT/'data/audit/saved_assessment_activation_v1_error.json').is_file()
    assert p.read(ROOT/'data/fixtures/shared_operator_v1'/b.UID/'interrupted.json')['no_resume']
    try:os.kill(98055,0)
    except ProcessLookupError:return
    except PermissionError:raise RuntimeError('Cannot verify original worker termination; no transition allowed')
    raise RuntimeError('Original worker PID present; no transition allowed')


def main():
    for target in (START,RESULT,ARTIFACTS):assert not target.exists(),'Consumed real-recovery destination; never rerun'
    actual=ROOT/c.OWNED
    proof=p.read(PROOF);assert proof['passed'] and proof['real_state_transitions']==proof['real_provider_calls']==0
    assert p.digest(actual)==p.digest(PRIOR)==proof['real_ledger_sha256']==BEFORE_SHA
    assert p.digest(ROOT/'work/saved-outcome-ack-v1/verify_once.py')==proof['diagnostic_sha256']
    pins=proof['source_sha256'];assert pins[c.OWNED]==BEFORE_SHA
    immutable={k:v for k,v in pins.items() if k!=c.OWNED}
    def unchanged_sources():
        assert all(p.digest(ROOT/name)==sha for name,sha in immutable.items()),'Protected source/history changed'
        assert p.digest(PRIOR)==BEFORE_SHA,'Preserved interrupted snapshot changed'
    unchanged_sources();worker_stopped()
    before,old_events,old_meta=snapshot(actual);req=before['requests'][RID]
    assert len(old_events)==461 and len(before['units'])==13 and len(before['requests'])==29
    assert [k for k,v in before['operations'].items() if v['state']=='pending_ack']==[OP]
    assert req['state']=='accepted' and req['unit']==b.UID and req['slot']==0
    assert before['units'][b.UID]['state']=='running' and before['units'][b.UID]['closure'] is None
    assert before['units'][b.UID]['reserve']==2660000
    registration=p.read(ROOT/'data/fixtures/shared_operator_v1'/b.UID/'registration.json');plan=registration['plan']
    raw=bytes.fromhex(req['outcome']['raw_hex']);raw_sha=hashlib.sha256(raw).hexdigest()
    assert raw_sha==proof['result']['raw_response_sha256']
    value,bill,_,_=b.evaluate(plan['manifest'],plan['manifest']['rows'][0],req['context'],
                            {'raw':raw,'http_status':req['outcome']['http_status']})
    assert value==req['value'] and c._outcome_ticks(plan,bill['estimated_reserved_usd'])==req['exposure']==20872
    authority={'coordinator_chat':{'hostId':'durable','threadId':'01a166f2-5129-756d-82ea-7c82b4b47011'},
      'owner_delegation':'Owner directly authorized CC coordination and routine ClinReason mechanical work.',
      'specific_instruction':'Carry out ONLY the discrete REAL acknowledgement bookkeeping recovery using the original tested reconcile_acknowledgement for this existing operation after fresh preserved snapshot, exact ledger/raw/source, terminal worker and no competing writer checks.',
      'excluded':['worker restart','remaining 13 calls','paid work','new grants','hold release','unit closure','archive','old-score changes'],
      'stop_on_access_or_automatic_review_rejection':True}
    save(START,{'started_at':now(),'pid':os.getpid(),'authority':authority,'operation':OP,
      'before_ledger_sha256':BEFORE_SHA,'preserved_before':str(PRIOR.relative_to(ROOT)),
      'copy_proof_sha256':p.digest(PROOF),'script_sha256':p.digest(Path(__file__)),
      'immutable_sha256':immutable,'raw_response_sha256':raw_sha,'one_shot_no_resume':True})
    ARTIFACTS.mkdir(exist_ok=False)
    began=time.monotonic();failure=None;returned=None;verified={};method_entered=False
    try:
        with ExitStack() as stack:
            blocked=[]
            for name in ('socket.socket','socket.create_connection','http.client.HTTPSConnection.request',
                'benchmark.local_settings.read_setting','benchmark.partner_beta.semantic_suppliers_v1._read_claimed',
                'benchmark.partner_beta.shared_operator_v1.run','benchmark.partner_beta.gated_controller_v3.execute_unit'):
                blocked.append(stack.enter_context(patch(name,side_effect=AssertionError('Bookkeeping only; no execution'))))
            for name in ('_write','admit','start','claim','dispatch','consume_send','record_outcome','retain_unknown','close_uncertain'):
                blocked.append(stack.enter_context(patch.object(c.OwnedCoordinator,name,
                    side_effect=AssertionError('Only existing acknowledgement reconciliation is authorized'))))
            blocked.append(stack.enter_context(patch.object(op.JoinedStore,'close_known',
                side_effect=AssertionError('Unit closure is not authorized'))))
            print('Reconstructing original read-only catalogue with no suppliers or paid entries.',flush=True)
            scope=stack.enter_context(b.installed(plan,replay=True))
            assert not scope['live'] and not op._RUNNING and not op._MUTEX.locked()
            assert not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS
            store=c.OwnedCoordinator(scope['record'],c._APPLICATION_INSTALLATIONS)
            assert not store.permits
            original_locked=c.OwnedCoordinator.locked
            original_tx=c.OwnedCoordinator.transaction
            original_ack=c.OwnedCoordinator._ack
            original_set=c.OwnedCoordinator._set
            calls={'lock':0,'transaction':0,'ack':0,'set':0}
            @contextmanager
            def guarded_lock(owner):
                assert owner is store and calls['lock']==0 and not owner.permits
                calls['lock']+=1
                with original_locked(owner):
                    # The original nonblocking interprocess writer lock remains
                    # held through fresh checks, transaction, delta verification
                    # and preservation of the resulting actual snapshot.
                    worker_stopped();unchanged_sources()
                    assert p.digest(actual)==BEFORE_SHA and snapshot(actual)==(before,old_events,old_meta)
                    assert not op._RUNNING and not op._PRODUCTION_OPERATORS and not op._PRODUCTION_TRANSPORTS
                    yield
                    after,new_events,new_meta=snapshot(actual)
                    expected=deepcopy(before);expected['operations'][OP]['state']='acknowledged'
                    assert after==expected and new_meta==old_meta
                    assert len(new_events)==462 and new_events[:-1]==old_events
                    seq,body,digest=new_events[-1];event=json.loads(body)
                    assert event=={'seq':462,'previous':old_events[-1][2],'action':'set',
                        'row':{'table':'operations','key':OP,'value':expected['operations'][OP]}}
                    assert p.sha(event)==digest and not owner.permits
                    unchanged_sources()
                    after_sha=p.digest(actual)
                    shutil.copyfile(actual,ARTIFACTS/'after_acknowledgement.sqlite')
                    assert p.digest(ARTIFACTS/'after_acknowledgement.sqlite')==after_sha
                    save(ARTIFACTS/'ack_event.json',{'body':event,'hash':digest})
                    verified.update({'before_ledger_sha256':BEFORE_SHA,'after_ledger_sha256':after_sha,
                        'event_count_before':461,'event_count_after':462,'one_event_delta_verified':True,
                        'all_unit_request_hold_and_other_operation_rows_unchanged':True,
                        'metadata_and_old_event_prefix_unchanged':True,'no_competing_writer_under_original_lock':True,
                        'old_worker_pid_absent':True,'source_pins_unchanged':True,
                        'after_snapshot':str((ARTIFACTS/'after_acknowledgement.sqlite').relative_to(ROOT)),
                        'unit_state':'running','closure':None,'raw_outcome_unchanged':True,
                        'raw_response_sha256':raw_sha,'permits_recreated':0,'dispatches':0,
                        'actual_retained_usd':'3.200000','actual_available_usd':'46.800000'})
            @contextmanager
            def guarded_tx(owner):
                assert owner is store and calls['lock']==1 and calls['transaction']==0
                assert owner.path==actual and not owner.permits
                calls['transaction']+=1
                with original_tx(owner) as db:yield db
            def guarded_ack(owner,db,op_id):
                assert owner is store and op_id==OP and calls['ack']==0
                calls['ack']+=1;return original_ack(owner,db,op_id)
            def guarded_set(owner,db,table,key,row):
                assert owner is store and calls['set']==0 and table=='operations' and key==OP
                assert row=={**before['operations'][OP],'state':'acknowledged'}
                calls['set']+=1;return original_set(owner,db,table,key,row)
            for name,fn in (('locked',guarded_lock),('transaction',guarded_tx),('_ack',guarded_ack),('_set',guarded_set)):
                stack.enter_context(patch.object(c.OwnedCoordinator,name,fn))
            print('Fresh state and original read passed; acknowledging one existing outcome under the original lock.',flush=True)
            method_entered=True
            returned=store.reconcile_acknowledgement(OP)
            assert returned=={'operation':OP,'outcome':'committed_consumed','permit_recreated':False,
                              'resend':False,'released_usd':'0.000000'}
            assert calls=={'lock':1,'transaction':1,'ack':1,'set':1} and all(m.call_count==0 for m in blocked)
            verified['original_method_call_counts']=calls
            print('REAL acknowledgement verified: one event appended, no unit/request/hold change.',flush=True)
    except BaseException:
        failure=traceback.format_exc();print(failure,flush=True)
    save(RESULT,{'version':'saved-outcome-ack-real-1','finished_at':now(),
        'elapsed_seconds':round(time.monotonic()-began,3),'passed':failure is None and bool(verified),
        'failure':failure,'method_entered':method_entered,'return_value':returned,'verification':verified,
        'observed_actual_ledger_sha256':p.digest(actual),'real_provider_calls':0,'unit_closed':False,
        'authenticated_archive':False,'initiating_exception_cause':'unknown; original exception not retained',
        'actual_charges_unknown':True,'authority':authority,'started_sha256':p.digest(START),
        'no_retry_resume_or_further_action':True})
    if failure or not verified:raise SystemExit(1)

if __name__=='__main__':main()
