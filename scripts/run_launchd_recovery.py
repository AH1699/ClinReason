"""One-shot driver for the separately authorized 13-position continuation.

No automatic launch, wait, retry or successor. Requires successful current
offline proof, a fresh unchanged ledger, exclusive ownership and native atomic
admission. The old unit is never resumed or closed. Import makes no calls.
"""
from contextlib import ExitStack, contextmanager
import fcntl
import json
import os
from pathlib import Path
import sys
import time
import traceback
from unittest.mock import patch

from benchmark.partner_beta import saved_launchd_recovery as b

ROOT = b.p.ROOT
PROOF = 'data/audit/saved_launchd_recovery_native_proof.json'
START = 'data/audit/saved_launchd_recovery_started_v1.json'
RESULT = 'data/audit/saved_launchd_recovery_result_v1.json'
CLOSEOUT = 'data/audit/saved_launchd_recovery_closeout_v1.json'
ERROR = 'data/audit/saved_launchd_recovery_error_v1.json'
LEASE = 'work/saved-launchd-recovery/exclusive-owner.lock'
IMMUTABLE_PROOF = 'data/audit/saved_outcome_ack_real_v1_started.json'
IMMUTABLE_PROOF_SHA = '1f713d94fd76e53b8271d978f06625fea8b47092b25a0ee04a68202ca7ffcaea'


def save(name, value):
    with (ROOT/name).open('x') as out:
        json.dump(value, out, ensure_ascii=False, indent=2)
        out.write('\n'); out.flush(); os.fsync(out.fileno())


def old_worker_stopped():
    status = b.p.read(ROOT/'data/audit/saved_assessment_continuation_stopped_metadata_v1.json')
    b.p.require(status['process_stopped_confirmed'] and not status['new_requests'],
                'Exact stopped continuation evidence required')
    for pid in (98055, 13928, 20119, 20136):
        try: os.kill(pid, 0)
        except ProcessLookupError: continue
        except PermissionError: raise RuntimeError('Cannot verify prior worker termination; no launch')
        raise RuntimeError('Prior worker PID present; no launch')


def readiness():
    b.p.require((b.op.BASE/b.unadmitted.UID/'exchange-events.jsonl').read_bytes() == b'', 'Prior attempt has exchange evidence; no new launch')
    for name in (START, RESULT, CLOSEOUT, ERROR):
        b.p.require(not (ROOT/name).exists(), 'Consumed driver destination; never retry or resume')
    proof = b.p.read(ROOT/PROOF)
    # Require every original immutable pin, without accepting a re-observed
    # digest as a substitute for its protected expected value.
    b.p.require(b.p.digest(ROOT/IMMUTABLE_PROOF) == IMMUTABLE_PROOF_SHA,
                'Original immutable-pin record changed')
    immutable = b.p.read(ROOT/IMMUTABLE_PROOF)['immutable_sha256']
    b.p.require(len(immutable) == 571 and all(
        proof.get('source_sha256', {}).get(name) == digest == b.p.digest(ROOT/name)
        for name, digest in immutable.items()), 'Original immutable evidence or proof binding changed')
    b.p.require(proof['passed'] and proof['real_provider_calls'] == proof['real_ledger_mutations'] == 0 and
                proof.get('streamed_retention_original_replay_unchanged') is True and
                proof['original_native_writer_used'] and proof['original_lock_transactions_and_permits_used'] and
                proof['original_writer_latch_used'] and proof['all_parent_rows_preserved'] and
                proof['exact_thirteen_exclusions_checked'] and proof['completed_slot_zero_excluded'] and
                proof['duplicate_identity_refused'] and proof['real_clock_used'] and
                proof['parent_sha256'] == b.PARENT_SHA and proof['source_sha256'] == b.sources(),
                'Exact current temporary-copy admission proof required')
    b.p.require(b.p.digest(ROOT/b.c.OWNED) == b.PARENT_SHA and not b.op._RUNNING and
                not b.op._MUTEX.locked(), 'Moved parent or competing native runtime')
    old_worker_stopped()
    # Complete eight-hour window and public evidence still fit, using real time.
    plan = b.build(b.c._utc())
    b.p.require(len(plan['manifest']['rows']) == 13 and all(r['original_slot'] > 0
                for r in plan['manifest']['rows']), 'Accepted slot zero must remain excluded')
    return proof, plan


@contextmanager
def exclusive_owner():
    path = ROOT/LEASE
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        st = os.fstat(fd)
        b.p.require(st.st_uid == os.getuid() and st.st_nlink == 1 and
                    (st.st_dev, st.st_ino) == (path.stat().st_dev, path.stat().st_ino),
                    'Changed continuation owner file')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally: os.close(fd)


def fresh_parent_under_lock(store):
    # Do not call snapshot() here: it takes the same nonblocking file lock.
    # Exact file equality binds all parent rows; original atomic admission
    # independently replays and rechecks them in its own transaction afterward.
    with store.locked():
        old_worker_stopped()
        b.p.require(b.p.digest(ROOT/b.c.OWNED) == b.PARENT_SHA,
                    'Parent changed before native admission')


def replay():
    plan = b.p.read(b.op.BASE/b.UID/'registration.json')['plan']
    before = b.p.digest(ROOT/b.c.OWNED)
    with ExitStack() as stack:
        for name in ('socket.socket', 'socket.create_connection', 'benchmark.local_settings.read_setting',
                     'benchmark.partner_beta.semantic_suppliers_v1._read_claimed'):
            stack.enter_context(patch(name, side_effect=b.denied))
        with b.installed(plan, replay=True) as scope, b.production_entry(scope, consumed=True):
            result = b.report(b.UID)
    b.p.require(b.p.digest(ROOT/b.c.OWNED) == before, 'Read-only replay changed ledger')
    return result


def run():
    with exclusive_owner():
        proof, plan = readiness()
        started = b.c._utc(); clock = time.monotonic()
        save(START, {'version': b.VERSION, 'unit_id': b.UID, 'started_at': started.isoformat(),
            'pid': os.getpid(), 'maximum_calls': 13, 'maximum_seconds': b.SECONDS,
            'per_request_seconds': 240, 'scope_sha256': b.SCOPE_SHA,
            'offline_proof_sha256': b.p.digest(ROOT/PROOF),
            'driver_sha256': b.p.digest(Path(__file__)), 'parent_sha256': b.PARENT_SHA,
            'pre_admission_retained_usd': '5.860000', 'pre_admission_available_usd': '44.140000',
            'maximum_new_hold_usd': '2.660000', 'actual_admission_not_inferred': True,
            'actual_charges_unknown': True, 'no_retry_resume_fallback_refill_successor': True})
        try:
            print('One new finite continuation entered; native atomic admission owns the reservation.', flush=True)
            with b.installed(plan, live=True) as scope:
                # Fresh original interprocess lock, followed by the native
                # transaction's own complete source/history/budget rechecks.
                fresh_parent_under_lock(scope['store'])
                with b.production_entry(scope), patch.object(b.latch, 'native', b), b.latch.bind_writer(scope):
                    result = b.op.run(scope['record'].project_id, b.UID)
            save(RESULT, result)
            print('New unit closed; independently replaying saved records only.', flush=True)
            before = b.p.digest(ROOT/b.c.OWNED)
            replayed = replay()
            b.p.require(result == replayed and b.p.digest(ROOT/b.c.OWNED) == before,
                        'Saved result or read-only replay differs')
            b.p.require(all(b.p.digest(ROOT/name) == sha for name, sha in proof['source_sha256'].items()),
                        'Protected source changed during continuation')
            save(CLOSEOUT, {'unit_id': b.UID, 'verified_at': b.c._utc().isoformat(),
                'elapsed_seconds': round(time.monotonic()-clock, 3),
                'result_sha256': b.p.digest(ROOT/RESULT), 'ledger_sha256': before,
                'read_only_replay_equal': True, 'source_pins_unchanged': True,
                'old_unit_still_interrupted': True, 'old_hold_released': False,
                'historical_scores_changed': False, 'actual_charges_unknown': True,
                'result': result})
            print(json.dumps({key: result[key] for key in ('accepted', 'rejected', 'unknown', 'not_dispatched')}), flush=True)
            return result
        except BaseException:
            save(ERROR, {'unit_id': b.UID, 'at': b.c._utc().isoformat(),
                'elapsed_seconds': round(time.monotonic()-clock, 3), 'failure': traceback.format_exc(),
                'no_retry_resume_or_successor': True,
                'next_action': 'Read saved actual metadata; do not infer delivery or resend.'})
            raise


if __name__ == '__main__':
    b.p.require(len(sys.argv) == 2 and sys.argv[1] in ('check', 'run', 'replay'), 'Choose check, run or replay')
    if sys.argv[1] == 'check':
        proof, plan = readiness()
        print(json.dumps({'ready': True, 'admitted': False, 'planned_calls': 13,
                          'maximum_new_hold_usd': '2.660000', 'paid_calls': 0}))
    elif sys.argv[1] == 'run': run()
    else: print(json.dumps(replay(), indent=2))
