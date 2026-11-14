"""One-shot exact-panel activation, usable only after the native proof passes.

No waiting, retries, fallback or successor. A failed/consumed invocation is never
rerun. This wrapper adds durable start/result/error records and read-only replay;
the existing native controller owns every request and budget transaction.
"""
import json
import os
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from benchmark.partner_beta import saved_assessment_live as b

START = ROOT/'data/audit/saved_assessment_activation_v1_started.json'
RESULT = ROOT/'data/audit/saved_assessment_activation_v1.json'
CLOSEOUT = ROOT/'data/audit/saved_assessment_live_closeout_v1.json'
ERROR = ROOT/'data/audit/saved_assessment_activation_v1_error.json'


def save(path, value):
    with path.open('x') as out:
        json.dump(value, out, ensure_ascii=False, indent=2); out.write('\n')


if __name__ == '__main__':
    for path in (START, RESULT, CLOSEOUT, ERROR):
        if path.exists(): raise SystemExit('Consumed activation destination; no retry or resume: '+str(path))
    proof = b.p.read(ROOT/b.PROOF)
    attempt_ref = proof['acceptance']
    attempt = b.carry.checked(attempt_ref['path'], attempt_ref['sha256'])
    assert attempt['passed'] is True and attempt['failure'] is None
    assert attempt['actual_parent_unchanged'] and attempt['real_provider_calls'] == 0
    evidence = attempt['native_evidence']
    assert evidence['inert_requests'] == [0, 1] and evidence['continued_after_accepted_then_fee_stop']
    assert evidence['temporary_archive_readback_equal'] and evidence['duplicate_claim_and_entry_refused']
    assert evidence['all_parent_rows_preserved'] and evidence['real_clock_used']
    assert proof['source_sha256'] == attempt['source_sha256'] == b.sources()
    assert all(b.p.digest(ROOT/path) == sha for path, sha in proof['test_sha256'].items())
    assert b.p.digest(ROOT/b.c.OWNED) == proof['parent_sha256'] == b.PARENT_SHA
    # Fail before consuming the wrapper if there is insufficient fresh evidence
    # for the whole fixed eight-hour window. The native entry checks again.
    b.build(b.c._utc())
    started = b.c._utc().isoformat(); clock = time.monotonic()
    save(START, {'version': b.VERSION, 'unit_id': b.UID, 'started_at': started, 'pid': os.getpid(),
        'readiness_sha256': b.p.digest(ROOT/b.PROOF), 'fixed_panel_sha256': b.SOURCE_SHA,
        'parent_sha256': b.PARENT_SHA, 'maximum_calls': 14, 'outer_hold_usd': '2.660000',
        'pre_admission_retained_usd': '0.540000', 'pre_admission_available_usd': '49.460000',
        'actual_charges_unknown': True, 'one_shot_no_retry_resume_fallback_successor': True})
    try:
        print('Exact fixed-panel activation entered once; native admission still owns the hold.', flush=True)
        result = b.activate(); save(RESULT, result)
        print('Native execution closed; beginning read-only replay.', flush=True)
        before = b.p.digest(ROOT/b.c.OWNED)
        replayed = b.replay()
        assert result == replayed and b.p.digest(ROOT/b.c.OWNED) == before
        assert all(b.p.digest(ROOT/path) == sha for path, sha in proof['source_sha256'].items())
        save(CLOSEOUT, {'version': b.VERSION, 'unit_id': b.UID, 'verified_at': b.c._utc().isoformat(),
            'elapsed_seconds': round(time.monotonic()-clock, 3), 'source_sha256': proof['source_sha256'],
            'result_sha256': b.p.digest(RESULT), 'closed_ledger_sha256': before,
            'independent_read_only_replay_equal': True, 'source_pins_unchanged': True,
            'replay_provider_calls': 0, 'actual_charges_unknown': True, 'result': result})
        print(json.dumps({'closed_and_replayed': True, 'accepted': result['accepted'],
            'rejected': result['rejected'], 'unknown': result['unknown'],
            'not_dispatched': result['not_dispatched'], 'budget': result['budget']['allowance_epoch']}, indent=2), flush=True)
    except BaseException:
        save(ERROR, {'version': b.VERSION, 'unit_id': b.UID, 'at': b.c._utc().isoformat(),
            'elapsed_seconds': round(time.monotonic()-clock, 3), 'failure': traceback.format_exc(),
            'no_retry_resume_or_successor': True,
            'next_action': 'Read saved actual metadata; never infer delivery or resend from this wrapper error.'})
        raise
