"""Focused R1/R2 boundary, fallback and descriptive-agreement proofs."""
import base64
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from companions.bank_v2_pilot_c2.store import Store
from companions.bank_v2_pilot_r1 import requests as original
from .common import ROOT,WORK,PARENT_WORK,FIELDS,read,encoded,save
from . import phase,selection,requests,fixtures
from .runtime import execute
from .verify import verify


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.a=phase.load_artifacts();self.b=phase.load_artifacts('remeasure')
        self.taxonomy=read(WORK/'FAILURE_TAXONOMY.json')
        self.slots=[s['id'] for s in self.b['PLAN.json']['slots']]
        self.records=[{'slot':sid,'request_id':str(i),'provider':'minimax','kind':'judge','language':self.b['PLAN.json']['slots'][i]['language'],
            'replacement':False,'outcome':'accepted','cost':1,'format_reject':False,'transport_error':False} for i,sid in enumerate(self.slots)]

    def choose(self,rows):return selection.choose(rows,self.slots,self.taxonomy)

    def rejected(self,row,error='Exact positional observations row width'):
        return {**row,'outcome':'rejected','format_reject':True,'validation_error':error,
            'positional_shape':{'list_rows_with_width_error':True}}

    def context(self,root,a):
        a=deepcopy(a);a['simulation_only']=True;a['AUTHORITY_PROPOSAL.json']['shared_lock_paths']=[str(root/'writer.lock')]
        return a,Store(root/'authority.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json'])

    def test_R1_zero_one_two_first_rejects_and_replacements(self):
        self.assertEqual(self.choose(self.records)['selected_variant'],'positional')
        rows=deepcopy(self.records);rows[0]=self.rejected(rows[0])
        self.assertEqual(self.choose(rows)['selected_variant'],'positional')
        rows.append({**self.rejected(rows[0]),'replacement':True,'request_id':'replacement'})
        self.assertEqual(self.choose(rows)['first_rejects'],1)
        self.assertEqual(self.choose(rows)['selected_variant'],'positional')  # one residual failure is not a second first reject
        rows[1]=self.rejected(rows[1]);self.assertEqual(self.choose(rows)['selected_variant'],'original')
        rows=deepcopy(self.records);rows.append({**self.rejected(rows[0],'Grade-anchor prerequisite mismatch'),'replacement':True})
        self.assertEqual(self.choose(rows)['selected_variant'],'original')

    def test_R1_all_attempt_unknown_terminal_new_types_and_incomplete(self):
        for outcome in ('unknown','provider_content_block','transport_unknown'):
            for replacement in (False,True):
                rows=deepcopy(self.records)
                event={**rows[0],'outcome':outcome,'cost':None,'replacement':replacement}
                if replacement:rows.append(event)
                else:rows[0]=event
                self.assertEqual(self.choose(rows)['selected_variant'],'original')
        self.assertEqual(self.choose(self.records[:-1])['selected_variant'],'original')
        for error in ('Flat source IDs must be strings','Grade-anchor prerequisite mismatch','Exactly five positional review entries','Complete matching envelope'):
            rows=deepcopy(self.records);rows[0]=self.rejected(rows[0],error)
            self.assertEqual(self.choose(rows)['new_failure_count'],1)
        r=self.rejected(self.records[0]);r['positional_shape']={'list_rows_with_width_error':False}
        self.assertEqual(selection.classify_failure(r,self.taxonomy),'new_failure')
        r=self.rejected(r,"Expecting ',' delimiter: line 1 column 42 (char 41)")
        self.assertEqual(selection.classify_failure(r,self.taxonomy),'missing_comma_syntax')

    def test_R2_exact_agreement_flag_null_missing_and_no_selection_effect(self):
        controls=read(WORK/'CONTROL_BASELINES.json')['controls'];rows=deepcopy(self.records);accepted={}
        byslot={r['slot']:r for r in rows}
        for c in controls:accepted[c['slot']]={'request_id':byslot[c['slot']]['request_id'],'review':{'level':c['original_accepted_level']}}
        report=selection.agreement(controls,accepted,rows)
        self.assertEqual((report['planned'],report['comparable'],report['exact']),(11,11,11));self.assertFalse(report['claude_flag_before_pilot_go'])
        for c in controls[:3]:accepted[c['slot']]['review']['level']=3 if c['original_accepted_level']==4 else c['original_accepted_level']+1
        report=selection.agreement(controls,accepted,rows)
        self.assertEqual(report['exact'],8);self.assertTrue(report['claude_flag_before_pilot_go'])
        self.assertEqual(self.choose(rows)['selected_variant'],'positional')
        # Selected replacement is labelled, and first-attempt comparison stays separate.
        c=controls[0];accepted[c['slot']]['request_id']='replacement'
        rows.append({**byslot[c['slot']],'replacement':True,'request_id':'replacement'})
        del accepted[controls[3]['slot']];accepted[controls[4]['slot']]['review']['level']=None
        report=selection.agreement(controls,accepted,rows)
        self.assertEqual((report['planned'],report['comparable'],report['missing'],report['reviewed_null']),(11,9,1,1))
        self.assertTrue(report['rows'][0]['selected_from_replacement'])
        self.assertEqual(report['accepted_first_attempt_comparison']['available'],8)

    def test_both_variants_share_candidates_google_rubrics_budget_and_criteria(self):
        positional=self.a;legacy=phase.load_artifacts(variant='original')
        self.assertEqual(positional['CANDIDATE_REQUESTS.json'],legacy['CANDIDATE_REQUESTS.json'])
        self.assertEqual(read(WORK/'PASS_CRITERIA.json'),read(PARENT_WORK/'PASS_CRITERIA.json'))
        self.assertEqual(positional['BANK.json'],legacy['BANK.json'])
        self.assertEqual(positional['PLAN.json']['maximum_hold_micro'],legacy['PLAN.json']['maximum_hold_micro'])
        for sid,r in legacy['ANCHOR_REQUESTS.json'].items():
            slot=next(s for s in legacy['PLAN.json']['slots'] if s['id']==sid)
            f=next(f for f in legacy['BANK.json']['families'] if f['id']==slot['family'])
            self.assertEqual(r,original.review(slot,f,legacy['ANCHOR_INPUTS.json'][slot['answer_slot']],legacy['prices'],legacy['prices']['observed_at']))
            if r['provider']=='google':self.assertEqual(r,positional['ANCHOR_REQUESTS.json'][sid])
            else:
                self.assertNotEqual(r['payload_sha256'],positional['ANCHOR_REQUESTS.json'][sid]['payload_sha256'])
                self.assertEqual(r['compiled_review']['compact_packet']['parent'],positional['ANCHOR_REQUESTS.json'][sid]['compiled_review']['compact_packet']['parent'])

    def test_full_original_pilot_and_seeded_stop_before_first_dispatch(self):
        for stop in (False,True):
            with tempfile.TemporaryDirectory() as name:
                root=Path(name);a,store=self.context(root,phase.load_artifacts(variant='original'))
                if stop:a['PLAN.json']['prior_content_blocks']['minimax']=3
                with ThreadPoolExecutor(3) as pool,store.lease():
                    store.create();out=execute(store,root,a,pool,fixtures.send,lambda unit,rows:a['prices'])
                    self.assertTrue(out['verified'],out)
                    self.assertEqual(out['physical_attempts'],0 if stop else 156)
                    if stop:self.assertIn('three_provider_content_blocks',out['stop'])
                    else:self.assertEqual(verify(root,a)['accepted_slots'],156)

    def test_closed_stopped_remeasure_selects_original_preserves_holds_and_binds_go(self):
        for outcome in ('unknown','provider_content_block','transport_unknown'):
            with tempfile.TemporaryDirectory(dir=WORK) as name:
                root=Path(name);a,store=self.context(root,self.b);save(root/'ADMISSION_ARTIFACTS.json',a)
                def send(r):
                    if outcome=='provider_content_block':return {'status':400,'raw_base64':base64.b64encode(encoded({'error':{'code':'content_blocked'}})).decode(),'complete':True}
                    result={'status':0,'raw_base64':'','complete':False}
                    if outcome=='transport_unknown':result['transport_evidence']={'version':'sent-http-witness-v1','request_send_completed':True,
                        'complete_http_response_seen':False,'reason':'transport_exception','error_class':'AbsoluteTransportDeadline',**{k:r[k] for k in FIELDS}}
                    return result
                with ThreadPoolExecutor(3) as pool,store.lease():
                    store.create();before=store.replay()['pilot_committed_micro'];out=execute(store,root,a,pool,send,lambda unit,rows:a['prices'])
                    self.assertTrue(out['verified'],out);self.assertEqual(store.replay()['pilot_committed_micro'],before)
                with patch.object(phase,'load_artifacts',return_value=a):gate=phase.remeasure_gate(root)
                self.assertEqual(gate['selection']['selected_variant'],'original')
                with patch.object(phase,'remeasure_gate',return_value=gate),patch.object(phase,'phase_directory',return_value=root):
                    pilot=phase.load_artifacts('pilot',for_native=True)
                    self.assertEqual(pilot['PLAN.json']['selected_variant'],'original')
                    with self.assertRaises(ValueError):phase.load_artifacts('pilot',for_native=True,variant='positional')
                self.assertEqual(pilot['AUTHORITY_PROPOSAL.json']['protected_current_micro'],198590091)
                key='prior_content_blocks' if outcome=='provider_content_block' else 'prior_transport_unknowns'
                self.assertEqual(pilot['PLAN.json'][key]['google'],1)
                if outcome!='unknown':self.assertEqual(pilot['PLAN.json'][key]['minimax'],3)
                approval={'phase':'pilot','seal_sha256':'new','owner_go':True,'claude_check':True,'owner_evidence':'fixture','claude_evidence':'fixture',
                    'remeasure_analysis_approved':True,'remeasure_closed_book_sha256':gate['closed_book_sha256'],
                    'selected_variant':'original','remeasure_analysis_sha256':gate['analysis_sha256']}
                with patch.object(phase,'digest',return_value='new'),patch.object(phase,'remeasure_gate',return_value=gate):
                    phase.authorize('pilot',approval)
                    with self.assertRaises(ValueError):phase.authorize('pilot',{**approval,'selected_variant':'positional'})
                    with self.assertRaises(ValueError):phase.authorize('pilot',{**approval,'remeasure_analysis_sha256':'wrong'})

    def test_one_observation_width_reject_is_classified_from_saved_capture(self):
        first_slot=self.slots[0]
        def send(r):
            result=fixtures.send(r)
            if r['slot_id']==first_slot and not r.get('replacement_of'):
                data=fixtures.envelope(r);value=__import__('json').loads(data['choices'][0]['message']['content'])
                value[1][0].pop(2);data['choices'][0]['message']['content']=encoded(value).decode()
                result['raw_base64']=base64.b64encode(encoded(data)).decode()
            return result
        with tempfile.TemporaryDirectory(dir=WORK) as name:
            root=Path(name);a,store=self.context(root,self.b);save(root/'ADMISSION_ARTIFACTS.json',a)
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,send,lambda unit,rows:a['prices'])
                self.assertTrue(out['verified'],out);self.assertEqual(out['physical_attempts'],25)
            with patch.object(phase,'load_artifacts',return_value=a):gate=phase.remeasure_gate(root)
            self.assertEqual(gate['selection']['selected_variant'],'positional')
            self.assertEqual(gate['selection']['first_rejects'],1);self.assertEqual(gate['selection']['new_failure_count'],0)


if __name__=='__main__':unittest.main()
