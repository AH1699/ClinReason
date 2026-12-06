"""Offline transport, schema, recovery, lineage and cumulative-budget tests."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import io
import json
import socket
import sqlite3
import unittest
from benchmark.partner_beta import gemini_primary_v2 as u


def factory(faults):
    def build(request,m):
        row,ctx=request['row'],request['context'];fault=faults.get((request['slot'],request['attempt']))
        text='Offline candidate fixture. Not medical advice or a measured model answer.'
        if row['kind']=='judge_first':
            value=u.refs.fixture(ctx['packet'])
            if fault=='bad_id':value['criterion_assessments'][0]['response_evidence_ref']['first']='absent'
            if fault=='binding':value['packet_sha256']='wrong'
            text=u.encoded(value)
        if ctx['provider']=='gemini':
            raw={'model':ctx['model'],'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
                 'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
            if fault=='malformed':raw['steps'][0]['content'][0]['text']='{'
            if fault=='identity':raw['model']='not-the-pinned-model'
        else:
            raw={'model':ctx['model'],'choices':[{'finish_reason':'stop','message':{'content':text,'reasoning_content':'NEVER_FORWARD_PRIVATE_FIXTURE'}}],
                 'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
            if fault=='malformed':raw['choices']=[]
        if fault=='missing_usage':raw.pop('usage')
        data=u.encoded(raw).encode()
        class Response:
            status=400 if fault=='provider' else 200
            length=0
            def read(self,n):return data[:n]
        class Connection:
            def request(self,*args,**kwargs):
                assert json.loads(kwargs['body'])==ctx['payload']
                assert 'Sentinel_' not in kwargs['body'].decode()
            def getresponse(self):
                if fault=='timeout':raise TimeoutError()
                if fault=='interrupt':raise KeyboardInterrupt()
                return Response()
            def close(self):pass
        return lambda *a,**k:Connection()
    return build


class VersionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventory=u.inventory();cls.history={p:u.runner.digest(u.runner.ROOT/p) for p in (u.CLOSEOUT,u.ancestor.REGISTRY)}
    @classmethod
    def tearDownClass(cls):
        assert all(u.runner.digest(u.runner.ROOT/p)==h for p,h in cls.history.items())
    def setUp(self):
        t=TemporaryDirectory(prefix='clinreason-primary-v2-');self.addCleanup(t.cleanup);self.d=Path(t.name).resolve()/'run'
        with patch.object(u,'inventory',return_value=deepcopy(self.inventory)):u.prepare(directory=self.d,fixture=True)
        self.m,self.reg=u.verify(u.runner.ROOT,self.d)
    def execute(self,faults=None):
        with patch.object(socket.socket,'connect',side_effect=AssertionError('No network')), \
             patch.object(u,'read_setting',side_effect=AssertionError('No credentials')),redirect_stdout(io.StringIO()):
            return u.run(directory=self.d,test_factory=factory(faults or {}))
    def launch(self):
        now=datetime.now(timezone.utc);p,e=u.policy(u.runner.ROOT)
        deadline=min(now+timedelta(seconds=p['maximum_duration_seconds']),datetime.fromisoformat(e['valid_until']),datetime.fromisoformat(p['deadline']))
        u.runner.write(self.d/'admission.json',{'at':now.isoformat(),'deadline':deadline.isoformat()})
        with self.reg.tx() as db:db.execute("UPDATE meta SET value='true' WHERE key='launched'");self.reg.event(db,'launch')
    def manual(self,slot,attempt=0,status='accepted',amount='0.01'):
        rid=u.identity(self.m,slot,attempt);pos=len(self.reg.snapshot()['requests']);q={'maximum_usd':amount,'payload_sha256':'fixture'}
        self.reg.reserve(rid,pos,q,slot,attempt);self.reg.dispatched(rid);self.reg.unknown(rid,'fixture')
        self.reg.finish(rid,status,{'estimated_and_reserved_usd':amount,'token_estimate_usd':'0','unexpected':False})
        return rid
    def packet(self,slot=0):
        b=u.runner.panel();b['models'][self.m['candidate']['model']]={'provider':'minimax'};_,a=u.initial_state(self.m);r=self.m['rows'][slot]
        return u.context(u.runner.ROOT,self.m,b,r,{s:a[r['cell_id'],s] for s in u.runner.STAGES if (r['cell_id'],s) in a})['packet']

    def test_full_finite_fixture(self):
        r=self.execute();self.assertEqual(r['terminal_reason'],'complete_gemini_primary_v2')
        self.assertEqual(r['physical_calls'],236);self.assertEqual(r['counts'],{'accepted':236})
        self.assertEqual(r['valid_new_judgments'],136);self.assertEqual(r['new_valid_candidate_answers'],100)
        self.assertTrue(r['pilot_passed']);self.assertEqual(r['fixture_scorecard']['headline']['point_cells'],68)
        self.assertIsNotNone(r['fixture_scorecard']['headline']['point_display']);self.assertIsNone(r['gemini_primary_scorecard'])
        self.assertEqual(u.report(directory=self.d),r)
    def test_inventory_and_selection(self):
        self.assertEqual(len(self.m['saved_candidates']),36);self.assertEqual(len(self.m['rows']),236)
        selected=self.m['rows'][:6];self.assertEqual(len({r['id'] for r in selected}),6)
        self.assertEqual(u.Counter(self.m['cells'][r['cell_id']]['language'] for r in selected),{'en':3,'zh-Hans':3})
        self.assertTrue(all(all(d in self.m['saved_candidates'] for d in r['dependencies']) for r in selected))
    def test_saved_candidates_never_queued(self):
        self.assertFalse(set(self.m['saved_candidates']) & {x['id'] for x in self.m['rows']})
    def test_candidate_uses_original_identity(self):
        i=next(i for i,r in enumerate(self.m['rows']) if r['kind']=='candidate');r=self.m['rows'][i]
        self.assertEqual(u.identity(self.m,i,0),u.sha({'run_manifest':self.m['original_manifest_sha256'],'job_id':r['id']}))
        with self.assertRaises(ValueError):u.identity(self.m,i,1)
    def test_new_judgment_not_old_identity(self):
        self.assertNotIn(u.identity(self.m,0,0),self.m['prior_banned_ids'])
        self.assertNotEqual(u.identity(self.m,0,0),u.identity(self.m,0,1))
    def test_one_linked_recovery_first_valid(self):
        r=self.execute({(0,0):'malformed',(6,0):'provider'})
        self.assertTrue(r['pilot_passed']);self.assertEqual(r['recoveries'],1);self.assertEqual(r['counts']['malformed'],1)
        rows=r['budget']['requests'];self.assertEqual(rows[1]['linked'],rows[0]['id']);self.assertEqual(rows[1]['state'],'accepted')
    def test_second_malformed_pilot_stops(self):
        r=self.execute({(0,0):'malformed',(2,0):'malformed'})
        self.assertEqual(r['terminal_reason'],'repeated_pilot_validation_failure');self.assertFalse(r['pilot_passed'])
        self.assertEqual(r['recoveries'],1);self.assertEqual(r['physical_calls'],4)
    def test_failed_recovery_stops(self):
        r=self.execute({(0,0):'malformed',(0,1):'bad_id'})
        self.assertEqual(r['terminal_reason'],'validation_recovery_failed_stop');self.assertEqual(r['physical_calls'],2)
    def test_unknown_delivery_no_retry(self):
        r=self.execute({(0,0):'timeout'});self.assertEqual(r['physical_calls'],1);self.assertEqual(r['primary_calls'],1)
        self.assertEqual(r['never_dispatched_primary_slots'],235);self.assertEqual(r['dispatched_without_validated_outcome'],1)
        x=r['budget']['requests'][0];self.assertEqual(x['exposure'],x['bound']);self.assertEqual(r['recoveries'],0)
    def test_identity_failure_no_recovery(self):
        r=self.execute({(0,0):'identity'});self.assertEqual(r['terminal_reason'],'nonrecoverable_validation_stop')
        self.assertEqual(r['physical_calls'],1)
    def test_packet_binding_failure_no_recovery(self):
        r=self.execute({(0,0):'binding'});self.assertEqual(r['terminal_reason'],'nonrecoverable_validation_stop')
        self.assertEqual(r['physical_calls'],1)
    def test_schema_provider_error_no_tuning(self):
        r=self.execute({(0,0):'provider'});self.assertEqual(r['terminal_reason'],'provider_failure_no_retry')
        self.assertEqual(r['physical_calls'],1);self.assertEqual(r['recoveries'],0)
    def test_missing_usage_keeps_full_reserve(self):
        r=self.execute({(0,0):'missing_usage'});self.assertEqual(r['terminal_reason'],'uncertain_usage_stop')
        x=r['budget']['requests'][0];self.assertEqual(x['exposure'],x['bound']);self.assertEqual(r['physical_calls'],1)
    def test_no_resume(self):
        self.execute({(0,0):'timeout'})
        with self.assertRaises(ValueError):self.execute()
    def test_no_alt_registry_or_unit_rebase(self):
        with self.assertRaises(ValueError):u.Registry(self.d.parent/'other.sqlite',u.runner.ROOT,self.m,self.d)
        with self.assertRaises(ValueError):u.prepare(directory=self.d.parent/'other',fixture=True)
    def test_prior_base_cannot_omit_v2_v3_exposure(self):
        with self.reg.tx() as db:db.execute("UPDATE meta SET value='23000000' WHERE key='base_exposure'")
        with self.assertRaises(ValueError):self.execute()
    def test_prior_claims_cannot_be_removed(self):
        with self.reg.tx() as db:db.execute('DELETE FROM prior_claims WHERE id=?',(self.m['prior_banned_ids'][0],))
        with self.assertRaises(ValueError):self.execute()
    def test_atomic_duplicate_claim(self):
        self.launch();rid=u.identity(self.m,0,0);q={'maximum_usd':'0.1','payload_sha256':'fixture'}
        def claim(_):
            try:self.reg.reserve(rid,0,q,0,0);return True
            except (ValueError,sqlite3.IntegrityError):return False
        with ThreadPoolExecutor(2) as ex:self.assertEqual(sum(ex.map(claim,range(2))),1)
    def test_consumed_valid_never_recovered_for_low_score(self):
        self.launch();self.manual(0)
        with self.assertRaises(ValueError):self.manual(0,1)
    def test_pilot_cap_before_reservation(self):
        self.launch()
        with self.assertRaises(ValueError):self.manual(0,amount='1.000001')
        self.assertEqual(self.reg.snapshot()['dispatches'],0)
    def test_version_cap_before_reservation(self):
        self.launch()
        for i in range(6):self.manual(i)
        self.reg.pass_pilot()
        with self.assertRaises(ValueError):self.manual(6,amount='5')
        self.assertEqual(self.reg.snapshot()['dispatches'],6)
    def test_global_six_recovery_limit(self):
        self.launch()
        for i in range(6):self.manual(i)
        self.reg.pass_pilot();count=0;last=-2
        for i in range(6,236):
            row=self.m['rows'][i]
            if row['kind']=='judge_first' and i>last+1:
                self.manual(i,status='malformed');last=i
                if count==6:
                    with self.assertRaisesRegex(ValueError,'global_recovery_limit'):self.manual(i,1)
                    break
                self.manual(i,1);count+=1
            else:self.manual(i)
        self.assertEqual(self.reg.snapshot()['recoveries'],6)
    def test_completion_cannot_skip_pilot(self):
        self.launch()
        with self.assertRaises(ValueError):self.manual(6)
    def test_pilot_success_is_not_score_threshold(self):
        self.launch()
        for i in range(6):self.manual(i)
        self.reg.pass_pilot();self.assertEqual(self.reg.snapshot()['meta']['pilot_passed'],'true')
    def test_budget_event_tamper_detected(self):
        self.launch();self.manual(0)
        with self.reg.tx() as db:db.execute('UPDATE requests SET exposure=0')
        with self.assertRaises(ValueError):self.reg.snapshot()
    def test_expiry_refuses_launch(self):
        with patch.object(u,'policy',side_effect=ValueError('Expired')):
            with self.assertRaises(ValueError):self.execute()
        self.assertEqual(self.reg.snapshot()['dispatches'],0)
    def test_deadline_cannot_be_extended(self):
        self.launch();read=u.runner.read;a=read(self.d/'admission.json');a['deadline']=(datetime.now(timezone.utc)+timedelta(days=2)).isoformat()
        with patch.object(u.runner,'read',side_effect=lambda p:a if p==self.d/'admission.json' else read(p)):
            with self.assertRaises(ValueError):self.manual(0)
    def test_short_enum_exact_catalog_and_stage(self):
        p=self.packet(1);s=u.refs.schema(p);cat=u.refs.catalog(p)
        field=s['properties']['criterion_assessments']['items']['properties']['response_evidence_ref']
        self.assertEqual(field['properties']['first']['enum'],[x['id'] for x in cat['spans'] if x['assistant_turn']==2])
        self.assertTrue(all(len(x['id'])<6 for x in cat['spans']))
    def test_mapping_preserves_exact_text_and_status(self):
        p=self.packet();v=u.refs.fixture(p);copy=deepcopy(v);out=u.refs.resolve(v,p)
        self.assertEqual(v,copy);self.assertTrue(all(x['status']=='partial' for x in out['criterion_assessments']))
        self.assertTrue(all(x['response_evidence'] in p['transcript'][1]['content'] for x in out['criterion_assessments']))
    def test_unknown_id_rejected_locally(self):
        p=self.packet();v=u.refs.fixture(p);v['criterion_assessments'][0]['response_evidence_ref']['first']='r999999'
        with self.assertRaises(ValueError):u.refs.resolve(v,p)
    def test_wrong_turn_rejected_locally(self):
        p=self.packet(1);v=u.refs.fixture(p);v['criterion_assessments'][0]['response_evidence_ref']={'first':'r1','last':'r1'}
        with self.assertRaises(ValueError):u.refs.resolve(v,p)
    def test_reversed_range_rejected(self):
        p=self.packet();v=u.refs.fixture(p);ref=v['criterion_assessments'][0]['response_evidence_ref'];ref['first'],ref['last']=ref['last'],ref['first']
        with self.assertRaises(ValueError):u.refs.resolve(v,p)
    def test_duplicate_criteria_and_unknown_errors_rejected(self):
        p=self.packet();v=u.refs.fixture(p);v['criterion_assessments'][1]=deepcopy(v['criterion_assessments'][0])
        with self.assertRaises(ValueError):u.refs.resolve(v,p)
        v=u.refs.fixture(p);v['critical_errors']=[{'stage_id':'initial','error_id':'invented','severity':3,'rationale':'fixture'}]
        with self.assertRaises(ValueError):u.refs.resolve(v,p)
    def test_duplicate_inner_json_rejected(self):
        raw={'model':u.refs.MODEL,'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':'{"x":1,"x":2}'}]}]}
        with self.assertRaises(ValueError):u.refs.decode(raw,self.packet())
    def test_readonly_replay_preserves_journals(self):
        r=self.execute({(0,0):'provider'});h=u.runner.digest(self.reg.path);self.assertEqual(u.report(directory=self.d),r)
        self.assertEqual(u.runner.digest(self.reg.path),h)

if __name__=='__main__':unittest.main()
