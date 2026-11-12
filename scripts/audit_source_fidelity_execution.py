"""One finite offline diagnosis; no live entry, runtime repair or optimization.

Three serial fresh-process samples of the SAME closed reader. Timing categories
are mutually exclusive; no provider, key, supplier or writable coordinator is
available. The output is an audit record, not another benchmark result.
"""
from collections import Counter, defaultdict
from contextlib import ExitStack, contextmanager
from functools import wraps
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

from benchmark.partner_beta import source_fidelity_closed as reader

ROOT = reader.live.p.ROOT
SELF = 'scripts/audit_source_fidelity_execution.py'
OUTPUT = 'data/audit/source_fidelity_execution_diagnosis_v1.json'
CLOSEOUT = 'data/audit/source_fidelity_closeout_v1.json'
LEDGER = 'work/partner-beta-project-ledger-v3/aggregate.sqlite'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Clock:
    def __init__(self, now=time.perf_counter):
        self.now = now
        self.start = self.last = now()
        self.stack = ['other']
        self.seconds = defaultdict(float)
        self.calls = Counter()

    def charge(self):
        at = self.now()
        self.seconds[self.stack[-1]] += at - self.last
        self.last = at

    @contextmanager
    def phase(self, name):
        self.charge(); self.stack.append(name); self.calls[name] += 1
        try:
            yield
        finally:
            self.charge(); self.stack.pop()

    def finish(self):
        assert self.stack == ['other']
        self.charge()
        elapsed = self.last - self.start
        assert abs(sum(self.seconds.values()) - elapsed) < 0.000001
        return elapsed, dict(self.seconds), dict(self.calls)


def timed(clock, name, fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        with clock.phase(name):
            return fn(*args, **kwargs)
    return wrapped


def clock_check():
    # Nested costs partition the wall interval instead of being added twice.
    tick = [0.0]; clock = Clock(lambda: tick[0]); tick[0] = 1
    with clock.phase('archive_other'):
        tick[0] = 3
        with clock.phase('inventory'): tick[0] = 6
        tick[0] = 7
    tick[0] = 10
    assert clock.finish() == (10.0, {'other': 4.0, 'archive_other': 3.0, 'inventory': 3.0},
                              {'archive_other': 1, 'inventory': 1})


def sample():
    expected = json.loads((ROOT / CLOSEOUT).read_text())['result']['report']
    before = digest(ROOT / LEDGER)
    owned = reader.live.c
    counts = Counter()
    walk = owned.os.walk
    clock = Clock()

    def counted_walk(*args, **kwargs):
        for row in walk(*args, **kwargs):
            if 'inventory' in clock.stack:
                counts['directories_visited'] += 1
                counts['file_entries_seen'] += len(row[2])
            yield row

    with ExitStack() as stack:
        stack.enter_context(patch.object(owned.os, 'walk', counted_walk))
        for obj, name, category in ((owned, '_inventory', 'inventory'),
                (json.JSONDecoder, 'decode', 'json_decode'),
                (reader.live.archive._ArchivedCoordinator, '_read', 'archive_other')):
            stack.enter_context(patch.object(obj, name, timed(clock, category, getattr(obj, name))))
        stack.enter_context(patch.object(reader.live.Supplier, '__call__', side_effect=reader.denied))
        # The maintained reader additionally denies network, keys, writer
        # construction, writes and activation before its archive checks.
        value = reader.replay()
    elapsed, seconds, calls = clock.finish()
    assert value['report'] == expected and digest(ROOT / LEDGER) == before
    assert calls['inventory'] == 2 and calls['archive_other'] == 1
    return {'wall_seconds': elapsed, 'exclusive_seconds': seconds,
            'timed_calls': calls, 'inventory_counts_across_both_passes': dict(counts),
            'report_sha256': hashlib.sha256(json.dumps(value['report'], sort_keys=True).encode()).hexdigest(),
            'ledger_sha256': before, 'paid_calls': 0, 'report_unchanged': True}


def stop_information_check():
    """Different inert errors through the unchanged handler; not a run replay."""
    controller = reader.live.op.controller
    results = []
    for failure in (ValueError('inert private-looking payload'), KeyError('different inert payload')):
        saved = []
        def fail(): raise failure
        registry = SimpleNamespace(runtime=SimpleNamespace(mode='production'),
            get_manifest=lambda _: {'rows': []}, start_unit=lambda *args: None,
            next_slot=lambda _: fail(), close_unit=lambda uid, reason: saved.append(reason))
        with patch.object(controller, 'HTTPAttempt', side_effect=reader.denied) as transport:
            reason = controller.execute_unit(registry, 'inert', 'inert')
        transport.assert_not_called()
        assert saved == [reason] == ['guard_or_transport_stop']
        results.append({'fabricated_exception_type': type(failure).__name__, 'recorded_reason': reason})
    return {'fixture_only': True, 'results': results, 'messages_not_recorded': True,
            'original_exception_recovered': False}


def main():
    clock_check()
    target = ROOT / OUTPUT
    assert not target.exists(), 'One-time audit output already exists; do not overwrite'
    old = json.loads((ROOT / CLOSEOUT).read_text())
    pins = dict(json.loads((ROOT / 'data/audit/source_fidelity_production_ready_v1.json').read_text())['source_sha256'])
    pins.update(old['preservation']['artifact_sha256']); pins.update(old['preservation']['origin_sha256'])
    pins.update({LEDGER: old['result']['ledger_sha256_before_after'], CLOSEOUT: digest(ROOT / CLOSEOUT),
                 reader.SELF: old['validation']['source_fidelity_reader_sha256']})
    assert all(digest(ROOT / name) == wanted for name, wanted in pins.items())
    samples = []
    for index in range(3):
        child = subprocess.run([sys.executable, '-B', '-m', 'scripts.audit_source_fidelity_execution', '--sample'],
                               cwd=ROOT, check=True, capture_output=True, text=True, timeout=120)
        value = json.loads(child.stdout); samples.append(value)
        print(json.dumps({'sample_completed': index + 1, **value}), flush=True)
    assert len({v['report_sha256'] for v in samples}) == len({v['ledger_sha256'] for v in samples}) == 1
    stop = stop_information_check()
    assert all(digest(ROOT / name) == wanted for name, wanted in pins.items())
    result = {'version': 'source-fidelity-execution-diagnosis-v1', 'script_sha256': digest(ROOT / SELF),
        'runtime': sys.version.split()[0], 'method': 'Three serial fresh Python processes, identical read-only archive replay, exclusive wall-time categories; no cProfile.',
        'samples': samples, 'median_wall_seconds': statistics.median(v['wall_seconds'] for v in samples),
        'median_exclusive_seconds': {k: statistics.median(v['exclusive_seconds'].get(k, 0) for v in samples)
                                     for k in ('inventory', 'json_decode', 'archive_other', 'other')},
        'stop_information_check': stop, 'preserved_sha256': pins,
        'limits': ['Reader timings are not live request timings or a speedup comparison.',
                   'Fresh interpreter does not imply cold OS filesystem caches.',
                   'Exclusive sample buckets sum to each sample total; medians need not add exactly.',
                   'The original guard exception was not retained and cannot be reconstructed from the generic reason.',
                   'No checks were removed, cached, narrowed or weakened; no runtime optimization adopted.'],
        'smallest_prospective_diagnostic': {'installed': False,
            'fields': ['original_slot_integer_or_null', 'fixed_phase_enum', 'fixed_stop_code_enum',
                       'builtin_exception_type_enum', 'monotonic_stage_duration_ms'],
            'rules': ['Assign explicit fixed stop codes at maintained guard sites; unknown sites stay unclassified.',
                      'Record the structured code before normal closure; preserve sealed code and failures.',
                      'Never record exception messages, stack locals, credentials, headers, raw prompts or responses.',
                      'Measure non-overlapping verification/claim/send/outcome/closure phases; do not change decisions.']},
        'paid_calls': 0, 'real_reservations': 0, 'holds_released': False,
        'retained_exposure_usd': '38.610000', 'remaining_usd': '11.390000',
        'scientific_results_or_scores_changed': False}
    with target.open('x') as stream: json.dump(result, stream, ensure_ascii=False, indent=2); stream.write('\n')
    print(json.dumps({'output': OUTPUT, 'median_wall_seconds': result['median_wall_seconds'],
                      'median_exclusive_seconds': result['median_exclusive_seconds'], 'preservation_verified': True}))


if __name__ == '__main__':
    if sys.argv[1:] == ['--sample']: print(json.dumps(sample()))
    else:
        assert not sys.argv[1:]
        main()
