"""Four targeted checks; reuse mechanical fixtures, never the sealed suite."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import json
from pathlib import Path
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tests.test_account_bound_experiment_v1 import Environment, packet, judgment
from benchmark.partner_beta import shared_operator_v1 as op
from benchmark.partner_beta import shared_archive_v1 as archive

c=op.owned; ROOT=op.p.ROOT; RESULTS={}


def response(provider,model,mode):
    text=op.p.encoded(judgment(packet()))
    raw={'model':model,'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
         'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}} if provider=='google' else {
         'model':model,'choices':[{'finish_reason':'stop','message':{'content':text}}],
         'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
    if mode=='fees':raw['fees_uncertain']=True
    if mode=='overflow':
        raw['usage']['total_input_tokens' if provider=='google' else 'prompt_tokens']=10000000
        raw['usage']['total_tokens']=10000050
    return op.p.encoded(raw).encode()


class FinancialStopTests(unittest.TestCase):
    def setUp(self):self.environments=[];self.evidence={}
    def env(self,name,provider='google',mode=None):
        e=Environment('financial-stop-'+name,provider=provider);self.environments.append(e)
        if mode:
            parent=e.transport.connection_type;model=e.plan['accounts']['judge_first']['model']
            class Connection(parent):
                def getresponse(self):return op.http.MockResponse(response(provider,model,mode),200,None)
            e.transport=replace(e.transport,connection_type=Connection)
            op._ISOLATED_BOUND_TRANSPORTS[(e.project,e.uid)]=e.transport
        return e
    def tearDown(self):
        RESULTS[self._testMethodName]={'roots':[str(e.root) for e in self.environments],
            'inert_http_calls':sum(e.http_calls for e in self.environments),
            'inert_supplier_calls':sum(e.supplier_calls for e in self.environments),'evidence':deepcopy(self.evidence)}
        for e in self.environments:e.close()
    def assert_hold(self,e,report):
        self.assertEqual((e.http_calls,e.supplier_calls),(1,1))
        self.assertEqual(report['request_states'],{'accepted':1})
        self.assertEqual(report['slots'][0]['judgment'],judgment(packet()))
        self.assertEqual(report['missing_slots'],3);self.assertIsNone(report['overall_score'])
        self.assertEqual(report['terminal_reason'],'halted_uncertainty_or_rejection')
        store=c._resolve(c._ISOLATED_INSTALLATIONS,e.project);snap=store.snapshot()
        row=next(iter(snap['tables']['requests'].values()));hold=snap['accounting']['financial_uncertainty'][row['id']]
        self.assertEqual(row['state'],'accepted');self.assertEqual(row['value'],judgment(packet()))
        self.assertEqual(hold['status'],'unresolved');self.assertFalse(hold['settlement_proven'])
        self.assertEqual(hold['outcome_sha256'],op.p.sha(row['outcome']))
        self.assertGreaterEqual(row['exposure'],c.atomic.ticks(row['quote']['maximum_usd']))
        self.assertEqual(snap['tables']['units'][e.uid]['state'],'closed_uncertain')
        self.assertEqual(snap['accounting']['outer_usd'],'2.000000')
        self.assertFalse(snap['accounting']['child_counted_twice'])
        self.assertTrue(snap['accounting']['original_five_dollar_reservation_retained'])
        self.assertEqual(store.permits,{})
        # This is consumed-unit/no-resume proof, not proof of financial _ready.
        with self.assertRaisesRegex(ValueError,'^Consumed operation identity; no replay$'):store.admit(e.uid,e.plan)
        self.assertEqual(archive.report(e.uid),report)
        with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(e.entry,transport=e.transport)
        self.assertEqual((e.http_calls,e.supplier_calls),(1,1))
        return row,snap
    def test_01_valid_judgment_uncertain_fees_stops_and_reopens(self):
        e=self.env('fees',mode='fees');report=op._execute(e.entry,transport=e.transport)
        row,snap=self.assert_hold(e,report)
        self.assertTrue(json.loads(bytes.fromhex(row['outcome']['raw_hex']))['fees_uncertain'])
        self.assertEqual(row['exposure'],c.atomic.ticks(row['quote']['maximum_usd']))
        self.assertEqual(report['budget']['financial_uncertainty'],snap['accounting']['financial_uncertainty'])
    def test_02_valid_judgment_usage_overflow_retains_full_liability(self):
        e=self.env('overflow',provider='minimax',mode='overflow');report=op._execute(e.entry,transport=e.transport)
        row,_=self.assert_hold(e,report)
        raw=bytes.fromhex(row['outcome']['raw_hex']);m=e.plan['manifest'];planned=m['rows'][0]
        value,bill,_,_=c.evaluate(m,planned,row['context'],{'raw':raw,'http_status':200})
        self.assertEqual(value,judgment(packet()));self.assertTrue(bill['unexpected'])
        self.assertGreater(row['exposure'],c.atomic.ticks(row['quote']['maximum_usd']))
        self.assertEqual(row['exposure'],c.atomic.ticks(bill['estimated_reserved_usd']))
    def test_03_stale_progress_atomic_claim_supplier_and_send_boundaries(self):
        e=self.env('atomic');store,unit=e.start();args=e.args();request=store.claim(unit,*args)
        send=store.dispatch(request,args[2]);store.consume_send(send,args[2])
        raw=response('google',args[2]['model'],'fees');store.record_outcome(unit,request.request_id,raw,200)
        before=store.snapshot();row=before['tables']['requests'][request.request_id]
        self.assertEqual(row['state'],'accepted')  # No new field/flag is needed to detect stale accepted rows.
        # Establish that DISTINCT slot1 is otherwise eligible. Do not clear the
        # actual hold, manufacture a new ID, call _ready with altered state, or
        # weaken any product guard to demonstrate the independent rejection.
        m=e.plan['manifest'];next_slot,next_context,account=e.args(1);planned=m['rows'][next_slot]
        own=list(before['tables']['requests'].values());accepted={r['job_id']:r for r in own if r['state']=='accepted'}
        history=c._history(e.record);active=before['tables']['units'][e.uid];now=e.record.clock()
        store.guard();self.assertEqual(c.validate_plan(e.record,e.uid,e.plan,now),e.plan)
        self.assertEqual(next_slot,1);self.assertEqual(len(own),1);self.assertEqual(active['state'],'running')
        self.assertIs(store.permits[id(unit)],unit)
        self.assertEqual(set(before['accounting']['financial_uncertainty']),{request.request_id})
        self.assertEqual(before['accounting']['pending_acknowledgements'],[])
        self.assertFalse(before['accounting']['cap_exceeded'])
        self.assertTrue(all(m['rows'][i]['id'] in accepted for i in range(next_slot)))
        self.assertTrue(all(dep in accepted for dep in planned['dependencies']))
        self.assertEqual(next_context,c.request_context(e.plan,planned,accepted))
        self.assertEqual(account,e.plan['accounts'][planned['kind']])
        self.assertLess(now+timedelta(seconds=c.policy.request_limits(m,planned)['timeout_seconds']),c.policy.timestamp(active['deadline']))
        self.assertLess(len(own),min(m['operator_config']['unit_max_calls'],m['operator_config']['intent_max_calls']))
        logical=c.policy.logical_id(planned['id']);next_id=op.p.sha({'logical':logical,'attempt':0})
        payload=op.p.sha(next_context['payload']);semantic=c.semantic_id(e.plan,planned)
        for value,kind in ((logical,'logical'),(payload,'payload'),(semantic,'semantic')):
            self.assertNotIn(value,history['blocked_'+kind])
        original=e.plan['experiment']['source']
        self.assertNotIn(original['historical_semantic'],history['blocked_semantic'])
        self.assertNotIn(original['original_logical'],history['blocked_logical'])
        self.assertNotIn(original['original_payload'],history['blocked_payload'])
        self.assertNotIn(next_id,before['tables']['requests'])
        self.assertNotIn('claim:'+e.uid+':1',before['tables']['operations'])
        self.assertTrue(all(r['logical']!=logical and r['semantic']!=semantic and r['payload_sha256']!=payload for r in own))
        needed=c.atomic.ticks(c.quote(m,planned,next_context)['maximum_usd'])
        self.assertLessEqual(sum(r['exposure'] for r in own)+needed,min(active['reserve'],c.atomic.ticks(m['operator_config']['intent_cap_usd'])))
        self.assertEqual(row['exposure'],c.atomic.ticks(row['quote']['maximum_usd']))
        self.assertNotIn(id(request),store.permits)
        self.assertIn('claim:'+e.uid+':0',before['tables']['operations'])
        self.evidence['otherwise_eligible_next_slot']={'slot':1,'job_id':planned['id'],'request_id':next_id,
            'unclaimed':True,'active_unit':True,'order_dependencies_account_sources_deadline_funding_verified':True,
            'history_and_payload_exclusions_clear':True,'prior_semantic_state':'accepted','original_consumed_id':request.request_id,
            'request_count_before':len(own),'claim_operations_before':sum(k.startswith('claim:') for k in before['tables']['operations'])}
        stale=deepcopy(before);stale['accounting']['financial_uncertainty']={}
        barrier=threading.Barrier(2)
        def attempt():
            barrier.wait()
            try:store.claim(unit,next_slot,next_context,account)
            except (ValueError,c.atomic.Busy) as exc:return str(exc)
            return 'INCORRECTLY_ADMITTED'
        with patch.object(store,'snapshot',return_value=stale):
            self.assertEqual(store.snapshot()['accounting']['financial_uncertainty'],{})
            with ThreadPoolExecutor(max_workers=2) as pool:denied=list(pool.map(lambda _:attempt(),range(2)))
        financial='Unresolved financial outcome blocks new work; no settlement or retry'
        busy='Project admission already locked; no automatic retry'
        self.assertTrue(all(message in (financial,busy) for message in denied))
        self.assertIn(financial,denied)
        self.assertEqual(store.snapshot(),before)  # Atomic _read, not caller/cached snapshots.
        self.evidence['concurrent_claim_denials']=denied
        runtime=op.Runtime(e.entry,store,e.transport)
        runtime.registry=SimpleNamespace(pending_request=request.request_id,manifest=e.plan['manifest'])
        op._RUNNING[e.uid]=runtime
        try:
            with self.assertRaisesRegex(ValueError,'^Unresolved financial outcome blocks supplier access$'):runtime.credential_supplier(op.request_profile(e.plan['manifest'],e.plan['manifest']['rows'][0]))
        finally:op._RUNNING.pop(e.uid,None)
        # These stale slot0 capabilities reference already-consumed send
        # operations. Their earlier duplicate-operation denial is no-resume
        # proof, NOT evidence that financial _advance was reached.
        for phase,method in (('request',store.dispatch),('send',store.consume_send)):
            stale_permit=c.proven._Permit(unit.unit_id,request.request_id,phase)
            store.permits[id(stale_permit)]=stale_permit
            with self.assertRaisesRegex(ValueError,'^Consumed operation identity; no replay$'):method(stale_permit,args[2])
            self.assertNotIn(id(stale_permit),store.permits)
        self.assertEqual(store.snapshot(),before)
        reopened=c._resolve(c._ISOLATED_INSTALLATIONS,e.project)
        self.assertEqual(reopened.permits,{})
        with self.assertRaisesRegex(ValueError,'^Consumed operation identity; no replay$'):reopened.admit(e.uid,e.plan)
        self.assertEqual((e.http_calls,e.supplier_calls),(0,0))
        reg=op.Registry.__new__(op.Registry);reg.store=store;reg.uid=e.uid;reg.iid='test';reg.manifest=e.plan['manifest']
        self.assertIsNone(reg.next_slot('test'))
        final=store.snapshot();self.assertEqual(final,before)
        self.evidence.update(request_count_after=len(final['tables']['requests']),
            claim_operations_after=sum(k.startswith('claim:') for k in final['tables']['operations']),
            original_identity_and_full_liability_unchanged=True,subsequent_supplier_calls=e.supplier_calls,
            subsequent_http_calls=e.http_calls,financial_claim_and_supplier_guards_reached=True,
            stale_permits_prove_duplicate_rejection_only=True,unused_financial_send_capability_exercised=False)
    def test_04_known_fee_control_and_preservation(self):
        e=self.env('known');report=op._execute(e.entry,transport=e.transport)
        self.assertEqual((e.http_calls,e.supplier_calls),(4,4))
        self.assertEqual(report['request_states'],{'accepted':4});self.assertEqual(report['missing_slots'],0)
        self.assertEqual(report['budget']['financial_uncertainty'],{})
        self.assertEqual(archive.report(e.uid),report)
        self.assertFalse(op._PRODUCTION_OPERATORS);self.assertFalse(op._PRODUCTION_TRANSPORTS);self.assertFalse(c._APPLICATION_INSTALLATIONS)
        from scripts.beta_status_v1 import status
        discovered=status();self.assertEqual(discovered['production']['activation'],'closed')
        self.assertEqual(discovered['domains']['saved_measured']['counts']['missing_criterion_positions'],3)
        plan=json.loads((ROOT/'data/audit/financial_uncertainty_stop_v1_plan.json').read_text())
        for name,digest in plan['sealed_evidence'].items():self.assertEqual(op.p.digest(ROOT/name),digest)
        for name,digest in plan['prior_source_sha256'].items():self.assertEqual(op.p.digest(ROOT/(plan['prior_archive_root']+'/'+name)),digest)
