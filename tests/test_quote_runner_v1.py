"""Maintained transactions/sender/archive with qv3; all transports are inert."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
import http.client
import json
from types import MappingProxyType, SimpleNamespace
import threading
import unittest
from unittest.mock import patch

from benchmark.partner_beta import quote_runner_v1 as q
from tests.test_allowance_enforcement_v1 import Environment, bind_epoch, install, retask_fixture
from tests.test_isolated_quote_binding_v3 import prepare

p,c,s,op,archive=q.p,q.c,q.s,q.op,q.archive
RESULTS={}


def responses(env,fault=None):
    """Only fabricated envelopes; not observations of a provider or clinician."""
    env.calls=[];env.wire_calls=[];env.suppliers=[]
    def response(slot):
        plan=env.plan;m=plan['manifest'];role=m['rows'][slot]['kind'];a=plan['accounts'][role]
        text='Please discuss the next assessment with the treating team.'
        if slot:
            task=m['semantic_task'];item=s.anchors.template(task['criterion_id'],task['language'],text)
            proposal=q.codec.q.template(item,plan['model_identities'][role])
            text=p.encoded(proposal)
            if fault=='rejected' and slot==1:text='```json\n{}\n```'
        if a['provider']=='google':
            value={'model':a['model'],'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
                   'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
        else:
            value={'model':a['model'],'object':'chat.completion','choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],
                   'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
        if fault=='usage-unknown' and slot==1:value.pop('usage')
        return p.encoded(value).encode()
    class Inert:
        def __init__(self,host,port=443,timeout=240):self.host=host
        def request(self,method,path,body=None,headers=None):
            assert self.host.endswith('.invalid');self.slot=len(env.calls)
            env.calls.append(json.loads(body));env.wire_calls.append({k:v for k,v in headers.items() if k not in ('Authorization','x-goog-api-key')})
            if fault=='timeout' and self.slot==1:raise TimeoutError('Inert delivery uncertainty')
        def getresponse(self):return op.http.MockResponse(response(self.slot),200,None)
        def close(self):pass
    env.transport=replace(env.transport,connection_type=Inert)
    op._ISOLATED_BOUND_TRANSPORTS[(env.project,env.uid)]=env.transport


class QuoteRunnerTests(unittest.TestCase):
    def setUp(self):
        self.envs=[];self.stack=ExitStack();self.before=p.digest(p.ROOT/c.OWNED)
        self.forbidden=[self.stack.enter_context(patch(n,side_effect=AssertionError('Offline only'))) for n in
                        ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting')]
        self.originals=(op.sources,s.context,s.evaluate,s.validate,op.Registry.capture_wire,archive.exchanges,archive.report)
    def tearDown(self):
        try:
            self.assertEqual(self.before,p.digest(p.ROOT/c.OWNED));self.assertFalse(any(x.call_count for x in self.forbidden))
            self.assertFalse(op._RUNNING);self.assertFalse(c._APPLICATION_INSTALLATIONS)
            self.assertFalse(op._PRODUCTION_OPERATORS);self.assertFalse(op._PRODUCTION_TRANSPORTS)
            self.assertEqual(self.originals,(op.sources,s.context,s.evaluate,s.validate,op.Registry.capture_wire,archive.exchanges,archive.report))
        finally:
            for env in self.envs:env.close()
            self.stack.close()
    def env(self,name):
        env=Environment('prospective-quote-'+name);self.envs.append(env);return env
    def configure(self,env,fault=None):
        prepare(env);responses(env,fault);install(env,q.prepare_plan(env.plan))

    def test_same_path_new_generation_preserves_prior_epoch_and_closed_rows(self):
        env=self.env('generations');cutover=bind_epoch(env)
        old_report=op._execute(env.entry,transport=env.transport)
        parent=env.store().snapshot();old_plan=deepcopy(env.plan);old_sources=env.record.source_json
        metadata=env.record.metadata_json
        env.build(uid=env.uid+'-distinct-source',parent=s.frozen_parent(parent))
        with q.active():
            # Existing test helper normally creates the FIRST cutover. For a
            # later generation reuse the immutable original reference instead.
            with patch('tests.test_isolated_quote_binding_v3.bind_epoch',side_effect=lambda e:bind_epoch(e,cutover=cutover)):
                prepare(env)
            retask_fixture(env,s.anchors.TREATMENT,'en')
            responses(env);install(env,q.prepare_plan(env.plan))
            self.assertEqual(env.plan['allowance_cutover'],cutover)
            self.assertNotEqual(p.sha(env.plan['new_grant']['parent']),env.plan['allowance_epoch']['cutover_parent_sha256'])
            self.assertNotEqual(env.record.source_json,old_sources)
            self.assertEqual(c._load(env.record.plans_json)[old_plan['run_id']],old_plan)
            original=op.http.HTTPAttempt.exchange
            with patch.object(op.http.HTTPAttempt,'exchange',autospec=True,side_effect=original) as attempts:
                report=op._execute(env.entry,transport=env.transport)
            self.assertEqual(attempts.call_count,3);self.assertEqual(report,archive.report(env.uid))
            snapshot=env.store().snapshot()
            self.assertEqual(archive.report(old_plan['run_id']),old_report)
            for table,rows in parent['tables'].items():self.assertEqual({k:snapshot['tables'][table][k] for k in rows},rows)
            self.assertEqual(env.record.metadata_json,metadata)
            self.assertEqual(snapshot['accounting']['allowance_epoch']['new_remaining_usd'],'46.000000')
            self.assertEqual(snapshot['accounting']['allowance_epoch']['new_estimated_reserved_usd'],'4.000000')
            self.assertEqual(report['request_states'],{'accepted':3});self.assertTrue(report['fixture_only'])
            self.assertEqual(report['observation_comparison']['review_coverage']['determinate_ordinal'],0)
            self.assertEqual(env.wire_calls[1],q.HEADERS['review_google'])
            self.assertTrue(env.calls[2]['reasoning_split']);self.assertNotIn('response_format',env.calls[2])
            self.assertEqual(report['quote_contract'],q.descriptor());self.assertIsNone(report['overall_score'])
            first=env.plan['manifest']['rows'][0]
            with self.assertRaisesRegex(ValueError,'Consumed'):s.no_resend(env.record,snapshot,env.plan,first,c.request_context(env.plan,first,{}))
            with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(env.entry,transport=env.transport)
            # A new marker/version or filename is NOT substantive novelty.
            renamed=deepcopy(env.plan);renamed['run_id']+='-renamed'
            self.assertEqual(s.identity(renamed,first),s.identity(env.plan,first))
            for row in parent['tables']['requests'].values():
                if row['state'] in ('accepted','rejected'):
                    old=parent['tables']['units'][row['unit']]['plan'];m=old['manifest'];planned=m['rows'][row['slot']]
                    actual=c.evaluate(m,planned,row['context'],{'http_status':row['outcome']['http_status'],'raw':bytes.fromhex(row['outcome']['raw_hex'])})
                    self.assertEqual(actual[0],row['value'])
            RESULTS['generations']={'new_inert_calls':3,'prior_inert_calls':old_report['dispatches'],
                'old_rows_and_sources_preserved':True,'cutover_distinct_from_latest_parent':True,
                'fixture_epoch_held':'4.000000','fixture_epoch_available':'46.000000',
                'report_review_coverage':report['review_coverage'],'new_protocol':report['quote_contract']}

    def test_rejection_known_usage_unknown_usage_and_delivery_stop(self):
        for fault in ('rejected','usage-unknown','timeout'):
            env=self.env(fault)
            with q.active():
                self.configure(env,fault);report=op._execute(env.entry,transport=env.transport)
                snap=env.store().snapshot();self.assertEqual(len(env.calls),2)
                self.assertEqual(report,archive.report(env.uid));self.assertEqual(report['review_coverage']['unresolved_or_missing'],2)
                own=sorted((r for r in snap['tables']['requests'].values() if r['unit']==env.uid),key=lambda r:r['slot'])
                row=own[1];self.assertIsNone(row['value']);self.assertEqual(row['state'],'unknown' if fault=='timeout' else 'rejected')
                maximum=op.policy.ticks(row['quote']['maximum_usd'])
                if fault=='rejected':self.assertLess(row['exposure'],maximum);self.assertFalse(snap['accounting']['financial_uncertainty'])
                else:self.assertEqual(row['exposure'],maximum)
                if fault=='usage-unknown':self.assertTrue(snap['accounting']['financial_uncertainty'])
                self.assertEqual(report['observation_comparison']['reviews']['review_minimax']['record_state'],'not_dispatched')
                RESULTS[fault]={'inert_calls':len(env.calls),'state':row['state'],'exposure':row['exposure'],
                    'maximum':maximum,'financial_uncertainty':bool(snap['accounting']['financial_uncertainty']),
                    'missing_reviews':2,'retry':False}

    def test_budget_concurrent_admission_and_exact_supplier_binding(self):
        env=self.env('atomic')
        with q.active():
            self.configure(env);one,two=env.store(),env.store();gate=threading.Barrier(2)
            def admit(store):
                gate.wait()
                try:return store.admit(env.uid,env.plan)
                except ValueError:return None
            with ThreadPoolExecutor(max_workers=2) as pool:tokens=list(pool.map(admit,(one,two)))
            self.assertEqual(sum(t is not None for t in tokens),1)
            from benchmark.partner_beta import allowance_enforcement_v1 as epoch
            snap=one.snapshot()
            with self.assertRaisesRegex(ValueError,'limit reached'):epoch.guard(env.record,snap,env.plan,env.record.clock(),reserve=48000001)
            bad=replace(env.transport,supplier_handles=MappingProxyType({**env.transport.supplier_handles,
                env.plan['accounts']['review_google']['supplier_handle']:lambda profile:'UNBOUND'}))
            with self.assertRaises(ValueError):op.bound_authority(env.entry,bad)
            self.assertFalse(env.calls+env.suppliers)
            RESULTS['atomic']={'one_admission':True,'new_inert_calls':0,'overflow_and_supplier_substitution_refused':True}

    def test_version_mode_and_archive_tampering_fail_closed(self):
        env=self.env('tamper')
        with q.active():
            self.configure(env);original=deepcopy(env.plan)
            for field in ('codec_version','modes','nonsecret_headers'):
                changed=deepcopy(original);changed['quote_contract'][field]='unapproved'
                with self.assertRaisesRegex(ValueError,'Exact versioned'):q.ensure(changed)
            with self.assertRaisesRegex(ValueError,'overwrite'):q.prepare_plan(env.plan)
            report=op._execute(env.entry,transport=env.transport);snap=env.store().snapshot()
            package,_=op.paths(env.uid);registration=p.read(package/'registration.json')
            events=[json.loads(line) for line in (package/'exchange-events.jsonl').read_text().splitlines()]
            folder=env.root/'tampered-quote-archive';folder.mkdir()
            for key,bad in (('nonsecret_headers',{'Api-Revision':'wrong'}),('quote_mode','fallback'),('quote_body_sha256','0'*64)):
                changed=deepcopy(events);previous='genesis'
                for event in changed:
                    body=event['body']
                    if body['action']=='wire_entered' and 'quote_wire_version' in body['value']:body['value'][key]=bad
                    body['previous']=previous;event['sha256']=p.sha(body);previous=event['sha256']
                (folder/'exchange-events.jsonl').write_text(''.join(p.encoded(e)+'\n' for e in changed))
                with self.assertRaisesRegex(ValueError,'Archived quote'):archive.exchanges(folder,registration,snap)
            RESULTS['tamper']={'inert_calls':3,'mode_header_body_refused':True,'no_fallback':True}

    def test_standard_constructor_and_same_class_request_without_socket(self):
        # Supplement the transactional inert tests with the actual stdlib class.
        # This is NOT real admission: no application installation exists; the
        # claim is explicitly supplied test data and HTTPConnection is a spy.
        env=self.env('standard-class')
        with q.active():
            self.configure(env);plan=env.plan;m=plan['manifest'];row=m['rows'][1]
            candidate={m['rows'][0]['id']:{'value':{'text':'Please discuss the next assessment with the treating team.'}}}
            ctx=c.request_context(plan,row,candidate);account=plan['accounts']['review_google']
            record=SimpleNamespace(project_id='standard-class-test-only',domain='real-project',source_json=env.record.source_json)
            entry=op._Entry(env.uid,record)
            transport=op._TransportAuthority(record.project_id,env.uid,p.encoded(plan['accounts']),{},record.source_json)
            claim={'id':'test-claim-not-an-admission','slot':1,'context':ctx,'account':account,'state':'sent','payload_sha256':p.sha(ctx['payload'])}
            runtime=SimpleNamespace(mode='production',entry=entry,transport=transport,_credential=(claim['id'],'INERT-NOT-A-KEY'))
            events=[];reg=SimpleNamespace(plan=plan,manifest=m,runtime=runtime,pending_request=claim['id'],
                store=SimpleNamespace(snapshot=lambda:{'tables':{'requests':{claim['id']:claim}}}),
                observations={claim['id']:{'wire':None}},event=lambda *args:events.append(args))
            conn=op._ORIGINAL_HTTPS('synthetic-google.invalid',port=443,timeout=240)
            try:
                key=(record.project_id,env.uid)
                with patch.object(op,'_PRODUCTION_OPERATORS',MappingProxyType({key:entry})), \
                     patch.object(op,'_PRODUCTION_TRANSPORTS',MappingProxyType({key:transport})), \
                     patch.object(http.client.HTTPConnection,'request',return_value='INERT') as lower:
                    op.observation.attach(conn,'synthetic-google.invalid',443,240,
                        lambda connection,method,path,body,headers:q.capture(reg,connection,method,path,body,headers))
                    with self.assertRaisesRegex(ValueError,'Exact owned'):
                        conn.request('POST','/v1beta/interactions',body=p.encoded(ctx['payload']).encode(),
                            headers={'Content-Type':'application/json','x-goog-api-key':'INERT-NOT-A-KEY','X-Injected':'no'})
                    self.assertEqual(lower.call_count,0);self.assertFalse(events)
                    result=conn.request('POST','/v1beta/interactions',body=p.encoded(ctx['payload']).encode(),
                                        headers={'Content-Type':'application/json','x-goog-api-key':'INERT-NOT-A-KEY'})
                    self.assertEqual(result,'INERT');self.assertEqual(lower.call_count,1)
                    self.assertEqual(lower.call_args.kwargs['headers']['Api-Revision'],'2026-05-20')
                    self.assertIs(http.client.HTTPSConnection,op._ORIGINAL_HTTPS)
                    self.assertIsNone(runtime._credential);self.assertFalse(c._APPLICATION_INSTALLATIONS)
                    self.assertEqual(events[0][0],'wire_entered')
                    self.assertNotIn('INERT-NOT-A-KEY',p.encoded(events))
            finally:conn.close()
            RESULTS['standard-class']={'real_standard_constructor':True,'same_class_request':True,
                                       'sockets':0,'actual_admission':False,'supplied_claim_test_only':True}


if __name__=='__main__':unittest.main()
