"""New offline tests of the exact scoped history path. No provider dispatch."""
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch

from tests.test_account_bound_experiment_v1 import Environment, foundation
from benchmark.partner_beta import owned_coordinator_v1 as c

x=c.experiments; ROOT=c.p.ROOT


class ExactEnvironment(Environment):
    def __init__(self, name):
        super().__init__('finite-history-'+name)
        plan=self.plan; e=plan['experiment']; m=plan['manifest']
        self.meta=c._load(self.record.metadata_json)
        proof=json.loads((ROOT/c.FINITE_HISTORY_PROOF).read_text())
        prep=json.loads((ROOT/proof['preparation']['path']).read_text())
        self.proof=proof
        copies={c.FINITE_HISTORY_PROOF:c.FINITE_HISTORY_SHA,**proof['evidence_sha256'],
                **x.google_billed_basis()['source_files_sha256']}
        for path,want in copies.items():
            raw=(ROOT/path).read_bytes();assert hashlib.sha256(raw).hexdigest()==want
            out=self.root/path;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(raw)
        account=plan['accounts']['judge_first'];account['model']='gemini-3.8-flash'
        self.meta['model_aliases']={'google::gemini-3.8-flash':'isolated-google-judge',
                                   'google::gemini-3.5-flash-lite':'isolated-google-candidate'}
        plan['model_identities']={'judge_first':'isolated-google-judge'}
        original_payload=json.loads((ROOT/(prep['source']['first']['path']+'/payload.json')).read_text())
        saved={'status':'accepted','split':'development','packet':prep['source']['packet'],
            'case_identity':x.language_case_identity('HC-MT-TRIAGE-019','en'),
            'original_identity':{'family_id':'HC-MT-TRIAGE-019','language':'en','stage':'initial',
                'candidate_provider':'google','candidate_model':'gemini-3.5-flash-lite',
                'judge_provider':'google','judge_model':'gemini-3.8-flash',
                'job_id':prep['source']['first']['job_id'],'payload':original_payload}}
        ids=x.original_identity(saved,self.meta['model_aliases'],domain=self.record.domain)
        saved['historical_semantic']=ids['semantic']
        self.source=saved
        sp='data/audit/exact-public-source.json';foundation._write(self.root/sp,saved)
        e['source']={'path':sp,'sha256':c.p.sha(saved),'packet_sha256':proof['source_packet_sha256'],
            'answer_sha256':proof['source_answer_sha256'],'historical_semantic':ids['semantic'],
            'original_logical':ids['logical'],'original_payload':ids['payload']}
        e['source_reuse_policy']=x.SOURCE_DATA_POLICY
        basis=x.google_billed_basis()
        settings={'generation':{'max_output_tokens':32768,'thinking_level':'medium'},
            'input_token_ceiling':50992,'billed_output_ceiling':65536,
            'bound_evidence_sha256':c.p.sha(basis),'billed_output_basis':basis}
        e['settings']=settings;e['account_sha256']=c.p.sha(plan['accounts'])
        e['model_identities']=plan['model_identities']
        e['arms']={arm:hashlib.sha256(v['payload']['system_instruction'].encode()).hexdigest() for arm,v in prep['arms'].items()}
        e['slots']=[]
        for sid in e['slot_schedule']:
            payload=deepcopy(prep['arms'][sid[0]]['payload'])
            e['slots'].append({'slot_id':sid,'protocol':x.s36.VERSION if sid[0]=='A' else x.variant.VERSION,
                'wire_sha256':c.p.sha(payload),'settings_sha256':c.p.sha(settings),
                'context':{'packet':saved['packet'],'payload':payload,'model':account['model'],
                    'provider':'google','endpoint_descriptor':account['endpoint']}})
        e['authorization']={k:deepcopy(e[k]) for k in ('study_id','source','settings','arms','slot_schedule',
            'account_sha256','model_identities','maximum_usd','expires_at','data_scope','source_reuse_policy')}
        ap='data/audit/exact-public-authority.json';foundation._write(self.root/ap,e['authorization'])
        e['authority_source']={'path':ap,'sha256':c.p.sha(e['authorization'])}
        e['grant_sha256']=c.p.sha({k:v for k,v in e.items() if k!='grant_sha256'})
        m['rows']=[{'id':'experiment__'+e['grant_sha256']+'__'+s['slot_id'],'kind':'judge_first','stage':'initial',
            'model':account['model'],'cell_id':saved['packet']['case_id'],'experiment_slot':i,'dependencies':[]}
            for i,s in enumerate(e['slots'])]
        m.update(experimental_settings=settings,judge_model=account['model'],measurement_sha256=c.p.sha(e))
        m['experimental_profile']['model']=account['model']
        plan['binding']['manifest_sha256']=c.p.sha(m)
        plan['published_price_evidence'].update(account_sha256=c.p.sha(account),bounds_sha256=settings['bound_evidence_sha256'])
        history=self.meta['history'];history['complete']=False
        history['sources_sha256'].update({c.FINITE_HISTORY_PROOF:c.FINITE_HISTORY_SHA,**proof['evidence_sha256']})
        records={path:json.loads((self.root/path).read_text()) for path in proof['evidence_sha256']}
        self.required=c._finite_history_blocks(proof,records)
        history.update({key:sorted(values) for key,values in self.required.items()})
        history['finite_scope']={'version':c.FINITE_HISTORY,'proof_sha256':c.FINITE_HISTORY_SHA,'grant_sha256':e['grant_sha256']}
        self.meta['experimental_grants']={e['grant_sha256']:{k:v for k,v in e.items() if k!='grant_sha256'}}
        self.refresh()

    def refresh(self):
        self.plan['history_sha256']=c.p.sha(self.meta['history'])
        self.record=replace(self.record,metadata_json=c.p.encoded(self.meta),plans_json=c.p.encoded({self.uid:self.plan}))
        with sqlite3.connect(self.root/c.OWNED) as db:
            db.execute('UPDATE meta SET value=? WHERE key=?',(self.record.metadata_json,'project'))
        c._ISOLATED_INSTALLATIONS[self.project]=self.record

    def start(self):
        store=c._resolve(c._ISOLATED_INSTALLATIONS,self.project)
        unit=store.admit(self.uid,self.plan);store.start(unit);return store,unit


class FiniteHistoryTests(unittest.TestCase):
    def setUp(self):
        self.environments=[];self.stack=ExitStack();self.no_calls=[]
        for target in ('socket.socket','socket.create_connection','http.client.HTTPSConnection',
                       'benchmark.local_settings.read_setting'):
            self.no_calls.append(self.stack.enter_context(patch(target,side_effect=AssertionError('Offline only'))))
    def tearDown(self):
        try:
            self.assertFalse(any(mock.call_count for mock in self.no_calls))
            for env in self.environments:
                self.assertEqual(env.http_calls+env.supplier_calls,0);env.close()
        finally:self.stack.close()
    def env(self, suffix=''):
        env=ExactEnvironment(self._testMethodName+suffix);self.environments.append(env);return env

    def test_exact_opt_in_reaches_same_claim_without_global_relabel(self):
        env=self.env();store,unit=env.start();request=store.claim(unit,*env.args())
        snap=store.snapshot()
        self.assertFalse(c._history(env.record)['complete'])
        self.assertEqual(len(snap['tables']['requests']),1)
        self.assertEqual(snap['tables']['requests'][request.request_id]['state'],'reserved')
        self.assertEqual(snap['accounting']['combined_usd'],'41.923258')
        self.assertEqual(snap['accounting']['outer_usd'],'2.000000')
        self.assertTrue(snap['accounting']['original_five_dollar_reservation_retained'])
        for key,values in env.required.items():self.assertTrue(values<=set(c._history(env.record)[key]))

    def test_default_and_caller_flag_still_fail_before_io(self):
        for extra in (False,True):
            env=self.env(str(extra));h=env.meta['history'];h.pop('finite_scope')
            if extra:h['relevant_complete']=True
            env.refresh()
            with patch.object(c,'_read_file') as read,patch.object(c.sqlite3,'connect') as sql:
                with self.assertRaisesRegex(ValueError,'Incomplete'):c._resolve(c._ISOLATED_INSTALLATIONS,env.project)
                read.assert_not_called();sql.assert_not_called()

    def test_evidence_tamper_or_omission_denied_before_store(self):
        for kind in ('changed','omitted'):
            env=self.env(kind);path=next(iter(env.proof['evidence_sha256']))
            if kind=='changed':(env.root/path).write_text('{}')
            else:env.meta['history']['sources_sha256'].pop(path);env.refresh()
            with patch.object(c.sqlite3,'connect') as sql:
                with self.assertRaises(ValueError):c._resolve(c._ISOLATED_INSTALLATIONS,env.project)
                sql.assert_not_called()

    def test_dropping_any_kind_of_old_block_denied(self):
        for key in ('blocked_logical','blocked_payload','blocked_semantic'):
            env=self.env(key);env.meta['history'][key].pop();env.refresh()
            with patch.object(c.sqlite3,'connect') as sql:
                with self.assertRaisesRegex(ValueError,'exclusion removed'):c._resolve(c._ISOLATED_INSTALLATIONS,env.project)
                sql.assert_not_called()

    def test_exact_wire_schedule_and_grant_cannot_be_swapped(self):
        for kind in ('wire','schedule','grant'):
            env=self.env(kind)
            if kind=='wire':env.plan['experiment']['slots'][0]['context']['payload']['generation_config']['max_output_tokens']=1
            elif kind=='schedule':env.plan['experiment']['slot_schedule'].reverse()
            else:env.meta['history']['finite_scope']['grant_sha256']='a'*64
            env.refresh()
            with patch.object(c.sqlite3,'connect') as sql:
                with self.assertRaises(ValueError):c._resolve(c._ISOLATED_INSTALLATIONS,env.project)
                sql.assert_not_called()

    def test_additional_completed_or_uncertain_block_still_blocks_claim(self):
        for kind in ('blocked_logical','blocked_payload','blocked_semantic'):
            env=self.env(kind);row=env.plan['manifest']['rows'][0]
            val=(c.policy.logical_id(row['id']) if kind=='blocked_logical' else
                 c.p.sha(env.args()[1]['payload']) if kind=='blocked_payload' else c.semantic_id(env.plan,row))
            env.meta['history'][kind].append(val);env.refresh();store,unit=env.start()
            with self.assertRaisesRegex(ValueError,'Consumed/uncertain'):store.claim(unit,*env.args())
            self.assertEqual(store.snapshot()['tables']['requests'],{})

    def test_finite_order_and_unknown_hold_no_resume(self):
        env=self.env();store,unit=env.start()
        with self.assertRaisesRegex(ValueError,'order'):store.claim(unit,*env.args(1))
        with self.assertRaisesRegex(ValueError,'slot'):store.claim(unit,4,env.args()[1],env.args()[2])
        request=store.claim(unit,*env.args());send=store.dispatch(request,env.args()[2]);store.consume_send(send,env.args()[2])
        store.retain_unknown(unit,request.request_id)
        with self.assertRaisesRegex(ValueError,'Unresolved'):store.claim(unit,*env.args(1))
        snap=store.snapshot();self.assertEqual(snap['accounting']['outer_usd'],'2.000000')
        self.assertEqual(len(snap['tables']['requests']),1)

    def test_actual_production_catalogue_stays_empty(self):
        self.assertFalse(c._APPLICATION_INSTALLATIONS)
        with patch.object(c,'_read_file') as read,patch.object(c.sqlite3,'connect') as sql:
            with self.assertRaises(PermissionError):c.ApplicationResolver().resolve('ClinReason')
            read.assert_not_called();sql.assert_not_called()

    def test_scoped_evidence_is_read_once_then_validated_in_memory(self):
        env=self.env()
        with patch.object(c,'_read_file',wraps=c._read_file) as read:
            c._history(env.record)
        paths=[call.args[1] for call in read.call_args_list]
        self.assertEqual(len(paths),len(set(paths)))
        self.assertEqual(set(paths),set(env.meta['history']['sources_sha256']))

    def test_real_contract_source_and_account_checks_still_apply(self):
        for kind in ('source','account'):
            env=self.env(kind)
            if kind=='source':
                changed=deepcopy(env.source);changed['status']='unknown'
                (env.root/env.plan['experiment']['source']['path']).write_text(c.p.encoded(changed))
            else:
                env.plan['accounts']['judge_first']['account_ref']='synthetic-substituted-account';env.refresh()
            with self.assertRaises(ValueError):env.start()
            self.assertEqual(env.supplier_calls+env.http_calls,0)


if __name__=='__main__':unittest.main()
