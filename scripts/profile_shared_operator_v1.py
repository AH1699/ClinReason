"""Single-use offline measurements; never executes a benchmark lifecycle."""
from contextlib import ExitStack
from collections import Counter
import ast
import cProfile
import hashlib
import inspect
import json
import os
from pathlib import Path
import pstats
import shutil
import signal
import sys
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PREFIX = ROOT / 'data/audit/shared_operator_v1_profile'
PLAN = Path(str(PREFIX) + '_plan.json')
HISTORY = ROOT / 'data/audit/shared_operator_v1_accepted_sources'
RECEIPT = ROOT / 'data/audit/shared_operator_v1_correction_verified.json'
RECEIPT_SHA = 'f9c7f9f607a600d148684ad3291aceb38ba47b1cde8ec57a0e32a9d0aedd59fe'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2)
        stream.write('\n')


def preserve():
    assert digest(RECEIPT) == RECEIPT_SHA
    value = json.loads(RECEIPT.read_text())
    pins = {**value['artifact_sha256'], str(RECEIPT.relative_to(ROOT)): RECEIPT_SHA}
    assert len(pins) == 37 and not HISTORY.exists()
    assert all(digest(ROOT / name) == want for name, want in pins.items())
    HISTORY.mkdir()
    entries = []
    for name, want in sorted(pins.items()):
        dest = HISTORY / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with (ROOT / name).open('rb') as source, dest.open('xb') as target:
            shutil.copyfileobj(source, target)
        assert digest(dest) == digest(ROOT / name) == want
        entries.append({'original': name, 'archived': str(dest.relative_to(ROOT)), 'sha256': want})
    write_new(HISTORY / 'manifest.json', {'accepted_receipt': str(RECEIPT.relative_to(ROOT)),
        'accepted_receipt_sha256': RECEIPT_SHA, 'entries': entries,
        'historical_copies_not_new_producer_origins': True})
    print(json.dumps({'archived': len(entries), 'mapping_sha256': digest(HISTORY / 'manifest.json')}))


def phase(name):
    assert name in ('before', 'after')
    plan = json.loads(PLAN.read_text())
    started = Path(str(PREFIX) + '_' + name + '_started.json')
    output = Path(str(PREFIX) + '_' + name + '.json')
    assert not started.exists() and not output.exists()
    write_new(started, {'plan_sha256': digest(PLAN), 'phase': name,
        'script_sha256': digest(Path(__file__)), 'no_repeat': True})
    checks, results, errors = [], [], []
    counters = Counter(); active = [False]; violations = []; mocks = {}; sql = {}

    def audit(event, args):
        if not active[0]: return
        if event == 'open':
            path = str(args[0]); mode = args[1] or ''; flags = args[2]
            if any(x in path for x in ('.env', '/.codex/', '/.aws/', 'credentials', 'settings.local')):
                violations.append('restricted_read'); raise AssertionError('Restricted file read')
            if any(x in mode for x in 'wax+') or (isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)):
                violations.append('write'); raise AssertionError('Read-only operation attempted write')
            counters['read_opens'] += 1
            counters['read_opens_' + (Path(path).suffix or 'no_suffix')] += 1
        if event in ('subprocess.Popen', 'os.system', 'socket.connect', 'socket.bind', 'os.remove', 'os.rename', 'os.mkdir'):
            violations.append(event); raise AssertionError('Forbidden side effect: ' + event)

    sys.addaudithook(audit)
    begun = time.monotonic()
    try:
        for item in ('benchmark/partner_beta/shared_operator_v1.py', 'benchmark/partner_beta/shared_archive_v1.py',
                     'scripts/shared_operator_v1.py', 'scripts/profile_shared_operator_v1.py'):
            ast.parse((ROOT / item).read_text(), filename=item)
        checks.append('syntax')
        with ExitStack() as stack:
            for target in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection', 'sqlite3.connect'):
                stack.enter_context(patch(target, side_effect=AssertionError('Import I/O: ' + target)))
            active[0] = True
            from scripts import verify_shared_operator_v1 as accepted
            accepted.load_modules()
            from scripts import shared_operator_v1 as cli
            active[0] = False
        op, archive = accepted.op, accepted.archive
        checks.append('guarded_imports')
        assert list(inspect.signature(archive._load).parameters) == ['ref']
        assert list(inspect.signature(archive.report).parameters) == ['uid'] and callable(cli.main)
        checks.append('interfaces')
        assert not any((op._PRODUCTION_OPERATORS, op._PRODUCTION_TRANSPORTS, op._SYNTHETIC_OPERATORS,
                        op._RUNNING, op.owned._APPLICATION_INSTALLATIONS, op.owned._ISOLATED_INSTALLATIONS))
        checks.append('empty_catalogues')
        mapping = json.loads((HISTORY / 'manifest.json').read_text())
        assert digest(RECEIPT) == RECEIPT_SHA and len(mapping['entries']) == 37
        assert all(digest(ROOT / e['archived']) == e['sha256'] for e in mapping['entries'])
        if name == 'before':
            assert all(digest(ROOT / e['original']) == e['sha256'] for e in mapping['entries'])
        checks.append('accepted_preservation')
        with accepted.guards(reading=True) as (mocks, sql):
            active[0] = True
            targets = [('full_load', lambda: archive._load(archive.reference(op.NAMES[0]))),
                       ('partial_report', lambda: archive.report(op.NAMES[1]))]
            signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('120-second phase bound')))
            signal.alarm(plan['maximum_seconds_per_phase'])
            for target, call in targets:
                counters.clear(); profiler = cProfile.Profile(); tick = time.perf_counter()
                value = profiler.runcall(call); elapsed = time.perf_counter() - tick
                if target == 'full_load':
                    projection = {'manifest': value[1], 'snapshot': value[3], 'card': value[4], 'by_job': value[5], 'known': value[6]}
                else: projection = value
                stats = pstats.Stats(profiler)
                rows = [{'file': k[0], 'line': k[1], 'function': k[2], 'primitive_calls': v[0],
                         'calls': v[1], 'self_seconds': v[2], 'cumulative_seconds': v[3]}
                        for k, v in stats.stats.items()]
                results.append({'target': target, 'seconds': elapsed, 'counts': dict(counters),
                    'output_sha256': op.p.sha(projection), 'stats': sorted(rows, key=lambda r: -r['cumulative_seconds'])})
            signal.alarm(0); active[0] = False
            assert not any(m.call_count for m in mocks.values()) and not violations
        assert not any(any(x in module for x in ('m3_import_compatibility_v1', 'local_producer_witness',
                   'closed_outcome_report', 'direct_operator_v7')) for module in sys.modules)
    except BaseException as exc:
        errors.append({'type': type(exc).__name__, 'message': str(exc)})
    finally:
        signal.alarm(0); active[0] = False
    result = {'phase': name, 'preflight': checks, 'results': results, 'errors': errors, 'passed': not errors,
        'elapsed_with_preflight': time.monotonic() - begun, 'forbidden_callbacks': {n: m.call_count for n, m in mocks.items()},
        'sql': dict(sql), 'violations': violations, 'new_calls': 0, 'new_lifecycles': 0, 'new_cost_usd': '0.000000'}
    write_new(output, result)
    print(json.dumps({**result, 'results': [{k: v for k, v in r.items() if k != 'stats'} for r in results]}))
    if errors: raise SystemExit(1)


if __name__ == '__main__':
    if sys.argv[1:] == ['preserve']: preserve()
    elif len(sys.argv) == 2: phase(sys.argv[1])
    else: raise SystemExit('preserve | before | after')
