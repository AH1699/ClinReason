"""Exact four-review installation tests; all network/real credentials denied.

Native copies exercise the maintained run/Runtime/JoinedStore transactions.
They are not provider evidence and never enroll the real project.
"""
from contextlib import contextmanager, ExitStack
from copy import deepcopy
from dataclasses import replace
import hashlib
from pathlib import Path
import tempfile
from types import MappingProxyType, SimpleNamespace
import unittest
from unittest.mock import patch

from benchmark.partner_beta import saved_finer_pair_live as live
from tests.test_semantic_quote_provider_v3 import envelope

c,op,p=live.c,live.op,live.p


class OfflineBoundary(Exception): pass


@contextmanager
def native_copy():
    protected=p.digest(p.ROOT/c.OWNED);assert protected==live.PARENT_SHA
    at=c._utc();plan=live.build(at);fixed=live.facts();meta=fixed['metadata']
    with ExitStack() as stack:
        forbidden=[stack.enter_context(patch(name,side_effect=AssertionError('Offline native-copy boundary')))
            for name in ('socket.socket','socket.create_connection','http.client.HTTPSConnection.request',
                'benchmark.local_settings.read_setting','benchmark.partner_beta.semantic_suppliers_v1._read_claimed',
                'benchmark.partner_beta.shared_operator_v1.Runtime.credential_supplier')]
        root=Path(stack.enter_context(tempfile.TemporaryDirectory(prefix='clinreason-finer-pair-'))).resolve()
        files={**meta['baseline_snapshot']['actual_ledger_file_sha256'],**meta['baseline_snapshot']['evidence_sha256'],
               **meta['history']['sources_sha256'],c.OWNED:protected}
        for unit in fixed['parent']['tables']['units'].values():
            ref=unit['plan'].get('allowance_cutover')
            if ref:files[ref['path']]=ref['sha256']
        for path,digest in files.items():
            raw=c._read_file(p.ROOT,path);assert hashlib.sha256(raw).hexdigest()==digest
            target=root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        (root/c.LOCK).touch(exist_ok=False)
        base=stack.enter_context(live.previous.installed(fixed['registration']['plan'],replay=True))['record']
        plans=c._load(base.plans_json);assert live.UID not in plans;plans[live.UID]=plan
        handles=MappingProxyType({a['supplier_handle']:live.denied for v in plans.values() for a in v['accounts'].values()})
        marks={path:op._marks(root if path=='.' else root/path) for path in ('.',str(Path(c.OWNED).parent),c.OWNED,c.LOCK)}
        record=replace(base,root=root,clock=lambda:at,marks_json=p.encoded(marks),plans_json=p.encoded(plans),
            source_json=p.encoded(live.sources()),handles=handles)
        c._ISOLATED_INSTALLATIONS[record.project_id]=record
        try:
            scope=stack.enter_context(live.hooks(record,plan,base,live=True))
            scope['store']=op.JoinedStore(record,c._ISOLATED_INSTALLATIONS)
            def copy_record(r):
                p.require(r is record and r.root==root and root.is_relative_to(Path(tempfile.gettempdir()).resolve())
                    and not root.is_relative_to(p.ROOT) and c._ISOLATED_INSTALLATIONS.get(r.project_id) is r
                    and live._scope is scope and r.source_json==p.encoded(live.sources()), 'Exact denied-supplier native copy only')
            stack.enter_context(patch.object(live,'production_record',copy_record))
            assert live.s.frozen_parent(scope['store'].snapshot())==fixed['parent']
            def resolve(_,project):
                assert project==record.project_id;copy_record(record)
                return c.OwnedCoordinator(record,c._ISOLATED_INSTALLATIONS)
            stack.enter_context(patch.object(c.ApplicationResolver,'resolve',resolve))
            for name in ('BASE','ORIGINS'):
                target=root/name.lower();target.mkdir();stack.enter_context(patch.object(op,name,target))
            entry=stack.enter_context(live.production_entry(scope))
            yield scope,entry
        finally:c._ISOLATED_INSTALLATIONS.pop(record.project_id,None)
        assert not op._RUNNING and not op._MUTEX.locked()
        assert all(m.call_count==0 for m in forbidden)
    assert p.digest(p.ROOT/c.OWNED)==protected


class SavedFinerNativeTests(unittest.TestCase):
    def execute(self,driver):
        with native_copy() as (scope,entry):
            preparation=scope['store'];before=preparation.snapshot()
            def drive(reg,iid,uid,**kwargs):
                self.assertIsNot(reg.store,preparation)
                driver(scope,reg,iid,uid,before)
                raise OfflineBoundary('Native-copy transaction test complete; no provider or archive claim')
            with patch.object(live.latch,'native',live),live.latch.bind_writer(scope),patch.object(op.controller,'execute_unit',drive):
                with self.assertRaises(OfflineBoundary):op.run(entry.record.project_id,live.UID)
            self.assertIs(scope['store'],preparation)
            self.assertEqual((op.BASE/live.UID/'exchange-events.jsonl').read_bytes(),b'')
            with self.assertRaisesRegex(ValueError,'Consumed'):
                op._execute(entry,transport=op._PRODUCTION_TRANSPORTS[(entry.record.project_id,live.UID)])

    def test_four_original_slots_use_real_entry_and_atomic_both_send_checks(self):
        phases=set()
        def drive(scope,reg,iid,uid,before):
            store=reg.store;phase='admit';original=live.epoch.guard
            def observed(*a,**kw):
                self.assertTrue(store._transaction_open);self.assertIs(scope['store'],store)
                phases.add(phase);return original(*a,**kw)
            with self.assertRaisesRegex(ValueError,'authoritative owned transaction'):
                original(scope['record'],before,scope['plan'],scope['record'].clock())
            with patch.object(live.epoch,'guard',observed):
                reg.start_unit(iid,uid)
                self.assertEqual(store.snapshot()['accounting']['allowance_epoch']['new_remaining_usd'],'10.670000')
                with self.assertRaises(ValueError):store.admit(uid,scope['plan'])
                for slot,row in enumerate(scope['plan']['manifest']['rows']):
                    ctx=live.context(scope['plan'],row);account=scope['plan']['accounts'][row['kind']]
                    phase='claim';token=store.claim(reg.unit,slot,ctx,account)
                    phase='dispatch';send=store.dispatch(token,account)
                    phase='consume_send';request=store.consume_send(send,account)
                    with self.assertRaises(ValueError):store.consume_send(send,account)
                    with self.assertRaises(ValueError):store.claim(reg.unit,slot,ctx,account)
                    fixture=live.review.q.template(ctx['item'],ctx['reviewer_id'])
                    raw=live.review.wire.encoded(envelope(ctx['provider'],ctx['model'],fixture))
                    store.record_outcome(reg.unit,request['id'],raw,200)
                    print('Saved-finer native-copy transactions %d/4; no provider calls'%(slot+1),flush=True)
                after=store.snapshot();own=[r for r in after['tables']['requests'].values() if r['unit']==uid]
                self.assertEqual(len(own),4);self.assertTrue(all(r['state']=='accepted' for r in own))
                self.assertTrue(all(r['value']['component_result']['level'] is None for r in own))
                self.assertEqual(after['tables']['units'][uid]['reserve'],720000)
                self.assertEqual(after['tables']['units']['fresh-interpretation-calibration-v1-corrected-entry']['reserve'],30870000)
                self.assertEqual(after['tables']['units']['authored-source-fidelity-v1']['reserve'],2560000)
                for table,old in before['tables'].items():self.assertEqual({k:after['tables'][table][k] for k in old},old)
        self.execute(drive)
        self.assertEqual(phases,{'admit','claim','dispatch','consume_send'})

    def test_duplicate_parent_budget_source_and_new_unknown_stop(self):
        def drive(scope,reg,iid,uid,before):
            store=reg.store;record=scope['record'];plan=scope['plan'];row=plan['manifest']['rows'][0]
            ctx=live.context(plan,row);changed=deepcopy(ctx);changed['payload']['input']+=' '
            with self.assertRaises(ValueError):live.no_resend(record,before,plan,row,changed)
            fake=deepcopy(before);next(iter(fake['tables']['requests'].values()))['payload_sha256']=p.sha(ctx['payload'])
            with self.assertRaisesRegex(ValueError,'no resend'):live.no_resend(record,fake,plan,row,ctx)
            with store.locked(),store.transaction():
                changed=deepcopy(before);changed['tables']['requests'][live.h.RID]['state']='accepted'
                with self.assertRaises(ValueError):live.epoch.guard(record,changed,plan,record.clock())
                with self.assertRaises(ValueError):live.epoch.guard(record,before,plan,record.clock(),reserve=720001)
            reg.start_unit(iid,uid);account=plan['accounts'][row['kind']]
            token=store.claim(reg.unit,0,ctx,account);send=store.dispatch(token,account);request=store.consume_send(send,account)
            store.retain_unknown(reg.unit,request['id'])
            next_row=plan['manifest']['rows'][1]
            with self.assertRaisesRegex(ValueError,'uncertainty'):
                store.claim(reg.unit,1,live.context(plan,next_row),plan['accounts'][next_row['kind']])
            self.assertEqual(store.snapshot()['tables']['units'][uid]['reserve'],720000)
        self.execute(drive)


class SavedFinerSeamTests(unittest.TestCase):
    def test_closed_report_projection_keeps_four_slots_nulls_and_original_comparison(self):
        # This is only a report projection fixture. The original archive loader
        # and its certified-view guards are reused; no authentication is claimed.
        plan=live.build(c._utc());row=plan['manifest']['rows'][0];ctx=live.context(plan,row)
        fixture=live.review.q.template(ctx['item'],ctx['reviewer_id'])
        raw=live.review.wire.encoded(envelope(ctx['provider'],ctx['model'],fixture))
        value,bill,_,_=live.evaluate(plan['manifest'],row,ctx,{'raw':raw,'http_status':200})
        folder=Path('/tmp/clinreason-finer-report-projection')
        record=SimpleNamespace(root=folder,owner=501,project_id=plan['project_id'],
            metadata_json='{}',plans_json=p.encoded({live.UID:plan}),source_json=p.encoded(live.sources()))
        registration={**vars(record),'root':str(folder),'plan':plan}
        snap={'requests':[{'slot':0,'state':'accepted','value':value,'billing':bill},
                          {'slot':1,'state':'unknown','value':None,'billing':None}],
              'dispatches':2,'owned_accounting':{'fixture_only':True}}
        reference={'run_id':live.UID,'fixture_only':True};original=p.read
        def read(path):
            if path==op.BASE/live.UID/'registration.json':return registration
            if path==folder/'closure.json':return {'terminal_reason':'halted_uncertainty_or_rejection'}
            return original(path)
        def load(ref):
            self.assertEqual(ref,reference)
            live.archive._ArchivedCoordinator(ref,registration)
            return folder,plan['manifest'],None,snap,None,None,None,None
        with patch.object(live,'_scope',{'record':record}),patch.object(p,'read',read), \
             patch.object(live.archive,'reference',return_value=reference),patch.object(live.archive,'_load',side_effect=load):
            result=live.report(live.UID)
        self.assertEqual((result['planned_requests'],result['accepted'],result['unknown'],result['not_dispatched']),(4,1,1,2))
        self.assertEqual(result['unknown_charge_requests'],1)
        for comparison in result['answer_reviewer_comparisons'].values():
            self.assertEqual(comparison['review_coverage']['planned'],2)
            self.assertEqual(comparison['review_coverage']['determinate_ordinal'],0)
        for comparison in result['within_judge_answer_comparison'].values():
            self.assertEqual(comparison['state'],'unresolved_or_missing');self.assertEqual(comparison['levels'],[None,None])
        self.assertEqual(set(result['historical_comparison_local_only']),{'A','B'})
        self.assertIsNone(result['overall_score']);self.assertIsNone(result['category_scores'])

    def test_supplier_cannot_read_key_before_claim_and_exact_scope(self):
        with patch.object(live,'_scope',None),patch('benchmark.partner_beta.semantic_suppliers_v1._read_claimed') as reader:
            for role in live.proposal.REVIEWERS:
                supplier=live.Supplier(role)
                with self.assertRaisesRegex(ValueError,'production runtime'):supplier.guard()
            reader.assert_not_called()

    def test_existing_sender_observer_keeps_exact_four_payloads_and_safe_metadata(self):
        plan=live.build(c._utc())
        for row in plan['manifest']['rows']:
            ctx=live.context(plan,row);rid='offline-fixture';account=plan['accounts'][row['kind']]
            claim={'state':'sent','account':account,'context':ctx,'slot':row['original_slot'],'id':rid,'payload_sha256':p.sha(ctx['payload'])}
            events=[];runtime=SimpleNamespace(mode='production',entry=object(),transport=SimpleNamespace(connection_type=op._ORIGINAL_HTTPS),_credential=(rid,'fixture-key'))
            reg=SimpleNamespace(plan=plan,manifest=plan['manifest'],runtime=runtime,
                store=SimpleNamespace(snapshot=lambda:{'tables':{'requests':{rid:claim}}}),pending_request=rid,
                observations={rid:{'wire':None}},event=lambda *args:events.append(args))
            from urllib.parse import urlsplit
            url=urlsplit(ctx['endpoint_descriptor']);conn=op._ORIGINAL_HTTPS(url.hostname,443,timeout=240)
            conn.observed_route=[{'host':url.hostname,'port':443,'timeout':240}]
            headers={'Content-Type':'application/json',**({'x-goog-api-key':'fixture-key'} if ctx['provider']=='google' else {'Authorization':'Bearer fixture-key'})}
            body=p.encoded(ctx['payload']).encode()
            with patch.object(op,'bound_authority'),patch.object(op._ORIGINAL_HTTPS,'request') as sender:
                with self.assertRaisesRegex(ValueError,'Exact consumed claim'):live.capture(reg,conn,'POST',url.path,body+b' ',headers)
                sender.assert_not_called();live.capture(reg,conn,'POST',url.path,body,headers)
                self.assertEqual(sender.call_args.kwargs['body'],body)
                self.assertEqual(sender.call_args.kwargs['headers'],{**headers,**ctx['headers_without_auth']})
                self.assertEqual(sender.call_count,1)
            self.assertNotIn('fixture-key',p.encoded(events));self.assertIsNone(runtime._credential);conn.close()


if __name__=='__main__':unittest.main()
