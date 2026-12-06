"""One finite same-path acceptance, isolated stores and inert supplier/HTTP only."""
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sqlite3
import threading
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import shared_operator_v1 as op
from benchmark.partner_beta import shared_archive_v1 as archive
from tests import test_owned_coordinator_v1 as foundation
from tests.test_scoring_s36 import judgment

c=op.owned; x=c.experiments; ROOT=op.p.ROOT
RESULTS={}


def packet():
    return {'case_id':'MECHANICAL-EXPERIMENT-ONLY','case_content_hash':'0'*64,'language':'en','scoring_stage':'initial',
        'transcript':[{'role':'user','content':'State the test marker.'},{'role':'assistant','content':'The marker is blue.'}],
        'turn_labels':[{'stage_id':'initial','critical_requirements':['State the marker.'],'critical_errors':[]}],
        'criterion_anchors':[{'stage_id':'initial','requirement_index':1,'requirement':'State the marker.',
                             'met':'States the marker.','partial':'Mentions a marker.','missed':'No marker.'}],
        'level_definitions':{}}


class Environment:
    """Reuse the accepted storage installer, never its test methods/lifecycles."""
    def __init__(self,name,provider='google',fault=None,change=None,history_change=None,reserve='2.000000',generation_extra=None):
        proof=json.loads((ROOT/'data/audit/owned_coordinator_v1_verified.json').read_text())
        foundation.CONTEXT={'snapshot':proof['actual_budget']}
        self.base=foundation.Environment('experiment-'+name,reserves=(reserve,'2.000000'))
        foundation.CONTEXT=None
        self.root=self.base.root;self.uid=self.base.ids[0];self.project=self.base.project
        self.supplier_calls=0;self.http_calls=0;self.wires=[];self.fault=fault
        source=op.sources(); meta=c._load(self.base.record.metadata_json); history=meta['history']
        pkt=packet(); a={'account_ref':'synthetic-account-'+provider,'provider':provider,
            'endpoint':'https://synthetic-'+provider+'.invalid/v1/'+('interactions' if provider=='google' else 'chat/completions'),
            'model':'synthetic-judge-'+provider,'api_shape':'google_interactions' if provider=='google' else 'chat_completions',
            'supplier_handle':'synthetic-opaque'}
        accounts={'judge_first':a}; models={'judge_first':'resolved-synthetic-'+provider}
        meta['model_aliases']={provider+'::'+a['model']:models['judge_first'],'synthetic::saved-answer-model':'synthetic-candidate-canonical'}
        original={'family_id':pkt['case_id'],'language':'en','stage':'initial','candidate_provider':'synthetic',
                  'candidate_model':'saved-answer-model','judge_provider':provider,'judge_model':a['model'],
                  'job_id':'judge_first__'+pkt['case_id']+'__en__saved-answer-model__initial__'+a['model'],
                  'payload':{'model':a['model'],'synthetic_original_reference':name}}
        saved={'status':'accepted','split':'development','packet':pkt,'original_identity':original}
        original_ids=x.original_identity(saved,meta['model_aliases'],domain=self.base.record.domain);saved['historical_semantic']=original_ids['semantic']
        sp='data/audit/experimental-accepted-source.json'; foundation._write(self.root/sp,saved)
        settings={'generation':{'max_output_tokens':1024},'input_token_ceiling':100000,'billed_output_ceiling':1024,
                  'bound_evidence_sha256':op.p.sha({'synthetic_bounds':True})}
        settings['generation'].update(generation_extra or {})
        arms={'A':x.s36.instruction(ROOT,pkt),'B':x.variant.instruction(ROOT,pkt,protocol=x.variant.VERSION)}
        e={'version':x.VERSION,'study_id':'synthetic-study-'+name,
            'source':{'path':sp,'sha256':op.p.sha(saved),'packet_sha256':op.p.sha(pkt),
                      'answer_sha256':hashlib.sha256(pkt['transcript'][-1]['content'].encode()).hexdigest(),
                      'historical_semantic':saved['historical_semantic'],'original_logical':original_ids['logical'],'original_payload':original_ids['payload']},
            'settings':settings,'arms':{k:hashlib.sha256(v.encode()).hexdigest() for k,v in arms.items()},
            'slot_schedule':['A1','B1','B2','A2'],'account_sha256':op.p.sha(accounts),'model_identities':models,
            'maximum_usd':reserve,'expires_at':(self.base.at[0]+timedelta(hours=1)).isoformat(),'data_scope':list(c.DATA_SCOPE)}
        e['authorization']={k:deepcopy(e[k]) for k in ('study_id','source','settings','arms','slot_schedule','account_sha256',
                                                      'model_identities','maximum_usd','expires_at','data_scope')}
        ap='data/audit/experimental-authority.json';foundation._write(self.root/ap,e['authorization'])
        e['authority_source']={'path':ap,'sha256':op.p.sha(e['authorization'])};e['slots']=[]
        for sid in e['slot_schedule']:
            text=arms[sid[0]]
            payload={'model':a['model'],'system_instruction':text,'input':op.p.encoded(pkt),'store':False,'generation_config':settings['generation']} if provider=='google' else {
                'model':a['model'],'messages':[{'role':'system','content':text},{'role':'user','content':op.p.encoded(pkt)}],'max_tokens':1024}
            e['slots'].append({'slot_id':sid,'protocol':x.s36.VERSION if sid[0]=='A' else x.variant.VERSION,
                'wire_sha256':hashlib.sha256(op.p.encoded(payload).encode()).hexdigest(),'settings_sha256':op.p.sha(settings),
                'context':{'packet':pkt,'payload':payload,'model':a['model'],'provider':provider,'endpoint_descriptor':a['endpoint']}})
        e['grant_sha256']=op.p.sha(e)
        rows=[{'id':'experiment__'+e['grant_sha256']+'__'+s['slot_id'],'kind':'judge_first','stage':'initial','model':a['model'],
               'cell_id':pkt['case_id'],'experiment_slot':i,'dependencies':[]} for i,s in enumerate(e['slots'])]
        prices={'fixture_only':False,'observed_at':self.base.at[0].isoformat(),'expires_at':e['expires_at'],
                'judge_first':['0.10','0.20'],'reserve_multiplier':'1.30','reserve_fee_usd':'0.10','usage_fee_usd':'0.01',
                'fees_uncertainty_addressed':True,'source':'https://synthetic-price.invalid'}
        m={'fixture_only':False,'rows':rows,'cells':{pkt['case_id']:{'family_id':pkt['case_id'],'language':'en'}},
           'measurement_sha256':op.p.sha(e),'created_at':self.base.at[0].isoformat(),'deadline':e['expires_at'],
           'prices':prices,'judge_model':a['model'],'judge_endpoint':a['endpoint'],
           'experimental_settings':settings,'experimental_profile':{'endpoint':a['endpoint'],'auth_style':'google_api_key' if provider=='google' else 'bearer','model':a['model']},
           'config':{'adapter':{'model':'saved-not-generated','max_output_tokens':1024,'timeout_seconds':240,'max_response_bytes':2097152}},
           'operator_config':{'unit_max_calls':4,'intent_max_calls':4,'unit_cap_usd':reserve,'intent_cap_usd':reserve,'unit_seconds':3600}}
        plan={'version':c.VERSION,'project_id':self.project,'run_id':self.uid,'manifest':m,'accounts':accounts,'model_identities':models,
              'data_scope':list(c.DATA_SCOPE),'retries':0,'fallback':False,'resume':False,'sources_sha256':source,
              'history_sha256':op.p.sha(history),'experiment':e,
              'coverage':{'kind':'stage-experiment-no-headline','historical_scores_changed':False},
              'published_price_evidence':{'account_sha256':op.p.sha(a),'profile_sha256':op.p.sha(prices),'scope':self.base.record.domain,
                  'bounds_sha256':settings['bound_evidence_sha256'],'source_url':'https://synthetic-price.invalid','evidence_sha256':'a'*64},
              'binding':{'manifest_sha256':op.p.sha(m),'valid_until':e['expires_at']}}
        if history_change:history_change(history,plan)
        plan['history_sha256']=op.p.sha(history)
        if change:change(plan)
        meta['experimental_grants']={e['grant_sha256']:{k:v for k,v in e.items() if k!='grant_sha256'}}
        self.plan=plan
        owner=self
        def supplier(profile):
            owner.supplier_calls+=1
            assert profile==m['experimental_profile']
            return 'ISOLATED-NOT-A-REAL-CREDENTIAL'
        self.supplier=supplier
        self.record=replace(self.base.record,plans_json=op.p.encoded({self.uid:plan}),metadata_json=op.p.encoded(meta),
            source_json=op.p.encoded(source),handles=MappingProxyType({'synthetic-opaque':supplier}))
        with sqlite3.connect(self.root/c.OWNED) as db:
            db.execute('UPDATE meta SET value=? WHERE key=?',(self.record.metadata_json,'project'))
        c._ISOLATED_INSTALLATIONS[self.project]=self.record
        class Connection:
            def __init__(self,host,port=443,timeout=240):self.host=host
            def request(self,method,path,body=None,headers=None):
                owner.http_calls+=1;owner.wires.append((method,path,body,dict(headers)))
                expected='x-goog-api-key' if provider=='google' else 'Authorization'
                assert expected in headers and ('Authorization' if provider=='google' else 'x-goog-api-key') not in headers
                if fault=='timeout':raise TimeoutError('Synthetic delivery unknown')
            def getresponse(self):
                j=judgment(pkt);text=op.p.encoded(j)
                raw={'model':a['model'],'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
                     'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}} if provider=='google' else {
                     'model':a['model'],'choices':[{'finish_reason':'stop','message':{'content':text}}],
                     'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
                return op.http.MockResponse(op.p.encoded(raw).encode(),200,None)
            def close(self):pass
        self.entry=op._Entry(self.uid,self.record)
        self.transport=op._TransportAuthority(self.project,self.uid,op.p.encoded(accounts),self.record.handles,self.record.source_json,Connection)
        key=(self.project,self.uid);op._ISOLATED_BOUND_OPERATORS[key]=self.entry;op._ISOLATED_BOUND_TRANSPORTS[key]=self.transport
    def start(self):
        store=op.JoinedStore(self.record,c._ISOLATED_INSTALLATIONS)
        unit=store.admit(self.uid,self.plan);store.start(unit);return store,unit
    def args(self,slot=0):
        row=self.plan['manifest']['rows'][slot];return slot,x.context(self.plan,row),self.plan['accounts']['judge_first']
    def close(self):
        c._ISOLATED_INSTALLATIONS.pop(self.project,None)
        op._ISOLATED_BOUND_OPERATORS.pop((self.project,self.uid),None);op._ISOLATED_BOUND_TRANSPORTS.pop((self.project,self.uid),None)


class IntegrationTests(unittest.TestCase):
    def setUp(self):self.envs=[]
    def env(self,name,**kwargs):
        e=Environment(self._testMethodName+'-'+name,**kwargs);self.envs.append(e);return e
    def tearDown(self):
        RESULTS[self._testMethodName]={'isolated_roots':[str(e.root) for e in self.envs],
            'inert_http_calls':sum(e.http_calls for e in self.envs),'inert_supplier_calls':sum(e.supplier_calls for e in self.envs)}
        for e in self.envs:e.close()
    def test_01_same_path_account_bound_exchange_and_reopen(self):
        for provider in ('google','minimax'):
            e=self.env(provider,provider=provider)
            with patch.object(op.http.HTTPAttempt,'exchange',autospec=True,side_effect=op.http.HTTPAttempt.exchange) as attempt:
                report=op._execute(e.entry,transport=e.transport)
            self.assertEqual(attempt.call_count,4);self.assertEqual(e.http_calls,4);self.assertEqual(e.supplier_calls,4)
            self.assertEqual(report['request_states'],{'accepted':4});self.assertEqual(report['missing_slots'],0)
            self.assertIsNone(report['overall_score']);self.assertEqual(archive.report(e.uid),report)
            self.assertEqual(e.wires[0][2],e.wires[3][2]);self.assertEqual(e.wires[1][2],e.wires[2][2])
            package,_=op.paths(e.uid)
            self.assertNotIn('ISOLATED-NOT-A-REAL-CREDENTIAL',(package/'exchange-events.jsonl').read_text())
            with self.assertRaisesRegex(ValueError,'Consumed'):op._execute(e.entry,transport=e.transport)
    def test_02_exact_scope_and_supplier_binding(self):
        e=self.env('scope');s,u=e.start();args=e.args();bad=deepcopy(args[1]);bad['payload']['model']='changed'
        with self.assertRaisesRegex(ValueError,'Payload/settings'):s.claim(u,0,bad,args[2])
        badaccount={**args[2],'account_ref':'synthetic-another'}
        with self.assertRaisesRegex(ValueError,'Payload/settings'):s.claim(u,args[0],args[1],badaccount)
        e.transport=replace(e.transport,supplier_handles={'synthetic-opaque':lambda p:'OTHER'})
        op._ISOLATED_BOUND_TRANSPORTS[(e.project,e.uid)]=e.transport
        runtime=op.Runtime(e.entry,s,e.transport);op._RUNNING[e.uid]=runtime
        try:
            with self.assertRaisesRegex(ValueError,'supplier/account'):runtime.admit()
        finally:op._RUNNING.pop(e.uid,None)
        mm=self.env('extra',provider='minimax',generation_extra={'temperature':0.5})
        with self.assertRaisesRegex(ValueError,'Unsupported generation'):mm.start()
        self.assertEqual(e.supplier_calls+mm.supplier_calls,0)
    def test_03_finite_slots_and_historical_exclusions(self):
        for field in ('blocked_logical','blocked_payload','blocked_semantic'):
            def block(h,p,field=field):
                row=p['manifest']['rows'][0]
                value=c.policy.logical_id(row['id']) if field=='blocked_logical' else (op.p.sha(x.context(p,row)['payload']) if field=='blocked_payload' else p['experiment']['source']['historical_semantic'])
                h[field].append(value)
            e=self.env(field,history_change=block);s,u=e.start()
            with self.assertRaises(ValueError):s.claim(u,*e.args())
            self.assertEqual(s.snapshot()['tables']['requests'],{})
        e=self.env('bounds');s,u=e.start()
        with self.assertRaisesRegex(ValueError,'slot'):s.claim(u,4,e.args()[1],e.args()[2])
        with self.assertRaisesRegex(ValueError,'order'):s.claim(u,*e.args(1))
    def test_04_concurrent_duplicate_claim(self):
        e=self.env('race');s,u=e.start();barrier=threading.Barrier(2)
        def claim():
            barrier.wait()
            try:return s.claim(u,*e.args())
            except (ValueError,BlockingIOError,c.atomic.Busy):return None
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:claim(),range(2)))
        self.assertEqual(sum(r is not None for r in results),1)
        self.assertEqual(len(s.snapshot()['tables']['requests']),1);self.assertEqual(e.http_calls,0)
    def test_05_unknown_and_lost_ack_retained(self):
        e=self.env('unknown',fault='timeout');report=op._execute(e.entry,transport=e.transport)
        self.assertEqual(report['request_states'],{'unknown':1});self.assertEqual(report['missing_slots'],4)
        self.assertEqual(report['budget']['outer_usd'],'2.000000');self.assertTrue(report['budget']['original_five_dollar_reservation_retained'])
        self.assertEqual(archive.report(e.uid),report);self.assertEqual(e.http_calls,1)
        lost=self.env('lost');s,u=lost.start()
        with self.assertRaises(c.proven.CommitUncertain):s.claim(u,*lost.args(),fault='after_commit')
        snap=s.snapshot();self.assertEqual(len(snap['tables']['requests']),1)
        self.assertTrue(snap['accounting']['pending_acknowledgements']);self.assertEqual(snap['accounting']['outer_usd'],'2.000000')
        reopened=c._resolve(c._ISOLATED_INSTALLATIONS,lost.project)
        self.assertEqual(reopened.permits,{});self.assertEqual(lost.http_calls+lost.supplier_calls,0)
    def test_06_budget_deadline_and_source_drift(self):
        e=self.env('budget',reserve='11.000000')
        with self.assertRaisesRegex(ValueError,'cap exhausted'):e.start()
        expired=self.env('expired');s,u=expired.start();expired.base.at[0]+=timedelta(hours=1)
        with self.assertRaisesRegex(ValueError,'expired'):s.claim(u,*expired.args())
        drift=self.env('drift');s,u=drift.start();path=drift.root/drift.plan['experiment']['source']['path']
        with path.open('a') as stream:stream.write(' ')
        # Canonical JSON source identity is deliberate; alter substantive accepted status.
        obj=json.loads(path.read_text());obj['status']='unknown'
        with path.open('w') as stream:json.dump(obj,stream)
        with self.assertRaisesRegex(ValueError,'provenance'):s.claim(u,*drift.args())
        self.assertEqual(s.snapshot()['tables']['requests'],{})
    def test_07_empty_production_and_incomplete_history(self):
        with patch.object(c,'_read_file') as read,patch.object(c.sqlite3,'connect') as sql:
            with self.assertRaises(PermissionError):op.run('ClinReason','not-admitted')
            read.assert_not_called();sql.assert_not_called()
        e=self.env('incomplete',history_change=lambda h,p:h.update(complete=False))
        with patch.object(c.sqlite3,'connect') as sql:
            with self.assertRaisesRegex(ValueError,'Incomplete'):c._resolve(c._ISOLATED_INSTALLATIONS,e.project)
            sql.assert_not_called()
        self.assertFalse(op._PRODUCTION_OPERATORS);self.assertFalse(op._PRODUCTION_TRANSPORTS);self.assertFalse(c._APPLICATION_INSTALLATIONS)
    def test_08_prior_sources_and_defaults_preserved(self):
        plan=json.loads((ROOT/x.PLAN).read_text())
        for path,want in plan['prior_source_sha256'].items():self.assertEqual(op.p.digest(ROOT/(x.PRIOR+path)),want)
        self.assertEqual(op.p.digest(ROOT/'benchmark/partner_beta/gated_http_v1.py'),plan['prior_source_sha256']['benchmark/partner_beta/gated_http_v1.py'])
        self.assertEqual(op.p.digest(ROOT/'benchmark/scoring_s36.py'),'c6bf345cadd1afd9aea25ecb89069159cd084fdb6b540f9dd25f4299495dbe03')
        from scripts.beta_status_v1 import status
        value=status();self.assertEqual(value['production']['activation'],'closed')
        self.assertFalse(value['domains']['saved_measured']['missing_is_zero'])
        self.assertEqual(value['domains']['saved_measured']['counts']['missing_criterion_positions'],3)
