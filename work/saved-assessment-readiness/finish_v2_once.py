"""Bounded one-shot continuation: successful exact native proof -> fixed launch.

This process sends nothing while waiting. The fixed activation wrapper repeats
all source, history, budget and no-resend checks and owns the only paid entry.
Any failure/expiry/cancellation stops this process; no retry or resume exists.
"""
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timezone, timedelta
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'work/saved-assessment-readiness'
PREFIX=FOLDER/'pipeline_v1'
START=Path(str(PREFIX)+'_STARTED.json')
STATUS=Path(str(PREFIX)+'_STATUS.json')
EVENTS=Path(str(PREFIX)+'_events.jsonl')
LOG=Path(str(PREFIX)+'.log')
STOP=Path(str(PREFIX)+'_STOP')
ATTEMPT=ROOT/'data/audit/saved_assessment_native_attempt_v2.json'
PROOF=ROOT/'data/audit/saved_assessment_native_readiness_v2.json'
WRAPPER=FOLDER/'activate_once_v1.py'
SCOPE=ROOT/'data/proposals/saved_assessment_native_scope_v2.json'
SCOPE_SHA='1b1ae0571c397fc981fa38cab5be6aa656903ac0dce7e7dacea6d4fadc6b2226'


def now():return datetime.now(timezone.utc)
def sha(raw):return hashlib.sha256(raw).hexdigest()


def complete_json(path):
    try:return json.loads(path.read_text())
    except FileNotFoundError:return None
    except json.JSONDecodeError:return None  # The verifier may be writing its final file.


def gate(attempt,proof,clock,latest,cancelled):
    if cancelled:return 'cancelled_before_activation'
    if clock>=latest:return 'stopped_evidence_window_expired'
    if attempt is not None and attempt.get('passed') is not True:return 'stopped_native_acceptance_failed'
    if attempt is None or proof is None:return 'awaiting_native_proof'
    if not (proof.get('native_lifecycle_passed') is True and proof.get('read_only_preflight_passed') is True
            and proof.get('real_provider_calls')==0 and proof.get('real_clock_used') is True):
        return 'stopped_invalid_native_proof'
    return 'check_exact_proof_then_activate_once'


def record(state,**values):
    value={'at':now().isoformat(),'state':state,'pid':os.getpid(),
        'unit_id':'saved-assessment-discrimination-v1','no_retry_resume_or_successor':True,**values}
    with EVENTS.open('a') as out:out.write(json.dumps(value,sort_keys=True)+'\n');out.flush();os.fsync(out.fileno())
    temporary=STATUS.with_suffix('.tmp')
    with temporary.open('x') as out:json.dump(value,out,indent=2);out.write('\n')
    os.replace(temporary,STATUS)


def run():
    for path in (START,STATUS,EVENTS,LOG):
        if path.exists():raise SystemExit('Consumed pipeline destination: never rerun')
    scope_raw=SCOPE.read_bytes();assert sha(scope_raw)==SCOPE_SHA
    scope=json.loads(scope_raw)
    assert scope['maximum_calls']==14 and scope['outer_hold_usd']=='2.660000'
    latest=datetime.fromisoformat(scope['expires_at'].replace('Z','+00:00'))-timedelta(seconds=scope['maximum_seconds'])
    wrapper_bytes=WRAPPER.read_bytes();wrapper_sha=sha(wrapper_bytes)
    with START.open('x') as out:json.dump({'started_at':now().isoformat(),'pid':os.getpid(),
        'scope_sha256':SCOPE_SHA,'activation_wrapper_sha256':wrapper_sha,
        'latest_full_window_start':latest.isoformat(),'paid_entry_not_started':True,
        'pre_admission_retained_usd':'0.540000','pre_admission_available_usd':'49.460000'},out,indent=2)
    EVENTS.touch(exist_ok=False)
    with LOG.open('x') as log,redirect_stdout(log),redirect_stderr(log):
        try:
            record('awaiting_native_proof',real_paid_entry_started=False,
                   retained_usd='0.540000',remaining_usd='49.460000')
            while True:
                attempt=complete_json(ATTEMPT);proof=complete_json(PROOF)
                state=gate(attempt,proof,now(),latest,STOP.exists())
                if state=='awaiting_native_proof':time.sleep(2);continue
                if state!='check_exact_proof_then_activate_once':
                    record(state,real_paid_entry_started=False);return
                assert proof['acceptance']=={'path':str(ATTEMPT.relative_to(ROOT)),'sha256':sha(ATTEMPT.read_bytes())}
                assert proof['source_sha256']==attempt['source_sha256']
                assert proof['test_sha256']==attempt['test_sha256']
                assert sha(SCOPE.read_bytes())==SCOPE_SHA and sha(WRAPPER.read_bytes())==wrapper_sha
                if STOP.exists():record('cancelled_before_activation',real_paid_entry_started=False);return
                record('running_fixed_activation_wrapper',actual_admission_not_inferred=True,
                       maximum_paid_requests=14,proposed_outer_hold_usd='2.660000',
                       native_proof_sha256=sha(PROOF.read_bytes()))
                # Only these previously read/hashed local wrapper bytes execute;
                # no code comes from provider output or JSON artifacts.
                exec(compile(wrapper_bytes,str(WRAPPER),'exec'),{'__name__':'__main__','__file__':str(WRAPPER)})
                closed=json.loads((ROOT/'data/audit/saved_assessment_live_closeout_v1.json').read_text())
                assert closed['independent_read_only_replay_equal'] and closed['source_pins_unchanged']
                result=closed['result'];budget=result['budget']['allowance_epoch']
                record('closed_and_replayed',accepted=result['accepted'],rejected=result['rejected'],
                    unknown=result['unknown'],not_dispatched=result['not_dispatched'],
                    retained_usd=budget['new_estimated_reserved_usd'],remaining_usd=budget['new_remaining_usd'],
                    actual_charges_unknown=True,closeout='data/audit/saved_assessment_live_closeout_v1.json')
                return
        except BaseException as exc:
            traceback.print_exc()
            record('stopped_requires_saved_metadata_review',error_type=type(exc).__name__,
                   actual_admission_not_inferred=True,log=str(LOG.relative_to(ROOT)))
            raise


def selfcheck():
    t=now();later=t+timedelta(hours=1)
    ready={'native_lifecycle_passed':True,'read_only_preflight_passed':True,'real_provider_calls':0,'real_clock_used':True}
    assert gate(None,None,t,later,False)=='awaiting_native_proof'
    assert gate({'passed':False},ready,t,later,False)=='stopped_native_acceptance_failed'
    assert gate({'passed':True},None,t,later,False)=='awaiting_native_proof'
    assert gate({'passed':True},ready,later,later,False)=='stopped_evidence_window_expired'
    assert gate({'passed':True},ready,t,later,True)=='cancelled_before_activation'
    assert gate({'passed':True},{**ready,'real_provider_calls':1},t,later,False)=='stopped_invalid_native_proof'
    assert gate({'passed':True},ready,t,later,False)=='check_exact_proof_then_activate_once'
    print('Seven offline continuation-gate checks pass; no files written or paid entry invoked.')


if __name__=='__main__':
    if sys.argv[1:]==['selfcheck']:selfcheck()
    elif sys.argv[1:]==['run']:run()
    else:raise SystemExit('Choose selfcheck or run')
