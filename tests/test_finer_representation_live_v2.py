"""Fresh v2 controller fixtures: exact frozen payloads, no real API or ledger."""
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import json
import socket
import tempfile
import unittest
from unittest.mock import patch
from benchmark.partner_beta import finer_representation_live_v2 as live
from tests.test_finer_pilot_live_v1 import Factory,Response

p=live.p


class ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=live.execution_manifest()
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name).resolve()/'fixture.sqlite'
        self.a={'expires_at':(live.journal.now()+timedelta(hours=2)).isoformat()}
        self.u=live.Unit.create(self.path,self.m,self.a,fixture=True)
    def raw(self,pos=0):
        j=self.m['requests'][pos];packet=next(x for x in self.m['packets'] if x['packet_id']==j['packet_id'])
        value=p.fixture(packet['packet'],packet['supplements']);value['protocol']=live.repair.VERSION
        for a in value['assessments']:
            if a['state']=='graded':a['boundary_concern']='none'
        return {'model':'gemini-3.8-flash','status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':p.encoded(value)}]}],
            'usage':{'total_input_tokens':200,'total_output_tokens':100,'total_thought_tokens':50,'total_tokens':350}}
    def send(self,raw=None,fail=None):
        f=Factory(p.encoded(raw or self.raw()).encode(),fail)
        with patch.object(socket,'socket',side_effect=AssertionError('No real network')):
            result=live.exchange(self.u,0,factory=f,supplier=lambda:'FIXTURE')
        return result,f
    def test_sixteen_fresh_and_seventeen_total(self):
        bodies=[]
        for i in range(16):
            f=Factory(p.encoded(self.raw(i)).encode())
            with patch.object(socket,'socket',side_effect=AssertionError('No real network')):
                self.assertTrue(live.exchange(self.u,i,factory=f,supplier=lambda:'FIXTURE'))
            self.assertEqual(f.calls,1);bodies.append(f.sent[0][2])
        self.u.close('all_sixteen_completed');s=self.u.snapshot()
        self.assertEqual(s['dispatches'],16);self.assertEqual(s['two_version_dispatches'],17)
        for i in range(12,16):self.assertEqual(bodies[i],bodies[self.m['requests'][i]['repeat_of_position']])
        with self.assertRaises(ValueError):self.u.reserve(16)
    def test_exact_frozen_proposal_payloads(self):
        proposal=p.read(p.ROOT/live.PROPOSAL)
        self.assertEqual(self.m['requests'],proposal['requests']);self.assertEqual(self.m['packets'],proposal['packets'])
        self.assertEqual(self.m['request_scenario_sum_usd'],'5.516524')
    def test_no_old_identity_reuse(self):
        old=p.read(p.ROOT/live.repair.V1_MANIFEST)
        self.assertFalse({j['request_id'] for j in old['requests']}&{j['request_id'] for j in self.m['requests']})
    def test_correct_baseline_and_active_commitment(self):
        s=self.u.snapshot();self.assertEqual(s['unit']['baseline_usd'],'28.724209')
        self.assertEqual(s['aggregate_estimated_reserved_usd'],'34.724209');self.assertEqual(s['remaining_usd'],'15.275791')
        self.assertEqual(s['historical_holds_usd'],'23.000000')
    def test_close_preserves_failed_cost(self):
        self.send();self.u.close('fixture');s=self.u.snapshot()
        self.assertEqual(live.ticks(s['aggregate_estimated_reserved_usd']),live.BASE+live.ticks(s['new_estimated_reserved_usd']))
        self.assertEqual(s['two_version_dispatches'],2)
    def test_creation_consumed_never_reopen(self):
        with self.assertRaises(FileExistsError):live.Unit.create(self.path,self.m,self.a,fixture=True)
        self.u.close('fixture')
        with self.assertRaises(ValueError):self.u.reserve(0)
    def test_duplicate_request_and_order(self):
        with self.assertRaises(ValueError):self.u.reserve(1)
        self.send()
        with self.assertRaises(ValueError):self.u.reserve(0)
    def test_unknown_retains_full_and_stops(self):
        ok,f=self.send(fail='transport');self.assertFalse(ok);self.assertEqual(f.calls,1)
        r=self.u.snapshot()['requests'][0];self.assertEqual(r['state'],'unknown')
        self.assertEqual(r['exposure'],live.ticks(self.m['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_interrupt_retains_claim(self):
        self.assertFalse(self.send(fail='interrupt')[0]);self.assertEqual(self.u.snapshot()['requests'][0]['state'],'unknown')
    def test_reserved_crash_has_no_resend(self):
        self.u.reserve(0)
        with self.assertRaises(ValueError):self.u.reserve(0)
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_unknown_usage_stops(self):
        raw=self.raw();raw.pop('usage');self.assertFalse(self.send(raw)[0])
        self.assertIsNone(self.u.snapshot()['requests'][0]['billing'])
    def test_incoherent_and_fees_uncertain_stop(self):
        raw=self.raw();raw['usage']['total_tokens']=999;self.assertFalse(self.send(raw)[0])
        raw=self.raw();raw['fees_uncertain']=True
        _,bill,reason=live.decode(self.m,self.m['requests'][0],200,p.encoded(raw).encode())
        self.assertIsNone(bill);self.assertEqual(reason,'unknown_or_unexpected_usage')
    def test_usage_prices_thought_and_cushion(self):
        value,bill,reason=live.decode(self.m,self.m['requests'][0],200,p.encoded(self.raw()).encode())
        self.assertIsNone(reason);self.assertEqual(bill['token_estimate_usd'],'0.000713')
        self.assertEqual(bill['estimated_reserved_usd'],'0.010927');self.assertEqual(value['assessments'][0]['boundary_concern'],'none')
    def test_budget_overrun_blocks_next(self):
        raw=self.raw();raw['usage'].update(total_input_tokens=10000000,total_tokens=10000150)
        self.assertFalse(self.send(raw)[0]);self.assertGreater(self.u.snapshot()['requests'][0]['exposure'],live.UNIT)
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_first_format_failure_no_retry(self):
        raw=self.raw();raw['steps'][0]['content'][0]['text']='bad';self.assertFalse(self.send(raw)[0])
        with self.assertRaises(ValueError):self.u.reserve(1)
    def test_real_concern_cannot_be_accepted_as_grade(self):
        raw=self.raw();value=json.loads(raw['steps'][0]['content'][0]['text'])
        value['assessments'][0]['boundary_concern']='Adjacent anchors overlap.'
        raw['steps'][0]['content'][0]['text']=p.encoded(value);self.assertFalse(self.send(raw)[0])
    def test_old_protocol_stays_rejected(self):
        raw=self.raw();raw['steps'][0]['content'][0]['text']=raw['steps'][0]['content'][0]['text'].replace(live.repair.VERSION,'finer-anchor-pilot-v1')
        self.assertFalse(self.send(raw)[0])
    def test_model_identity_failure_retains_full(self):
        raw=self.raw();raw['model']='other';self.assertFalse(self.send(raw)[0]);self.assertIsNone(self.u.snapshot()['requests'][0]['billing'])
    def test_http_schema_failure_stops(self):
        value,bill,reason=live.decode(self.m,self.m['requests'][0],400,p.encoded(self.raw()).encode())
        self.assertIsNone(value);self.assertTrue(bill['unexpected']);self.assertIsNotNone(reason)
    def test_incomplete_provider_status(self):
        raw=self.raw();raw['status']='incomplete';self.assertFalse(self.send(raw)[0])
    def test_truncated_http_capture_stops_unknown(self):
        f=Factory(p.encoded(self.raw()).encode());response=Response(f.body);response.length=2
        f.getresponse=lambda:response
        self.assertFalse(live.exchange(self.u,0,factory=f,supplier=lambda:'FIXTURE'))
        self.assertEqual(self.u.snapshot()['requests'][0]['state'],'unknown')
    def test_oversized_response_stops_unknown(self):
        f=Factory(b'X'*2097153)
        self.assertFalse(live.exchange(self.u,0,factory=f,supplier=lambda:'FIXTURE'))
        self.assertEqual(self.u.snapshot()['requests'][0]['state'],'unknown')
    def test_credential_failure_precedes_socket(self):
        f=Factory(b'');self.assertFalse(live.exchange(self.u,0,factory=f,supplier=lambda:''));self.assertEqual(f.calls,0)
        self.assertEqual(self.u.snapshot()['requests'][0]['state'],'not_sent')
    def test_deadline_guard(self):
        with patch.object(live.journal,'now',return_value=live.journal.now()+timedelta(hours=2)):
            with self.assertRaises(ValueError):self.u.reserve(0)
    def test_manifest_drift_blocked(self):
        self.u.m=deepcopy(self.m);self.u.m['requests'][0]['payload']['input']+='drift'
        with self.assertRaises(ValueError):self.u.reserve(0)
    def test_real_path_cannot_be_fixture(self):
        with self.assertRaises(ValueError):live.Unit.create(live.REGISTRY,self.m,self.a,fixture=True)
        with self.assertRaises(ValueError):live.Unit.create(live.journal.REGISTRY,self.m,self.a,fixture=False)
    def test_live_admission_before_credential_or_transport(self):
        from benchmark import local_settings
        self.u.fixture=False
        with patch.object(live,'verify_authority',side_effect=ValueError('unadmitted')),patch.object(local_settings,'read_setting',side_effect=AssertionError('Credential')):
            with self.assertRaises(ValueError):live.exchange(self.u,0)
    def test_new_report_projection_does_not_mutate(self):
        self.send();self.u.close('fixture');s=self.u.snapshot();before=deepcopy(s)
        r=live.readout(self.m,s);self.assertEqual(s,before)
        self.assertFalse(r['v1_historical_result_imported']);self.assertIsNone(r['ordinal_inventory']['overall'])
        self.assertEqual(r['ordinal_inventory']['criterion_counts']['valid_point'],2)
        self.assertEqual(s['requests'][0]['value']['protocol'],live.repair.VERSION)
    def test_journal_tamper_detected(self):
        self.send()
        with self.u.transaction() as db:db.execute("UPDATE events SET hash='altered' WHERE seq=1")
        with self.assertRaises(ValueError):self.u.snapshot()


if __name__=='__main__':unittest.main()
