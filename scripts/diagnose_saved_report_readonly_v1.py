"""One fail-closed diagnostic; captures a forbidden operation before execution.

Not a profiler, report runner, optimization or repair of the consumed profiler.
"""
from contextlib import ExitStack
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ROOT / 'data/audit/saved_report_readonly_diagnosis_v1'
PLAN = Path(str(PREFIX) + '_plan.json')


class DeniedBeforeExecution(RuntimeError): pass


def write(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, sort_keys=True, indent=2); f.write('\n')


def main():
    start = Path(str(PREFIX) + '_started.json'); out = Path(str(PREFIX) + '_result.json')
    assert not start.exists() and not out.exists(), 'Single diagnostic already consumed'
    plan_bytes = PLAN.read_bytes(); plan = json.loads(plan_bytes)
    write(start, {'native_turn': plan['native_turn'], 'plan_sha256': hashlib.sha256(plan_bytes).hexdigest(),
                  'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  'target': plan['diagnostic_target'], 'invocation': 1})
    active = [True]; phase = ['guarded_imports']; denied = []; reads = []
    counts = {'read_opens': 0, 'read_bytes_by_size': 0, 'sql_connections': 0, 'provider_calls': 0}
    begun = time.perf_counter(); timings = {}; mocks = {}; temp_before = None; temp_after = None
    status = 'UNREACHED'; error = None; target_entered = False; reference_returned = False

    def deny(event, path=None, mode=None, flags=None):
        frames = []; frame = sys._getframe(1)
        while frame is not None and len(frames) < 32:
            frames.append({'file': frame.f_code.co_filename, 'line': frame.f_lineno,
                           'function': frame.f_code.co_name})
            frame = frame.f_back
        del frame
        if not denied:
            denied.append({'event': event, 'path': path, 'mode': mode, 'flags': flags,
                           'phase': phase[0], 'stack_inner_to_outer': frames,
                           'captured_before_execution': True, 'operation_executed': False})
        raise DeniedBeforeExecution('Stopped before prohibited operation: ' + event)

    def audit(event, args):
        if not active[0]: return
        if event == 'open':
            name, mode, flags = args
            name = os.fsdecode(name) if isinstance(name, (str, bytes, os.PathLike)) else str(name)
            p = Path(name).absolute()
            if any(t.startswith('.env') or t in ('.codex', '.aws', '.ssh') for t in p.parts):
                deny('restricted_open', str(p), mode, flags)
            writing = ((isinstance(mode, str) and any(c in mode for c in 'wax+')) or
                       (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)))
            if writing:
                # Only this diagnostic's final additive audit output is permitted.
                if phase[0] == 'seal' and p == out and isinstance(flags, int) and flags & os.O_EXCL:
                    return
                deny('open_write_or_create', str(p), mode, flags)
            counts['read_opens'] += 1
            if counts['read_opens'] > plan['bounds']['read_open_attempts_including_guarded_imports']:
                deny('read_open_budget', str(p), mode, flags)
            size = p.stat().st_size if p.is_file() else 0
            counts['read_bytes_by_size'] += size
            if size > plan['bounds']['single_read_file_bytes'] or counts['read_bytes_by_size'] > plan['bounds']['read_bytes_by_file_size_including_imports']:
                deny('read_byte_budget', str(p), mode, flags)
            reads.append({'path': str(p), 'bytes_by_size': size, 'phase': phase[0]})
        elif event == 'sqlite3.connect':
            counts['sql_connections'] += 1; deny(event)
        elif event.startswith('socket.') or event in ('subprocess.Popen', 'os.system', 'os.remove',
                'os.rename', 'os.mkdir', 'os.rmdir', 'os.chmod', 'os.truncate'):
            deny(event, str(args[0]) if args else None)

    sys.addaudithook(audit)
    previous_alarm = signal.signal(signal.SIGALRM, lambda *_: deny('wall_time_budget'))
    signal.alarm(plan['bounds']['diagnostic_wall_seconds'])
    try:
        with ExitStack() as stack:
            for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect'):
                mocks[name] = stack.enter_context(patch(name, side_effect=lambda *a, **k: deny('forbidden_callback')))
            # Importing the module does not initialize its selected directory.
            import tempfile
            temp_before = tempfile.tempdir
            from benchmark.partner_beta import shared_archive_v1 as archive
            timings['guarded_imports_seconds'] = time.perf_counter() - begun
            if temp_before is not None or tempfile.tempdir is not None:
                status = 'STOPPED_NONREPRESENTATIVE_TEMP_DIRECTORY_ALREADY_INITIALIZED'
            else:
                assert not any((archive.op._PRODUCTION_OPERATORS, archive.op._PRODUCTION_TRANSPORTS,
                                archive.op._RUNNING, archive.op._SYNTHETIC_OPERATORS,
                                archive.owned._APPLICATION_INSTALLATIONS, archive.owned._ISOLATED_INSTALLATIONS))
                phase[0] = 'reference_only'; target_entered = True; tick = time.perf_counter()
                try:
                    archive.reference('owned-shared-join-a')
                    reference_returned = True
                    status = 'REFERENCE_RETURNED_NO_REPORT_MEASUREMENT_AUTHORIZED'
                finally:
                    timings['reference_until_stop_seconds'] = time.perf_counter() - tick
    except DeniedBeforeExecution as exc:
        status = 'STOPPED_FIRST_DENIED_OPERATION_CAPTURED'
        error = {'type': type(exc).__name__, 'message': str(exc)}
    except BaseException as exc:
        status = 'STOPPED_FIRST_UNEXPECTED_FAILURE'
        error = {'type': type(exc).__name__, 'message': str(exc)[:200]}
    finally:
        signal.alarm(0); signal.signal(signal.SIGALRM, previous_alarm)
        if 'tempfile' in sys.modules: temp_after = sys.modules['tempfile'].tempdir
        timings['diagnostic_total_seconds'] = time.perf_counter() - begun
        phase[0] = 'seal'
        result = {'native_turn': plan['native_turn'], 'completed_at': datetime.now(timezone.utc).isoformat(),
                  'status': status, 'error': error, 'invocations': 1, 'target': plan['diagnostic_target'],
                  'python_version': sys.version.split()[0], 'tempfile_directory_before': temp_before,
                  'tempfile_directory_after': temp_after, 'tempfile_preinitialized_or_reset': False,
                  'target_entered': target_entered, 'reference_returned': reference_returned,
                  'denied_operations': denied, 'read_events': reads, 'counts': counts,
                  'guarded_callbacks': {n: m.call_count for n,m in mocks.items()},
                  'diagnostic_timings_not_performance_attribution': timings,
                  'report_measurement_run': False, 'full_load_called': False,
                  'sql_or_archive_integrity_checks_bypassed': False,
                  'report_output_available_for_equality_comparison': False,
                  'optimization_implemented': False, 'speedup_claim': None,
                  'new_calls': 0, 'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
                  'holds_released': False, 'historical_scores_changed': False, 'automatic_successor': False}
        write(out, result); active[0] = False
        print(json.dumps({'result': str(out.relative_to(ROOT)), 'sha256': hashlib.sha256(out.read_bytes()).hexdigest(),
                          'status': status, 'denied': denied, 'counts': counts,
                          'timings_are_not_report_benchmarks': timings}), flush=True)


if __name__ == '__main__': main()
