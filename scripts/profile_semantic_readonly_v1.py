"""One offline profile of the supported closed replay, not a study rerun.

No writer/store construction, credential reads, sends, retries, or optimizations.
All original verification executes. Only this new measurement is written.
"""
from collections import Counter
from contextlib import ExitStack
import cProfile
import hashlib
import json
import os
from pathlib import Path
import pstats
import signal
import sqlite3
import sys
import tempfile
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CLOSEOUT = 'data/audit/semantic_native_v1_closeout.json'
CLOSEOUT_SHA = 'b72a049d1e30ba9297acd0b88c4770f390761231d966d164a8aa71ca9b85bf10'
OUTPUT = 'data/audit/semantic_readonly_profile_v1.json'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    output = ROOT/OUTPUT
    if output.exists(): raise ValueError('Preserve existing profile; no implicit repeat')
    if digest(ROOT/CLOSEOUT) != CLOSEOUT_SHA: raise ValueError('Closeout changed')
    closeout = json.loads((ROOT/CLOSEOUT).read_text())
    pins = {CLOSEOUT: CLOSEOUT_SHA, **closeout['artifact_sha256'],
            **closeout['original_report_generation_preserved'],
            'work/partner-beta-project-ledger-v3/aggregate.sqlite': closeout['actual_ledger_sha256_before_and_after']}
    for name, expected in closeout['archive']['artifact_sha256'].items():
        pins[str((Path(closeout['archive']['directory'])/name).relative_to(ROOT))] = expected
    for name, expected in pins.items():
        if digest(ROOT/name) != expected: raise ValueError('Pinned file changed: '+name)
    # OS tempfile discovery may create an OS probe file on first use. Resolve it
    # before the measured read-only phase; no benchmark fixture/lifecycle exists.
    tempfile.gettempdir()
    from benchmark.partner_beta import semantic_live_v1 as live
    counters = Counter(); active = [False]; violations = []

    def audit(event, args):
        if not active[0]: return
        if event == 'open':
            path, mode, flags = str(args[0]), args[1] or '', args[2]
            if any(part in path for part in ('.env', '/.aws/', '/.codex/', 'settings.local', 'credentials')):
                violations.append('restricted_read'); raise AssertionError('Restricted file read')
            if any(c in mode for c in 'wax+') or isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                violations.append('write'); raise AssertionError('Write in measured read-only phase')
            counters['read_open_events'] += 1
        if event in ('subprocess.Popen', 'os.system', 'socket.connect', 'socket.bind', 'os.remove', 'os.rename', 'os.mkdir'):
            violations.append(event); raise AssertionError('Forbidden side effect: '+event)

    sys.addaudithook(audit)
    original_connect = sqlite3.connect

    def readonly_connect(database, *args, **kwargs):
        if not isinstance(database, str) or not database.startswith('file:') or '?mode=ro&immutable=1' not in database or kwargs.get('uri') is not True:
            raise AssertionError('Only immutable read-only archive SQLite is allowed')
        counters['readonly_sqlite_connections'] += 1
        return original_connect(database, *args, **kwargs)

    profiler = cProfile.Profile(); errors = []; result = None; denied = {}
    started = time.perf_counter()
    old_alarm = signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('240-second read-only profile bound')))
    try:
        with ExitStack() as stack:
            for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection',
                         'benchmark.local_settings.read_setting',
                         'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator._write'):
                denied[name] = stack.enter_context(patch(name, side_effect=AssertionError('Offline profile: '+name)))
            stack.enter_context(patch('sqlite3.connect', side_effect=readonly_connect))
            signal.alarm(240); active[0] = True
            result = profiler.runcall(live.replay)
            active[0] = False
    except BaseException as error:
        errors.append({'type': type(error).__name__, 'message': str(error)})
    finally:
        active[0] = False; signal.alarm(0); signal.signal(signal.SIGALRM, old_alarm)
    elapsed = time.perf_counter()-started
    for name, expected in pins.items():
        if digest(ROOT/name) != expected: raise ValueError('Read-only profile changed: '+name)
    stats = pstats.Stats(profiler)
    rows = [{'file': k[0], 'line': k[1], 'function': k[2], 'primitive_calls': v[0],
             'calls': v[1], 'self_seconds': v[2], 'cumulative_seconds': v[3]}
            for k, v in stats.stats.items()]
    value = {'version': 'semantic-readonly-profile-v1', 'target': 'semantic_live_v1.replay',
             'kind': 'one_supported_saved_replay_not_a_benchmark_rerun',
             'passed': not errors, 'seconds': elapsed, 'errors': errors, 'violations': violations,
             'counters': dict(counters), 'denied_calls': {n: m.call_count for n, m in denied.items()},
             'function_stats': sorted(rows, key=lambda r: -r['cumulative_seconds']),
             'result': None if result is None else {k: result[k] for k in ('closed_verified', 'dispatches', 'request_states', 'terminal_reason')},
             'source_sha256': digest(Path(__file__)), 'preserved_sha256': pins,
             'provider_calls': 0, 'new_lifecycles': 0, 'ledger_mutations': 0,
             'interpretation': 'Single instrumented local replay; CPU profiler/audit overhead included. Not provider latency, live-send timing or statistical speedup evidence.'}
    with output.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, sort_keys=True, indent=2); stream.write('\n')
    print(json.dumps({k: v for k, v in value.items() if k not in ('function_stats', 'preserved_sha256')}, indent=2))
    print(json.dumps(value['function_stats'][:18], indent=2))
    if errors or violations or any(m.call_count for m in denied.values()): raise SystemExit(1)


if __name__ == '__main__': main()
