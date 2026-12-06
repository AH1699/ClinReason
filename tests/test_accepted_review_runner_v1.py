"""One-review contract on the existing lifecycle; no real provider or key."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
import json
from types import MappingProxyType
import threading
import unittest
from unittest.mock import patch

from benchmark.partner_beta import accepted_review_runner_v1 as r
from tests.test_allowance_enforcement_v1 import Environment, bind_epoch

p,c,s,op,archive=r.p,r.c,r.s,r.op,r.archive
RESULTS={}


def seal(env,plan):
    plan=deepcopy(plan);plan['binding']={'manifest_sha256':p.sha(plan['manifest']),'valid_until':plan['manifest']['deadline']}
    plan['new_grant']['authority_source']=env.write('data/audit/single-authority-'+p.sha(plan)+'.json',
        {'version':r.VERSION,'binding_sha256':s.binding(plan),'domain':env.record.domain,
         'scope':'one_saved_source_review_no_resume_no_backfill_no_score_adoption'})
    env.plan=plan
    env.record=replace(env.record,plans_json=p.encoded({**c._load(env.record.plans_json),env.uid:plan}),source_json=p.encoded(op.sources()))
    c._ISOLATED_INSTALLATIONS[env.project]=env.record;env.entry=op._Entry(env.uid,env.record)
    env.transport=replace(env.transport,run_id=env.uid,accounts_json=p.encoded(plan['accounts']),
                          source_json=env.record.source_json,supplier_handles=env.record.handles)
    op._ISOLATED_BOUND_OPERATORS[env.project,env.uid]=env.entry
    op._ISOLATED_BOUND_TRANSPORTS[env.project,env.uid]=env.transport


def configure(env,fault=None,cutover=None):
    bind_epoch(env,cutover=cutover);facts=r.source.load();plan=deepcopy(env.plan);m=plan['manifest']
    account={'account_ref':'synthetic-minimax-single-review','provider':'minimax','model':'MiniMax-M3',
        'api_shape':'chat_completions','supplier_handle':'single-scoped-synthetic',
        'endpoint':'https://synthetic-minimax.invalid/v1/chat/completions'}
    plan.update(accounts={r.ROLE:account},model_identities={r.ROLE:'minimax::MiniMax-M3'},
        accepted_source=facts['descriptor'],quote_contract=r.q.descriptor(),sources_sha256=op.sources())
    plan['new_grant']['version']=r.VERSION
    m.update(accepted_review_version=r.VERSION,quote_contract_version=r.q.VERSION,semantic_task=facts['task'],
        semantic_accounts=plan['accounts'],semantic_settings={r.ROLE:facts['settings']},rows=[{**facts['row'],'dependencies':[]}])
    m.pop('candidate_instruction',None);m.pop('review_instruction_sha256',None)
    m['operator_config'].update(unit_max_calls=1,intent_max_calls=1,unit_cap_usd='0.500000',intent_cap_usd='0.500000')
    m['prices']['roles']={r.ROLE:['0.30','1.20']}
    m['measurement_sha256']=p.sha(r.history_scope(plan))
    plan['new_grant']['history_source']=env.write('data/audit/single-history.json',r.history_proof(env.record,plan))
    supplier=env.write('data/audit/single-supplier.json',{'fixture_only':True,'account':account,'scope':env.uid})
    route=env.write('data/audit/single-route.json',{'fixture_only':True,'route':account['endpoint'],'model':account['model']})
    plan['new_grant']['role_source']=env.write('data/audit/single-roles.json',{'version':r.VERSION,'domain':env.record.domain,
        'accounts':plan['accounts'],'model_identities':plan['model_identities'],
        'identity_meaning':'provider_qualified_requested_models_not_backend_revision',
        'sources_sha256':{f['path']:f['sha256'] for f in (supplier,route)},
        'binding_evidence':{r.ROLE:{'account_supplier':supplier['path'],'model_route':route['path']}}})
    plan['published_price_evidence']=env.write('data/audit/single-prices.json',{'domain':env.record.domain,
        'account_sha256':p.sha(plan['accounts']),'prices':m['prices'],'settings_sha256':p.sha(m['semantic_settings'])})
    def handle(profile):
        assert profile==s.profile(m,m['rows'][0])
        env.suppliers.append(deepcopy(profile));return 'ISOLATED-NOT-A-REAL-CREDENTIAL'
    env.record=replace(env.record,handles=MappingProxyType({**env.record.handles,account['supplier_handle']:handle}))
    env.calls=[];env.wire_calls=[]
    text=p.encoded(r.q.codec.q.template(facts['item'],facts['descriptor']['reviewer_id']))
    if fault=='rejected':text='```json\n{}\n```'
    raw={'model':'MiniMax-M3','object':'chat.completion','choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],
         'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
    if fault=='unknown-usage':raw.pop('usage')
    if fault=='overflow':raw['usage']={'prompt_tokens':9000000,'completion_tokens':50,'total_tokens':9000050}
    class Inert:
        def __init__(self,host,port=443,timeout=240):assert host.endswith('.invalid')
        def request(self,method,path,body=None,headers=None):
            env.calls.append(json.loads(body));env.wire_calls.append({k:v for k,v in headers.items() if k!='Authorization'})
            if fault=='timeout':raise TimeoutError('Inert uncertain delivery')
        def getresponse(self):return op.http.MockResponse(p.encoded(raw).encode(),200,None)
        def close(self):pass
    env.transport=replace(env.transport,connection_type=Inert)
    seal(env,plan)


class SingleReviewTests(unittest.TestCase):
    def setUp(self):
        self.envs=[];self.stack=ExitStack();self.before=p.digest(p.ROOT/c.OWNED)
        self.denied=[self.stack.enter_context(patch(n,side_effect=AssertionError('Offline only'))) for n in
                     ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting')]
    def tearDown(self):
        try:
            self.assertEqual(self.before,p.digest(p.ROOT/c.OWNED));self.assertFalse(any(x.call_count for x in self.denied))
            self.assertFalse(op._RUNNING);self.assertFalse(c._APPLICATION_INSTALLATIONS)
            self.assertFalse(op._PRODUCTION_OPERATORS);self.assertFalse(op._PRODUCTION_TRANSPORTS)
            RESULTS[self._testMethodName]={'inert_calls':sum(len(e.calls) for e in self.envs),'real_calls':0}
        finally:
            for e in self.envs:e.close()
            self.stack.close()
    def env(self,name):
        env=Environment('single-review-'+name);self.envs.append(env);return env

    def test_same_path_one_request_and_fixed_separate_denominator(self):
        e=self.env('accepted')
        with r.active():
            configure(e);metadata=e.record.metadata_json
            with patch.object(op.http.HTTPAttempt,'exchange',autospec=True,side_effect=op.http.HTTPAttempt.exchange) as attempts:
                result=op._execute(e.entry,transport=e.transport)
            self.assertEqual(attempts.call_count,1);self.assertEqual(len(e.calls),1)
            self.assertEqual(result,archive.report(e.uid));self.assertEqual(result['planned_requests'],1)
            self.assertEqual(result['review_coverage']['planned'],1);self.assertEqual(result['review_coverage']['unresolved_or_missing'],1)
            self.assertIsNone(result['overall_score']);self.assertIsNone(result['category_scores'])
            self.assertFalse(result['old_unit_backfilled']);self.assertFalse(result['protocols_pooled'])
            self.assertEqual(result['request_states'],{'accepted':1});self.assertEqual(e.wire_calls,[r.q.HEADERS[r.ROLE]])
            snap=e.store().snapshot();self.assertEqual(e.record.metadata_json,metadata)
            for table,rows in e.before['tables'].items():self.assertEqual({k:snap['tables'][table][k] for k in rows},rows)
            self.assertEqual(snap['accounting']['allowance_epoch']['new_remaining_usd'],'49.500000')
            own=[v for v in snap['tables']['requests'].values() if v['unit']==e.uid][0]
            self.assertEqual(own['logical'],e.plan['accepted_source']['original_logical'])
            self.assertEqual(own['semantic'],e.plan['accepted_source']['original_semantic'])
            with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(e.entry,transport=e.transport)
            with self.assertRaisesRegex(ValueError,'consumed|blocked'):r.history_proof(e.record,{**e.plan,
                'new_grant':{**e.plan['new_grant'],'parent':s.frozen_parent(snap)}})

    def test_rejection_usage_uncertainty_timeout_and_overflow(self):
        for fault in ('rejected','unknown-usage','timeout','overflow'):
            e=self.env(fault)
            with r.active():
                configure(e,fault);result=op._execute(e.entry,transport=e.transport);snap=e.store().snapshot()
                self.assertEqual(len(e.calls),1);self.assertEqual(result,archive.report(e.uid))
                own=next(v for v in snap['tables']['requests'].values() if v['unit']==e.uid)
                self.assertEqual(result['review_coverage']['planned'],1);self.assertEqual(result['review_coverage']['unresolved_or_missing'],1)
                self.assertIsNone(result['overall_score']);self.assertIsNone(result['category_scores'])
                if fault=='rejected':
                    self.assertEqual(own['state'],'rejected');self.assertFalse(snap['accounting']['financial_uncertainty'])
                    bill=c.evaluate(e.plan['manifest'],e.plan['manifest']['rows'][0],own['context'],
                        {'http_status':own['outcome']['http_status'],'raw':bytes.fromhex(own['outcome']['raw_hex'])})[1]
                    self.assertIsNotNone(bill)
                elif fault=='timeout':self.assertEqual(own['state'],'unknown')
                else:self.assertTrue(snap['accounting']['financial_uncertainty'])
                if fault!='rejected':self.assertGreaterEqual(own['exposure'],s.p.ticks(own['quote']['maximum_usd']))

    def test_plan_identity_source_price_and_role_mutation_refuse(self):
        e=self.env('tamper')
        with r.active():
            configure(e);original=deepcopy(e.plan)
            edits=[lambda x:x['accepted_source'].update(answer_sha256='0'*64),
                   lambda x:x['manifest']['rows'][0].update(id='renamed'),
                   lambda x:x['manifest']['operator_config'].update(unit_max_calls=2),
                   lambda x:x['accounts'][r.ROLE].update(model='MiniMax-M3.1-Flash'),
                   lambda x:x['manifest']['prices'].update(expires_at='2000-01-01T00:00:00Z')]
            for edit in edits:
                plan=deepcopy(original);edit(plan);seal(e,plan)
                with self.assertRaises(ValueError):c.validate_plan(e.record,e.uid,e.plan,e.record.clock())
            self.assertFalse(e.calls);self.assertFalse(e.suppliers)

    def test_concurrent_atomic_admission_and_supplier_substitution(self):
        e=self.env('atomic')
        with r.active():
            configure(e);barrier=threading.Barrier(2)
            def admit():
                barrier.wait()
                try:return e.store().admit(e.uid,e.plan)
                except ValueError:return None
            with ThreadPoolExecutor(max_workers=2) as pool:tokens=list(pool.map(lambda _:admit(),range(2)))
            self.assertEqual(sum(t is not None for t in tokens),1)
            snap=e.store().snapshot();self.assertEqual(len(snap['tables']['units']),len(e.before['tables']['units'])+1)
            bad=replace(e.transport,supplier_handles=MappingProxyType({**e.record.handles,'single-scoped-synthetic':lambda p:'BAD'}))
            with self.assertRaises(ValueError):op.bound_authority(e.entry,bad)
            self.assertFalse(e.calls);self.assertFalse(e.suppliers)

    def test_source_is_immutable_not_current_ledger_dependent(self):
        facts=r.source.load()
        self.assertEqual(facts['descriptor']['answer_sha256'],'284373360658d4bfaff6ee9ae6710fabed00bb0e14bbfbea8c2721fc1cb81fb6')
        self.assertEqual(facts['descriptor']['minimax_claims'],0)
        self.assertEqual(facts['descriptor']['qv3_body_sha256'],'023520c1892e8c06bfb4f7aa796d3d8d257636b38a9fe835a628415bb1437f4c')
        self.assertEqual(facts['descriptor']['reviewer_id'],'minimax::MiniMax-M3')

    def test_native_closed_two_review_report_unchanged(self):
        from benchmark.partner_beta import semantic_live_v1 as old
        with old.installed(old.accepted(),consumed=True):before=archive.report(old.UID)
        # Keep the original producer's source generation. A newly generated
        # installation is deliberately NOT accepted as that old producer.
        with old.installed(old.accepted(),consumed=True),r.active():after=archive.report(old.UID)
        self.assertEqual(before,after);self.assertEqual(after['review_coverage']['planned'],2)
        self.assertEqual(after['review_coverage']['determinate'],0)
        self.assertEqual(after['request_states'],{'accepted':1,'rejected':1})

    def test_new_supplier_refuses_without_exact_durable_runtime(self):
        from benchmark.partner_beta import accepted_review_supplier_v1 as supplier
        facts=supplier.source();handle=supplier.Supplier('ClinReason-triage-probe-v1',facts)
        self.assertNotEqual(facts['supplier_handle'],'semantic-v1-existing-local-review_minimax')
        with self.assertRaisesRegex(ValueError,'No exact real'):handle(facts['profile'])
        with self.assertRaisesRegex(ValueError,'profile mismatch'):handle({**facts['profile'],'model':'different'})
        wrong=deepcopy(facts);wrong['run_id']='semantic-development-unit-v1-001'
        with self.assertRaisesRegex(ValueError,'Exact new scoped'):supplier.Supplier('ClinReason-triage-probe-v1',wrong)
        self.assertFalse(op._RUNNING)


if __name__=='__main__':unittest.main()
