"""Finite temporary-copy admission proof; no HTTP, key, outcome or real writes.

Uses the original native writer, lock, transactions, permits, source/history
checks and writer latch. Ends with an unsent claim in a disposable copy. It is
an admission/identity proof, not a transport, closure or clinical acceptance.
"""
from contextlib import ExitStack
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import time
import shutil
from types import MappingProxyType
from unittest.mock import patch

from benchmark.partner_beta import saved_assessment_continuation as b


def verify():
    started = time.monotonic()
    actual = b.p.ROOT/b.c.OWNED
    before = b.p.digest(actual)
    assert before == b.PARENT_SHA
    plan = b.build(b.c._utc())
    fixed = b.facts(); meta = fixed['metadata']
    with ExitStack() as stack:
        forbidden = [stack.enter_context(patch(name, side_effect=AssertionError('Offline admission proof only')))
            for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection.request',
                         'benchmark.local_settings.read_setting',
                         'benchmark.partner_beta.semantic_suppliers_v1._read_claimed')]
        # Retain a failed transaction copy for inspection. Earlier attempt 02
        # lost this input when TemporaryDirectory unwound; never repeat that.
        root = Path(tempfile.mkdtemp(prefix='clinreason-unsent-admission-')).resolve()
        print('Offline diagnostic copy: '+str(root), flush=True)
        files = {**meta['baseline_snapshot']['actual_ledger_file_sha256'],
                 **meta['baseline_snapshot']['evidence_sha256'], **meta['history']['sources_sha256'],
                 b.c.OWNED: before}
        for unit in fixed['parent']['tables']['units'].values():
            ref = unit['plan'].get('allowance_cutover')
            if ref: files[ref['path']] = ref['sha256']
        for path, digest in files.items():
            raw = b.c._read_file(b.p.ROOT, path)
            assert hashlib.sha256(raw).hexdigest() == digest
            target = root/path; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        (root/b.c.LOCK).touch(exist_ok=False)
        print('Offline copy prepared; reconstructing exact native catalogue.', flush=True)
        base = stack.enter_context(b.parent_catalogue())
        plans = b.c._load(base.plans_json); assert b.UID not in plans; plans[b.UID] = plan
        encoded = b.p.encoded(plans); assert len(encoded.encode()) <= 64*1024*1024
        handles = {a['supplier_handle']: b.denied for v in plans.values() for a in v['accounts'].values()}
        marks = {path: b.op._marks(root if path == '.' else root/path)
                 for path in ('.', str(Path(b.c.OWNED).parent), b.c.OWNED, b.c.LOCK)}
        record = replace(base, root=root, clock=b._REAL_CLOCK, marks_json=b.p.encoded(marks),
            plans_json=encoded, source_json=b.p.encoded(b.sources()), handles=MappingProxyType(handles))
        b.c._ISOLATED_INSTALLATIONS[record.project_id] = record
        stack.callback(b.c._ISOLATED_INSTALLATIONS.pop, record.project_id, None)
        scope = stack.enter_context(b.hooks(record, plan, base, copy_test=True))
        scope['store'] = b.op.JoinedStore(record, b.c._ISOLATED_INSTALLATIONS)
        initial = scope['store'].snapshot()
        assert initial['tables'] == fixed['parent']['tables'] and len(initial['events']) == 462
        initial_budget = b.decision(record, initial, plan, record.clock(), reserve=b.ENVELOPE)
        assert initial_budget['new_estimated_reserved_usd'] == '3.200000'
        assert initial_budget['new_remaining_usd'] == '46.800000'
        for row in b.rows(): b.no_resend(record, initial, plan, row, b.context(plan, row))
        print('Original read and all thirteen native exclusion checks passed; testing atomic admission.', flush=True)
        entry = stack.enter_context(b.production_entry(scope, consumed=True))
        # Retain the original connection class and transport binding. Every
        # supplier, socket and request entry is denied; no dispatch is invoked.
        key = (record.project_id, b.UID)
        transport = b.op._PRODUCTION_TRANSPORTS[key]
        stack.enter_context(patch.object(b.latch, 'native', sys.modules[b.__name__]))
        stack.enter_context(b.latch.bind_writer(scope))
        assert b.op._MUTEX.acquire(blocking=False)
        stack.callback(b.op._MUTEX.release)
        writer = b.op.JoinedStore(record, b.c._ISOLATED_INSTALLATIONS)
        runtime = b.op.Runtime(entry, writer, transport)
        b.op._RUNNING[b.UID] = runtime
        stack.callback(b.op._RUNNING.pop, b.UID, None)
        runtime.admit()
        phases = []
        # Original _write takes this original nonblocking interprocess lock.
        original_lock = b.c.OwnedCoordinator.locked
        from contextlib import contextmanager
        @contextmanager
        def observed_lock(store):
            assert store is writer
            with original_lock(store):
                phases.append('exclusive_lock')
                yield
        stack.enter_context(patch.object(b.c.OwnedCoordinator, 'locked', observed_lock))
        unit = writer.admit(b.UID, plan)
        print('Temporary native unit admitted with a distinct full $2.66 hold.', flush=True)
        writer.start(unit)
        print('Temporary native unit started; testing the first original unsent identity.', flush=True)
        row = b.rows()[0]
        request = writer.claim(unit, 0, b.context(plan, row), plan['accounts'][row['kind']])
        print('Temporary original-slot-1 claim made; no send transition or key lookup.', flush=True)
        snap = writer.snapshot()
        b.preserve_parent(snap)
        own = [r for r in snap['tables']['requests'].values() if r['unit'] == b.UID]
        assert len(own) == 1 and own[0]['state'] == 'reserved' and own[0]['outcome'] is None
        assert own[0]['id'] == b.facts()['selection'][0]['request_id']
        assert own[0]['payload_sha256'] == b.facts()['selection'][0]['payload_sha256']
        assert snap['tables']['units'][b.UID]['reserve'] == b.ENVELOPE
        budget = b.classify(snap, b.UID)
        assert budget['new_estimated_reserved_usd'] == '5.860000'
        assert budget['new_remaining_usd'] == '44.140000'
        # Three original write operations plus the final original read snapshot.
        assert len(phases) == 4, ('write_and_read_exclusive_sections', len(phases))
        # Verify original claim exclusion on the actual copied snapshot, without
        # writing another attempted transaction or claiming a future position.
        try: b.no_resend(record, snap, plan, row, b.context(plan, row))
        except ValueError: pass
        else: raise AssertionError('Duplicate native identity was not refused')
        assert all(f.call_count == 0 for f in forbidden)
        assert len(writer.permits) == 2 and request.unit_id == unit.unit_id == b.UID
        result = {'passed': True, 'proof_lane': 'temporary_native_admission_and_unsent_claim',
            'real_provider_calls': 0, 'real_ledger_mutations': 0, 'transport_or_closure_proven': False,
            'original_native_writer_used': True, 'original_lock_transactions_and_permits_used': True,
            'original_writer_latch_used': True, 'all_parent_rows_preserved': True,
            'observed_exclusive_sections': len(phases),
            'exact_thirteen_exclusions_checked': True, 'completed_slot_zero_excluded': True,
            'first_unsent_original_request_id_preserved': own[0]['id'],
            'duplicate_identity_refused': True, 'temporary_unit_hold_usd': '2.660000',
            'temporary_retained_usd': '5.860000', 'temporary_remaining_usd': '44.140000',
            'source_sha256': b.sources(), 'parent_sha256': before,
            'plan_sha256': b.p.sha(plan), 'real_clock_used': True,
            'elapsed_seconds': round(time.monotonic()-started, 3)}
    assert b.p.digest(actual) == before
    assert not b.op._RUNNING and not b.op._MUTEX.locked()
    shutil.rmtree(root)  # Only the successfully verified copy created above.
    return result


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
