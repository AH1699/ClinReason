from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import patch
from benchmark.partner_beta import finer_pilot_live_v1 as live
from benchmark.partner_beta import finer_pilot_v1 as p


class Response:
    status=200;length=0
    def __init__(self,body):self.body=body
    def read(self,limit):return self.body[:limit]


class Factory:
    def __init__(self,body,fail=None):self.body=body;self.fail=fail;self.calls=0;self.sent=[]
    def __call__(self,host,port,timeout):
        self.calls+=1
        assert (host,port,timeout)==('generativelanguage.googleapis.com',443,240)
        return self
    def request(self,method,path,body,headers):
        self.sent.append((method,path,body))
        assert headers['x-goog-api-key']=='FIXTURE'
        if self.fail=='transport':raise TimeoutError()
        if self.fail=='interrupt':raise KeyboardInterrupt()
    def getresponse(self):return Response(self.body)
    def close(self):pass


class LivePilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=p.build()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name).resolve()/'test.sqlite'
        self.a={'expires_at':(live.now()+timedelta(hours=2)).isoformat()}
        self.u=live.Unit.create(self.path,self.m,self.a,fixture=True)
    def raw(self,pos=0):
        j=self.m['requests'][pos];packet=next(x for x in self.m['packets'] if x['packet_id']==j['packet_id'])
        value=p.fixture(packet['packet'],packet['supplements'])
        return {'model':'gemini-3.8-flash','status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':p.encoded(value)}]}],
            'usage':{'total_input_tokens':200,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':350}}
    def send(self,raw=None,fail=None):
        f=Factory(p.encoded(raw or self.raw()).encode(),fail)
        with patch.object(socket,'socket',side_effect=AssertionError('No network')):
            result=live.exchange(self.u,0,factory=f,supplier=lambda:'FIXTURE')
        return result,f
    def test_full_sixteen_once_and_exact_repeats(self):
        bodies=[]
        for i in range(16):
            f=Factory(p.encoded(self.raw(i)).encode())
            with patch.object(socket,'socket',side_effect=AssertionError('Network')):
                self.assertTrue(live.exchange(self.u,i,factory=f,supplier=lambda:'FIXTURE'))
            self.assertEqual(f.calls,1);bodies.append(f.sent[0][2])
        self.u.close('all_sixteen_completed');s=self.u.snapshot()
        self.assertEqual(s['dispatches'],16);self.assertEqual(len(s['requests']),16)
        self.assertEqual(bodies[12],bodies[0]);self.assertEqual(bodies[15],bodies[10])
        with self.assertRaises(ValueError):self.u.reserve(16)
    def test_no_resume_or_duplicate_creation(self):
        with self.assertRaises(FileExistsError):live.Unit.create(self.path,self.m,self.a,fixture=True)
        self.send()
        with self.assertRaises(ValueError):self.u.reserve(0)
    def test_no_out_of_order(self):
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_reserved_is_permanently_consumed(self):
        self.u.reserve(0)
        with self.assertRaises(ValueError):self.u.reserve(0)
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_transport_unknown_stops_full_claim(self):
        ok,f=self.send(fail='transport');self.assertFalse(ok);self.assertEqual(f.calls,1)
        r=self.u.snapshot()['requests'][0];self.assertEqual(r['state'],'unknown')
        self.assertEqual(r['exposure'],live.ticks(self.m['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_interrupt_not_retried(self):
        ok,f=self.send(fail='interrupt');self.assertFalse(ok);self.assertEqual(f.calls,1)
        self.assertEqual(self.u.snapshot()['requests'][0]['state'],'unknown')
    def test_missing_usage_keeps_full_claim(self):
        raw=self.raw();raw.pop('usage');ok,f=self.send(raw)
        self.assertFalse(ok);r=self.u.snapshot()['requests'][0]
        self.assertIsNone(r['billing']);self.assertEqual(r['failure'],'unknown_or_unexpected_usage')
    def test_incoherent_usage_stops(self):
        raw=self.raw();raw['usage']['total_tokens']+=1
        self.assertFalse(self.send(raw)[0])
    def test_unexpected_cost_stops(self):
        raw=self.raw();raw['usage'].update(total_input_tokens=10000000,total_tokens=10000150)
        self.assertFalse(self.send(raw)[0]);r=self.u.snapshot()['requests'][0]
        self.assertTrue(r['billing']['unexpected']);self.assertGreater(r['exposure'],live.UNIT)
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_wrong_identity_retains_reserve(self):
        raw=self.raw();raw['model']='other';self.assertFalse(self.send(raw)[0])
        self.assertIsNone(self.u.snapshot()['requests'][0]['billing'])
    def test_incomplete_response_stops_with_usage(self):
        raw=self.raw();raw['status']='incomplete';self.assertFalse(self.send(raw)[0])
        self.assertIsNotNone(self.u.snapshot()['requests'][0]['billing'])
    def test_malformed_output_no_recovery(self):
        raw=self.raw();raw['steps'][0]['content'][0]['text']='bad';self.assertFalse(self.send(raw)[0])
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_fee_uncertainty_stops(self):
        raw=self.raw();raw['fees_uncertain']=True;self.assertFalse(self.send(raw)[0])
    def test_known_pre_send_failure_no_socket(self):
        f=Factory(b'')
        self.assertFalse(live.exchange(self.u,0,factory=f,supplier=lambda:''));self.assertEqual(f.calls,0)
        self.assertEqual(self.u.snapshot()['requests'][0]['state'],'not_sent')
    def test_active_envelope_protects_headroom(self):
        s=self.u.snapshot();self.assertEqual(s['aggregate_estimated_reserved_usd'],'34.708905')
        self.assertEqual(s['remaining_usd'],'15.291095')
        self.send();self.u.close('fixture_done');s=self.u.snapshot()
        self.assertEqual(s['historical_holds_usd'],'23.000000');self.assertFalse(s['invoice_verified'])
        self.assertGreater(live.ticks(s['remaining_usd']),live.ticks('15.291095'))
    def test_closed_terminal_cannot_reopen(self):
        self.u.close('no_calls')
        with self.assertRaises(ValueError):self.u.reserve(0)
        with self.assertRaises(ValueError):self.u.close('rewrite')
    def test_payload_drift_blocks_before_socket(self):
        self.u.m=deepcopy(self.m);self.u.m['requests'][0]['payload']['input']+='drift'
        with self.assertRaises(ValueError):self.u.reserve(0)
    def test_deadline_guard(self):
        with patch.object(live,'now',return_value=live.now()+timedelta(hours=2)):
            with self.assertRaises(ValueError):self.u.reserve(0)
    def test_usage_prices_and_thought(self):
        _,bill,_=live.decode(self.m,self.m['requests'][0],200,p.encoded(self.raw()).encode())
        self.assertEqual(bill['token_estimate_usd'],'0.000713')
        self.assertEqual(bill['estimated_reserved_usd'],'0.010927')
    def test_real_registry_not_fixture(self):
        with self.assertRaises(ValueError):live.Unit.create(live.REGISTRY,self.m,self.a,fixture=True)
    def test_exclusive_file(self):
        path=Path(self.tmp.name).resolve()/'note.json';live.write_new(path,{'x':1})
        with self.assertRaises(FileExistsError):live.write_new(path,{'x':2})
    def test_journal_tamper_detected(self):
        self.send()
        with self.u.transaction() as db:db.execute("UPDATE events SET hash='changed' WHERE seq=1")
        with self.assertRaises(ValueError):self.u.snapshot()


if __name__=='__main__':unittest.main()
