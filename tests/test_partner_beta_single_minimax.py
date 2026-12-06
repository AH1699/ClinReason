"""Isolated-ledger/in-process HTTP tests; no actual credential or provider calls."""
from copy import deepcopy
from datetime import datetime,timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import partner_beta_single_minimax as s


class OneRequestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bound=s.binding();cls.payload=cls.bound['context']['payload']
        cls.approval=s.runner.read(s.ROOT/s.APPROVAL);cls.evidence=s.runner.read(s.ROOT/s.EVIDENCE)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        base=self.root/'work/partner-beta-v1';base.mkdir(parents=True)
        self.ledger=s.budget.Ledger.create(base/'budget.sqlite',baseline={'reconciled':True,'ambiguous_liability_usd':'0',
            'owner_message_id':s.BASE_OWNER,'approval_at':'2026-11-06T01:24:33Z'},simulation=True)
        for p,value in ((s.APPROVAL,self.approval),(s.EVIDENCE,self.evidence)):
            path=self.root/p;path.parent.mkdir(parents=True,exist_ok=True);s.runner.write(path,value)
        (self.root/s.REFERENCE).mkdir()
        (self.root/s.DIRECTORY).mkdir();s.runner.write(self.root/s.DIRECTORY/'binding.json',self.bound)

    def factory(self,*,status=200,fault=None,usage=None):
        calls=[]
        raw={'model':s.MODEL,'choices':[{'finish_reason':'stop','message':{'content':'Fixture visible answer',
            'reasoning_content':'PRIVATE_FIXTURE_REASONING'}}],
            'usage':usage or {'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
        body=json.dumps(raw).encode()
        class Response:
            length=0
            def read(self,_):return body
        Response.status=status
        class Connection:
            def request(self,*args,**kwargs):calls.append((args,kwargs))
            def getresponse(self):
                if fault=='timeout':raise TimeoutError('do not log secrets')
                if fault=='interrupt':raise KeyboardInterrupt()
                return Response()
            def close(self):pass
        return lambda *a,**k:Connection(),calls

    def exchange(self,*,evidence=None,approval=None,request_id=s.REQUEST,bucket='reference',payload=None,**factory_options):
        factory,calls=self.factory(**factory_options)
        channel=s.SingleAttempt(self.ledger,evidence or self.evidence,approval or self.approval,connection_factory=factory)
        return channel.exchange(request_id,bucket,payload or self.payload,{'endpoint':s.ENDPOINT,'auth_style':'bearer'},
                self.root/'capture',credential='FIXTURE_SECRET',timeout=240,max_bytes=2097152),calls

    def test_practical_math_and_truthful_flags(self):
        q=s.quote(self.payload,self.evidence,self.approval)
        self.assertEqual(q['maximum_usd'],'5.000000')
        self.assertFalse(q['covers_all_billable_components'])
        self.assertIn('not_verified_contractual',q['amount_interpretation'])

    def test_payload_model_setting_changes_block(self):
        for field,value in (('model','MiniMax-M3'),('max_completion_tokens',999),('tools',[{}])):
            p=deepcopy(self.payload);p[field]=value
            with self.assertRaises(ValueError):s.quote(p,self.evidence,self.approval)

    def test_wrong_or_expanded_authority_blocks(self):
        for key,value in (('owner_message_id','wrong'),('max_paid_requests',2),('endpoint','https://other.invalid'),
                          ('subsequent_calls',1),('payload_sha256','changed')):
            a={**self.approval,key:value}
            with self.assertRaises(ValueError):s.quote(self.payload,self.evidence,a)

    def test_expired_estimate_blocks_before_reservation(self):
        e={**self.evidence,'valid_until':'2020-01-01T00:00:00+00:00'}
        with self.assertRaises(s.transport.PreSendRefusal):self.exchange(evidence=e)
        self.assertEqual(self.ledger.snapshot()['requests'],[])

    def test_cannot_relabel_estimate_as_fact(self):
        for key,value in (('account_specific_terms_verified',True),('usage_release_supported',True),('review_status','verified_complete')):
            with self.assertRaises(ValueError):s.quote(self.payload,{**self.evidence,key:value},self.approval)

    def test_no_reserve_reduction(self):
        e=deepcopy(self.evidence);e['arithmetic']['reserved_usd']='1'
        with self.assertRaises(ValueError):s.quote(self.payload,e,self.approval)

    def test_one_capture_full_reserve_no_global_admission(self):
        result,calls=self.exchange();state=self.ledger.snapshot()
        self.assertEqual(len(calls),1);self.assertEqual(result['http_status'],200)
        self.assertEqual(state['committed_usd'],'5.000000');self.assertEqual(state['remaining_usd'],'45.000000')
        self.assertEqual(state['requests'][0]['state'],'unknown');self.assertFalse(state['paid_admission'])
        for p in (self.root/'capture').iterdir():self.assertNotIn(b'FIXTURE_SECRET',p.read_bytes())

    def test_duplicate_identity_never_resends(self):
        self.exchange()
        q=s.quote(self.payload,self.evidence,self.approval);q['simulation']=True
        with self.assertRaisesRegex(ValueError,'Already reserved'):s.reserve_once(self.ledger,s.REQUEST,self.payload,q,self.approval,fixture=True)
        self.assertEqual(len(self.ledger.snapshot()['requests']),1)

    def test_wrong_request_bucket_and_ledger_mode_block(self):
        for args in ({'request_id':'different'},{'bucket':'partner'}):
            with self.assertRaises(s.transport.PreSendRefusal):self.exchange(**args)
        q=s.quote(self.payload,self.evidence,self.approval)
        with self.assertRaisesRegex(ValueError,'Wrong ledger'):s.reserve_once(self.ledger,s.REQUEST,self.payload,q,self.approval,fixture=False)
        self.assertEqual(self.ledger.snapshot()['requests'],[])

    def test_uncertain_baseline_and_headroom_block(self):
        with self.ledger.transaction() as db:
            meta=self.ledger.meta(db);meta['baseline']['ambiguous_liability_usd']='25.000001'
            db.execute('UPDATE meta SET value=? WHERE key=?',(s.budget.encoded(meta['baseline']),'baseline'))
        with self.assertRaises(s.transport.PreSendRefusal):self.exchange()
        self.assertEqual(self.ledger.snapshot()['requests'],[])

    def test_http_denial_no_retry_full_commitment(self):
        result,calls=self.exchange(status=429)
        self.assertEqual(result['http_status'],429);self.assertEqual(len(calls),1)
        self.assertEqual(self.ledger.snapshot()['unresolved_reserved_usd'],'5.000000')

    def test_timeout_interruption_never_releases(self):
        with self.assertRaises(ValueError):self.exchange(fault='timeout')
        self.assertEqual(self.ledger.snapshot()['unresolved_reserved_usd'],'5.000000')
        self.assertEqual(s.runner.read(self.root/'capture/interruption.json')['delivery'],'unknown')

    def test_usage_violation_halts_and_records_higher_liability(self):
        self.exchange()
        bad={'prompt_tokens':1000000,'completion_tokens':10000000,'total_tokens':11000000}
        self.assertTrue(s.record_usage_anomaly(self.ledger,bad,'6.150000'))
        snap=self.ledger.snapshot();self.assertTrue(snap['halted']);self.assertEqual(snap['committed_usd'],'10.370854')
        self.assertEqual(snap['actual_settled_usd'],'0.000000')

    def test_full_send_entrypoint_once_no_private_reasoning_forwarded(self):
        factory,calls=self.factory();channel=s.SingleAttempt(self.ledger,self.evidence,self.approval,connection_factory=factory)
        with patch.object(s,'binding',return_value=self.bound),patch.object(s,'read_setting',return_value='FIXTURE_SECRET') as key,\
             patch.object(s,'SingleAttempt',return_value=channel):
            out=s.send(self.root)
            self.assertEqual(out['status'],'accepted_single_candidate_capture');self.assertEqual(len(calls),1)
            self.assertEqual(out['full_commitment_retained_usd'],'5.000000');self.assertFalse(out['usage_released_any_reservation'])
            self.assertEqual(out['token_estimate_before_tax_fees_usd'],'0.000045')
            key.assert_called_once()
            with self.assertRaisesRegex(ValueError,'no resend'):s.send(self.root)
        visible=s.runner.read(self.root/s.DIRECTORY/'visible-answer.json')
        self.assertNotIn('PRIVATE_FIXTURE',json.dumps(visible))
        self.assertEqual(out['judge_calls'],0);self.assertFalse(out['subsequent_call_authorized'])

    def test_bad_binding_before_key_read(self):
        with patch.object(s,'binding',side_effect=ValueError('changed')),patch.object(s,'read_setting') as key:
            with self.assertRaises(ValueError):s.send(self.root)
            key.assert_not_called()
        self.assertEqual(self.ledger.snapshot()['requests'],[])

    def test_credential_missing_is_known_not_sent(self):
        with patch.object(s,'binding',return_value=self.bound),patch.object(s,'read_setting',side_effect=ValueError('missing')):
            result=s.send(self.root)
        self.assertEqual(result['paid_requests'],0);self.assertEqual(result['status'],'blocked_not_sent')
        self.assertEqual(self.ledger.snapshot()['requests'],[])


if __name__=='__main__':unittest.main()
