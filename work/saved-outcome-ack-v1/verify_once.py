"""One finite, offline acknowledgement recovery on an exact interrupted copy.

Never admits, sends, resumes or closes a unit. Original read/transaction/ack
methods execute on an ephemeral root with denied suppliers; actual state stays
byte-identical. Failure is retained without another attempt.
"""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import time
import traceback
from types import MappingProxyType
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from benchmark.partner_beta import saved_assessment_live as b
c, p, op = b.c, b.p, b.op
RID = 'eaa4e5ec2ab008b3a2e1b191ffbe73de9dce36ea8322680acac44ef7702a1d4a'
OP = 'outcome:' + RID
LEDGER_SHA = 'b312b35847a1d1ec7119166c9fb89f61f9139bffe595c20a08c2d8a617dd7e15'
OUT = ROOT/'data/audit/saved_outcome_ack_copy_v1.json'
START = ROOT/'data/audit/saved_outcome_ack_copy_v1_started.json'
FIXTURE = ROOT/'data/fixtures/saved_outcome_ack_copy_v1'


def save(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False); stream.write('\n')


def raw_snapshot(path):
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1', uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        tables = {t: {k: json.loads(v) for k, v in db.execute('SELECT id,data FROM '+t)}
                  for t in ('units','requests','operations')}
        events = list(db.execute('SELECT seq,CAST(body AS BLOB),hash FROM events ORDER BY seq'))
    return tables, events


def now(): return datetime.now(timezone.utc).isoformat()


def main():
    for target in (OUT, START, FIXTURE):
        assert not target.exists(), 'Consumed offline destination; do not rerun'
    actual = ROOT/c.OWNED
    assert p.digest(actual) == LEDGER_SHA
    source_files = {c.OWNED: LEDGER_SHA}
    for prefix in ('data/fixtures/shared_operator_v1/'+b.UID,
                   'data/provenance/shared_operator_v1/'+b.UID):
        for path in (ROOT/prefix).rglob('*'):
            if path.is_file(): source_files[str(path.relative_to(ROOT))] = p.digest(path)
    for rel in ('data/audit/saved_assessment_activation_v1_started.json',
                'data/audit/saved_assessment_activation_v1_error.json',
                'work/saved-assessment-readiness/pipeline_v1_STATUS.json',
                'work/saved-assessment-readiness/pipeline_v1_events.jsonl',
                'work/saved-assessment-readiness/pipeline_v1.log',
                'work/saved-assessment-readiness/activate_once_v1.py',
                'work/saved-assessment-readiness/finish_v2_once.py'):
        source_files[rel] = p.digest(ROOT/rel)
    proof = p.read(ROOT/b.PROOF)
    source_files.update(proof['source_sha256'])
    assert all(p.digest(ROOT/name) == digest for name,digest in source_files.items())
    registration = p.read(ROOT/'data/fixtures/shared_operator_v1'/b.UID/'registration.json')
    plan = registration['plan']; metadata = json.loads(registration['metadata_json'])
    before, old_events = raw_snapshot(actual); req = before['requests'][RID]
    assert before['operations'][OP]['state']=='pending_ack' and req['state']=='accepted'
    assert len(old_events)==461 and before['units'][b.UID]['closure'] is None
    assert len([r for r in before['requests'].values() if r['unit']==b.UID])==1
    raw = bytes.fromhex(req['outcome']['raw_hex'])
    value,bill,_,_=b.evaluate(plan['manifest'],plan['manifest']['rows'][0],req['context'],
                            {'raw':raw,'http_status':req['outcome']['http_status']})
    assert value==req['value'] and c._outcome_ticks(plan,bill['estimated_reserved_usd'])==req['exposure']
    save(START, {'started_at':now(),'real_ledger_sha256':LEDGER_SHA,'source_sha256':source_files,
                 'diagnostic_sha256':p.digest(Path(__file__)),'offline_only':True,'one_finite_attempt':True})
    FIXTURE.mkdir(exist_ok=False)
    shutil.copyfile(actual,FIXTURE/'interrupted_before.sqlite')
    assert p.digest(FIXTURE/'interrupted_before.sqlite')==LEDGER_SHA
    save(FIXTURE/'PRESERVATION.json',{'source_sha256':source_files,'ledger_copy_sha256':LEDGER_SHA,
                                    'no_original_file_modified':True})
    started=time.monotonic(); failure=None; result={}
    try:
        with ExitStack() as stack:
            blocked=[]
            for name in ('socket.socket','socket.create_connection','http.client.HTTPSConnection.request',
                         'benchmark.local_settings.read_setting',
                         'benchmark.partner_beta.semantic_suppliers_v1._read_claimed',
                         'benchmark.partner_beta.shared_operator_v1.run',
                         'benchmark.partner_beta.gated_controller_v3.execute_unit'):
                blocked.append(stack.enter_context(patch(name,side_effect=AssertionError('Offline recovery cannot execute'))))
            for name in ('_write','admit','start','claim','dispatch','consume_send','record_outcome','retain_unknown','close_uncertain'):
                blocked.append(stack.enter_context(patch.object(c.OwnedCoordinator,name,
                                      side_effect=AssertionError('Only existing acknowledgement readback is allowed'))))
            blocked.append(stack.enter_context(patch.object(op.JoinedStore,'close_known',
                                      side_effect=AssertionError('No unit closure or archive claim'))))
            root=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-ack-copy-'))).resolve()
            assert root.is_relative_to(Path(tempfile.gettempdir()).resolve()) and not root.is_relative_to(ROOT)
            files={**metadata['baseline_snapshot']['actual_ledger_file_sha256'],
                   **metadata['baseline_snapshot']['evidence_sha256'],
                   **metadata['history']['sources_sha256'],c.OWNED:LEDGER_SHA}
            for unit in before['units'].values():
                ref=unit['plan'].get('allowance_cutover')
                if ref:files[ref['path']]=ref['sha256']
            for rel,digest in files.items():
                assert p.digest(ROOT/rel)==digest
                target=root/rel;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/rel,target);assert p.digest(target)==digest
            (root/c.LOCK).touch(exist_ok=False)
            print('Exact interrupted copy made; reconstructing read-only historical catalogue.',flush=True)
            base=stack.enter_context(b.parent_catalogue())
            plans=c._load(base.plans_json);assert b.UID not in plans;plans[b.UID]=plan
            handles={a['supplier_handle']:b.denied for v in plans.values() for a in v['accounts'].values()}
            marks={rel:op._marks(root if rel=='.' else root/rel)
                   for rel in ('.',str(Path(c.OWNED).parent),c.OWNED,c.LOCK)}
            record=replace(base,root=root,marks_json=p.encoded(marks),plans_json=p.encoded(plans),
                           source_json=p.encoded(proof['source_sha256']),handles=MappingProxyType(handles))
            c._ISOLATED_INSTALLATIONS[record.project_id]=record
            stack.callback(c._ISOLATED_INSTALLATIONS.pop,record.project_id,None)
            scope=stack.enter_context(b.hooks(record,plan,base,copy_test=True))
            # No Runtime/Entry/transport is created. Restrict even the original
            # transaction context to this exact temporary store and operation.
            original_tx=c.OwnedCoordinator.transaction
            expected_store=[None]
            @contextmanager
            def copy_tx(store):
                assert store is expected_store[0] and store.record is record and store.path==root/c.OWNED
                assert store.path!=actual and not store.permits and not op._RUNNING
                with original_tx(store) as db:yield db
            stack.enter_context(patch.object(c.OwnedCoordinator,'transaction',copy_tx))
            store=c.OwnedCoordinator(record,c._ISOLATED_INSTALLATIONS);expected_store[0]=store;scope['store']=store
            assert store.permits=={} and not op._RUNNING
            print('Original coordinator read passed; reconcile exactly one copied pending outcome.',flush=True)
            returned=store.reconcile_acknowledgement(OP)
            assert returned=={'operation':OP,'outcome':'committed_consumed','permit_recreated':False,
                             'resend':False,'released_usd':'0.000000'}
            after,new_events=raw_snapshot(store.path)
            expected=deepcopy(before);expected['operations'][OP]['state']='acknowledged'
            assert after==expected and new_events[:-1]==old_events and len(new_events)==462
            seq,body,digest=new_events[-1];event=json.loads(body)
            assert event=={'seq':462,'previous':old_events[-1][2],'action':'set',
                'row':{'table':'operations','key':OP,'value':expected['operations'][OP]}}
            assert p.sha(event)==digest and store.permits=={}
            assert after['units'][b.UID]['state']=='running' and after['units'][b.UID]['closure'] is None
            assert after['requests'][RID]==req and all(m.call_count==0 for m in blocked)
            save(FIXTURE/'copy_ack_event.json',{'body':event,'hash':digest})
            # This is a return value from copied reconciliation, not an execution
            # permit, original lost return token, or authenticated closed archive.
            result={'copied_reconciliation_return':returned,'copy_ledger_sha256':p.digest(store.path),
                'exactly_one_ack_event_appended':True,'all_unit_request_and_other_operation_rows_unchanged':True,
                'journal_prefix_preserved':True,'permits':0,'supplier_or_execution_attempts':0,
                'unit_still_running':True,'copy_closed_verified':False,'actual_closed_verified':False,
                'capture_reconstructable_from_saved_raw':True,'original_capture_event_present':False,
                'original_lost_return_token_recovered':False,'new_send_authority':False,
                'raw_response_sha256':hashlib.sha256(raw).hexdigest(),'accepted_observation_preserved':True,
                'planned_judgments':14,'accepted_saved_observations':1,'never_dispatched':13,
                'actual_retained_usd':'3.200000','actual_available_usd':'46.800000',
                'known_padded_estimate_usd':bill['estimated_reserved_usd'],'actual_charges_unknown':True}
            print('Copy acknowledgement committed; no request/unit/hold changed and no permit created.',flush=True)
    except BaseException:
        failure=traceback.format_exc();print(failure,flush=True)
    unchanged=all(p.digest(ROOT/name)==digest for name,digest in source_files.items())
    save(OUT,{'version':'saved-outcome-ack-copy-1','finished_at':now(),'elapsed_seconds':round(time.monotonic()-started,3),
        'passed':failure is None and unchanged,'failure':failure,'real_and_frozen_sources_unchanged':unchanged,
        'real_ledger_sha256':p.digest(actual),'real_provider_calls':0,'real_state_transitions':0,
        'result':result,'diagnostic_sha256':p.digest(Path(__file__)),'source_sha256':source_files,
        'limits':'Copy-only original acknowledgement path. Original initiating exception was not retained; no root-cause claim, closure, archive, resend or production recovery.'})
    if failure or not unchanged:raise SystemExit(1)

if __name__=='__main__':main()
