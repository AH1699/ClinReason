"""Native-copy genuine-entry tests. No live registration, credentials or HTTP.

Original run/_execute/Runtime/JoinedStore execute against copied native history.
Only the test resolver/storage path and controller's network boundary differ.
Results below are transaction fixtures, never authenticated provider evidence.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import source_fidelity_binding as b
from benchmark.partner_beta import source_fidelity_transactions as binding
from tests.test_source_fidelity import envelope, review

c, op, p = b.c, b.op, b.p


class OfflineBoundary(Exception): pass


@contextmanager
def native_copy():
    protected = p.digest(p.ROOT / c.OWNED)
    assert protected == b.PARENT_SHA
    at = c._utc(); plan = b.build(at); fixed = b.facts(); meta = fixed['metadata']
    with ExitStack() as stack:
        forbidden = [stack.enter_context(patch(name, side_effect=AssertionError('Offline test: forbidden network/credential path')))
            for name in ('socket.socket', 'socket.create_connection', 'http.client.HTTPSConnection.request',
                         'benchmark.local_settings.read_setting', 'benchmark.partner_beta.semantic_suppliers_v1._read_claimed',
                         'benchmark.partner_beta.shared_operator_v1.Runtime.credential_supplier')]
        root = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-source-fidelity-'))).resolve()
        files = {**meta['baseline_snapshot']['actual_ledger_file_sha256'], **meta['baseline_snapshot']['evidence_sha256'],
                 **meta['history']['sources_sha256'], c.OWNED: protected}
        for unit in fixed['parent']['tables']['units'].values():
            ref = unit['plan'].get('allowance_cutover')
            if ref: files[ref['path']] = ref['sha256']
        for path, digest in files.items():
            raw = c._read_file(p.ROOT, path); assert hashlib.sha256(raw).hexdigest() == digest
            target = root / path; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        (root / c.LOCK).touch(exist_ok=False)
        base = stack.enter_context(b.parent_catalogue())
        plans = c._load(base.plans_json); assert b.UID not in plans; plans[b.UID] = plan
        handles = MappingProxyType({a['supplier_handle']: b.denied for v in plans.values() for a in v['accounts'].values()})
        marks = {path: op._marks(root if path == '.' else root / path)
                 for path in ('.', str(Path(c.OWNED).parent), c.OWNED, c.LOCK)}
        record = replace(base, root=root, clock=lambda: at, marks_json=p.encoded(marks),
                         plans_json=p.encoded(plans), source_json=p.encoded(b.sources()), handles=handles)
        c._ISOLATED_INSTALLATIONS[record.project_id] = record
        try:
            scope = stack.enter_context(b.hooks(record, plan))
            scope['store'] = op.JoinedStore(record, c._ISOLATED_INSTALLATIONS)
            assert b.s.frozen_parent(scope['store'].snapshot()) == fixed['parent']
            entry = op._Entry(b.UID, record)
            transport = op._TransportAuthority(record.project_id, b.UID, p.encoded(plan['accounts']), handles, record.source_json)
            def resolve(_, project):
                assert project == record.project_id and record.root == root and not root.is_relative_to(p.ROOT)
                return c.OwnedCoordinator(record, c._ISOLATED_INSTALLATIONS)
            stack.enter_context(patch.object(c.ApplicationResolver, 'resolve', resolve))
            stack.enter_context(patch.object(op, '_PRODUCTION_OPERATORS', MappingProxyType({(record.project_id, b.UID): entry})))
            stack.enter_context(patch.object(op, '_PRODUCTION_TRANSPORTS', MappingProxyType({(record.project_id, b.UID): transport})))
            for name in ('BASE', 'ORIGINS'):
                path = root / name.lower(); path.mkdir(); stack.enter_context(patch.object(op, name, path))
            yield scope, entry, root
        finally:
            c._ISOLATED_INSTALLATIONS.pop(record.project_id, None)
        assert not op._RUNNING and not op._MUTEX.locked()
        assert all(m.call_count == 0 for m in forbidden)
    assert p.digest(p.ROOT / c.OWNED) == protected


class NativeSourceFidelityTests(unittest.TestCase):
    def execute(self, driver):
        with native_copy() as (scope, entry, root):
            preparation = scope['store']; prior = preparation.snapshot()
            def drive(reg, iid, uid, **kwargs):
                self.assertIsNot(reg.store, preparation)
                self.assertIs(type(reg.store), op.JoinedStore)
                driver(scope, reg, iid, uid, prior)
                raise OfflineBoundary('Transaction fixture complete; no provider evidence or authenticated closeout')
            with binding.bind_writer(scope), patch.object(op.controller, 'execute_unit', drive):
                with self.assertRaises(OfflineBoundary): op.run(entry.record.project_id, b.UID)
            self.assertIs(scope['store'], preparation)
            self.assertEqual((op.BASE / b.UID / 'exchange-events.jsonl').read_bytes(), b'')
            with self.assertRaisesRegex(ValueError, 'Consumed'):
                op._execute(entry, transport=op._PRODUCTION_TRANSPORTS[(entry.record.project_id, b.UID)])

    def test_exact_sixteen_original_slots_through_real_entry_and_all_transactions(self):
        phases = set()
        def drive(scope, reg, iid, uid, before):
            store = reg.store; record = scope['record']; plan = scope['plan']; phase = 'admit'
            with self.assertRaisesRegex(ValueError, 'Offline native-copy'):
                b.copy_only(replace(record, root=p.ROOT))
            original_guard = b.epoch.guard
            def observed(*args, **kwargs):
                self.assertTrue(store._transaction_open); self.assertIs(scope['store'], store)
                phases.add(phase); return original_guard(*args, **kwargs)
            with self.assertRaisesRegex(ValueError, 'authoritative owned transaction'):
                original_guard(record, before, plan, record.clock())
            with self.assertRaisesRegex(ValueError, 'identity changed'):
                with scope['store'].transaction(): pass
            with patch.object(b.epoch, 'guard', observed):
                reg.start_unit(iid, uid); unit = reg.unit
                self.assertEqual(store.snapshot()['accounting']['allowance_epoch']['new_remaining_usd'], '11.390000')
                with self.assertRaises(ValueError): store.admit(uid, plan)
                for slot, row in enumerate(plan['manifest']['rows']):
                    ctx = b.codec.context(plan, row); account = plan['accounts'][row['kind']]
                    phase = 'claim'; token = store.claim(unit, slot, ctx, account)
                    phase = 'dispatch'; send = store.dispatch(token, account)
                    phase = 'consume_send'; request = store.consume_send(send, account)
                    if slot in (0, 2):
                        with self.assertRaises(ValueError): store.consume_send(send, account)
                        with self.assertRaises(ValueError): store.claim(unit, slot, ctx, account)
                    status = 'supported' if row['item']['condition'] == 'A' else 'contradicted'
                    text = b.codec.wire.encoded(review(ctx, status)).decode()
                    store.record_outcome(unit, request['id'], envelope(row, text), 200)
                    if slot == 0 or (slot + 1) % 4 == 0:
                        print('Offline transaction fixtures accepted: %d/16; no provider calls' % (slot + 1), flush=True)
                after = store.snapshot()
                own = [r for r in after['tables']['requests'].values() if r['unit'] == uid]
                self.assertEqual(len(own), 16); self.assertTrue(all(r['state'] == 'accepted' for r in own))
                self.assertEqual(len({r['payload_sha256'] for r in own}), 8)
                self.assertEqual(b.codec.analyze(own)['determinate'], 16)
                self.assertEqual(after['tables']['units'][uid]['reserve'], 2560000)
                self.assertEqual(after['tables']['units'][b.PARENT_UID]['reserve'], 30870000)
                self.assertEqual(after['tables']['requests'][b.h.RID]['state'], 'unknown')
                for table, old in before['tables'].items():
                    self.assertEqual({k: after['tables'][table][k] for k in old}, old)
        self.execute(drive)
        self.assertEqual(phases, {'admit', 'claim', 'dispatch', 'consume_send'})

    def test_mutations_old_identities_and_new_unknown_block_further_work(self):
        def drive(scope, reg, iid, uid, before):
            store = reg.store; record = scope['record']; plan = scope['plan']
            with self.assertRaisesRegex(ValueError, 'Offline native-copy'):
                b.copy_only(replace(record, root=p.ROOT))
            for field in ('run_id',):
                altered = deepcopy(plan); altered[field] += '-new-name'
                with self.assertRaises(ValueError): b.ensure(altered)
            altered = deepcopy(plan); altered['manifest']['operator_config']['unit_cap_usd'] = '3.000000'
            with self.assertRaises(ValueError): b.ensure(altered)
            row = plan['manifest']['rows'][0]; ctx = b.codec.context(plan, row)
            changed = deepcopy(ctx); changed['payload']['input'] += ' '
            with self.assertRaisesRegex(ValueError, 'Changed authored context'):
                b.no_resend(record, before, plan, row, changed)
            fake = deepcopy(before); old = next(iter(fake['tables']['requests'].values()))
            old['payload_sha256'] = p.sha(ctx['payload'])
            with self.assertRaisesRegex(ValueError, 'Duplicate payload'):
                b.no_resend(record, fake, plan, row, ctx)
            with store.locked(), store.transaction():
                changed = deepcopy(before); changed['tables']['requests'][b.h.RID]['state'] = 'accepted'
                with self.assertRaises(ValueError): b.epoch.guard(record, changed, plan, record.clock())
                with self.assertRaises(ValueError): b.epoch.guard(record, before, plan, record.clock(), reserve=14000000)
            reg.start_unit(iid, uid)
            account = plan['accounts'][row['kind']]
            token = store.claim(reg.unit, 0, ctx, account)
            send = store.dispatch(token, account); request = store.consume_send(send, account)
            store.retain_unknown(reg.unit, request['id'])
            next_row = plan['manifest']['rows'][1]
            with self.assertRaisesRegex(ValueError, 'uncertainty'):
                store.claim(reg.unit, 1, b.codec.context(plan, next_row), account)
            after = store.snapshot()
            self.assertEqual(after['tables']['requests'][request['id']]['exposure'], 171885)
            self.assertEqual(after['tables']['units'][b.PARENT_UID]['reserve'], 30870000)
        self.execute(drive)


if __name__ == '__main__': unittest.main()
