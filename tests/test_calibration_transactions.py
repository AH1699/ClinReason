"""Explicit offline regression of the genuine shared operator construction.

Full native parent is copied, never renamed/rebased. A test-scoped resolver
redirects only storage to that copy. The original run/_execute/Runtime/JoinedStore
constructors execute; no provider, account or supplier callback is invoked.
"""
from contextlib import contextmanager,ExitStack,nullcontext
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import hashlib
import json
from pathlib import Path
import tempfile
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import calibration_transactions as fix

n=fix.native;op=n.op;c=n.c
PLAN_PATH=op.BASE/n.UID/'registration.json'


class OfflineTestBoundary(Exception):pass


@contextmanager
def operator_copy():
    # Use the actual failed packet and historical clock for a repeatable offline
    # mechanics test, not current price eligibility or a replacement run identity.
    plan=n.p.read(PLAN_PATH)['plan'];n.ensure(plan)
    at=op.policy.timestamp(plan['manifest']['created_at'])+timedelta(seconds=30)
    fixed=n.facts();meta=fixed['metadata'];parent=fixed['parent']
    stop=n.p.read(n.p.ROOT/'data/audit/fresh_calibration_activation_stop.json')
    protected={**stop['activation_artifact_sha256'],c.OWNED:n.PARENT_SHA,**plan['sources_sha256']}
    for path,sha in protected.items():assert n.p.digest(n.p.ROOT/path)==sha,path
    with ExitStack() as stack:
        forbidden=[stack.enter_context(patch(name,side_effect=AssertionError('Offline regression forbids provider/key/supplier access')))
            for name in ('socket.socket','socket.create_connection','http.client.HTTPSConnection.request',
                         'benchmark.local_settings.read_setting','benchmark.partner_beta.semantic_suppliers_v1._read_claimed',
                         'benchmark.partner_beta.shared_operator_v1.Runtime.credential_supplier')]
        root=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-writer-binding-'))).resolve()
        copies={**meta['baseline_snapshot']['actual_ledger_file_sha256'],**meta['baseline_snapshot']['evidence_sha256'],
                **meta['history']['sources_sha256'],c.OWNED:n.PARENT_SHA}
        for unit in parent['tables']['units'].values():
            ref=unit['plan'].get('allowance_cutover')
            if ref:copies[ref['path']]=ref['sha256']
        for path,sha in copies.items():
            raw=c._read_file(n.p.ROOT,path);assert hashlib.sha256(raw).hexdigest()==sha
            dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        (root/c.LOCK).touch(exist_ok=False)
        old_plan=parent['tables']['units'][n.previous.UID]['plan']
        base=stack.enter_context(n.previous.installed(old_plan,closed_replay=True))
        plans=c._load(base['record'].plans_json);plans[n.UID]=plan
        denied=lambda *a,**k:(_ for _ in ()).throw(AssertionError('No opaque supplier invocation'))
        handles=MappingProxyType({a['supplier_handle']:denied for v in plans.values() for a in v['accounts'].values()})
        marks={rel:op._marks(root if rel=='.' else root/rel) for rel in ('.',str(Path(c.OWNED).parent),c.OWNED,c.LOCK)}
        record=replace(base['record'],root=root,clock=lambda:at,marks_json=n.p.encoded(marks),
                       plans_json=n.p.encoded(plans),source_json=n.p.encoded(n.sources()),handles=handles)
        c._ISOLATED_INSTALLATIONS[record.project_id]=record
        try:
            with n.hooks(record,plan) as scope:
                scope['store']=op.JoinedStore(record,c._ISOLATED_INSTALLATIONS)
                entry=op._Entry(n.UID,record)
                transport=op._TransportAuthority(record.project_id,n.UID,n.p.encoded(plan['accounts']),handles,record.source_json)
                # Do not relabel real history as synthetic or reset the ledger.
                # This exact resolver seam is test-only; no native registration
                # is called. Both public run() and _execute() use it and still
                # construct their own original coordinator/writer instances.
                def resolve(_,project):
                    assert project==record.project_id and record.root==root and root.is_relative_to(Path(tempfile.gettempdir()).resolve())
                    assert not root.is_relative_to(n.p.ROOT)
                    return c.OwnedCoordinator(record,c._ISOLATED_INSTALLATIONS)
                with ExitStack() as local:
                    local.enter_context(patch.object(c.ApplicationResolver,'resolve',resolve))
                    local.enter_context(patch.object(op,'_PRODUCTION_OPERATORS',MappingProxyType({(record.project_id,n.UID):entry})))
                    local.enter_context(patch.object(op,'_PRODUCTION_TRANSPORTS',MappingProxyType({(record.project_id,n.UID):transport})))
                    for name in ('BASE','ORIGINS'):
                        path=root/name.lower();path.mkdir();local.enter_context(patch.object(op,name,path))
                    yield scope,entry,root
        finally:c._ISOLATED_INSTALLATIONS.pop(record.project_id,None)
        assert not op._RUNNING and not op._MUTEX.locked()
        assert all(m.call_count==0 for m in forbidden),'Forbidden provider/supplier/key entry reached'
    for path,sha in protected.items():assert n.p.digest(n.p.ROOT/path)==sha,path


class WriterBindingTests(unittest.TestCase):
    def test_original_real_entry_reproduces_pre_admission_failure_on_copy(self):
        original=op.controller.execute_unit
        with operator_copy() as (scope,entry,root):
            preparation=scope['store'];before=n.p.digest(preparation.path);seen=[]
            def observe(reg,*a,**kw):
                seen.append(reg.store)
                self.assertIsNot(reg.store,preparation)
                self.assertIs(type(reg.store),op.JoinedStore)
                return original(reg,*a,**kw)
            with patch.object(op.controller,'execute_unit',observe),self.assertRaisesRegex(ValueError,'existing owned transaction'):
                op.run(entry.record.project_id,n.UID)
            self.assertEqual(len(seen),1);self.assertEqual(n.p.digest(preparation.path),before)
            self.assertEqual((op.BASE/n.UID/'exchange-events.jsonl').read_bytes(),b'')
            self.assertTrue((op.BASE/n.UID/'interrupted.json').is_file())

    def test_corrected_real_entry_uses_own_transaction_and_preserves_all_guards(self):
        with operator_copy() as (scope,entry,root):
            preparation=scope['store'];before=preparation.snapshot();phases=set();checks=[]
            def drive(reg,iid,uid,**kwargs):
                writer=reg.store;runtime=reg.runtime;record=scope['record'];plan=scope['plan'];at=record.clock()
                self.assertIsNot(writer,preparation);self.assertIs(scope['store'],preparation)
                with self.assertRaisesRegex(ValueError,'authoritative owned transaction'):
                    n.epoch.guard(record,before,plan,at)
                with self.assertRaisesRegex(ValueError,'identity changed'):
                    with preparation.transaction():pass
                # Even matching file paths/record are insufficient: the runtime
                # must keep the exact writer object captured at construction.
                runtime.store=preparation
                try:
                    with self.assertRaisesRegex(ValueError,'identity changed'):
                        with writer.transaction():pass
                finally:runtime.store=writer
                saved_path=writer.path;writer.path=root/'foreign.sqlite'
                try:
                    with self.assertRaisesRegex(ValueError,'identity changed'):
                        with writer.transaction():pass
                finally:writer.path=saved_path
                checks.extend(['outside_transaction','other_store','changed_runtime_store','changed_path'])
                real_guard=n.epoch.guard;phase='admit'
                def observed_guard(*a,**kw):
                    self.assertTrue(writer._transaction_open);self.assertIs(scope['store'],writer)
                    result=real_guard(*a,**kw);phases.add(phase);return result
                with patch.object(n.epoch,'guard',observed_guard):
                    reg.start_unit(iid,uid);unit=reg.unit
                    with self.assertRaises(ValueError):writer.admit(uid,plan)
                    snap=writer.snapshot()
                    self.assertEqual(snap['accounting']['allowance_epoch']['new_remaining_usd'],'13.950000')
                    # Existing budget/parent predicates run inside the actual
                    # writer transaction; only detached negative inputs vary.
                    with writer.locked(),writer.transaction():
                        with self.assertRaisesRegex(ValueError,'Budget|uncertainty'):
                            real_guard(record,snap,plan,at,reserve=n.ENVELOPE)
                        changed=deepcopy(snap);changed['tables']['requests'][n.h.RID]['state']='accepted'
                        with self.assertRaises(ValueError):real_guard(record,changed,plan,at)
                    checks.extend(['duplicate_admission','budget_headroom','old_parent'])
                    row=plan['manifest']['rows'][0];account=plan['accounts'][row['kind']]
                    ctx=n.context(plan,row,{})
                    phase='claim';token=writer.claim(unit,0,ctx,account)
                    phase='dispatch';send=writer.dispatch(token,account)
                    phase='consume_send';claim=writer.consume_send(send,account)
                    with self.assertRaises(ValueError):writer.consume_send(send,account)
                    with self.assertRaises(ValueError):writer.claim(unit,0,ctx,account)
                    with self.assertRaisesRegex(ValueError,'no resend'):
                        n.s.no_resend(record,writer.snapshot(),plan,row,ctx)
                    checks.extend(['duplicate_consume','duplicate_claim','no_resend'])
                    writer.retain_unknown(unit,claim['id'])
                    with self.assertRaisesRegex(ValueError,'uncertain|uncertainty'):
                        writer.claim(unit,1,{},plan['accounts']['review_google'])
                    after=writer.snapshot();checks.append('new_unknown')
                for name,old in before['tables'].items():self.assertEqual({k:after['tables'][name][k] for k in old},old)
                self.assertEqual(after['tables']['units'][n.h.UID]['reserve'],230000)
                self.assertEqual(after['tables']['requests'][n.h.RID]['state'],'unknown')
                self.assertEqual(after['tables']['requests'][claim['id']]['exposure'],232056)
                self.assertEqual(after['tables']['units'][uid]['reserve'],n.ENVELOPE)
                self.assertIs(scope['store'],preparation)
                with self.assertRaisesRegex(ValueError,'authoritative owned transaction'):
                    n.epoch.guard(record,after,plan,at)
                # No fabricated provider exchange or authenticated closeout.
                raise OfflineTestBoundary('transaction-only regression complete')
            with fix.bind_writer(scope),patch.object(op.controller,'execute_unit',drive):
                with self.assertRaises(OfflineTestBoundary):op.run(entry.record.project_id,n.UID)
            self.assertEqual(phases,{'admit','claim','dispatch','consume_send'})
            self.assertEqual(len(checks),11)
            self.assertEqual((op.BASE/n.UID/'exchange-events.jsonl').read_bytes(),b'')
            self.assertIs(scope['store'],preparation)
            with self.assertRaisesRegex(ValueError,'Consumed'):
                op._execute(entry,transport=op._PRODUCTION_TRANSPORTS[(entry.record.project_id,n.UID)])


if __name__=='__main__':unittest.main()
