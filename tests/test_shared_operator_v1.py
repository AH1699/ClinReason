"""One full original traversal plus one five-attempt unknown lifecycle."""
from contextlib import redirect_stdout
from copy import deepcopy
from dataclasses import replace
import hashlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from benchmark.partner_beta import shared_operator_v1 as op
from benchmark.partner_beta import shared_archive_v1 as archive
from scripts import shared_operator_v1 as cli
from tests import shared_operator_fixtures_v1 as fixtures

CONTEXT=None
RESULTS={}


class SharedOperatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        op.p.require(CONTEXT is not None and not op.BASE.exists() and not op.ORIGINS.exists(),'Fresh declared namespace required')
        cls.scope=fixtures.installed(CONTEXT['snapshot']);cls.env=cls.scope.__enter__();cls.closed_scope=False;cls.views={}

    @classmethod
    def tearDownClass(cls):
        if not cls.closed_scope:cls.scope.__exit__(None,None,None);cls.closed_scope=True

    def test_01_closed_real_and_incomplete_source_before_claim(self):
        with self.assertRaises(PermissionError):op.run('ClinReason','new-real-run')
        entry=op._SYNTHETIC_OPERATORS[op.NAMES[0]];original=entry.record
        with patch.object(op.JoinedStore,'admit') as claim,patch.object(op.http.MockHTTPFactory,'credential') as credential:
            try:
                entry.record=replace(original,domain='real-project')
                with self.assertRaisesRegex(ValueError,'real/unverified'):op.execute_synthetic(entry.uid)
                metadata=op.owned._load(original.metadata_json);metadata['history']['complete']=False
                entry.record=replace(original,metadata_json=op.p.encoded(metadata))
                with self.assertRaisesRegex(ValueError,'Incomplete'):op.execute_synthetic(entry.uid)
            finally:entry.record=original
            claim.assert_not_called();credential.assert_not_called()
        self.assertFalse(entry.consumed)

    def test_02_full_original_traversal(self):
        concurrent=[]
        def progress(value):
            print(json.dumps({'progress':value}),flush=True)
            if value['saved_requests']==25:
                with self.assertRaisesRegex(ValueError,'busy'):op.execute_synthetic(op.NAMES[1])
                concurrent.append(True)
        view=op.execute_synthetic(op.NAMES[0],progress=progress);self.views[op.NAMES[0]]=view
        self.assertEqual((view['dispatches'],view['request_states'],view['aggregation']['complete']), (272,{'accepted':272},68))
        self.assertTrue(view['aggregation']['overall_eligible']);self.assertIsNotNone(view['aggregation']['overall']);self.assertEqual(concurrent,[True])
        RESULTS['full']={'dispatches':272,'complete':68,'overall':view['aggregation']['overall'],
                         'categories':{k:v['value'] for k,v in view['aggregation']['categories'].items()}}

    def test_03_minimum_interval_then_unknown_lifecycle(self):
        view=op.execute_synthetic(op.NAMES[1]);self.views[op.NAMES[1]]=view
        a=view['aggregation'];self.assertEqual((view['dispatches'],a['complete'],a['missing']), (5,1,67))
        self.assertEqual(view['request_states'],{'accepted':4,'unknown':1});self.assertIsNone(a['overall'])
        observed=[u for u in a['units'] if u['complete']];self.assertEqual(len(observed),1)
        self.assertIsNone(observed[0]['score']['point_score'])
        self.assertLess(*observed[0]['score']['criterion_score_interval'])
        RESULTS['partial']={'dispatches':5,'complete':1,'missing':67,'unknown':1,'overall':None,
                            'interval':observed[0]['score']['criterion_score_interval']}

    def test_04_cleanup_before_independent_archive_use(self):
        self.scope.__exit__(None,None,None);type(self).closed_scope=True
        self.assertFalse(op._RUNNING);self.assertFalse(op._SYNTHETIC_OPERATORS);self.assertFalse(op.owned._ISOLATED_INSTALLATIONS)
        with self.assertRaises(PermissionError):op.owned.ApplicationResolver().resolve(self.env.project)

    def test_05_fresh_interpreter_reopens_known_closures(self):
        completed=subprocess.run([sys.executable,'-B','-m','scripts.verify_shared_operator_v1','--reopen'],
            cwd=op.p.ROOT,capture_output=True,text=True,timeout=600)
        self.assertEqual(completed.returncode,0,completed.stderr[-2000:])
        result=json.loads(completed.stdout)
        self.assertFalse(any(result['forbidden_callbacks'].values()));self.assertTrue(result['runtime_catalogues_empty'])
        for uid,value in self.views.items():self.assertEqual(result['report_sha256'][uid],op.p.sha(value))
        RESULTS['independent_reopen']=result

    def test_06_saved_overall_topic_and_missing_policy(self):
        for uid in op.NAMES:
            value=archive.report(uid);self.assertEqual(value,self.views[uid])
            self.assertFalse(value['measured_model_scores']);self.assertTrue(value['closed_verified'])
            self.assertEqual(value['policy_binding']['config']['minimum_each_language'],{
                'triage':{'en':7,'zh-Hans':7},'medication_safety':{'en':12,'zh-Hans':12},'clinical_reasoning':{'en':13,'zh-Hans':13}})
        self.assertTrue(all(c['eligible'] for c in self.views[op.NAMES[0]]['aggregation']['categories'].values()))

    def test_07_candidate_projection_has_no_hidden_material(self):
        checked=0
        for uid in op.NAMES:
            folder,_=op.paths(uid);registration=op.p.read(folder/'registration.json');m=registration['plan']['manifest']
            _,_,reg,snap,_,_,_,_=archive._load(archive.reference(uid));answers={}
            for request in snap['requests']:
                row=m['rows'][request['slot']]
                if row['kind']!='candidate':continue
                cell=m['cells'][row['cell_id']];ctx=request['context'];messages=ctx['payload']['messages']
                self.assertIsNone(ctx['packet']);self.assertEqual(len(messages),2 if row['stage']=='initial' else 4)
                family=reg.bundle['catalog'][cell['family_id']]['family']
                history=op.policy.shared.runner.wire.old.pilot.candidate_history(family,cell['language'],row['stage'],answers.get(row['cell_id']))
                self.assertEqual(messages[1:],history)
                if request['state']=='accepted' and row['stage']=='initial':answers[row['cell_id']]=request['value']['text']
                checked+=1
        self.assertEqual(checked,139);RESULTS['candidate_projections_checked']=checked

    def test_08_claim_account_wire_and_opaque_handle_binding(self):
        totals=0
        for uid in op.NAMES:
            folder,_=op.paths(uid);registration=op.p.read(folder/'registration.json')
            self.assertFalse(registration['supplier_handles_invoked'])
            lines=[json.loads(x) for x in (folder/'exchange-events.jsonl').read_text().splitlines()]
            wires=[x['body']['value'] for x in lines if x['body']['action']=='wire_entered'];totals+=len(wires)
            self.assertTrue(all(x['plan_sha256']==op.p.sha(registration['plan']) for x in wires))
            self.assertTrue(all(x['headers_contract']=='fixed_builtin_fake_token_only' for x in wires))
        self.assertEqual(totals,277);RESULTS['wire_entries']=totals

    def tamper_json(self,name,change):
        folder,_=op.paths(op.NAMES[0]);path=folder/name;raw=path.read_bytes()
        try:
            value=json.loads(raw);change(value)
            with path.open('wb') as stream:stream.write(op.p.encoded(value).encode())
            with self.assertRaises(ValueError):archive.report(op.NAMES[0])
        finally:
            with path.open('wb') as stream:stream.write(raw)
        self.assertEqual(op.p.digest(path),hashlib.sha256(raw).hexdigest())

    def test_09_identity_tamper_refused(self):self.tamper_json('registration.json',lambda v:v.update(run_id='substituted'))
    def test_10_candidate_settings_tamper_refused(self):self.tamper_json('registration.json',lambda v:v['plan']['manifest']['config']['adapter'].update(max_output_tokens=1))
    def test_11_source_tamper_refused(self):self.tamper_json('registration.json',lambda v:v['source_sha256'].update({op.SELF:'0'*64}))
    def test_12_policy_tamper_refused(self):self.tamper_json('registration.json',lambda v:v['plan']['coverage']['config']['minimum_each_language']['triage'].update(en=1))

    def test_13_archive_bytes_tamper_refused(self):
        folder,_=op.paths(op.NAMES[0]);path=folder/'exchange-events.jsonl';raw=path.read_bytes()
        try:
            with path.open('ab') as stream:stream.write(b'{}\n')
            with self.assertRaises(ValueError):archive.report(op.NAMES[0])
        finally:
            with path.open('wb') as stream:stream.write(raw)

    def test_14_caller_reference_not_producer_authority(self):
        ref=archive.reference(op.NAMES[0]);ref['origin']['registration_sha256']='0'*64
        with self.assertRaises(ValueError):archive._load(ref)
        with self.assertRaises(ValueError):archive.report('copied-run')
        forged=deepcopy(self.views[op.NAMES[0]]);forged.update(fixture_only=False,measured_model_scores=True)
        with self.assertRaisesRegex(ValueError,'label mismatch'):archive.render(forged)
        with self.assertRaisesRegex(ValueError,'No authenticated actual'):
            archive.producer_domain({'domain':'real-project','run_id':'caller-real','project_id':'ClinReason',
                'root':str(op.p.ROOT),'fixture_transport_only':False})

    def test_15_no_resume_or_duplicate_send(self):
        with patch.object(op.http.HTTPAttempt,'exchange') as exchange:
            for uid in op.NAMES:
                with self.assertRaises(ValueError):op.execute_synthetic(uid)
            exchange.assert_not_called()
        self.assertFalse(op._PRODUCTION_OPERATORS);self.assertFalse(op.owned._APPLICATION_INSTALLATIONS)

    def test_16_unknown_reserve_and_original_budget_retained(self):
        _,_,_,snap,_,_,_,_=archive._load(archive.reference(op.NAMES[1]))
        unknown=[r for r in snap['requests'] if r['state']=='unknown'];self.assertEqual(len(unknown),1)
        self.assertEqual(unknown[0]['exposure'],op.owned.atomic.ticks(unknown[0]['quote']['maximum_usd']))
        self.assertIsNone(unknown[0]['value'])
        a=snap['owned_accounting'];self.assertEqual((a['baseline_usd'],a['outer_usd'],a['combined_usd']),('39.923258','10.000000','49.923258'))
        self.assertFalse(a['child_counted_twice']);RESULTS['synthetic_owned_accounting']=a

    def test_17_pure_coverage_boundaries_not_new_lifecycles(self):
        original=self.views[op.NAMES[0]]['aggregation']['units'];cfg=self.views[op.NAMES[0]]['policy_binding']['config'];rows=[]
        for category,allowed in (('triage',0),('medication_safety',1),('clinical_reasoning',1)):
            for missing in (allowed,allowed+1):
                units=deepcopy(original);targets=[u for u in units if u['category']==category and u['language']=='en']
                for u in targets[:missing]:u.update(complete=False,score=None,reasons=['labelled_pure_boundary_only'])
                result=op.coverage.policy.aggregate(units,cfg)
                self.assertEqual(result['categories'][category]['eligible'],missing<=allowed)
                self.assertEqual(result['planned'],68);rows.append({'category':category,'removed':missing,'eligible':missing<=allowed})
        RESULTS['pure_boundary_fixtures']=rows

    def test_18_common_cases_keep_original_denominators(self):
        result=archive.compare(*op.NAMES)
        self.assertEqual((result['common_complete'],result['planned']),(1,68));self.assertFalse(result['comparison_eligible'])
        self.assertIsNone(result['overall_difference']);self.assertFalse(result['real_model_compatibility_verified'])
        RESULTS['comparison']={'common_complete':1,'planned':68,'comparison_eligible':False,'overall_difference':None}

    def test_19_unknown_closure_cannot_be_promoted(self):
        self.tamper_json('closure.json',lambda v:v.update(known_operator_closed=False))
        partial=self.views[op.NAMES[1]]
        self.assertEqual(sum(u['score'] is None for u in partial['aggregation']['units']),67)
        self.assertFalse(partial['aggregation']['overall_eligible'])

    def test_20_cli_and_bilingual_saved_rendering(self):
        for uid in op.NAMES:
            folder,_=op.paths(uid);value=self.views[uid]
            self.assertEqual(op.p.read(folder/'analysis.json'),value)
            for language in ('en','zh'):
                output=io.StringIO()
                with redirect_stdout(output):cli.main(['report',uid,'--language',language])
                self.assertEqual(output.getvalue().rstrip(),(folder/('ANALYSIS_'+language.upper()+'.md')).read_text().rstrip())
                self.assertIn('NOT measured model' if language=='en' else '不是模型实测',output.getvalue())
        RESULTS['bilingual_cli_exports_checked']=4
