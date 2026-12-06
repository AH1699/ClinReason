"""Focused transport uncertainty and capacity-transfer proof; entirely offline."""
from copy import deepcopy
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import ast
import base64
import json
import tempfile
import unittest
from .common import ROOT,WORK,FIELDS,PROVIDERS,read,encoded,sha,digest
from .runtime import load_artifacts,execute
from .store import Store,stop_rule
from . import requests,transport,transport_unknowns,fixtures,transfer,inherited
from .verify import verify
from .policy import format_summary


def witness(r,error='AbsoluteTransportDeadline'):
    return {'version':'sent-http-witness-v1',**{k:r[k] for k in FIELDS},'request_send_completed':True,
        'complete_http_response_seen':False,'reason':'transport_exception','error_class':error}


def lost(r):
    return {'status':0,'raw_base64':'','complete':False,'error_class':'AbsoluteTransportDeadline','transport_evidence':witness(r)}


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=load_artifacts()
    def context(self,root,slots=None,keep_transfer=False):
        a=deepcopy(self.a);a['simulation_only']=True
        a['AUTHORITY_PROPOSAL.json']['shared_lock_paths']=[str(root/'writer.lock')]
        if keep_transfer:
            a['AUTHORITY_PROPOSAL.json']['capacity_transfer']['exclusive_claim_path']=str(root/'transfer-claim.json')
        else:a['AUTHORITY_PROPOSAL.json'].pop('capacity_transfer')
        if slots is not None:
            a['INHERITED.json']=None;p=a['PLAN.json'];p['slots']=deepcopy(slots);p['execution_units']=sorted({s['unit'] for s in slots})
            p['prior_content_blocks']={};p['prior_transport_unknowns']={}
            p['maximum_hold_micro']=sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots)
            p['maximum_hold_by_provider_micro']={pr:sum(s['quote_micro']*(2 if s['kind']=='judge' else 1) for s in slots if s['provider']==pr) for pr in PROVIDERS}
        if a['AUTHORITY_PROPOSAL.json'].get('capacity_transfer'):a['PLAN.json']['capacity_transfer_sha256']=sha(a['AUTHORITY_PROPOSAL.json']['capacity_transfer'])
        return a,Store(root/'authority.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json'])
    def cases(self):
        return [next(r for r in self.a['CANDIDATE_REQUESTS.json'].values() if r['provider']==p) for p in ('google','openrouter')]+[next(r for r in self.a['ANCHOR_REQUESTS.json'].values() if r['provider']==p) for p in ('google','minimax')]

    def test_narrow_transport_outcome_both_roles_and_all_routes(self):
        for r in self.cases():
            for error in sorted(transport_unknowns.FAILURES):
                proof=witness(r,error);result=requests.capture(r,0,b'',False,proof)
                self.assertEqual(result['outcome'],'transport_unknown');self.assertIsNone(result['cost'])
                self.assertTrue(result['transport_error']);self.assertFalse(result['format_reject'])
                self.assertIsNone(result['answer']);self.assertIsNone(result['review'])
            partial=b'{"usage":'
            proof={**witness(r),'reason':'short_http_body','error_class':None,'received_body_bytes':len(partial),
                'expected_body_bytes':200,'within_response_limit':True}
            self.assertEqual(requests.capture(r,200,partial,False,proof)['outcome'],'transport_unknown')

    def test_other_unknowns_still_stop_and_full_http_never_qualifies(self):
        for r in self.cases():
            good=witness(r)
            bads=[None,{**good,'request_send_completed':False},{**good,'id':'0'*64},{**good,'error_class':'ValueError'},
                {**good,'reason':None},{**good,'complete_http_response_seen':True},
                {**good,'reason':'short_http_body','error_class':None,'expected_body_bytes':0,'received_body_bytes':0,'within_response_limit':True}]
            for proof in bads:
                result=requests.capture(r,0,b'',False,proof);self.assertEqual(result['outcome'],'unknown')
                self.assertIn('UNKNOWN',stop_rule([{'provider':r['provider'],'kind':r['kind'],**result}],9000000))
            # A complete malformed/no-usage response remains the accounting stop.
            for data in ({'error':{'code':'other'}},{'usage':{}},{'usage':{'total_tokens':-1}}):
                self.assertEqual(requests.capture(r,200,encoded(data),True,good)['outcome'],'unknown')
            block=encoded({'error':{'code':'content_blocked'}})
            self.assertEqual(requests.capture(r,400,block,True,good)['outcome'],'provider_content_block')

    def test_real_transport_witness_before_send_after_send_and_complete_close_failure(self):
        for r in self.cases():
            raw=encoded(fixtures.envelope(r));calls=[]
            class Response:
                status=200
                def read(self,n):return raw[:n]
                def getheader(self,k):return str(len(raw))
            class Connection:
                def __init__(self,*args,**kwargs):pass
                def request(self,method,path,body,headers):calls.append(body)
                def getresponse(self):raise TimeoutError('fixture')
                def close(self):pass
            def run(cls):
                with patch('http.client.HTTPSConnection',cls),patch('companions.openrouter_candidate_v1.credentials.read_api_key',return_value='fixture-key'),patch('benchmark.local_settings.read_setting',return_value='fixture-key'):
                    w=transport.native_send(r)
                return w,requests.capture(r,w['status'],base64.b64decode(w['raw_base64']),w['complete'],w['transport_evidence'])
            w,result=run(Connection);self.assertEqual(result['outcome'],'transport_unknown')
            self.assertEqual(calls, [base64.b64decode(r['request_bytes_base64'])])
            class BeforeSend(Connection):
                def request(self,*args,**kwargs):raise ConnectionResetError('before successful send')
            w,result=run(BeforeSend);self.assertFalse(w['transport_evidence']['request_send_completed']);self.assertEqual(result['outcome'],'unknown')
            class Complete(Connection):
                def getresponse(self):return Response()
            w,result=run(Complete);self.assertTrue(w['complete']);self.assertEqual(result['outcome'],'accepted')
            class CloseFailure(Complete):
                def close(self):raise ConnectionResetError('after complete body')
            # Native finally can surface a cleanup failure; the witness must
            # still prevent classifying a previously complete HTTP response.
            try:w,result=run(CloseFailure)
            except ConnectionResetError:continue # OpenRouter outer finally, unchanged C1 behavior
            self.assertTrue(w['transport_evidence']['complete_http_response_seen']);self.assertEqual(result['outcome'],'unknown')

    def test_transport_terminal_retains_all_reserve_and_no_resend_replacement(self):
        for r in self.cases():
            slot=next(s for s in self.a['PLAN.json']['slots'] if s['id']==r.get('slot_id') or self.a['CANDIDATE_REQUESTS.json'].get(s['id'],{}).get('id')==r['id'])
            with tempfile.TemporaryDirectory() as name:
                a,store=self.context(Path(name),[slot])
                with store.lease():
                    store.create();before=store.replay()['pilot_committed_micro'];store.claim(slot['id'],r)
                    result=requests.capture(r,0,b'',False,witness(r))
                    def fail():raise RuntimeError('rollback')
                    with self.assertRaises(RuntimeError):store.settle(r['id'],result,'a'*64,before_commit=fail)
                    self.assertEqual(store.rows()[0]['state'],'intent')
                    store.settle(r['id'],result,'a'*64);self.assertEqual(store.replay()['pilot_committed_micro'],before);self.assertIsNone(store.replay()['stop'])
                    with self.assertRaises(ValueError):store.claim(slot['id'],r)
                    if r['kind']=='judge':
                        with self.assertRaises(ValueError):store.claim(slot['id'],requests.replacement(r,r['id']))

    def test_separate_counters_cumulative_threshold_and_consecutive_rule(self):
        def row(i,p='google',outcome='transport_unknown',error=True):return {'slot':str(i),'provider':p,'kind':'judge','language':'en','replacement':False,
            'outcome':outcome,'cost':1 if outcome=='accepted' else None,'transport_error':error,'format_reject':False}
        rows=[row(1),row('success',outcome='accepted',error=False),row(2)]
        self.assertIsNone(stop_rule(rows,9000000,{'google':1}))
        self.assertEqual(stop_rule(rows,9000000,{'google':1},{'google':1}),'three_transport_unknowns:google')
        mixed=[row(1),row(2,'minimax'),row(3,'openrouter')];self.assertIsNone(stop_rule(mixed,9000000,{'google':1},{'google':1}))
        consecutive=[row(1,outcome='rejected'),row(2,outcome='rejected'),row(3)]
        self.assertEqual(stop_rule(consecutive,9000000),'three_consecutive_transport_errors:google')
        mixed=[row(1),row(2,outcome='provider_content_block',error=False)]
        self.assertIsNone(stop_rule(mixed,9000000,{'google':1},{'google':1}))
        summary=format_summary(rows)['google'];self.assertEqual(summary['completed_slots'],3)
        self.assertEqual(summary['E7_residual_failures'],0);self.assertEqual(summary['by_language']['en']['first_attempt_completed'],1)
        self.assertEqual(summary['transport_unknowns_excluded_from_P6'],2)

    def test_candidate_transport_missing_dependents_and_judge_no_replacement(self):
        candidate=next(s for s in self.a['PLAN.json']['slots'] if s['kind']=='candidate' and s['provider']=='google')
        deps=[s for s in self.a['PLAN.json']['slots'] if s.get('answer_slot')==candidate['id']]
        anchors=[next(s for s in self.a['PLAN.json']['slots'] if s['lane']=='anchor' and s['provider']==p) for p in ('google','minimax')]
        slots=deepcopy([candidate,*deps,*anchors])
        for s in slots:s['unit']=3
        def send(r):
            if r['provider']=='google':return lost(r)
            return {'status':200,'raw_base64':base64.b64encode(encoded(fixtures.envelope(r))).decode(),'complete':True}
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots)
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,send,lambda u,rows:a['prices'])
                self.assertTrue(out['verified'],out);self.assertIsNone(out['stop'],out)
                v=read(root/'VERIFICATION.json');self.assertEqual(v['physical_attempts'],3);self.assertEqual(v['accepted_slots'],1)
                self.assertEqual(len(v['missing_slots']),4);self.assertEqual(v['cumulative_transport_unknowns']['google'],2)
                self.assertFalse(any(r['replacement'] for r in v['records']))
                # Tamper the witness while keeping the capture at the same path.
                cap=next(p for p in (root/'attempts').glob('*/CAPTURE.json') if read(p)['result']['outcome']=='transport_unknown')
                c=read(cap);c['wire']['transport_evidence']['request_send_completed']=False;cap.write_bytes(encoded(c))
                with self.assertRaises(ValueError):verify(root,a)

    def test_google_seed_stops_at_two_new_transport_unknowns(self):
        slots=deepcopy([s for s in self.a['PLAN.json']['slots'] if s['lane']=='anchor' and s['provider']=='google'][:3])
        for s in slots:s['unit']=3
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,slots);a['PLAN.json']['prior_transport_unknowns']={'google':1}
            with ThreadPoolExecutor(3) as pool,store.lease():
                store.create();out=execute(store,root,a,pool,lost,lambda u,rows:a['prices'])
                self.assertTrue(out['verified'],out);self.assertEqual(out['stop'],'three_transport_unknowns:google')
                self.assertEqual(out['physical_attempts'],2);self.assertEqual(store.replay()['pilot_committed_micro'],a['PLAN.json']['maximum_hold_micro'])
        prior=inherited.load(self.a['INHERITED.json'])
        self.assertEqual(len(prior['accepted']),132);self.assertEqual(len(prior['answers']),34)
        google=[r for r in prior['control_records'] if r['provider']=='google']
        self.assertEqual(google[-1]['outcome'],'historical_transport_incident');self.assertTrue(google[-1]['transport_error'])
        self.assertEqual(sum(r['outcome']=='unknown' for r in prior['records']),2)

    def test_exact_capacity_transfer_conservation_replay_and_duplicate_claim(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,keep_transfer=True)
            t=a['AUTHORITY_PROPOSAL.json']['capacity_transfer'];before=digest(ROOT/t['source_book_path'])
            with store.lease():
                store.create();v=store.replay()
                self.assertEqual(v['pilot_committed_micro'],60215860)
                self.assertEqual(v['protected_current_micro'],164967529)
                self.assertEqual(v['pilot_committed_micro']+v['protected_current_micro'],225183389)
                self.assertEqual(t['source_commitment_after_micro'],22428866)
            self.assertEqual(digest(ROOT/t['source_book_path']),before)
            with Store(root/'duplicate.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json']).lease() as other:
                with self.assertRaises(FileExistsError):other.create()
            claim=Path(t['exclusive_claim_path']);c=read(claim);c['amount_micro']-=1;claim.write_bytes(encoded(c))
            with store.lease():
                with self.assertRaises(ValueError):store.replay()

    def test_transfer_rejects_attempted_unknown_permanent_and_wrong_amount(self):
        a=deepcopy(self.a);p=a['PLAN.json'];auth=a['AUTHORITY_PROPOSAL.json'];transfer.validate(auth,p)
        source=read(ROOT/'work/bank-v2-pilot-m3-c1/PLAN.json')
        ids=[read(WORK/'INHERITED.json')['historical_transport_incidents'][0]['slot'],p['excluded_permanent_dependents'][0]]
        for sid in ids:
            bad=deepcopy(p);bad['slots'].append(next(s for s in source['slots'] if s['id']==sid))
            forged=deepcopy(auth);s=bad['slots'][-1];forged['capacity_transfer']['slot_capacity_micro'][sid]=s['quote_micro']*2
            bad['capacity_transfer_sha256']=sha(forged['capacity_transfer'])
            with self.assertRaises(ValueError):transfer.validate(forged,bad)
        forged=deepcopy(auth);forged['capacity_transfer']['amount_micro']+=1
        bad=deepcopy(p);bad['capacity_transfer_sha256']=sha(forged['capacity_transfer'])
        with self.assertRaises(ValueError):transfer.validate(forged,bad)
        forged=deepcopy(auth);forged['protected_current_micro']-=1
        with self.assertRaises(ValueError):transfer.validate(forged,p)

        # Coherently forged local arithmetic must still fail against the source authority.
        forged=deepcopy(auth);t=forged['capacity_transfer'];forged['protected_current_micro']-=100
        for key in ('untouched_older_protection_micro','aggregate_before_micro','aggregate_after_micro'):t[key]-=100
        bad=deepcopy(p);bad['capacity_transfer_sha256']=sha(t)
        with self.assertRaisesRegex(ValueError,'Prior authority'):transfer.validate(forged,bad)
        bad=deepcopy(p);bad['maximum_hold_by_provider_micro']['google']-=1
        with self.assertRaisesRegex(ValueError,'Provider transfer'):transfer.validate(auth,bad)

    def test_crash_after_transfer_claim_rolls_back_admission_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);a,store=self.context(root,keep_transfer=True)
            with store.lease():
                def fail():raise RuntimeError('before admission commit')
                with self.assertRaises(RuntimeError):store.create(before_commit=fail)
                self.assertFalse(store.db.execute("SELECT 1 FROM sqlite_master WHERE name='meta'").fetchone())
            path=Path(a['AUTHORITY_PROPOSAL.json']['capacity_transfer']['exclusive_claim_path'])
            self.assertTrue(path.exists())
            with Store(root/'second.sqlite',a['AUTHORITY_PROPOSAL.json'],a['PLAN.json']).lease() as other:
                with self.assertRaises(FileExistsError):other.create()
            self.assertFalse((ROOT/'work/bank-v2-pilot-capacity-transfers-v1').exists())

if __name__=='__main__':unittest.main(verbosity=2)
