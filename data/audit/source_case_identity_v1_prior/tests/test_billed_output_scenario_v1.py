"""Pure validator/quote/evaluator checks: no installation, store or transport."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import tempfile
from types import MappingProxyType
import unittest
from unittest.mock import patch

from benchmark.partner_beta import experimental_slots_v1 as x
from benchmark.partner_beta import owned_coordinator_v1 as owned
from tests.test_scoring_s36 import judgment

p=x.p
ROOT=p.ROOT
CALLBACK_COUNTS={}


class BilledScenarioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack=ExitStack(); cls.blocked={}
        for target in ('socket.socket','socket.create_connection','http.client.HTTPSConnection',
                       'sqlite3.connect','benchmark.local_settings.read_setting',
                       'benchmark.providers.http_json.post_json',
                       'benchmark.partner_beta.canonical_contract_v2.current_snapshot',
                       'benchmark.partner_beta.saved_judge_v2.secure_credential',
                       'benchmark.partner_beta.saved_extension_v1.secure_credential',
                       'benchmark.partner_beta.gated_http_v1.HTTPAttempt.exchange'):
            cls.blocked[target]=cls.stack.enter_context(patch(target,side_effect=AssertionError('Forbidden offline callback: '+target)))
        cls.prep=json.loads((ROOT/'data/proposals/triage_component_probe_preparation_v1.json').read_text())
        cls.preservation=json.loads((ROOT/'data/audit/billed_output_scenario_v1_plan.json').read_text())
        cls.pins=cls.preservation['protected_sha256']
        assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in cls.pins.items())

    @classmethod
    def tearDownClass(cls):
        try:
            CALLBACK_COUNTS.update({n:m.call_count for n,m in cls.blocked.items()})
            assert not any(CALLBACK_COUNTS.values())
            assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in cls.pins.items())
        finally:
            cls.stack.close()

    def build(self,provider='google',billed=32768,basis=False,*,bind_basis=True,model=None,generation=None):
        """Construct an unregistered in-memory record with private evidence files.

        The synthetic history domain proves only validator mechanics. It is never
        put in any installation catalogue, admitted, claimed or used to send.
        """
        tmp=tempfile.TemporaryDirectory(prefix='clinreason-billing-contract-');self.addCleanup(tmp.cleanup)
        root=Path(tmp.name).resolve(); now=datetime(2026,11,10,17,tzinfo=timezone.utc)
        def write(name,value):
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(p.encoded(value));return name
        def forbidden_supplier(_):raise AssertionError('Supplier must never be called')
        uid='mechanical-only';project='isolated-owned-billing-contract';domain='isolated-synthetic-no-real-novelty'
        pkt=deepcopy(self.prep['source']['packet'])
        account={'account_ref':'synthetic-billing-test','provider':provider,
                 'endpoint':'https://billing-test.invalid/'+('interactions' if provider=='google' else 'chat/completions'),
                 'model':model or ('gemini-3.8-flash' if provider=='google' else 'MiniMax-M3'),
                 'api_shape':'google_interactions' if provider=='google' else 'chat_completions',
                 'supplier_handle':'inert-never-invoked'}
        models={'judge_first':'mechanical-resolved-judge'}; accounts={'judge_first':account}
        aliases={'google::gemini-3.5-flash-lite':'mechanical-candidate','google::gemini-3.8-flash':'mechanical-original-judge',
                 provider+'::'+account['model']:models['judge_first']}
        original_payload=json.loads((ROOT/(self.prep['source']['first']['path']+'/payload.json')).read_text())
        original={'family_id':pkt['case_id'],'language':'en','stage':'initial','candidate_provider':'google',
                  'candidate_model':'gemini-3.5-flash-lite','judge_provider':'google','judge_model':'gemini-3.8-flash',
                  # Synthetic source identity for this unregistered mechanical
                  # record, NOT the accepted historical job. Real family IDs
                  # and language-specific case IDs need a separate exact binding.
                  'job_id':'judge_first__'+pkt['case_id']+'__en__gemini-3.5-flash-lite__initial__gemini-3.8-flash',
                  'payload':original_payload}
        source={'status':'accepted','split':'development','packet':pkt,'original_identity':original}
        ids=x.original_identity(source,aliases);source['historical_semantic']=ids['semantic']
        source_path=write('data/audit/source.json',source)
        history={'version':owned.VERSION,'domain':domain,'complete':True,'blocked_logical':[ids['logical']],
                 'blocked_payload':[ids['payload']],'blocked_semantic':[ids['semantic']]}
        history_path=write('data/audit/synthetic-history.json',history)
        history['sources_sha256']={history_path:hashlib.sha256((root/history_path).read_bytes()).hexdigest()}
        settings={'generation':generation or ({'max_output_tokens':32768,'thinking_level':'medium'} if provider=='google' else {'max_output_tokens':32768}),
                  'input_token_ceiling':50992,'billed_output_ceiling':billed,'bound_evidence_sha256':'b'*64}
        if basis:
            settings['billed_output_basis']=x.google_billed_basis();settings['bound_evidence_sha256']=p.sha(settings['billed_output_basis'])
            for path,want in settings['billed_output_basis']['source_files_sha256'].items():
                raw=(ROOT/path).read_bytes();assert hashlib.sha256(raw).hexdigest()==want
                target=root/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        scope=list(owned.DATA_SCOPE);deadline=(now+timedelta(hours=1)).isoformat()
        instructions={'A':x.s36.instruction(ROOT,pkt),'B':x.variant.instruction(ROOT,pkt,protocol=x.variant.VERSION)}
        e={'version':x.VERSION,'study_id':'mechanical-validation-only','source_reuse_policy':x.SOURCE_DATA_POLICY,
           'source':{'path':source_path,'sha256':p.sha(source),'packet_sha256':p.sha(pkt),
                     'answer_sha256':hashlib.sha256(pkt['transcript'][-1]['content'].encode()).hexdigest(),
                     'historical_semantic':ids['semantic'],'original_logical':ids['logical'],'original_payload':ids['payload']},
           'settings':settings,'arms':{a:hashlib.sha256(t.encode()).hexdigest() for a,t in instructions.items()},
           'slot_schedule':['A1','B1','B2','A2'],'account_sha256':p.sha(accounts),'model_identities':models,
           'maximum_usd':'2.000000','expires_at':deadline,'data_scope':scope}
        e['authorization']={k:deepcopy(e[k]) for k in ('study_id','source','settings','arms','slot_schedule','account_sha256',
                              'model_identities','maximum_usd','expires_at','data_scope','source_reuse_policy')}
        if not bind_basis:e['authorization']['settings'].pop('billed_output_basis',None)
        authority_path=write('data/audit/authority.json',e['authorization'])
        e['authority_source']={'path':authority_path,'sha256':p.sha(e['authorization'])};e['slots']=[]
        for sid in e['slot_schedule']:
            instruction=instructions[sid[0]]
            payload={'model':account['model'],'system_instruction':instruction,'input':p.encoded(pkt),'store':False,
                     'generation_config':settings['generation']} if provider=='google' else {
                     'model':account['model'],'messages':[{'role':'system','content':instruction},{'role':'user','content':p.encoded(pkt)}],
                     'max_tokens':settings['generation']['max_output_tokens']}
            e['slots'].append({'slot_id':sid,'protocol':x.s36.VERSION if sid[0]=='A' else x.variant.VERSION,
                'wire_sha256':p.sha(payload),'settings_sha256':p.sha(settings),
                'context':{'packet':pkt,'payload':payload,'model':account['model'],'provider':provider,'endpoint_descriptor':account['endpoint']}})
        e['grant_sha256']=p.sha(e)
        prices={'judge_first':['0.75','3.75'],'reserve_multiplier':'1.30','reserve_fee_usd':'0.10','usage_fee_usd':'0.01',
                'fees_uncertainty_addressed':True,'observed_at':now.isoformat(),'expires_at':deadline}
        m={'operator_config':{'unit_max_calls':4,'intent_max_calls':4,'unit_cap_usd':'2.000000','intent_cap_usd':'2.000000','unit_seconds':3600},
           'rows':[{'id':'experiment__'+e['grant_sha256']+'__'+s['slot_id'],'kind':'judge_first','stage':'initial',
                    'model':account['model'],'cell_id':pkt['case_id'],'experiment_slot':i,'dependencies':[]} for i,s in enumerate(e['slots'])],
           'experimental_settings':settings,'experimental_profile':{'endpoint':account['endpoint'],
                 'auth_style':'google_api_key' if provider=='google' else 'bearer','model':account['model']},
           'judge_model':account['model'],'judge_endpoint':account['endpoint'],'prices':prices,'created_at':now.isoformat(),'deadline':deadline}
        sources={x.SELF:hashlib.sha256((ROOT/x.SELF).read_bytes()).hexdigest()}
        plan={'version':owned.VERSION,'run_id':uid,'project_id':project,'data_scope':scope,'history_sha256':p.sha(history),
              'manifest':m,'experiment':e,'accounts':accounts,'model_identities':models,'sources_sha256':sources,
              'retries':0,'fallback':False,'resume':False,'coverage':{'kind':'stage-experiment-no-headline','historical_scores_changed':False},
              'binding':{'manifest_sha256':p.sha(m),'valid_until':deadline},
              'published_price_evidence':{'account_sha256':p.sha(account),'profile_sha256':p.sha(prices),'scope':domain,
                 'bounds_sha256':settings['bound_evidence_sha256'],'source_url':'https://mechanical-evidence.invalid','evidence_sha256':'c'*64}}
        metadata={'history':history,'model_aliases':aliases,'experimental_grants':{e['grant_sha256']:{k:v for k,v in e.items() if k!='grant_sha256'}}}
        record=owned._Installation(project,root,0,'{}',p.encoded(metadata),p.encoded({uid:plan}),p.encoded(sources),
                                   MappingProxyType({'inert-never-invoked':forbidden_supplier}),lambda:now,domain)
        return record,uid,plan,now

    def response(self,plan,**changes):
        m=plan['manifest'];row=m['rows'][0];ctx=x.context(plan,row);google=ctx['provider']=='google'
        usage={'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150} if google else {
               'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}
        text=p.encoded(judgment(ctx['packet']))
        raw={'model':row['model'],'usage':usage}
        if google:raw.update(status='completed',steps=[{'type':'model_output','content':[{'type':'text','text':text}]}])
        else:raw['choices']=[{'finish_reason':'stop','message':{'content':text}}]
        raw.update(changes)
        return m,row,ctx,{'http_status':200,'raw':p.encoded(raw).encode()}

    def test_01_old_equal_limits_and_provider_behavior(self):
        for provider in ('google','minimax'):
            args=self.build(provider);self.assertEqual(x.validate(*args),args[2])
            m,row,ctx,response=self.response(args[2]);q=x.quote(m,row,ctx)
            self.assertEqual(q['maximum_usd'],'0.309462')
            value,bill,failure,_=x.evaluate(m,row,ctx,response)
            self.assertIsNotNone(value);self.assertIsNone(failure);self.assertFalse(bill['unexpected'])
            self.assertEqual(bill['token_estimate_usd'],'0.000263')
            self.assertEqual(bill['estimated_reserved_usd'],'0.010342')

    def test_02_independently_bound_google_scenario_identical_wire(self):
        old=self.build();new=self.build(billed=65536,basis=True)
        self.assertEqual(x.validate(*new),new[2])
        before=old[2]['experiment'];after=new[2]['experiment']
        self.assertNotEqual(before['grant_sha256'],after['grant_sha256'])
        for a,b in zip(before['slots'],after['slots']):
            self.assertEqual(a['context']['payload'],b['context']['payload'])
            self.assertEqual(a['wire_sha256'],b['wire_sha256'])
            self.assertEqual(b['wire_sha256'],self.prep['arms'][b['slot_id'][0]]['wire_sha256'])
            self.assertEqual(b['context']['payload']['generation_config']['max_output_tokens'],32768)
        m,row,ctx,_=self.response(new[2]);q=x.quote(m,row,ctx)
        self.assertEqual(q['maximum_usd'],'0.469206');self.assertEqual(q['output_scenario'],65536)
        self.assertEqual(p.dollars(4*p.ticks(q['maximum_usd'])),'1.876824')
        self.assertFalse(q['invoice_verified'])

    def test_03_under_bound_unsupported_unbound_and_drift_deny(self):
        cases=[{'billed':32767,'basis':True},{'billed':65536},
               {'provider':'minimax','billed':65536,'basis':True},
               {'model':'unverified-model','billed':65536,'basis':True},
               {'billed':65536,'basis':True,'generation':{'max_output_tokens':32768,'thinking_level':'high'}},
               {'billed':65536,'basis':True,'bind_basis':False},
               {'billed':True},{'generation':{'max_output_tokens':32768.0,'thinking_level':'medium'}}]
        for kwargs in cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):x.validate(*self.build(**kwargs))
        args=self.build(billed=65536,basis=True)
        path=args[0].root/'data/audit/saved_judge_live_v2_price.json';path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'Saved billed scenario documentation changed'):x.validate(*args)
        args=self.build(billed=65536,basis=True);args[2]['experiment']['settings']['billed_output_ceiling']=65537
        with self.assertRaisesRegex(ValueError,'Exact installed experiment'):x.validate(*args)

    def test_04_usage_limits_uncertainty_and_malformed_usage(self):
        plan=self.build(billed=65536,basis=True)[2]
        for usage in ({'total_input_tokens':100,'total_output_tokens':40000,'total_thought_tokens':0,'total_tokens':40100},
                      {'total_input_tokens':100,'total_output_tokens':10,'total_thought_tokens':65527,'total_tokens':65637},
                      {'total_input_tokens':50993,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':51043}):
            value,bill,failure,_=x.evaluate(*self.response(plan,usage=usage))
            self.assertIsNotNone(value);self.assertIsNone(failure);self.assertTrue(bill['unexpected'])
        for flag in (True,'unknown',None):
            self.assertTrue(x.evaluate(*self.response(plan,fees_uncertain=flag))[1]['unexpected'])
        bad_usage=[{}, {'total_input_tokens':100,'total_output_tokens':True,'total_thought_tokens':49,'total_tokens':150},
                   {'total_input_tokens':100,'total_output_tokens':-10,'total_thought_tokens':60,'total_tokens':150},
                   {'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':149}]
        for usage in bad_usage:
            value,bill,failure,_=x.evaluate(*self.response(plan,usage=usage))
            self.assertIsNone(value);self.assertIsNone(bill);self.assertEqual(failure,'format')
        self.assertIsNone(x.evaluate(*self.response(plan,model='unattributable-model'))[1])
        m,row,ctx,response=self.response(plan);response['http_status']=429
        self.assertTrue(x.evaluate(m,row,ctx,response)[1]['unexpected'])
        self.assertFalse(x.evaluate(*self.response(plan))[1]['unexpected'])

    def test_05_archive_and_saved_category_missing_discovery_unchanged(self):
        prior=self.preservation['prior_source_sha256'][x.SELF]
        self.assertTrue(x.source_matches(x.SELF,prior))
        self.assertFalse(x.source_matches(x.SELF,'0'*64))
        from scripts.beta_status_v1 import status,inspect_family
        report=status(); measured=report['domains']['saved_measured']
        self.assertEqual(measured['counts']['gemini_accepted_criteria'],105)
        self.assertEqual(measured['unavailable_update']['criterion_positions'],3)
        self.assertIsNone(measured['overall']['gemini']['point'])
        self.assertIsNone(measured['categories']['triage']['gemini']['point'])
        self.assertFalse(measured['eligible_ranking'])
        detail=inspect_family('HC-MT-TRIAGE-018','zh-Hans')
        self.assertEqual(sum(r['gemini_status'] is None for r in detail['criteria']),3)
        self.assertFalse(detail['measurement_limits']['subset_headline_computed'])
        self.assertEqual(report['domains']['synthetic_demonstration']['pairs'],14)
        self.assertFalse(report['domains']['synthetic_demonstration']['feeds_scorer'])


if __name__=='__main__':unittest.main()
