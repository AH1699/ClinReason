"""Only the two additive admission fixes; no older suite or real activation."""
from copy import deepcopy
from datetime import timedelta
import json
import os
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import finer_production_v2 as n
from tests.finer_production_fixtures_v2 import BoundaryHarness
from tests.test_atomic_admission_v1 import saved_fixture_evidence,REAL_CONNECT,claim


class AdmissionV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data,cls.inventory=saved_fixture_evidence()
    def harness(self):
        h=BoundaryHarness(self.data,self.inventory);h.__enter__();self.addCleanup(h.__exit__,None,None,None);return h
    def resolve(self,h):return n.ProductionResolver().resolve(h.identity)
    def writer(self,h):
        rt=self.resolve(h);return rt,n.AdmissionWriter(rt.store,rt.reader,rt.clock)
    def renew(self,h):
        h.record['authorization']['valid_until']=(h.now+timedelta(hours=3)).isoformat();h.identity=n.p.sha(h.record)
    def other(self,h,amount='1.000000'):
        rt,w=self.writer(h);w.admit(rt.binding,claim('prior',amount));return rt,w
    def claims(self,h):
        with REAL_CONNECT(h.directory/'claims.sqlite') as db:
            return [json.loads(r[0]) for r in db.execute('SELECT data FROM claims')]

    def test_default_remains_disabled_before_io_even_flags(self):
        with patch.object(n,'evidence_reader',side_effect=AssertionError('No I/O')),\
             patch.object(n,'PRODUCTION_ENABLED',True),patch.object(n,'PRODUCTION_INTENTS',{'fake':{}}),\
             patch.object(sqlite3,'connect',side_effect=AssertionError('No store')):
            with self.assertRaises(PermissionError):n.run_authorized('fake','fake')
        self.assertFalse(n.PRODUCTION_ENABLED);self.assertFalse(n.PRODUCTION_INTENTS)
        self.assertFalse(n.STORAGE_BINDINGS);self.assertFalse(n.SECURE_CREDENTIAL_PROVIDERS)

    def test_first_planned_request_can_establish_exact_acceptance(self):
        h=self.harness();v=h.run()
        self.assertFalse(h.record['test_only'])  # No test_only acceptance bypass.
        self.assertEqual(v['budget']['dispatches'],16);self.assertEqual(v['extra_preflight_calls'],0)
        self.assertEqual(h.sent,[r['payload_sha256'] for r in h.plan['requests']])
        first=v['request_acceptance'][0];self.assertTrue(first['request_accepted_observed'])
        self.assertTrue(first['local_output_and_evidence_valid'])
        for key in ('provider_schema_enforcement_verified','semantic_clinical_adequacy_verified','repeat_consistency_proven'):
            self.assertFalse(first[key])
        self.assertEqual(first['acceptance_scope'],'this_exact_payload_only')
        self.assertFalse(v['live_ready'])

    def test_http200_not_local_validity_or_adequacy(self):
        h=self.harness();h.fail[0]='malformed';v=h.run()
        self.assertEqual(len(h.sent),1);first=v['request_acceptance'][0]
        self.assertTrue(first['request_accepted_observed']);self.assertFalse(first['local_output_and_evidence_valid'])
        self.assertEqual(v['budget']['requests'][0]['state'],'rejected')
        self.assertEqual(self.claims(h)[0]['state'],'uncertain')

    def test_rejection_unknown_and_missing_usage_stop_no_next(self):
        for fault in ('403','request','usage'):
            with self.subTest(fault=fault),BoundaryHarness(self.data,self.inventory) as h:
                h.fail[0]=fault;v=h.run();self.assertEqual(len(h.sent),1)
                self.assertEqual(v['budget']['outer_retained_reserve_usd'],'7.100000')
                self.assertEqual(self.claims(h)[0]['state'],'uncertain')
                self.renew(h)
                with self.assertRaises(ValueError):h.run()
                self.assertEqual(len(h.sent),1)

    def test_no_flag_scope_or_cross_schema_bypass(self):
        h=self.harness();original=deepcopy(h.record)
        for test_only in (True,False):
            for key in ('first_payload_sha256','all_schemas_sha256','validator_sources_sha256'):
                h.record=deepcopy(original);h.record['test_only']=test_only;h.record['acceptance_contract'][key]='0'*64
                h.identity=n.p.sha(h.record)
                with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[]);self.assertEqual(self.claims(h),[])

    def test_wrong_provider_settings_source_or_authority_refused(self):
        h=self.harness();original=deepcopy(h.record)
        for group,key,value in (('account','model','another'),('authorization','max_calls',17),
            ('authorization','reserve_usd','8.000000'),('implementation_sha256',n.SOURCES[-1],'bad'),
            ('authorization','scope','normal_operation')):
            h.record=deepcopy(original);h.record[group][key]=value;h.identity=n.p.sha(h.record)
            with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[])

    def test_durable_first_result_and_prior_order_guard(self):
        h=self.harness();h.fail[1]='credential';v=h.run()
        self.assertEqual([r['state'] for r in v['budget']['requests']],['accepted','not_sent'])
        self.assertEqual(len(h.sent),1);self.assertEqual(self.claims(h)[0]['state'],'uncertain')
        self.renew(h)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(len(h.sent),1)

    def test_both_overlays_holds_and_own_claims_count_once(self):
        h=self.harness();self.other(h);self.renew(h);v=h.run()
        self.assertEqual(v['historical_budget']['estimated_reserved_usd'],'28.823258')
        self.assertEqual(v['historical_budget']['historical_holds_usd'],'23.000000')
        self.assertEqual(v['budget']['simulated_total_usd'],'36.923258')
        self.assertFalse(v['budget']['child_counted_twice'])
        self.assertEqual(len(self.claims(h)),2)

    def test_own_inventory_is_partitioned_not_ignored(self):
        h=self.harness();rt=self.resolve(h)
        self.assertEqual(len(h.reader.ledgers()),19)
        self.assertEqual(rt.reader.ledgers(),tuple(self.inventory))
        h.fail[0]='credential';h.run()
        self.assertEqual(len(h.reader.ledgers()),20)
        self.assertEqual(rt.reader.ledgers(),tuple(self.inventory))

    def test_unknown_historical_inventory_is_not_zero(self):
        h=self.harness();h.reader.inventory=(*h.reader.inventory,'work/unregistered/new.sqlite')
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[])

    def test_unknown_own_file_sidecar_or_nested_store_refused(self):
        for name in ('alien.sqlite','claims.sqlite-wal','finer-execution.sqlite-journal','nested'):
            with self.subTest(name=name),BoundaryHarness(self.data,self.inventory) as h:
                path=h.directory/name
                if name=='nested':path.mkdir()
                else:path.touch()
                with self.assertRaises(ValueError):h.run()
                self.assertEqual(h.events,[])

    def test_missing_or_replaced_coordinator_never_recreated(self):
        h=self.harness();path=h.directory/'claims.sqlite';path.rename(h.directory/'preserved.bin')
        with self.assertRaises(ValueError):h.run()
        self.assertFalse(path.exists());self.assertEqual(h.events,[])

    def test_alias_and_alternate_store_reset_refused(self):
        h=self.harness();other=h.directory/'alias.sqlite';os.link(h.directory/'claims.sqlite',other)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[])

    def test_different_registered_directory_cannot_replace_project_store(self):
        h=self.harness();h.record['storage']['directory']=str(h.directory/'another');h.identity=n.p.sha(h.record)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[])

    def test_nested_database_and_directory_alias_rejected(self):
        for name in ('deep.sqlite','deep.db','directory_alias'):
            with self.subTest(name=name),BoundaryHarness(self.data,self.inventory) as h:
                sub=h.directory/'nested';sub.mkdir()
                if name=='directory_alias':(h.directory/name).symlink_to(sub,target_is_directory=True)
                else:(sub/name).touch()
                with self.assertRaises(ValueError):h.run()
                self.assertEqual(h.events,[])

    def test_persisted_identity_cannot_be_rebound_or_reset(self):
        h=self.harness();rt,w=self.other(h)
        self.renew(h);self.assertEqual(rt.store.key,self.resolve(h).store.key)
        with REAL_CONNECT(h.directory/'claims.sqlite') as db:
            db.execute("UPDATE coordinator_identity SET binding_sha256='changed'")
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(len(self.claims(h)),1);self.assertEqual(h.events,[])

    def test_whole_timeout_after_first_response_blocks_next(self):
        h=self.harness()
        def hook(phase,pos):
            if phase=='close' and pos==0:h.now+=timedelta(seconds=3500)
        h.hook=hook;v=h.run()
        self.assertEqual(len(h.sent),1);self.assertEqual(v['budget']['dispatches'],1)
        self.assertEqual(self.claims(h)[0]['state'],'uncertain')

    def test_other_claim_cap_and_concurrent_coordinator(self):
        h=self.harness();rt,w=self.other(h,'15.000000')
        with self.assertRaisesRegex(ValueError,'cap risk'):h.run()
        with w.locked(),self.assertRaises(n.atomic.Busy):h.run()
        self.assertEqual(len(self.claims(h)),1);self.assertEqual(h.events,[])

    def test_completed_identity_never_repackaged_on_renewal(self):
        h=self.harness();h.run();self.renew(h)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(len(h.sent),16);self.assertEqual(len(self.claims(h)),1)

    def test_registration_or_history_drift_before_send_stops(self):
        for change in ('registration','history'):
            with self.subTest(change=change),BoundaryHarness(self.data,self.inventory) as h:
                def hook(phase,pos):
                    if phase=='credential':
                        if change=='registration':h.record['authorization']['max_calls']=17
                        else:h.drift()
                h.hook=hook
                try:h.run()
                except ValueError:pass
                self.assertEqual(h.sent,[]);self.assertEqual(self.claims(h)[0]['reserve'],7100000)

    def test_initial_and_between_request_cutoffs(self):
        h=self.harness();h.now+=timedelta(days=2)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[])

    def test_interrupted_commit_no_replay_or_new_credential(self):
        h=self.harness();original=n.AdmissionWriter.transaction
        from contextlib import contextmanager
        @contextmanager
        def uncertain(writer):
            with original(writer) as db:yield db
            # Simulate lost acknowledgement after the actual durable commit.
            raise n.atomic.CommitUncertain('Fictional unknown commit acknowledgement')
        with patch.object(n.AdmissionWriter,'transaction',uncertain),self.assertRaises(n.atomic.CommitUncertain):h.run()
        self.assertEqual(len(self.claims(h)),1);self.assertEqual(h.events,[])
        self.renew(h)
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(h.events,[])

    def test_first_capture_and_bound_repeat_identities_preserved(self):
        h=self.harness();v=h.run()
        self.assertEqual(len({r['id'] for r in v['budget']['requests']}),16)
        for repeat,first in zip(range(12,16),(0,3,5,10)):
            self.assertEqual(h.sent[repeat],h.sent[first])
        self.assertTrue(all(x['capture_sha256'] for x in v['request_acceptance']))
        self.assertTrue(all(c.closed for c in h.connections))


if __name__=='__main__':unittest.main()
