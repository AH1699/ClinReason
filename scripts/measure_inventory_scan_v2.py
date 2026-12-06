"""Read-only comparison of two full-inventory passes; no guard replacement."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import signal
import sys
import time
from unittest.mock import patch

from scripts.profile_semantic_readonly_v1 import ROOT, CLOSEOUT, CLOSEOUT_SHA, digest

OUTPUT = 'data/audit/inventory_scan_v2_measurement.json'


def main():
    target = ROOT/OUTPUT
    if target.exists(): raise ValueError('Do not overwrite or implicitly repeat measurement')
    if digest(ROOT/CLOSEOUT) != CLOSEOUT_SHA: raise ValueError('Sealed closeout changed')
    profile = json.loads((ROOT/'data/audit/semantic_readonly_profile_v1.json').read_text())
    closeout = json.loads((ROOT/CLOSEOUT).read_text())
    pins = {**profile['preserved_sha256'], **closeout['archive']['source_sha256']}
    for name, sha in pins.items():
        if digest(ROOT/name) != sha: raise ValueError('Preserved file changed: '+name)
    from benchmark.partner_beta import inventory_scan_prototype_v2 as scan
    active = [False]; violations = []

    def audit(event, args):
        if not active[0]: return
        if event == 'open':
            path, mode, flags = str(args[0]), args[1] or '', args[2]
            if '.env' in path or '/.codex/' in path or '/.aws/' in path:
                violations.append('restricted_read'); raise AssertionError('Restricted read')
            if any(c in mode for c in 'wax+') or isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
                violations.append('write'); raise AssertionError('Read-only inventory phase')
        if event in ('socket.connect', 'socket.bind', 'subprocess.Popen', 'os.system', 'os.mkdir', 'os.remove', 'os.rename'):
            violations.append(event); raise AssertionError('Read-only inventory side effect')

    sys.addaudithook(audit)
    results = []; errors = []; denied = {}
    old_alarm = signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('120-second inventory-only bound')))
    try:
        with ExitStack() as stack:
            for name in ('socket.socket', 'socket.create_connection', 'sqlite3.connect',
                         'benchmark.local_settings.read_setting',
                         'benchmark.partner_beta.owned_coordinator_v1.OwnedCoordinator._write'):
                denied[name] = stack.enter_context(patch(name, side_effect=AssertionError('Inventory only: '+name)))
            active[0] = True; signal.alarm(120)
            for label, fn in (('original', scan.original._inventory), ('prototype_not_adopted', scan.inventory)):
                for number in (1, 2):
                    start = time.perf_counter(); paths = fn(ROOT); seconds = time.perf_counter()-start
                    results.append({'scanner': label, 'pass': number, 'seconds': seconds, 'inventory': paths})
            if not all(row['inventory'] == results[0]['inventory'] for row in results):
                raise ValueError('Inventory mismatch or concurrent membership change')
    except BaseException as error:
        errors.append({'type': type(error).__name__, 'message': str(error)})
    finally:
        active[0] = False; signal.alarm(0); signal.signal(signal.SIGALRM, old_alarm)
    for name, sha in pins.items():
        if digest(ROOT/name) != sha: raise ValueError('Measured operation changed: '+name)
    value = {'version': 'inventory-scan-v2-readonly-measurement', 'passed': not errors,
             'results': results, 'errors': errors, 'violations': violations,
             'denied_calls': {name: m.call_count for name, m in denied.items()},
             'preserved_sha256': pins, 'script_sha256': digest(Path(__file__)),
             'prototype_sha256': digest(Path(scan.__file__)), 'baseline_guard_changed': False,
             'new_lifecycles': 0, 'provider_calls': 0, 'ledger_mutations': 0,
             'limitation': 'Single ordered local comparison with warm-cache/order effects; not an integrated-runner speedup claim. Both full scans and all subsequent checks remain required.'}
    with target.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, sort_keys=True, indent=2); stream.write('\n')
    print(json.dumps({k: v for k, v in value.items() if k != 'preserved_sha256'}, indent=2))
    if errors or violations or any(m.call_count for m in denied.values()): raise SystemExit(1)


if __name__ == '__main__': main()
