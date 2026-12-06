"""Sequential disposable admissions after the verified Unit13 recovery.

The V9 execution/transport/duplicate code is unchanged and already sealed.
Exercise each amended budget admission, rollback, full retained hold, closure,
replay, and preservation with one software response per original unit.
"""
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from . import native as n, report


def worker(root):
    root = Path(root); book = root/'book.sqlite'
    prices = n.read(n.design.PRICE); now = [prices['observed_at'] + 200]
    mono = [10.]; sent = []
    before = n.book_snapshot(book)
    now[0] = max(now[0], max(json.loads(u['spec'])['deadline'] for u in before['tables']['units']) + 1)
    assert now[0] + n.WINDOW <= prices['expires_at']
    expected_before = {14:246890000, 15:261740000}[n.design.INDEX]
    assert sum(u['held'] for u in before['tables']['units']) == expected_before
    m = n.assemble(n.FIXED_PLAN, prices, before, now[0], {}, test_only=True)
    store = n.Store(book, m, clock=lambda: now[0])
    for delta in (-7480000, 1):
        bad = deepcopy(m); bad['prior']['tables']['units'][0]['held'] += delta
        bad['spec']['runtime_contract_sha256'] = n.contract(bad)
        bad.pop('manifest_sha256'); bad['manifest_sha256'] = n.sha(bad)
        other = n.Store(book, bad, clock=lambda: now[0])
        digest = n.old.binding.digest(book)
        try:
            with other.lease(): other.admit(bad['spec'], bad['requests'])
        except ValueError: pass
        else: raise AssertionError('Altered retained budget was admitted')
        assert n.old.binding.digest(book) == digest
    def fail(): raise RuntimeError('Disposable rollback fixture')
    digest = n.old.binding.digest(book)
    try:
        with store.lease(): store.admit(m['spec'], m['requests'], before_commit=fail)
    except RuntimeError: pass
    else: raise AssertionError('Rollback did not raise')
    assert n.old.binding.digest(book) == digest
    with store.lease():
        try:
            with n.Store(book, m, clock=lambda: now[0]).lease(): pass
        except BlockingIOError: pass
        else: raise AssertionError('Shared lease admitted a second writer')
    def send(request):
        sent.append(request); now[0] += .01; mono[0] += .01
        return 200, n.bridge.encoded(n.collection.software_envelope(request)), True
    def hook(value):
        if value['phase'] == 'settled':
            now[0] += n.WINDOW; mono[0] += n.WINDOW
    directory = root/f'unit-{n.design.INDEX}'
    with patch('socket.socket', side_effect=AssertionError('Offline fixture only')), store.lease():
        n.execute(store, send, directory, hook=hook, monotonic=lambda: mono[0])
    closed = n.replay(directory, book)
    assert len(sent) == 1 and closed['request_outcomes'] == {'accepted':1, 'not_dispatched':83}
    assert closed['fresh_retained_micro'] == expected_before + 14850000
    assert closed['fresh_available_micro'] == 300000000 - expected_before - 14850000
    assert closed['unit_retained_micro'] == 14850000 and closed['prior_rows_and_audit_prefix_equal']
    assert report.build(closed)['counts'] == {'missing':56}
    digest = n.old.binding.digest(book)
    try:
        with store.lease(): store.admit(m['spec'], m['requests'])
    except ValueError: pass
    else: raise AssertionError('Consumed original unit was readmitted')
    assert n.old.binding.digest(book) == digest
    print(json.dumps({'unit':n.design.INDEX, 'software_calls':1, 'held':closed['fresh_retained_micro'],
        'available':closed['fresh_available_micro'], 'rollback_and_budget_guards':True,
        'prior_rows_unknowns_holds_preserved':True, 'replay_equal':True}), flush=True)


class BudgetBoundaryTests(unittest.TestCase):
    def test_sequential14_15_atomic_budget_closure_and_preservation(self):
        fixture = n.read(n.ROOT/'work/large-batch1-runtime-v10/BOUNDARY_FIXTURE.json')
        seed = Path(fixture['book'])
        self.assertFalse(seed.resolve().is_relative_to(n.ROOT))
        self.assertEqual(n.old.binding.digest(seed), fixture['book_sha256'])
        with tempfile.TemporaryDirectory(prefix='clinreason-v10-boundary-') as tmp:
            shutil.copyfile(seed, Path(tmp)/'book.sqlite')
            for unit in (14,15):
                result = subprocess.run([sys.executable, '-m', __package__+'.test_budget_boundary', '--worker', tmp],
                    cwd=n.ROOT, env={**os.environ, 'CLINREASON_BATCH1_UNIT':str(unit)}, capture_output=True, text=True)
                print(result.stdout, flush=True)
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--worker': worker(sys.argv[2])
    else: unittest.main()
