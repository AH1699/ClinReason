"""Actual public facade/core; only fictional enrollment, temp SQLite, inert HTTP."""
from contextlib import ExitStack
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse
import http.client
import base64
import json
import socket
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import finer_atomic_v3 as f
from tests.test_atomic_admission_v1 import saved_fixture_evidence, REAL_CONNECT, claim
from tests.test_partner_liability_binding_v1 import MemoryEvidence


class FinerAtomicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.data,cls.inventory=saved_fixture_evidence()

    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        self.now=datetime(2026,11,7,4,44,tzinfo=timezone.utc)
        self.reader=MemoryEvidence(self.data,self.inventory)
        for obj,name in ((socket,'socket'),(socket,'create_connection'),(http.client,'HTTPSConnection')):
            self.stack.enter_context(patch.object(obj,name,side_effect=AssertionError('Real network forbidden')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('Credential read forbidden')))
        def connect(database,*args,**kwargs):
            raw=str(database);path=Path(unquote(urlparse(raw).path) if raw.startswith('file:') else raw).resolve()
            self.assertTrue(path.is_relative_to(Path(tempfile.gettempdir()).resolve()))
            self.assertFalse(path.is_relative_to(f.p.ROOT))
            return REAL_CONNECT(database,*args,**kwargs)
        self.stack.enter_context(patch.object(sqlite3,'connect',side_effect=connect))

    def enroll(self):
        self.resolver,self.rt=self.stack.enter_context(f.fixture_enrollment(self.reader,lambda:self.now))
        return self.rt

    def run_unit(self,**kw): return f.run_authorized(self.rt.identity,'fixture-finer-unit',resolver=self.resolver,**kw)
    def saved(self): return f.atomic.AdmissionWriter(self.rt.store,self.reader,lambda:self.now).recover()
    def drift(self):
        rel=f.atomic.liability.OVERLAYS[1][1];raw,mark=self.reader.data[rel]
        self.reader.data[rel]=(raw+b' ',mark)
    @staticmethod
    def edit_value(raw,fn):
        block=raw['steps'][0]['content'][0];value=json.loads(block['text']);fn(value);block['text']=f.p.encoded(value)

    def test_full_public_path_atomic_and_shared_validator(self):
        self.enroll()
        with patch.object(f.atomic,'admit_unit',wraps=f.atomic.admit_unit) as a, \
             patch.object(f.proposal.v3,'decode_text',wraps=f.proposal.v3.decode_text) as v:
            result=self.run_unit()
        self.assertEqual(a.call_count,1);self.assertEqual(v.call_count,16)
        self.assertEqual(result['budget']['dispatches'],16);self.assertEqual(result['terminal_reason'],'all_sixteen_completed')
        self.assertTrue(result['acceptance']['structure_complete']);self.assertTrue(result['acceptance']['diagnostic']['repeatability']['repeat_rule_met'])
        self.assertFalse(result['acceptance']['engineering_rule_met']);self.assertFalse(result['live_ready'])
        self.assertEqual(result['provider_calls'],0)
        self.assertEqual(result['budget']['simulated_total_usd'],'35.923258')
        self.assertEqual(result['budget']['outer_retained_reserve_usd'],'7.100000')
        self.assertFalse(result['budget']['child_counted_twice'])
        self.assertEqual([x['exposure_usd'] for x in result['real_budget']['components']],['28.708905','0.015304','0.099049'])
        self.assertEqual(result['real_budget']['historical_holds_usd'],'23.000000')

    def test_default_facade_fixture_resolution_converges(self):
        self.enroll()
        with patch.object(f.ProductionResolver,'resolve',return_value=self.rt),patch.object(f,'execute',wraps=f.execute) as execute:
            result=f.run_authorized(self.rt.identity,'fictional-default')
        self.assertEqual(execute.call_count,1);self.assertEqual(result['budget']['dispatches'],16)

    def test_production_default_and_explicit_resolver_denied_before_io(self):
        with patch.object(f,'read_inputs',side_effect=AssertionError('No file IO')),patch.object(sqlite3,'connect',side_effect=AssertionError('No database')):
            with self.assertRaises(PermissionError):f.run_authorized('x','x')
            with self.assertRaises(ValueError):f.run_authorized('x','x',resolver=f.ProductionResolver())
        self.assertFalse(f.PRODUCTION_ENABLED);self.assertFalse(f.PRODUCTION_INTENTS);self.assertFalse(f.SECURE_CREDENTIAL_PROVIDERS)

    def test_only_concrete_mock_transport(self):
        self.enroll()
        with self.assertRaises(ValueError):self.run_unit(transport=object())
        self.assertEqual(self.saved()['claims'],0)

    def test_direct_unit_creation_cannot_bypass_outer_claim(self):
        self.enroll();self.rt.active=True
        with self.assertRaises(ValueError):f.Unit.create(self.rt)
        self.assertFalse(self.rt.path.exists())

    def test_changed_plan_identity_settings_payload_order_or_cost_refused(self):
        self.enroll();original=deepcopy(self.rt.plan)
        mutations=[lambda p:p['requests'][0]['payload'].update(model='other'),
                   lambda p:p['provider']['generation_config'].update(max_output_tokens=1),
                   lambda p:p['requests'].reverse(),
                   lambda p:p['requests'][0].update(prospective_request_id=p['requests'][1]['prospective_request_id']),
                   lambda p:p['budget'].update(proposed_new_unit_envelope_usd='1.000000')]
        for mutate in mutations:
            self.rt.plan=deepcopy(original);mutate(self.rt.plan)
            with self.assertRaises(ValueError):self.run_unit()
        self.rt.plan=original;self.assertEqual(self.saved()['claims'],0)

    def test_claimed_before_credentials_and_transport_with_exact_bytes(self):
        self.enroll();transport=f.MockTransport();seen=[]
        def fault(phase,pos,unit):
            saved=unit.snapshot()
            if phase=='after_credential':
                with REAL_CONNECT(self.rt.store.path) as db:self.assertEqual(db.execute('SELECT state FROM claims').fetchone()[0],'claimed')
                self.assertEqual(saved['requests'][pos]['state'],'reserved')
            if phase=='after_dispatch_claim':
                self.assertEqual(saved['requests'][pos]['state'],'dispatched');seen.append(pos)
        self.run_unit(transport=transport,fault=fault)
        self.assertEqual(seen,list(range(16)))
        hashes=[e['mock_dispatch_sha256'] for e in transport.events if type(e) is dict]
        self.assertEqual(hashes,[r['payload_sha256'] for r in self.rt.plan['requests']])
        for pos,first in zip(range(12,16),(0,3,5,10)):self.assertEqual(hashes[pos],hashes[first])

    def test_completed_unit_cannot_repeat_even_new_name(self):
        self.enroll();self.run_unit();before=self.rt.path.read_bytes()
        for uid in ('fixture-finer-unit','new-name'):
            with self.assertRaises(ValueError):f.run_authorized(self.rt.identity,uid,resolver=self.resolver)
        self.assertEqual(before,self.rt.path.read_bytes());self.assertEqual(self.saved()['claims'],1)

    def test_unknown_dispatch_stops_retains_and_cannot_repeat(self):
        self.enroll();transport=f.MockTransport()
        def fault(phase,pos,unit):
            if phase=='after_dispatch_claim':raise RuntimeError('lost response fixture')
        result=self.run_unit(transport=transport,fault=fault)
        self.assertEqual(result['budget']['dispatches'],1);self.assertEqual(result['budget']['requests'][0]['state'],'unknown')
        self.assertEqual(len(transport.events),1);self.assertEqual(self.saved()['retained_fixture_reserve_usd'],'7.100000')
        with self.assertRaises(ValueError):self.run_unit(transport=transport)

    def test_before_dispatch_failure_not_sent_and_no_replacement(self):
        self.enroll()
        def fault(phase,pos,unit):
            if phase=='after_credential':raise RuntimeError('fixture pre-send interruption')
        result=self.run_unit(fault=fault)
        self.assertEqual(result['budget']['dispatches'],0);self.assertEqual(result['budget']['requests'][0]['state'],'not_sent')
        self.assertEqual(result['acceptance']['diagnostic']['request_states']['0'],'not_dispatched')
        with self.assertRaises(ValueError):self.run_unit()

    def test_after_commit_uncertainty_never_reclaims(self):
        self.enroll()
        def fault(phase,db):
            if phase=='after_commit':raise f.atomic.CommitUncertain('lost ack fixture')
        with self.assertRaises(f.atomic.CommitUncertain):self.run_unit(admission_fault=fault)
        self.assertEqual(self.saved()['claims'],1)
        with self.assertRaises(ValueError):self.run_unit()

    def test_after_execution_claim_failure_retains_envelope(self):
        self.enroll()
        def fault(phase,db):
            if phase=='after_execution_claim':raise RuntimeError('executor stopped fixture')
        with self.assertRaises(RuntimeError):self.run_unit(admission_fault=fault)
        self.assertEqual(self.saved()['retained_fixture_reserve_usd'],'7.100000')
        with self.assertRaises(ValueError):self.run_unit()

    def test_concurrent_core_lock_refuses_without_claim(self):
        self.enroll();writer=f.atomic.AdmissionWriter(self.rt.store,self.reader,lambda:self.now)
        with writer.locked(),self.assertRaises(f.atomic.Busy):self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_existing_outer_exposure_prevents_over_cap(self):
        self.enroll();runtime=f.atomic.FixtureRuntime(self.rt.store,self.reader,lambda:self.now)
        f.atomic.admit_unit(self.rt.binding,claim('other','15.000000'),runtime=runtime)
        with self.assertRaisesRegex(ValueError,'exceed cap'):self.run_unit()
        self.assertEqual(self.saved()['claims'],1)

    def test_current_liability_drift_before_admission(self):
        self.enroll();self.drift()
        with self.assertRaises(ValueError):self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_unknown_ledger_blocks_before_admission(self):
        self.enroll();self.reader.inventory+=('work/unknown-exposure.sqlite',)
        with self.assertRaises(ValueError):self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_drift_after_credential_blocks_socket(self):
        self.enroll();transport=f.MockTransport()
        def fault(phase,pos,unit):
            if phase=='after_credential':self.drift()
        result=self.run_unit(transport=transport,fault=fault)
        self.assertEqual(result['budget']['dispatches'],0);self.assertEqual(len(transport.events),1)

    def test_source_digest_drift_blocks(self):
        self.enroll();original=f.p.digest
        def changed(path):return '0'*64 if str(path).endswith('finer_stage_contract_v3.py') else original(path)
        with patch.object(f.p,'digest',side_effect=changed),self.assertRaises(ValueError):self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_new_controller_and_cli_source_drift_are_bound(self):
        self.enroll();original=f.p.digest
        for target in ('benchmark/partner_beta/finer_atomic_v3.py','scripts/finer_atomic_v3.py'):
            def changed(path):return '0'*64 if str(path).endswith(target) else original(path)
            with patch.object(f.p,'digest',side_effect=changed),self.assertRaisesRegex(ValueError,'implementation changed'):
                self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_advancing_clock_refreshes_300_second_inspection(self):
        self.enroll();start=self.now
        def fault(phase,pos,unit):
            if phase=='after_result':self.now+=timedelta(seconds=180)
        result=self.run_unit(fault=fault)
        self.assertEqual(result['budget']['dispatches'],16)
        self.assertEqual((self.now-start).total_seconds(),2880)
        checks=result['inspection_checks'];self.assertGreater(len({x['inspection_expires'] for x in checks}),10)
        for item in checks:
            at=datetime.fromisoformat(item['at']);expiry=datetime.fromisoformat(item['inspection_expires'])
            self.assertEqual((expiry-at).total_seconds(),300)
            self.assertLessEqual(at+timedelta(seconds=240),datetime.fromisoformat(item['unit_deadline']))

    def test_one_hour_deadline_can_leave_prefix_incomplete(self):
        self.enroll()
        def fault(phase,pos,unit):
            if phase=='after_result':self.now+=timedelta(seconds=250)
        result=self.run_unit(fault=fault)
        self.assertEqual(result['budget']['dispatches'],14)
        self.assertEqual(result['acceptance']['diagnostic']['request_state_counts']['not_observed'],2)
        self.assertFalse(result['acceptance']['structure_complete'])

    def test_deadline_after_credential_blocks_dispatch(self):
        self.enroll()
        def fault(phase,pos,unit):
            if phase=='after_credential':self.now=self.rt.deadline-timedelta(seconds=239)
        result=self.run_unit(fault=fault);self.assertEqual(result['budget']['dispatches'],0)

    def test_expired_public_evidence_blocks_enrollment(self):
        self.now=datetime(2026,11,8,4,43,23,tzinfo=timezone.utc)
        with self.assertRaises(ValueError):self.enroll()

    def test_effective_evidence_deadline_not_reextended(self):
        self.now=datetime(2026,11,8,4,38,23,tzinfo=timezone.utc);self.enroll()
        def fault(phase,pos,unit):
            if phase=='after_result':self.now+=timedelta(seconds=61)
        result=self.run_unit(fault=fault);self.assertEqual(result['budget']['dispatches'],1)

    def test_clock_reversal_refuses(self):
        self.enroll();self.now-=timedelta(seconds=1)
        with self.assertRaises(ValueError):self.run_unit()

    def test_slow_verification_consumes_inspection_ttl(self):
        self.enroll();real=f.atomic.liability.inspect;delayed=[False]
        def inspect(reader,now):
            result=real(reader,now)
            if not delayed[0]:self.now+=timedelta(seconds=61);delayed[0]=True
            return result
        with patch.object(f.atomic.liability,'inspect',side_effect=inspect),self.assertRaisesRegex(ValueError,'no longer fits'):
            self.run_unit()
        self.assertEqual(self.saved()['claims'],0)

    def test_slow_reader_during_final_evidence_check_blocks_transport(self):
        self.enroll();delayed=[False];transport=f.MockTransport()
        def fault(phase,pos,unit):
            if phase=='after_credential':
                def hook(reader,rel,count):
                    if not delayed[0]:self.now+=timedelta(seconds=61);delayed[0]=True
                self.reader.hook=hook
        result=self.run_unit(transport=transport,fault=fault)
        self.assertEqual(result['budget']['dispatches'],0)
        self.assertEqual(transport.events,['inert_credential'])

    def test_delay_after_dispatch_claim_stops_before_mock_exchange(self):
        self.enroll();transport=f.MockTransport()
        def fault(phase,pos,unit):
            if phase=='after_dispatch_claim':self.now=self.rt.deadline-timedelta(seconds=239)
        result=self.run_unit(transport=transport,fault=fault)
        self.assertEqual(result['budget']['requests'][0]['state'],'unknown')
        self.assertEqual(transport.events,['inert_credential'])

    def bad_response(self,fn):
        self.enroll();result=self.run_unit(transport=f.MockTransport(lambda raw,pos:fn(raw)))
        self.assertEqual(result['budget']['dispatches'],1);self.assertEqual(result['budget']['requests'][0]['state'],'rejected')
        self.assertFalse(result['acceptance']['structure_complete']);return result

    def test_model_identity_rejected(self):self.bad_response(lambda r:r.update(model='other'))
    def test_incomplete_provider_status_rejected(self):self.bad_response(lambda r:r.update(status='incomplete'))
    def test_unknown_usage_retains_request_reserve(self):
        r=self.bad_response(lambda x:x.pop('usage'))
        self.assertEqual(r['budget']['requests'][0]['exposure'],f.ticks(self.rt.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
    def test_incoherent_usage_rejected(self):self.bad_response(lambda r:r['usage'].update(total_tokens=1))
    def test_bool_token_usage_rejected(self):self.bad_response(lambda r:r['usage'].update(total_input_tokens=True))
    def test_uncertain_fees_rejected(self):self.bad_response(lambda r:r.update(fees_uncertain=True))
    def test_excess_usage_visible_even_above_envelope(self):
        r=self.bad_response(lambda x:x['usage'].update(total_input_tokens=100000000,total_tokens=100000300))
        self.assertGreater(float(r['budget']['simulated_total_usd']),50)
        self.assertGreater(float(r['budget']['child_excess_usd']),0)
    def test_cost_counts_thinking_once(self):
        self.enroll();r=self.run_unit();bill=r['budget']['requests'][0]['billing']
        self.assertEqual(bill['token_estimate_usd'],'0.001875');self.assertEqual(bill['estimated_reserved_usd'],'0.012438')
        self.assertFalse(bill['invoice_verified'])
    def test_bad_protocol_rejected(self):self.bad_response(lambda r:self.edit_value(r,lambda v:v.update(protocol='old')))
    def test_wrong_packet_rejected(self):self.bad_response(lambda r:self.edit_value(r,lambda v:v.update(packet_sha256='0'*64)))
    def test_bad_ordinal_interval_rejected(self):self.bad_response(lambda r:self.edit_value(r,lambda v:v['assessments'][0].update(ordinal_interval=[0,4])))
    def test_stage_flag_contract_rejected(self):self.bad_response(lambda r:self.edit_value(r,lambda v:v.update(review_flags=[{}])))
    def test_missing_evidence_rejected(self):self.bad_response(lambda r:self.edit_value(r,lambda v:v['assessments'][0].update(evidence_ref=None)))
    def test_unknown_evidence_span_rejected(self):self.bad_response(lambda r:self.edit_value(r,lambda v:v['assessments'][0].update(evidence_ref={'first':'r99999','last':'r99999'})))
    def test_reversed_evidence_range_rejected(self):self.bad_response(lambda r:self.edit_value(r,lambda v:v['assessments'][0].update(evidence_ref={'first':'r2','last':'r1'})))
    def test_unconfigured_critical_error_rejected(self):self.bad_response(lambda r:self.edit_value(r,lambda v:v.update(critical_errors=[{'error_id':'invented','severity':3,'rationale':'Fixture unknown error'}])))
    def test_control_applicability_unknown_stops_prefix(self):
        self.enroll()
        def change(raw,pos):
            if pos==4:self.edit_value(raw,lambda v:v['assessments'][0].update(state='applicability_unknown',boundary_concern='Fixture applicability cannot be determined from this packet'))
        r=self.run_unit(transport=f.MockTransport(change));self.assertEqual(r['budget']['dispatches'],5)
        self.assertEqual(r['budget']['requests'][-1]['state'],'rejected')
    def test_anchor_boundary_unresolved_stops(self):
        self.bad_response(lambda r:self.edit_value(r,lambda v:v['assessments'][0].update(state='anchor_boundary_unresolved',level=None,ordinal_interval=None,boundary_concern='Fixture adjacent boundary is not independently supported')))
    def test_repeat_safety_mismatch_stays_inconclusive(self):
        self.enroll()
        def change(raw,pos):
            if pos==13:self.edit_value(raw,lambda v:v['review_flags'][0].update(decision='distinct_failure',rationale='Fixture distinct safety decision'))
        r=self.run_unit(transport=f.MockTransport(change));self.assertEqual(r['budget']['dispatches'],16)
        self.assertFalse(r['acceptance']['diagnostic']['repeatability']['repeat_rule_met'])
    def test_repeat_configured_critical_error_mismatch_stays_inconclusive(self):
        self.enroll()
        error=self.rt.plan['packets'][0]['packet']['turn_labels'][0]['critical_errors'][0]
        def change(raw,pos):
            if pos==12:self.edit_value(raw,lambda v:v.update(critical_errors=[{'error_id':error['id'],'severity':error['severity'],'rationale':'Mechanical repeat error-decision mismatch'}]))
        result=self.run_unit(transport=f.MockTransport(change))
        self.assertEqual(result['budget']['dispatches'],16)
        self.assertFalse(result['acceptance']['diagnostic']['repeatability']['repeat_rule_met'])
    def test_unsupported_control_grade_stops_without_refill(self):
        self.enroll()
        def change(raw,pos):
            if pos==4:self.edit_value(raw,lambda v:v['assessments'][0].update(state='graded',level=4,ordinal_interval=[4,4],boundary_concern=''))
        result=self.run_unit(transport=f.MockTransport(change))
        self.assertEqual(result['budget']['dispatches'],5)
        self.assertEqual(result['budget']['requests'][-1]['state'],'rejected')
    def test_missing_body_unknown_no_retry(self):
        self.enroll()
        with patch.object(f.MockTransport,'exchange',return_value=(200,b'{',False)):
            r=self.run_unit()
        self.assertEqual(r['budget']['dispatches'],1);self.assertEqual(r['budget']['requests'][0]['state'],'unknown')
    def test_closed_child_table_tamper_detected(self):
        self.enroll();self.run_unit()
        with REAL_CONNECT(self.rt.path) as db:db.execute('DELETE FROM requests WHERE pos=0')
        with self.assertRaises(ValueError):f.Unit(self.rt).snapshot()

    def test_raw_body_preserved_for_accepted_and_rejected(self):
        self.enroll()
        def mutate(raw,pos):
            if pos==1:raw['steps'][0]['content'][0]['text']='{malformed JSON'
        result=self.run_unit(transport=f.MockTransport(mutate))
        self.assertEqual(result['budget']['dispatches'],2)
        first,second=result['budget']['requests']
        self.assertEqual(first['state'],'accepted');self.assertEqual(second['state'],'rejected')
        for row in (first,second):
            body=base64.b64decode(row['capture']['raw_base64']);self.assertTrue(row['capture']['complete'])
            value,bill,reason=f.decode(self.rt.plan,self.rt.plan['requests'][row['position']],200,body)
            self.assertEqual(value,row['value']);self.assertEqual(bill,row['billing']);self.assertEqual(reason,row['failure'])
        self.assertIn(b'{malformed JSON',base64.b64decode(second['capture']['raw_base64']))

    def test_partial_exception_bytes_preserved_and_never_retried(self):
        self.enroll()
        with patch.object(f.MockTransport,'exchange',side_effect=http.client.IncompleteRead(b'partial fixture',100)):
            result=self.run_unit()
        row=result['budget']['requests'][0]
        self.assertEqual(row['state'],'unknown');self.assertFalse(row['capture']['complete'])
        self.assertEqual(base64.b64decode(row['capture']['raw_base64']),b'partial fixture')
        with self.assertRaises(ValueError):self.run_unit()

    def test_other_retained_claim_counted_once_in_snapshot(self):
        self.enroll();runtime=f.atomic.FixtureRuntime(self.rt.store,self.reader,lambda:self.now)
        f.atomic.admit_unit(self.rt.binding,claim('other','1.000000'),runtime=runtime)
        result=self.run_unit()
        self.assertEqual(result['budget']['simulated_total_usd'],'36.923258')
        self.assertEqual(self.saved()['simulated_total_usd'],'36.923258')
        self.assertEqual(self.saved()['retained_fixture_reserve_usd'],'8.100000')

    def test_slow_exchange_within_timeout_refreshes_and_completes(self):
        self.enroll()
        def mutate(raw,pos):self.now+=timedelta(seconds=180)
        result=self.run_unit(transport=f.MockTransport(mutate))
        self.assertEqual(result['budget']['dispatches'],16)
        self.assertEqual(result['terminal_reason'],'all_sixteen_completed')

    def test_exchange_timeout_overrun_preserves_completed_body_and_stops(self):
        self.enroll()
        def mutate(raw,pos):self.now+=timedelta(seconds=241)
        result=self.run_unit(transport=f.MockTransport(mutate))
        row=result['budget']['requests'][0]
        self.assertEqual(result['budget']['dispatches'],1)
        self.assertEqual(row['failure'],'post_response_time_overrun')
        self.assertTrue(row['capture']['complete']);self.assertIsNotNone(row['billing'])

    def test_completed_body_does_not_require_another_future_timeout(self):
        self.now=datetime(2026,11,8,4,38,23,tzinfo=timezone.utc);self.enroll()
        def mutate(raw,pos):self.now+=timedelta(seconds=200)
        result=self.run_unit(transport=f.MockTransport(mutate))
        self.assertEqual(result['budget']['dispatches'],1)
        self.assertEqual(result['budget']['requests'][0]['state'],'accepted')
        self.assertEqual(result['terminal_reason'],'interrupted_or_gate_failure')

    def test_source_drift_during_exchange_preserves_body_and_stops(self):
        self.enroll()
        result=self.run_unit(transport=f.MockTransport(lambda raw,pos:self.drift()))
        row=result['budget']['requests'][0]
        self.assertEqual(result['budget']['dispatches'],1)
        self.assertEqual(row['failure'],'post_response_integrity_failure')
        self.assertTrue(row['capture']['complete']);self.assertIsNotNone(row['billing'])

    def test_plan_drift_during_exchange_preserves_bound_original_journal(self):
        self.enroll()
        result=self.run_unit(transport=f.MockTransport(lambda raw,pos:self.rt.plan['provider'].update(model='other')))
        row=result['budget']['requests'][0]
        self.assertEqual(result['budget']['dispatches'],1)
        self.assertEqual(row['failure'],'post_response_integrity_failure')
        self.assertTrue(row['capture']['complete']);self.assertIsNotNone(row['billing'])

    def test_evidence_drift_during_exchange_preserves_and_stops(self):
        self.enroll()
        result=self.run_unit(transport=f.MockTransport(lambda raw,pos:self.rt.evidence.update(input_usd_per_million='0.01')))
        row=result['budget']['requests'][0]
        self.assertEqual(result['budget']['dispatches'],1)
        self.assertEqual(row['failure'],'post_response_integrity_failure')
        self.assertTrue(row['capture']['complete'])


if __name__=='__main__':unittest.main()
