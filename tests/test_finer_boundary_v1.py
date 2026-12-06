"""Focused optimization regressions; inert lower credential/HTTP boundaries."""
from copy import deepcopy
from datetime import timedelta
import json
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import finer_boundary_v1 as n
from tests.finer_boundary_fixtures_v1 import BoundaryHarness,evidence_scope,runtime_choice,measured_first_request
from tests.test_atomic_admission_v1 import REAL_CONNECT,claim
from tests.test_partner_liability_binding_v1 import MemoryEvidence,NOW


class BoundaryOptimizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.data,cls.inventory=evidence_scope()
    def h(self):
        h=BoundaryHarness(self.data,self.inventory);h.__enter__();self.addCleanup(h.__exit__,None,None,None)
        choice=runtime_choice(True);choice.__enter__();self.addCleanup(choice.__exit__,None,None,None)
        return h
    def claims(self,h):
        with REAL_CONNECT(h.directory/'claims.sqlite') as db:
            return [json.loads(r[0]) for r in db.execute('SELECT data FROM claims')]

    def test_default_denies_before_io(self):
        with patch.object(n.liability,'_snapshot',side_effect=AssertionError('no read')), \
             patch.object(sqlite3,'connect',side_effect=AssertionError('no ledger')):
            with self.assertRaises(PermissionError):n.run_authorized('anything')

    def test_exact_binding_and_exclusion_equivalence(self):
        reader=MemoryEvidence(self.data,self.inventory)
        binding=n.liability.inspect(reader,NOW);anchor=n.atomic.evidence(binding,reader,lambda:NOW)
        new_binding,new_anchor=n.coherent_boundary(reader,NOW,lambda:NOW)
        self.assertEqual((new_binding,new_anchor),(binding,anchor))
        self.assertEqual(anchor['inspection']['liabilities']['historical_holds_usd'],'23.000000')

    def test_completed_lower_path_same_results_half_snapshots(self):
        before=measured_first_request(self.data,self.inventory,False)
        after=measured_first_request(self.data,self.inventory,True)
        for key in ('payload_sha256','value_sha256','billing','state','lower_http_sends'):
            self.assertEqual(before[key],after[key])
        self.assertEqual((before['fresh_calls'],after['fresh_calls']),(7,7))
        self.assertEqual((before['snapshot_calls'],after['snapshot_calls']),(28,14))
        self.assertEqual((before['derive_calls'],after['derive_calls']),(14,7))
        self.assertLess(after['historical_reader_calls'],before['historical_reader_calls'])

    def test_full_fixed_mock_run_and_completed_identity_not_reused(self):
        h=self.h();result=h.run();self.assertEqual(len(h.sent),16)
        self.assertEqual(result['budget']['dispatches'],16)
        self.assertEqual(h.sent,[r['payload_sha256'] for r in h.plan['requests']])
        with self.assertRaises(ValueError):h.run()
        self.assertEqual(len(h.sent),16)

    def test_history_tamper_all_declared_evidence(self):
        reader=MemoryEvidence(self.data,self.inventory)
        for path in self.data:
            with self.subTest(path=path):
                raw,mark=reader.data[path];reader.data[path]=(raw+b' ',mark)
                try:
                    with self.assertRaises(ValueError):n.coherent_boundary(reader,NOW,lambda:NOW)
                finally:reader.data[path]=(raw,mark)

    def test_changed_metadata_between_passes(self):
        reader=MemoryEvidence(self.data,self.inventory);target=n.liability.BASE_TERMINAL
        def hook(r,rel,num):
            if rel==target and num==3:
                raw,mark=r.data[rel];r.data[rel]=(raw,(*mark[:-1],mark[-1]+1))
        reader.hook=hook
        with self.assertRaises(ValueError):n.coherent_boundary(reader,NOW,lambda:NOW)

    def test_concurrent_identity_only_change(self):
        reader=MemoryEvidence(self.data,self.inventory);target=n.atomic.EXCLUDED
        def hook(r,rel,num):
            if rel==target and num==2:
                raw,mark=r.data[rel];r.data[rel]=(raw,(*mark[:-1],mark[-1]+1))
        reader.hook=hook
        with self.assertRaises(ValueError):n.coherent_boundary(reader,NOW,lambda:NOW)

    def test_inventory_changes_between_passes(self):
        reader=MemoryEvidence(self.data,self.inventory);calls=0
        def inventory():
            nonlocal calls;calls+=1
            return self.inventory if calls<3 else (*self.inventory,'work/new.sqlite')
        reader.ledgers=inventory
        with self.assertRaises(ValueError):n.coherent_boundary(reader,NOW,lambda:NOW)

    def test_no_cached_success_across_boundaries(self):
        reader=MemoryEvidence(self.data,self.inventory);n.coherent_boundary(reader,NOW,lambda:NOW)
        raw,mark=reader.data[n.liability.OVERLAYS[1][1]]
        reader.data[n.liability.OVERLAYS[1][1]]=(raw+b' ',mark)
        with self.assertRaises(ValueError):n.coherent_boundary(reader,NOW,lambda:NOW)

    def test_clock_reversal_and_boundary_expiry(self):
        for shift in (-1,300,301):
            with self.subTest(shift=shift):
                reader=MemoryEvidence(self.data,self.inventory)
                with self.assertRaises(ValueError):n.coherent_boundary(reader,NOW,lambda:NOW+timedelta(seconds=shift))

    def test_mutation_after_credential_and_constructor_stops_send(self):
        for phase in ('credential','constructor'):
            with self.subTest(phase=phase),BoundaryHarness(self.data,self.inventory) as h,runtime_choice(True):
                h.hook=lambda event,pos:h.drift() if event==phase else None
                try:h.run()
                except ValueError:pass
                self.assertFalse(h.sent);self.assertEqual(self.claims(h)[0]['reserve'],7100000)

    def test_own_claim_tamper_after_constructor_stops_send(self):
        h=self.h()
        def hook(phase,pos):
            if phase=='constructor':
                with REAL_CONNECT(h.directory/'claims.sqlite') as db:db.execute('UPDATE claims SET reserve=1')
        h.hook=hook
        with self.assertRaises(ValueError):h.run()
        self.assertFalse(h.sent)

    def test_owned_unknown_nested_or_alias_ledger(self):
        for name in ('unlisted.db','nested'):
            with self.subTest(name=name),BoundaryHarness(self.data,self.inventory) as h,runtime_choice(True):
                def hook(phase,pos):
                    if phase=='credential':
                        path=h.directory/name
                        path.mkdir() if name=='nested' else path.touch()
                h.hook=hook
                try:h.run()
                except ValueError:pass
                self.assertFalse(h.sent)

    def test_live_own_claims_count_once_and_cap(self):
        for amount,success in (('1.000000',True),('15.000000',False)):
            with self.subTest(amount=amount),BoundaryHarness(self.data,self.inventory) as h,runtime_choice(True):
                rt=n.base.ProductionResolver().resolve(h.identity);writer=n.base.AdmissionWriter(rt.store,rt.reader,rt.clock)
                writer.admit(rt.binding,claim('other',amount));h.fail[1]='credential'
                if success:
                    result=h.run();self.assertEqual(result['budget']['simulated_total_usd'],'36.923258')
                    self.assertFalse(result['budget']['child_counted_twice'])
                else:
                    with self.assertRaises(ValueError):h.run()
                    self.assertFalse(h.sent)

    def test_deadline_reversal_and_expiry_after_constructor(self):
        for seconds in (-1,3400,7201):
            with self.subTest(seconds=seconds),BoundaryHarness(self.data,self.inventory) as h,runtime_choice(True):
                def hook(phase,pos):
                    if phase=='constructor':h.now+=timedelta(seconds=seconds)
                h.hook=hook;result=h.run()
                self.assertFalse(h.sent)
                self.assertEqual(result['budget']['requests'][0]['state'],'unknown')

    def test_fresh_inspection_renews_after_sixty_seconds_and_old_ttl(self):
        for seconds in (61,301):
            with self.subTest(seconds=seconds),BoundaryHarness(self.data,self.inventory) as h,runtime_choice(True):
                h.fail[1]='credential'
                def hook(phase,pos):
                    if phase=='constructor' and pos==0:h.now+=timedelta(seconds=seconds)
                h.hook=hook;result=h.run()
                self.assertEqual(result['budget']['requests'][0]['state'],'accepted')
                self.assertEqual(len(h.sent),1)

    def test_collection_time_still_consumes_whole_timeout_room(self):
        h=self.h();rt=n.base.ProductionResolver().resolve(h.identity);advanced=False
        def hook(reader,rel,num):
            nonlocal advanced
            if not advanced:advanced=True;h.now+=timedelta(seconds=61)
        h.reader.hook=hook
        with self.assertRaisesRegex(ValueError,'Whole timeout'):rt.fresh()
        self.assertFalse(h.sent)

    def test_post_response_history_change_not_accepted(self):
        h=self.h();h.hook=lambda phase,pos:h.drift() if phase=='read' else None
        result=h.run();row=result['budget']['requests'][0]
        self.assertEqual(row['state'],'rejected');self.assertEqual(row['failure'],'post_response_integrity_failure')
        self.assertIsNotNone(row['capture']);self.assertEqual(len(h.sent),1)

    def test_faults_close_retain_and_never_retry(self):
        for fault in ('credential','request','partial','403','usage','fees','malformed'):
            with self.subTest(fault=fault),BoundaryHarness(self.data,self.inventory) as h,runtime_choice(True):
                h.fail[0]=fault;result=h.run();sent=len(h.sent)
                self.assertEqual(result['budget']['outer_retained_reserve_usd'],'7.100000')
                self.assertEqual(self.claims(h)[0]['state'],'uncertain')
                with self.assertRaises(ValueError):h.run()
                self.assertEqual(len(h.sent),sent)

    def test_optimization_source_and_base_registration_drift(self):
        h=self.h()
        def hook(phase,pos):
            if phase=='credential':h.record['authorization']['max_calls']=17
        h.hook=hook
        try:h.run()
        except ValueError:pass
        self.assertFalse(h.sent)
        # A separate local runtime cannot silently switch its implementation hash.
        with BoundaryHarness(self.data,self.inventory) as other,runtime_choice(True):
            rt=n.base.ProductionResolver().resolve(other.identity);rt.optimization_sha256={}
            with self.assertRaises(ValueError):rt.fresh()


if __name__=='__main__':unittest.main()
