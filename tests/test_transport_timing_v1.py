"""Finite transport/local-validation split checks; no real credentials/network."""
from copy import deepcopy
from datetime import timedelta
import json,sqlite3,unittest
from unittest.mock import patch
from benchmark.partner_beta import transport_timing_v1 as n
from tests.transport_timing_fixtures_v1 import Harness,evidence_scope,summary,REAL_CONNECT

RESULTS={}
PRIOR='data/audit/saved_extension_v1_verified.json'
PRIOR_SHA='1980d079bdce4165b755f22cba635cb504c816f6886944632ba59cba804a169c'


def preservation():
    p=n.p;p.require(p.digest(p.ROOT/PRIOR)==PRIOR_SHA,'Sealed closeout changed')
    proof=p.read(p.ROOT/PRIOR)
    pins={**proof['inherited_protected_sha256'],**proof['selected_source_file_sha256'],
        **proof['artifact_sha256'],PRIOR:PRIOR_SHA}
    p.require(all(p.digest(p.ROOT/path)==want for path,want in pins.items()),'Inherited files changed')
    ledgers={path:p.digest(p.ROOT/path) for path in n.base.atomic.liability.DiskEvidence().ledgers()}
    p.require(ledgers==proof['actual_ledger_inventory_sha256'],'Real ledger state changed')
    return {'files':pins,'ledgers':ledgers,'budget':proof['cost']}


class TimingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.before=preservation();cls.data,cls.inventory=evidence_scope()
    @classmethod
    def tearDownClass(cls):assert preservation()==cls.before
    def h(self,**kw):
        h=Harness(self.data,self.inventory,**kw);h.__enter__();self.addCleanup(h.__exit__,None,None,None);return h
    def first(self,h):
        result=h.run();row=h.rows()[0]
        self.assertEqual(len(h.sent),1);self.assertEqual(h.claims()[0]['reserve'],7100000)
        self.assertEqual(result['budget']['outer_retained_reserve_usd'],'7.100000')
        return row,result

    def test_production_denied_before_io(self):
        with patch.object(n,'sources',side_effect=AssertionError('No source reads')),patch.object(sqlite3,'connect',side_effect=AssertionError('No DB')):
            with self.assertRaises(PermissionError):n.run_authorized('not-enrolled')
            with self.assertRaises(PermissionError):n.Runtime({'test_only':False})
        self.assertFalse(n.PRODUCTION_ENABLED)

    def test_near_boundary_transport_and_validation_separate(self):
        results=[]
        for legacy in (True,False):
            with Harness(self.data,self.inventory,legacy=legacy) as h:
                h.transport_us=219757278;h.validation_us=32990442
                row,result=self.first(h);results.append(row)
                if not legacy:
                    timing=row['capture']['prospective_timing']
                    self.assertEqual(timing['transport_ns'],'219757278000')
                    self.assertEqual(timing['local_validation_ns'],'32990442000')
                    self.assertEqual(timing['decision'],'within_limits')
                    RESULTS['near_boundary']={'mechanical_fixture_only':True,'legacy_state':results[0]['state'],
                        'prospective_state':row['state'],'timing':timing,'real_calls':0}
        self.assertEqual([r['state'] for r in results],['rejected','accepted'])
        for key in ('value','billing','payload_sha256','exposure'):self.assertEqual(results[0][key],results[1][key])

    def test_transport_overrun_rejected_with_known_cost(self):
        h=self.h();h.transport_us=240000001;row,_=self.first(h)
        self.assertEqual(row['state'],'rejected');self.assertIsNotNone(row['billing'])
        self.assertEqual(row['capture']['prospective_timing']['decision'],'transport_time_exceeded')

    def test_exact_transport_limit_remains_240_seconds(self):
        h=self.h();h.transport_us=240000000;h.validation_us=1000000
        row,_=self.first(h);self.assertEqual(row['state'],'accepted')

    def test_unit_deadline_expiry_during_integrity_validation(self):
        h=self.h();h.transport_us=100000000;h.validation_us=3501000000
        row,_=self.first(h);self.assertEqual(row['state'],'rejected')
        self.assertEqual(row['capture']['prospective_timing']['decision'],'unit_deadline_exceeded')

    def test_unit_deadline_expiry_during_output_validation(self):
        h=self.h();h.transport_us=100000000;h.decode_us=3501000000
        row,_=self.first(h);self.assertEqual(row['state'],'rejected')
        self.assertEqual(row['capture']['prospective_timing']['decision'],'unit_deadline_exceeded')

    def test_invalid_wall_or_unavailable_clock_fails_closed(self):
        for fault in ('wall_reverse','unzoned','wall_drift','unavailable'):
            with self.subTest(fault=fault),Harness(self.data,self.inventory) as h:
                h.transport_us=1000000;h.clock_fault=fault;row,_=self.first(h)
                self.assertEqual(row['state'],'rejected');self.assertTrue(row['capture']['complete'])
                self.assertFalse(row['capture']['prospective_timing']['clock_evidence_valid'])

    def test_invalid_monotonic_clock_fails_closed(self):
        for fault in ('mono_reverse','mono_bool'):
            with self.subTest(fault=fault),Harness(self.data,self.inventory) as h:
                h.transport_us=1000000;h.clock_fault=fault;row,_=self.first(h)
                self.assertEqual(row['state'],'rejected')

    def test_caller_duration_or_wrong_capture_not_trusted(self):
        complete=n.Registry.complete
        for fault in ('caller_duration','raw_binding'):
            with self.subTest(fault=fault),Harness(self.data,self.inventory) as h:
                def altered(registry,*args):
                    if fault=='caller_duration':registry._timing={'transport_seconds':0}
                    else:registry._timing.raw_sha256='0'*64
                    return complete(registry,*args)
                with patch.object(n.Registry,'complete',altered):row,_=self.first(h)
                self.assertEqual(row['state'],'rejected');self.assertTrue(row['capture']['complete'])
                self.assertEqual(row['capture']['prospective_timing']['decision'],'timing_evidence_unavailable')

    def test_fresh_source_failure_preserves_capture_and_charge(self):
        h=self.h();h.mutate=lambda raw,pos:h.drift() if pos==0 else None
        row,_=self.first(h);self.assertEqual(row['state'],'rejected')
        self.assertTrue(row['capture']['complete']);self.assertIsNotNone(row['billing'])
        self.assertIn('post_response_integrity_failure',row['failure'])

    def test_own_budget_guard_not_bypassed(self):
        h=self.h();h.budget_fault=True;row,_=self.first(h)
        self.assertEqual(row['state'],'rejected');self.assertIn('post_response_integrity_failure',row['failure'])

    def test_incomplete_capture_retains_unknown_allocation(self):
        h=self.h();h.fail[0]='partial';row,_=self.first(h)
        self.assertEqual(row['state'],'unknown');self.assertFalse(row['capture']['complete'])
        self.assertEqual(row['capture']['captured_bytes'],32);self.assertIsNone(row['billing'])
        self.assertEqual(row['exposure'],n.base.prior.ticks(h.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))

    def test_unresolved_usage_keeps_conservative_allocation(self):
        h=self.h();h.fail[0]='usage';row,_=self.first(h)
        self.assertEqual(row['state'],'rejected');self.assertIsNone(row['billing'])
        self.assertEqual(row['exposure'],n.base.prior.ticks(h.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))

    def test_no_resend_after_completed_or_unknown_request(self):
        for fault in (None,'request'):
            with self.subTest(fault=fault),Harness(self.data,self.inventory) as h:
                if fault:h.fail[0]=fault
                self.first(h);before=(len(h.sent),len(h.calls))
                with self.assertRaises(ValueError):h.run()
                self.assertEqual(before,(len(h.sent),len(h.calls)))

    def test_same_side_effect_order_and_seven_fresh_boundaries(self):
        outputs=[]
        for legacy in (True,False):
            with Harness(self.data,self.inventory,legacy=legacy) as h:
                row,_=self.first(h)
                self.assertEqual(h.fresh_counts[0],7)
                self.assertEqual([x['phase'] for x in h.events if x['position']==0],['credential','constructor','request','getresponse','read','close'])
                capture=deepcopy(row['capture']);capture.pop('prospective_timing',None)
                outputs.append({k:row[k] for k in ('value','billing','exposure','state')}|{'capture':capture})
        self.assertEqual(outputs[0],outputs[1])

    def test_new_source_change_stops_before_send(self):
        h=self.h();original=n.sources;changed=[False]
        def source():
            value=original()
            if changed[0]:value[n.SOURCE]='0'*64
            return value
        h.hook=lambda phase,pos:changed.__setitem__(0,True) if phase=='constructor' else None
        with patch.object(n,'sources',source):result=h.run()
        self.assertEqual(h.sent,[]);self.assertEqual(h.rows()[0]['state'],'unknown')
        self.assertEqual(result['budget']['outer_retained_reserve_usd'],'7.100000')

    def test_historical_exclusion_and_current_liabilities_unchanged(self):
        self.assertEqual(preservation(),self.before)
        terminal=n.p.read(n.p.ROOT/'data/audit/saved_extension_v1_terminal.json')
        row=terminal['snapshot']['requests'][23]
        self.assertEqual(row['state'],'rejected');self.assertIn('post_response_time_overrun',row['failure'])
        self.assertNotIn('prospective_timing',row['capture'])
        self.assertEqual(self.before['budget']['estimated_reserved_total_usd'],'39.923258')
        self.assertEqual(self.before['budget']['remaining_usd'],'10.076742')


if __name__=='__main__':unittest.main()
