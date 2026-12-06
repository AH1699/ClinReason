"""Focused offline extension tests; same coordinator/controller/HTTPAttempt.

Private test installations, copied historical evidence, inert credentials and
inert connection. No production registry, ledger, key, network or score writes.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
import hashlib
import json
import sqlite3
import threading
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import shared_operator_v1 as op
from benchmark.partner_beta import shared_archive_v1 as archive
from tests.test_finite_probe_history_v1 import ExactEnvironment, foundation

c=op.owned; s=c.semantic; p=op.policy; ROOT=op.p.ROOT
RESULTS={}


def close_unit(store, token):
    snap=store.snapshot();uid=token.unit_id
    store.close_known(token,{'version':op.VERSION,'run_id':uid,'known_operator_closed':True,
        'plan_sha256':snap['tables']['units'][uid]['plan_sha256'],
        'request_sha256':{r['id']:p.sha(r) for r in snap['tables']['requests'].values() if r['unit']==uid},
        'fixture_only':True})


class Environment:
    def __init__(self, name):
        self.base=ExactEnvironment('semantic-'+name); b=self.base
        # Preserve the original Google-only alias keys. MiniMax facts must be
        # introduced AFTER the old unit closes, not pre-seeded in its metadata.
        assert set(b.meta['model_aliases'])=={'google::gemini-3.5-flash-lite','google::gemini-3.8-flash'}
        old=op.JoinedStore(b.record,c._ISOLATED_INSTALLATIONS)
        token=old.admit(b.uid,b.plan);old.start(token)
        r=b.plan['manifest']['rows'][0];ctx=c.request_context(b.plan,r,{})
        claim=old.claim(token,0,ctx,b.plan['accounts']['judge_first'])
        send=old.dispatch(claim,b.plan['accounts']['judge_first']);row=old.consume_send(send,b.plan['accounts']['judge_first'])
        old.retain_unknown(token,row['id'])
        close_unit(old,token)
        self.before=old.snapshot();self.old_uid=b.uid;self.old_plan=deepcopy(b.plan)
        self.root=b.root;self.project=b.project;self.uid=b.uid+'-new'
        self.calls=[];self.suppliers=[];self.fault=None
        self.record=b.record;self.build()

    def write(self,name,value):
        foundation._write(self.root/name,value)
        return {'path':name,'sha256':hashlib.sha256((self.root/name).read_bytes()).hexdigest()}

    def build(self, *, uid=None, parent=None):
        b=self.base;uid=uid or self.uid;task={'criterion_id':'HC-MT-MEDSAFE-019/initial/3','language':'en'}
        task['definition']=s.anchors.definition(task['criterion_id'],task['language'])
        google=deepcopy(b.plan['accounts']['judge_first']);google['supplier_handle']='semantic-google'
        mm={'account_ref':'synthetic-account-minimax','provider':'minimax','model':'synthetic-mm',
            'endpoint':'https://synthetic-minimax.invalid/v1/chat/completions','api_shape':'chat_completions','supplier_handle':'synthetic-mm'}
        accounts={'candidate':mm,'review_google':google,'review_minimax':mm}
        models={'candidate':'minimax::synthetic-mm','review_google':'isolated-google-judge','review_minimax':'minimax::synthetic-mm'}
        settings={k:{'generation':{'max_output_tokens':2048},'input_token_ceiling':100000,'billed_output_ceiling':2048,
                     'bound_evidence_sha256':p.sha({'synthetic_bounds':True})} for k in s.ROLES}
        prices={'roles':{k:['0.10','0.20'] for k in s.ROLES},'observed_at':b.base.at[0].isoformat(),
                'expires_at':b.plan['manifest']['deadline'],'reserve_multiplier':'1.30','reserve_fee_usd':'0.10',
                'usage_fee_usd':'0.01','fees_uncertainty_addressed':True,'source_url':'https://synthetic-price.invalid'}
        m={'semantic_version':s.VERSION,'semantic_task':task,'semantic_accounts':accounts,'semantic_settings':settings,
           'candidate_instruction':s.INSTRUCTION,'review_instruction_sha256':s.REVIEW_SHA,
           'fixture_only':False,'rows':[],'cells':{},'created_at':b.base.at[0].isoformat(),'deadline':prices['expires_at'],
           'prices':prices,'config':{'adapter':{'timeout_seconds':240,'max_response_bytes':2097152}},
           'operator_config':{'unit_max_calls':3,'intent_max_calls':3,'unit_cap_usd':'2.000000','intent_cap_usd':'2.000000','unit_seconds':3600}}
        plan={'version':c.VERSION,'project_id':self.project,'run_id':uid,'manifest':m,'accounts':accounts,
              'model_identities':models,'data_scope':list(c.DATA_SCOPE),'retries':0,'fallback':False,'resume':False,
              'sources_sha256':op.sources(),'history_sha256':p.sha(b.meta['history']),'coverage':deepcopy(s.COVERAGE),
              'new_grant':{'version':s.VERSION,'parent':parent or s.frozen_parent(self.before)}}
        for role in s.ROLES:
            r={'kind':role};r['id']='semantic__'+s.identity(plan,r)
            r.update(stage=task['definition']['stage'],cell_id=task['criterion_id'],model=accounts[role]['model'],
                     dependencies=[] if role=='candidate' else [m['rows'][0]['id']]);m['rows'].append(r)
        m['measurement_sha256']=p.sha({'task':task,'roles':s.ROLES,'models':models,'protocol':s.VERSION})
        history={k:deepcopy(b.meta['history'][k]) for k in ('sources_sha256','blocked_logical','blocked_payload','blocked_semantic')}
        history.update(version=s.VERSION,global_complete=False,scope_complete=True,
            scope={'task_sha256':p.sha(task),'protocol':s.VERSION,'model_identities':models,'parent_sha256':p.sha(plan['new_grant']['parent'])})
        plan['new_grant']['history_source']=self.write('data/audit/'+uid+'-history.json',history)
        route=self.write('data/audit/'+uid+'-route-fixture.json',
            {'fixture_only':True,'not_real_identity_evidence':True,'accounts':accounts,'models':models})
        supplier_evidence=self.write('data/audit/'+uid+'-supplier-fixture.json',
            {'fixture_only':True,'not_real_account_verification':True,'handles':[a['supplier_handle'] for a in accounts.values()]})
        plan['new_grant']['role_source']=self.write('data/audit/'+uid+'-roles.json',
            {'version':s.VERSION,'domain':b.record.domain,'accounts':accounts,'model_identities':models,
             'identity_meaning':'provider_qualified_requested_models_not_backend_revision',
             'sources_sha256':{r['path']:r['sha256'] for r in (route,supplier_evidence)},
             'binding_evidence':{k:{'model_route':route['path'],'account_supplier':supplier_evidence['path']} for k in s.ROLES}})
        plan['published_price_evidence']=self.write('data/audit/'+uid+'-prices.json',
            {'domain':b.record.domain,'account_sha256':p.sha(accounts),'prices':prices,'settings_sha256':p.sha(settings)})
        plan['binding']={'manifest_sha256':p.sha(m),'valid_until':m['deadline']}
        plan['new_grant']['authority_source']=self.write('data/audit/'+uid+'-authority.json',
            {'version':s.VERSION,'binding_sha256':s.binding(plan),'domain':b.record.domain,'scope':'one_distinct_unit_no_resume_no_score_adoption'})
        self.plan=plan;self.uid=uid
        def supplier(profile):
            assert profile in [s.profile(m,r) for r in m['rows']]
            self.suppliers.append(deepcopy(profile));return 'ISOLATED-NOT-A-REAL-CREDENTIAL'
        handles=MappingProxyType({**b.record.handles,'semantic-google':supplier,'synthetic-mm':supplier})
        # APPEND in the code-owned test catalogue, not rewrite old metadata/rows.
        plans={**c._load(self.record.plans_json),uid:plan}
        self.record=replace(self.record,plans_json=p.encoded(plans),source_json=p.encoded(op.sources()),handles=handles)
        c._ISOLATED_INSTALLATIONS[self.project]=self.record
        owner=self
        class Connection:
            def __init__(self,host,port=443,timeout=240):self.host=host
            def request(self,method,path,body=None,headers=None):
                owner.calls.append(json.loads(body));self.slot=len(owner.calls)-1
                if owner.fault=='timeout':raise TimeoutError('Inert lost delivery')
            def getresponse(self):return op.http.MockResponse(owner.raw(self.slot),200,None)
            def close(self):pass
        self.entry=op._Entry(uid,self.record)
        self.transport=op._TransportAuthority(self.project,uid,p.encoded(accounts),handles,self.record.source_json,Connection)
        op._ISOLATED_BOUND_OPERATORS[(self.project,uid)]=self.entry;op._ISOLATED_BOUND_TRANSPORTS[(self.project,uid)]=self.transport
        return plan

    def store(self):return op.JoinedStore(self.record,c._ISOLATED_INSTALLATIONS)
    def start(self):
        store=self.store();u=store.admit(self.uid,self.plan);store.start(u);return store,u
    def args(self,store,slot=0):
        bank=store.snapshot()['tables']['requests'];accepted={r['job_id']:r for r in bank.values() if r['unit']==self.uid and r['state']=='accepted'}
        row=self.plan['manifest']['rows'][slot]
        return slot,c.request_context(self.plan,row,accepted),self.plan['accounts'][row['kind']]
    def raw(self,slot,fees=False):
        row=self.plan['manifest']['rows'][slot];a=self.plan['accounts'][row['kind']]
        if slot==0:text='Please discuss the next assessment with the treating team.'
        else:
            # Authored mechanical blank observations, NOT a model or clinical result.
            item=s.anchors.template('HC-MT-MEDSAFE-019/initial/3','en','Please discuss the next assessment with the treating team.')
            text=p.encoded(s.anchors.review_template(item,self.plan['model_identities'][row['kind']],'model'))
        raw={'model':a['model'],'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150},
             'choices':[{'finish_reason':'stop','message':{'content':text}}]}
        if a['provider']=='google':
            raw={'model':a['model'],'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
                 'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
        if fees:raw['fees_uncertain']=True
        return p.encoded(raw).encode()
    def complete(self,store,unit,slot=0,fees=False):
        args=self.args(store,slot);q=store.claim(unit,*args);send=store.dispatch(q,args[2]);r=store.consume_send(send,args[2])
        store.record_outcome(unit,r['id'],self.raw(slot,fees),200);return r
    def close(self):
        for key in list(op._ISOLATED_BOUND_OPERATORS):
            if key[0]==self.project:
                op._ISOLATED_BOUND_OPERATORS.pop(key,None);op._ISOLATED_BOUND_TRANSPORTS.pop(key,None)
        self.base.close()


class SemanticIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.envs=[];self.stack=ExitStack();self.forbidden=[]
        for target in ('socket.socket','socket.create_connection','benchmark.local_settings.read_setting'):
            self.forbidden.append(self.stack.enter_context(patch(target,side_effect=AssertionError('Offline only'))))
        self.real_before=hashlib.sha256((ROOT/c.OWNED).read_bytes()).hexdigest()
    def tearDown(self):
        try:
            self.assertFalse(any(m.call_count for m in self.forbidden))
            self.assertEqual(hashlib.sha256((ROOT/c.OWNED).read_bytes()).hexdigest(),self.real_before)
            RESULTS[self._testMethodName]={'isolated_roots':[str(e.root) for e in self.envs],
                'inert_exchanges':sum(len(e.calls) for e in self.envs),'real_calls':0}
            for e in self.envs:e.close()
        finally:self.stack.close()
    def env(self,suffix=''):
        e=Environment(self._testMethodName+suffix);self.envs.append(e);return e

    def test_same_runner_three_stages_closed_unknown_preserved_and_missing_not_zero(self):
        e=self.env();metadata=e.record.metadata_json
        with patch.object(op.controller,'execute_unit',wraps=op.controller.execute_unit) as execute, \
             patch.object(op.http.HTTPAttempt,'exchange',autospec=True,side_effect=op.http.HTTPAttempt.exchange) as exchange:
            report=op._execute(e.entry,transport=e.transport)
        self.assertEqual(execute.call_count,1);self.assertEqual(exchange.call_count,3)
        self.assertEqual(len(e.calls),3);self.assertEqual(len(e.suppliers),3)
        self.assertEqual(report['request_states'],{'accepted':3});self.assertEqual(report['missing_slots'],0)
        self.assertEqual(report['review_coverage']['unresolved_or_missing'],2)
        self.assertTrue(all(r['level'] is None for r in report['review_coverage']['observations']))
        self.assertIsNone(report['overall_score']);self.assertIsNone(report['category_scores'])
        self.assertEqual(archive.report(e.uid),report)
        snap=e.store().snapshot()
        for table,rows in e.before['tables'].items():
            self.assertEqual({k:snap['tables'][table][k] for k in rows},rows)
        self.assertEqual(e.record.metadata_json,metadata);self.assertEqual(snap['accounting']['combined_usd'],'43.923258')
        self.assertEqual(e.record.metadata_json,e.base.record.metadata_json)
        self.assertNotIn('minimax::synthetic-mm',json.loads(e.record.metadata_json)['model_aliases'])
        for name,handle in e.base.record.handles.items():self.assertIs(e.record.handles[name],handle)
        self.assertFalse(snap['accounting']['child_counted_twice'])
        self.assertTrue(snap['accounting']['original_five_dollar_reservation_retained'])
        self.assertEqual(json.loads(e.calls[1]['input'])['item']['answer']['text'],json.loads(e.calls[2]['messages'][1]['content'])['item']['answer']['text'])
        self.assertNotIn('component_result',e.calls[2]['messages'][1]['content'])

    def test_renamed_grant_cannot_replay_completed_or_unknown_work(self):
        e=self.env();store,u=e.start();e.complete(store,u)
        close_unit(store,u)
        parent=s.frozen_parent(store.snapshot());prior=e.plan
        e.build(uid=e.uid+'-renamed',parent=parent)
        self.assertEqual(e.plan['manifest']['rows'],prior['manifest']['rows'])
        store,u=e.start()
        with self.assertRaisesRegex(ValueError,'Consumed|consumed'):store.claim(u,*e.args(store))
        self.assertEqual(len(store.snapshot()['tables']['requests']),2)

    def test_unknown_inside_new_unit_stops_no_resume(self):
        e=self.env();e.fault='timeout';report=op._execute(e.entry,transport=e.transport)
        self.assertEqual(report['request_states'],{'unknown':1});self.assertEqual(len(e.calls),1)
        self.assertEqual(report['missing_slots'],3);self.assertEqual(report['review_coverage']['unresolved_or_missing'],2)
        with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(e.entry,transport=e.transport)
        self.assertEqual(report['budget']['outer_usd'],'4.000000')

    def test_concurrent_claim_and_lost_ack_no_recreated_send(self):
        e=self.env();store,u=e.start();args=e.args(store);barrier=threading.Barrier(2)
        def claim(_):
            barrier.wait()
            try:return store.claim(u,*args)
            except (ValueError,BlockingIOError,c.atomic.Busy):return None
        with ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(claim,range(2)))
        self.assertEqual(sum(v is not None for v in r),1)
        lost=self.env('-lost');st,un=lost.start()
        with self.assertRaises(c.proven.CommitUncertain):st.claim(un,*lost.args(st),fault='after_commit')
        self.assertTrue(st.snapshot()['accounting']['pending_acknowledgements'])
        reopened=lost.store();self.assertFalse(reopened.permits)
        with self.assertRaises(ValueError):reopened.admit(lost.uid,lost.plan)
        self.assertFalse(lost.calls+lost.suppliers)

    def test_financial_uncertainty_stops_even_semantically_accepted(self):
        e=self.env();store,u=e.start();e.complete(store,u,fees=True)
        self.assertTrue(store.snapshot()['accounting']['financial_uncertainty'])
        with self.assertRaisesRegex(ValueError,'financial'):store.claim(u,*e.args(store,1))
        close_unit(store,u)
        with self.assertRaisesRegex(ValueError,'financially'):s.frozen_parent(store.snapshot())

    def test_active_uncertainty_or_parent_omission_not_carryable(self):
        e=self.env();store,u=e.start();r=store.claim(u,*e.args(store))
        with self.assertRaisesRegex(ValueError,'closures'):s.frozen_parent(store.snapshot())
        snap=deepcopy(e.before);snap['tables']['requests'][next(iter(snap['tables']['requests']))]['state']='sent'
        with self.assertRaisesRegex(ValueError,'Active delivery'):s.frozen_parent(snap)
        bad=deepcopy(e.plan);bad['new_grant']['parent']['tables']['requests']={}
        with self.assertRaisesRegex(ValueError,'omits'):s.carry_guard(e.before,bad)

    def test_send_rechecks_no_resend_and_deadline(self):
        e=self.env();store,u=e.start();args=e.args(store);r=store.claim(u,*args)
        # Inject a changed trusted exclusion *read*, not change sealed evidence.
        original=s.exclusions
        def excluded(record,plan):
            h=original(record,plan);h['blocked_payload'].append(p.sha(args[1]['payload']));return h
        with patch.object(s,'exclusions',side_effect=excluded),self.assertRaisesRegex(ValueError,'Consumed finite-history'):
            store.dispatch(r,args[2])
        self.assertFalse(e.calls+e.suppliers)
        other=self.env('-send');st,un=other.start();a=other.args(st);r=st.claim(un,*a);send=st.dispatch(r,a[2])
        with patch.object(s,'exclusions',side_effect=lambda record,plan:{**original(record,plan),'blocked_payload':[p.sha(a[1]['payload'])]}), \
             self.assertRaisesRegex(ValueError,'Consumed finite-history'):
            st.consume_send(send,a[2])
        self.assertEqual(next(r for r in st.snapshot()['tables']['requests'].values() if r['unit']==other.uid)['state'],'dispatched')
        expired=self.env('-expired');st,un=expired.start();a=expired.args(st);r=st.claim(un,*a)
        expired.base.base.at[0]+=timedelta(hours=1)
        with self.assertRaisesRegex(ValueError,'expired'):st.dispatch(r,a[2])

    def test_old_payload_and_incomplete_scope_block_without_release(self):
        e=self.env();snap=e.store().snapshot();row=e.plan['manifest']['rows'][0]
        old=next(iter(e.before['tables']['requests'].values()))
        with self.assertRaisesRegex(ValueError,'Consumed|consumed'):
            s.no_resend(e.record,snap,e.plan,row,old['context'])
        bad=deepcopy(e.plan);bad['new_grant']['parent']['tables']['units'][e.old_uid]['reserve']-=1
        with self.assertRaisesRegex(ValueError,'Immutable'):s.carry_guard(snap,bad)
        overflow=deepcopy(e.before)
        overflow['tables']['requests'][old['id']]['exposure']=overflow['tables']['units'][e.old_uid]['reserve']+1
        with self.assertRaisesRegex(ValueError,'overflow'):s.frozen_parent(overflow)
        financial=deepcopy(e.before);financial['accounting']['cap_exceeded']=True
        with self.assertRaisesRegex(ValueError,'financial'):s.carry_guard(financial,e.plan)
        pending=deepcopy(e.before);pending['accounting']['pending_acknowledgements']=['unacknowledged']
        with self.assertRaisesRegex(ValueError,'Unacknowledged'):s.carry_guard(pending,e.plan)
        self.assertEqual(e.store().snapshot(),snap)

    def test_pins_and_production_default_remain_closed(self):
        plan=json.loads((ROOT/'data/audit/semantic_unit_integration_v1_plan.json').read_text())
        for path,want in plan['prior_source_sha256'].items():
            self.assertEqual(hashlib.sha256((ROOT/plan['prior_archive_root']/path).read_bytes()).hexdigest(),want)
            self.assertTrue(c.experiments.source_matches(path,want))
        self.assertFalse(c._APPLICATION_INSTALLATIONS);self.assertFalse(op._PRODUCTION_OPERATORS)
        self.assertFalse(op._PRODUCTION_TRANSPORTS)
        with patch.object(c.sqlite3,'connect') as connect,self.assertRaises(PermissionError):op.run('ClinReason','not-admitted')
        connect.assert_not_called()

    def test_new_roles_need_separate_evidence_without_old_metadata_update(self):
        e=self.env();before=e.store().snapshot();plan=e.plan
        role=plan['new_grant']['role_source'];path=e.root/role['path']
        with path.open('a') as stream:stream.write(' ')
        with self.assertRaisesRegex(ValueError,'Grant evidence changed'):e.start()
        self.assertEqual(e.store().snapshot(),before)
        self.assertEqual(e.record.metadata_json,e.base.record.metadata_json)
        self.assertFalse(e.calls+e.suppliers)


if __name__=='__main__':unittest.main()
