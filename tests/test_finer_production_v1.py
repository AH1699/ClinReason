"""Production-shaped public route; real adapter with lowest-boundary mocks."""
from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import base64
import http.client
import json
import os
import socket
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import finer_production_v1 as n
from tests.finer_production_fixtures_v1 import BoundaryHarness
from tests.test_atomic_admission_v1 import saved_fixture_evidence,REAL_CONNECT,claim


class ProductionSeamTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data,cls.inventory=saved_fixture_evidence()
    def harness(self):
        h=BoundaryHarness(self.data,self.inventory);h.__enter__();self.addCleanup(h.__exit__,None,None,None);return h
    def resolve(self,h):return n.ProductionResolver().resolve(h.identity)
    def readback(self,h):
        rt=self.resolve(h);rt.store.prepare()
        return n.AdmissionWriter(rt.store,rt.reader,rt.clock).recover()
    def other_claim(self,h,amount='1.000000',name='prior'):
        rt=self.resolve(h);rt.pre_storage();rt.store.prepare();rt.fresh()
        writer=n.AdmissionWriter(rt.store,rt.reader,rt.clock)
        writer.admit(rt.binding,claim(name,amount));return rt,writer
    def renew(self,h):
        h.record['authorization']['valid_until']=(h.now+timedelta(hours=3)).isoformat();h.identity=n.p.sha(h.record)

    def test_default_denies_before_any_io_even_registry_flags(self):
        with patch.object(n,'evidence_reader',side_effect=AssertionError('No evidence reads')), \
             patch.object(n,'sources',side_effect=AssertionError('No source reads')), \
             patch.object(n.sqlite3,'connect',side_effect=AssertionError('No storage')), \
             patch.object(http.client,'HTTPSConnection',side_effect=AssertionError('No HTTP')), \
             patch.object(n,'PRODUCTION_ENABLED',True),patch.object(n,'PRODUCTION_INTENTS',{'x':{}}):
            with self.assertRaises(PermissionError):n.run_authorized('x','x')
        self.assertFalse(n.PRODUCTION_ENABLED);self.assertFalse(n.PRODUCTION_INTENTS)
        self.assertFalse(n.STORAGE_BINDINGS);self.assertFalse(n.SECURE_CREDENTIAL_PROVIDERS)

    def test_real_runtime_storage_adapter_and_shared_validator(self):
        h=self.harness();rt=self.resolve(h)
        self.assertIs(type(rt),n.Runtime);self.assertNotIsInstance(rt,n.prior.FixtureRuntime)
        self.assertIs(type(rt.store),n.BoundStore);self.assertNotIsInstance(rt.store,n.atomic.FixtureStore)
        self.assertTrue(issubclass(n.HTTPAttempt,n.http_core.HTTPAttempt))
        with patch.object(n.prior.MockTransport,'exchange',side_effect=AssertionError('No high-level mock transport')), \
             patch.object(n.prior,'execute',side_effect=AssertionError('No fixture executor')), \
             patch.object(n.prior.proposal.v3,'decode_text',wraps=n.prior.proposal.v3.decode_text) as decode:
            result=h.run()
        self.assertEqual(decode.call_count,16);self.assertEqual(len(h.sent),16)
        self.assertEqual(result['budget']['dispatches'],16);self.assertEqual(result['terminal_reason'],'all_sixteen_completed')
        self.assertEqual(result['budget']['simulated_total_usd'],'35.923258')
        self.assertEqual(result['real_budget']['estimated_reserved_usd'],'28.823258')
        self.assertEqual(result['real_budget']['historical_holds_usd'],'23.000000')
        self.assertEqual(result['bindings'],{'production':0,'storage':0,'credential':0})
        self.assertEqual(result['budget']['unit']['registration'],h.record)
        self.assertEqual(result['budget']['unit']['registration_sha256'],h.identity)
        self.assertFalse(result['acceptance']['engineering_rule_met']);self.assertFalse(result['live_ready'])
        self.assertTrue(all(c.closed for c in h.connections))

    def test_exact_bytes_routes_limits_and_predeclared_repeat_identities(self):
        h=self.harness();result=h.run()
        self.assertEqual(h.sent,[r['payload_sha256'] for r in h.plan['requests']])
        self.assertEqual(len({r['id'] for r in result['budget']['requests']}),16)
        for repeat,first in zip(range(12,16),(0,3,5,10)):self.assertEqual(h.sent[repeat],h.sent[first])
        for row in result['budget']['requests']:
            self.assertEqual(row['capture']['limits'],{'timeout_seconds':240,'max_response_bytes':2097152})
        self.assertTrue(all(x=={'host':'generativelanguage.googleapis.com','port':443,'timeout':240} for x in h.calls))

    def test_credentials_have_no_file_env_fallback(self):
        with patch('os.getenv',side_effect=AssertionError('No env discovery')):
            with self.assertRaises(ValueError):n.secure_credential('not_enrolled',{})

    def test_changed_provider_registration_denied_before_storage(self):
        h=self.harness();h.record['account']['endpoint']='https://other.invalid/v1beta/interactions';h.identity=n.p.sha(h.record)
        with self.assertRaises(ValueError):h.run()
        self.assertFalse((h.directory/'claims.sqlite').exists());self.assertEqual(h.events,[])

    def test_changed_source_registration_denied_before_storage(self):
        h=self.harness();h.record['implementation_sha256']['benchmark/partner_beta/finer_production_v1.py']='0'*64;h.identity=n.p.sha(h.record)
        with self.assertRaises(ValueError):h.run()
        self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_live_scope_cannot_claim_unverified_schema(self):
        h=self.harness();h.record['test_only']=False;h.identity=n.p.sha(h.record)
        with self.assertRaisesRegex(ValueError,'schema acceptance'):h.run()
        self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_bound_plan_caps_and_count_cannot_be_relaxed(self):
        h=self.harness();original=deepcopy(h.record)
        for field,value in [('reserve_usd','8.000000'),('cap_usd','51.000000'),('max_calls',17),('unit_seconds',4000)]:
            h.record=deepcopy(original);h.record['authorization'][field]=value;h.identity=n.p.sha(h.record)
            with self.assertRaises(ValueError):h.run()
        self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_registration_change_during_credential_blocks_send(self):
        h=self.harness()
        def hook(phase,pos):
            if phase=='credential':h.record['authorization']['max_calls']=17
        h.hook=hook;result=h.run()
        self.assertEqual(len(h.sent),0);self.assertEqual(result['budget']['requests'][0]['state'],'not_sent')

    def test_changed_storage_directory_cannot_reset_budget(self):
        h=self.harness();other=h.directory/'other';other.mkdir(mode=0o700);s=other.stat()
        h.record['storage'].update(directory=str(other),device=s.st_dev,inode=s.st_ino);h.identity=n.p.sha(h.record)
        with self.assertRaisesRegex(ValueError,'replace project storage'):h.run()
        self.assertFalse((other/'claims.sqlite').exists())

    def test_two_registrations_same_store_preserve_prior_reservation(self):
        h=self.harness();rt,_=self.other_claim(h);oldkey=rt.store.key;oldid=h.identity
        self.renew(h);self.assertNotEqual(oldid,h.identity)
        self.assertEqual(self.resolve(h).store.key,oldkey)
        result=h.run();self.assertEqual(result['budget']['simulated_total_usd'],'36.923258')
        saved=self.readback(h);self.assertEqual(saved['claims'],2);self.assertEqual(saved['retained_fixture_reserve_usd'],'8.100000')

    def test_renewal_cannot_reset_cap_or_resend_completed_plan(self):
        h=self.harness();h.run();old=(h.directory/'finer-execution.sqlite').read_bytes();self.renew(h)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(old,(h.directory/'finer-execution.sqlite').read_bytes());self.assertEqual(len(h.sent),16)
        self.assertEqual(self.readback(h)['claims'],1)

    def test_new_registration_preserves_cap_from_other_claims(self):
        h=self.harness();self.other_claim(h,'15.000000');self.renew(h)
        with self.assertRaisesRegex(ValueError,'cap risk'):h.run()
        self.assertEqual(len(h.sent),0);self.assertEqual(self.readback(h)['claims'],1)

    def test_unknown_claim_blocks_renewed_registration(self):
        h=self.harness();h.fail[0]='request';h.run();self.renew(h)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(len(h.sent),1);self.assertEqual(self.readback(h)['retained_fixture_reserve_usd'],'7.100000')

    def test_store_reopen_audits_event_tampering(self):
        h=self.harness();self.other_claim(h)
        with REAL_CONNECT(h.directory/'claims.sqlite') as db:db.execute("UPDATE events SET hash='bad'")
        self.renew(h)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[])

    def test_store_symlink_or_partial_initialization_not_repaired(self):
        h=self.harness();(h.directory/'project.lock').touch(mode=0o600)
        with self.assertRaisesRegex(ValueError,'Partial storage'):h.run()
        self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_store_permissions_fail_closed(self):
        h=self.harness();os.chmod(h.directory,0o755)
        with self.assertRaisesRegex(ValueError,'permissions'):h.run()
        self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_existing_ledger_symlink_refused(self):
        h=self.harness();self.other_claim(h);target=h.directory/'copy.sqlite'
        # Retain original test data; the symlink points only within this temp fixture.
        (h.directory/'claims.sqlite').rename(target);(h.directory/'claims.sqlite').symlink_to(target)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[])

    def test_core_lock_blocks_second_writer_without_retry(self):
        h=self.harness();rt=self.resolve(h);rt.store.prepare();writer=n.AdmissionWriter(rt.store,rt.reader,rt.clock)
        with writer.locked(),self.assertRaises(n.atomic.Busy):h.run()
        self.assertEqual(h.events,[])

    def test_durable_atomic_claim_before_credential_and_dispatch_before_http(self):
        # Harness assertions run at the actual credential and request boundaries.
        h=self.harness();h.fail[1]='credential';result=h.run()
        self.assertEqual(len(h.sent),1);self.assertEqual(result['budget']['requests'][1]['state'],'not_sent')
        self.assertEqual(self.readback(h)['retained_fixture_reserve_usd'],'7.100000')

    def test_credentials_failure_has_no_connection(self):
        h=self.harness();h.fail[0]='credential';result=h.run()
        self.assertEqual(h.calls,[]);self.assertEqual(result['budget']['dispatches'],0)

    def test_constructor_failure_consumes_dispatch_intent_without_request(self):
        h=self.harness();h.fail[0]='constructor';result=h.run()
        self.assertEqual(result['budget']['dispatches'],1);self.assertEqual(len(h.sent),0)
        self.assertEqual(result['budget']['requests'][0]['state'],'unknown')

    def test_partial_and_truncated_raw_bodies_preserved(self):
        for fault in ('partial','truncated','oversized'):
            with self.subTest(fault=fault),BoundaryHarness(self.data,self.inventory) as h:
                h.fail[0]=fault;result=h.run();row=result['budget']['requests'][0]
                self.assertEqual(row['state'],'unknown');self.assertFalse(row['capture']['complete'])
                raw=base64.b64decode(row['capture']['raw_base64']);self.assertEqual(len(raw),2097152 if fault=='oversized' else 32)
                self.assertEqual(row['capture']['truncated_capture'],fault=='oversized');self.assertTrue(h.connections[0].closed)

    def test_malformed_complete_body_is_replayable_and_no_retry(self):
        h=self.harness();h.fail[0]='malformed';result=h.run();row=result['budget']['requests'][0]
        self.assertEqual(row['state'],'rejected');self.assertTrue(row['capture']['complete'])
        raw=base64.b64decode(row['capture']['raw_base64'])
        value,bill,reason=n.prior.decode(h.plan,h.plan['requests'][0],200,raw)
        self.assertEqual((value,bill,reason),(row['value'],row['billing'],row['failure']))
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(len(h.sent),1)

    def test_usage_fees_and_http_error_stop_with_retained_allowance(self):
        for fault in ('usage','fees','403'):
            with self.subTest(fault=fault),BoundaryHarness(self.data,self.inventory) as h:
                h.fail[0]=fault;result=h.run();row=result['budget']['requests'][0]
                self.assertEqual(row['state'],'rejected');self.assertEqual(len(h.sent),1)
                self.assertEqual(row['exposure'],n.prior.ticks(h.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))

    def test_advancing_transport_clock_refreshes_without_deadline_reset(self):
        h=self.harness();start=h.now
        h.hook=lambda phase,pos:setattr(h,'now',h.now+timedelta(seconds=180)) if phase=='read' else None
        result=h.run();self.assertEqual(len(h.sent),16);self.assertEqual((h.now-start).total_seconds(),2880)
        self.assertEqual(len({r['unit_deadline'] for r in result['inspection_checks']}),1)
        self.assertGreater(len({r['inspection_expires'] for r in result['inspection_checks']}),15)

    def test_slow_constructor_blocks_at_actual_request_boundary(self):
        h=self.harness();start=h.now
        h.hook=lambda phase,pos:setattr(h,'now',start+timedelta(seconds=3361)) if phase=='constructor' else None
        result=h.run();self.assertEqual(len(h.calls),1);self.assertEqual(len(h.sent),0)
        self.assertEqual(result['budget']['requests'][0]['state'],'unknown');self.assertTrue(h.connections[0].closed)

    def test_verification_delay_over_sixty_seconds_prevents_http(self):
        h=self.harness();armed=[False];delayed=[False]
        def hook(phase,pos):
            if phase=='credential':armed[0]=True
        def read_hook(reader,rel,count):
            if armed[0] and not delayed[0]:h.now+=timedelta(seconds=61);delayed[0]=True
        h.hook=hook;h.reader.hook=read_hook;result=h.run()
        self.assertEqual(len(h.sent),0);self.assertEqual(len(h.calls),0)

    def test_post_response_time_overrun_retains_full_result_and_stops(self):
        h=self.harness();h.hook=lambda phase,pos:setattr(h,'now',h.now+timedelta(seconds=241)) if phase=='read' else None
        result=h.run();row=result['budget']['requests'][0]
        self.assertEqual(row['failure'],'post_response_time_overrun');self.assertTrue(row['capture']['complete'])
        self.assertIsNotNone(row['billing']);self.assertEqual(len(h.sent),1)

    def test_finished_response_does_not_need_future_timeout_to_be_preserved(self):
        h=self.harness();h.record['authorization']['valid_until']=(h.now+timedelta(seconds=300)).isoformat();h.identity=n.p.sha(h.record)
        h.hook=lambda phase,pos:setattr(h,'now',h.now+timedelta(seconds=200)) if phase=='read' else None
        result=h.run();self.assertEqual(len(h.sent),1);self.assertEqual(result['budget']['requests'][0]['state'],'accepted')

    def test_source_drift_during_response_retains_raw_and_stops(self):
        h=self.harness();h.hook=lambda phase,pos:h.drift() if phase=='read' else None
        result=h.run();row=result['budget']['requests'][0]
        self.assertEqual(row['failure'],'post_response_integrity_failure');self.assertTrue(row['capture']['complete'])
        self.assertEqual(len(h.sent),1)

    def test_registration_drift_during_response_preserves_completed_body(self):
        h=self.harness()
        def hook(phase,pos):
            if phase=='read':h.record['account']['model']='changed'
        h.hook=hook;result=h.run()
        self.assertEqual(result['budget']['requests'][0]['failure'],'post_response_integrity_failure')
        self.assertTrue(result['budget']['requests'][0]['capture']['complete'])

    def test_schema_controls_and_semantic_gate_are_shared(self):
        h=self.harness()
        def mutate(raw,pos):
            if pos==4:
                block=raw['steps'][0]['content'][0];value=json.loads(block['text'])
                value['assessments'][0].update(state='graded',level=4,ordinal_interval=[4,4],boundary_concern='')
                block['text']=n.p.encoded(value)
        h.mutate=mutate;result=h.run();self.assertEqual(len(h.sent),5)
        self.assertEqual(result['budget']['requests'][-1]['state'],'rejected');self.assertFalse(result['acceptance']['engineering_rule_met'])

    def test_usage_overage_not_hidden_by_envelope(self):
        h=self.harness();h.mutate=lambda raw,pos:raw['usage'].update(total_input_tokens=100000000,total_tokens=100000300)
        result=h.run();self.assertGreater(float(result['budget']['simulated_total_usd']),50)
        self.assertEqual(len(h.sent),1)

    def test_no_http_after_authority_expiry(self):
        h=self.harness();h.now+=timedelta(hours=3)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[]);self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_source_drift_before_storage_creates_no_ledger(self):
        h=self.harness();rt=self.resolve(h);h.drift()
        with self.assertRaises(ValueError):rt.pre_storage()
        self.assertFalse((h.directory/'claims.sqlite').exists())

    def test_real_transport_error_retains_known_partial_prefix_and_no_fallback(self):
        h=self.harness();h.fail[2]='request';result=h.run()
        self.assertEqual(len(h.sent),3);self.assertEqual([r['state'] for r in result['budget']['requests']],['accepted','accepted','unknown'])
        self.assertEqual(result['acceptance']['diagnostic']['request_state_counts']['not_observed'],13)
        self.assertEqual(self.readback(h)['retained_fixture_reserve_usd'],'7.100000')

    def test_ledger_binding_revoke_between_credential_and_socket_stops(self):
        h=self.harness()
        def hook(phase,pos):
            if phase=='credential':h.storage['store_id']='revoked-fixture-store'
        h.hook=hook
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.calls,[])
        # Revoke only the fictional binding; restore it for read-only audit.
        h.storage=deepcopy(h.record['storage'])
        self.assertEqual(self.readback(h)['retained_fixture_reserve_usd'],'7.100000')


if __name__=='__main__':unittest.main()
