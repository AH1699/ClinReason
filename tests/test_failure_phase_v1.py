"""Finite real lower-boundary control flow with inert HTTP and temporary stores."""
from copy import deepcopy
from datetime import timedelta
import json
import sqlite3
import unittest
from unittest.mock import patch

from benchmark.partner_beta import failure_phase_v1 as n
from benchmark.partner_beta.partner_liability_binding_v1 import DiskEvidence
from tests.failure_phase_fixtures_v1 import Harness,evidence_scope,summary,SECRET,SecretNamedFixtureError,REAL_CONNECT

PRIOR='data/audit/case_attention_v1_verified.json'
PRIOR_SHA='e9ff1b0679692782636518cdd91349e15e78b72ccf9bdead4d2d7a014920c2e4'
RESULTS={}


def preservation():
    assert n.p.digest(n.p.ROOT/PRIOR)==PRIOR_SHA
    old=n.p.read(n.p.ROOT/PRIOR)
    pins={**old['protected_sha256'],**old['artifact_sha256'],PRIOR:PRIOR_SHA}
    assert all(n.p.digest(n.p.ROOT/path)==want for path,want in pins.items())
    ledgers={p:n.p.digest(n.p.ROOT/p) for p in DiskEvidence().ledgers()}
    assert ledgers==old['actual_ledger_inventory_sha256']
    return {'pins':pins,'ledgers':ledgers,'budget':old['budget']}


class FailurePhaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.before=preservation();cls.data,cls.inventory=evidence_scope()
    def h(self,**kwargs):
        h=Harness(self.data,self.inventory,**kwargs);h.__enter__();self.addCleanup(h.__exit__,None,None,None);return h
    def checked(self,name,h,result=None):
        data=summary(h,result);RESULTS[name]=data
        self.assertEqual(data['claim_reserves'],[7100000])
        self.assertIn(data['claim_states'][0],('claimed','uncertain'))
        self.assertEqual(len(h.calls),len(h.connections)+(1 if h.fail.get(0)=='constructor' else 0))
        return data
    def unknown(self,name,h,phase,category):
        result=h.run();data=self.checked(name,h,result);row=h.rows()[0]
        self.assertEqual(row['state'],'unknown')
        self.assertEqual(n.detail(row['failure'])['phase'],phase)
        self.assertEqual(n.detail(row['failure'])['category'],category)
        self.assertEqual(row['exposure'],n.base.prior.ticks(h.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
        self.assertEqual(data['outer_retained_usd'],'7.100000')
        return row

    def test_production_entry_denies_before_io(self):
        with patch.object(n,'sources',side_effect=AssertionError('No sources')), \
             patch.object(sqlite3,'connect',side_effect=AssertionError('No database')):
            with self.assertRaises(PermissionError):n.run_authorized('not-authorized','not-a-unit')

    def test_pre_credential_guard_before_lookup(self):
        h=self.h();h.guard_fault='pre_credential_guard'
        result=h.run();data=self.checked('pre_credential_guard',h,result)
        self.assertEqual(data['states'],['not_sent']);self.assertEqual(h.events,[])
        self.assertEqual(data['diagnostics'][0]['phase'],'pre_credential_guard')
        self.assertEqual(data['diagnostics'][0]['category'],'local_guard_failed')

    def test_post_intent_guard_never_relabels_known_unsent(self):
        h=self.h();h.guard_fault='post_intent_guard'
        self.unknown('post_intent_guard',h,'post_intent_guard','local_guard_failed')
        self.assertEqual(len(h.calls),1);self.assertEqual(h.sent,[])

    def test_constructor_failure_keeps_dispatch_and_full_allocation(self):
        h=self.h();h.fail[0]='constructor'
        self.unknown('constructor',h,'connection_constructor','os_error')
        self.assertEqual(h.sent,[])

    def test_request_failure_keeps_unknown_and_no_retry(self):
        h=self.h();h.fail[0]='request'
        self.unknown('request',h,'request','timeout')
        before=(len(h.sent),len(h.calls))
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((len(h.sent),len(h.calls)),before)

    def test_getresponse_failure(self):
        h=self.h();h.fail[0]='getresponse'
        self.unknown('getresponse',h,'getresponse','connection_error')

    def test_partial_capture_keeps_existing_prefix_not_in_diagnostic(self):
        h=self.h();h.fail[0]='partial'
        row=self.unknown('partial_read',h,'response_read','incomplete_read')
        self.assertEqual(row['capture']['captured_bytes'],32)
        self.assertFalse(row['capture']['complete'])
        d=json.loads(row['failure']);self.assertEqual(set(d),{'version','legacy_failure','phase','category'})

    def test_read_error_and_invalid_capture_are_distinct(self):
        for fault,phase,category in (('read_error','response_read','os_error'),('truncated','capture_validation','other_exception')):
            with self.subTest(fault=fault),Harness(self.data,self.inventory) as h:
                h.fail[0]=fault;self.unknown(fault,h,phase,category)

    def test_post_response_integrity_rejection_keeps_body_and_cost(self):
        h=self.h();h.mutate=lambda raw,pos:h.drift() if pos==0 else None
        result=h.run();data=self.checked('post_response_integrity',h,result);row=h.rows()[0]
        self.assertEqual(row['state'],'rejected');self.assertTrue(row['capture']['complete'])
        self.assertIsNotNone(row['billing'])
        self.assertEqual(data['diagnostics'][0]['phase'],'post_response_guard')
        self.assertEqual(data['diagnostics'][0]['legacy_failure'],'post_response_integrity_failure')
        self.assertEqual(data['outer_retained_usd'],'7.100000')

    def test_secret_like_exception_is_never_formatted_or_recorded(self):
        h=self.h();h.fail[0]='secret_request'
        row=self.unknown('secret_exception',h,'request','other_exception')
        self.assertNotIn('FICTIONAL_SECRET',row['failure'])
        self.assertNotIn('SecretNamedFixtureError',row['failure'])
        for path in ('claims.sqlite','finer-execution.sqlite'):
            with REAL_CONNECT(h.directory/path) as db:
                text='\n'.join(db.iterdump())
                self.assertNotIn(SECRET,text);self.assertNotIn('SecretNamedFixtureError',text)

    def test_secret_cleanup_cannot_escape_or_overwrite_primary_failure(self):
        for fault in ('request',None):
            with self.subTest(fault=fault),Harness(self.data,self.inventory) as h:
                h.secret_close=True
                if fault:h.fail[0]=fault
                result=h.run();data=self.checked('secret_close_'+str(fault),h,result)
                self.assertEqual(data['states'],['unknown' if fault else 'accepted'])
                if fault:self.assertEqual(data['diagnostics'][0]['phase'],'request')
                self.assertNotIn('FICTIONAL_SECRET',json.dumps(result))
                self.assertNotIn('SecretNamedFixtureError',json.dumps(result))
                self.assertEqual(len(h.sent),1)

    def test_absent_diagnostics_preserve_legacy_unknown_and_reserve(self):
        h=self.h();h.suppress_diagnostics=True;h.fail[0]='request'
        result=h.run();data=self.checked('absent_diagnostics',h,result)
        self.assertEqual(data['states'],['unknown'])
        self.assertEqual(h.rows()[0]['failure'],'transport_or_capture_uncertain')
        self.assertEqual(data['diagnostics'][0]['availability'],'unavailable')
        self.assertEqual(data['outer_retained_usd'],'7.100000')

    def test_diagnostic_preparation_failure_falls_back_before_single_write(self):
        h=self.h();h.fail[0]='request'
        with patch.object(n,'encode',side_effect=SecretNamedFixtureError(SECRET)):
            result=h.run()
        data=self.checked('metadata_failure',h,result)
        self.assertEqual(data['states'],['unknown']);self.assertEqual(data['diagnostics'][0]['phase'],'unknown')
        with REAL_CONNECT(h.directory/'finer-execution.sqlite') as db:
            events=[json.loads(x[0]) for x in db.execute('SELECT data FROM events')]
        self.assertEqual(sum(x['action']=='unknown' for x in events),1)

    def test_failure_while_saving_failure_record_does_not_retry_or_release(self):
        h=self.h();h.fail[0]='request'
        h.hook=lambda phase,pos:h.deny_failure_write() if phase=='request' and pos==0 else None
        result=h.run();data=self.checked('failure_record_write_failed',h,result)
        self.assertEqual(data['states'],['dispatched'])
        self.assertEqual(data['diagnostics'][0]['availability'],'unavailable')
        self.assertEqual(data['outer_retained_usd'],'7.100000')
        self.assertEqual(h.rows()[0]['exposure'],n.base.prior.ticks(h.plan['requests'][0]['proposed_cost']['proposed_request_reserve_usd']))
        before=(len(h.sent),len(h.calls))
        with self.assertRaises(ValueError):h.run()
        self.assertEqual((len(h.sent),len(h.calls)),before)

    def test_success_matches_unchanged_transport_decoder_and_fresh_checks(self):
        results=[]
        for legacy in (True,False):
            with Harness(self.data,self.inventory,legacy=legacy) as h:
                h.fail[1]='credential';result=h.run();row=h.rows()[0]
                results.append({k:deepcopy(row[k]) for k in ('state','payload_sha256','capture','value','billing','exposure')})
                self.assertEqual(h.fresh_counts[0],7)
                self.assertEqual(len(h.sent),1)
                if not legacy:self.checked('accepted_equivalence',h,result)
        self.assertEqual(results[0],results[1])

    def test_trace_is_private_per_attempt(self):
        h=self.h();h.fail[0]='constructor';h.run()
        registry=h.attempts[0].registry
        one=n.HTTPAttempt(registry);two=n.HTTPAttempt(registry)
        self.assertIsNot(one.registry.trace,two.registry.trace)
        one.registry.trace.enter('request');one.registry.trace.fail(TimeoutError(SECRET))
        self.assertIsNone(two.registry.trace.failure)

    def test_new_source_tamper_stops_after_intent_without_send(self):
        h=self.h();original=n.sources;active=[False]
        def source():
            value=original()
            if active[0]:value[n.SOURCE]='0'*64
            return value
        h.hook=lambda phase,pos:active.__setitem__(0,True) if phase=='constructor' else None
        with patch.object(n,'sources',side_effect=source):result=h.run()
        data=self.checked('new_source_guard',h,result)
        self.assertEqual(h.sent,[]);self.assertEqual(data['states'],['unknown'])
        self.assertEqual(data['diagnostics'][0]['phase'],'post_intent_guard')

    def test_shared_coordinator_lock_blocks_second_writer(self):
        h=self.h();rt=n.base.ProductionResolver().resolve(h.identity)
        writer=n.base.AdmissionWriter(rt.store,rt.reader,rt.clock)
        with writer.locked():
            with self.assertRaises(n.base.atomic.Busy):h.run()
        self.assertEqual(h.calls,[]);self.assertEqual(h.claims(),[])

    def test_old_unknown_cause_and_all_history_remain_unchanged(self):
        old=n.p.read(n.p.ROOT/'work/finer-stage-v3-live-001/terminal.json')['snapshot']['requests'][13]
        self.assertEqual(old['state'],'unknown')
        self.assertEqual(n.detail(old['failure'])['availability'],'unavailable')
        self.assertEqual(n.detail(old['failure'])['phase'],'unknown')
        self.assertEqual(preservation(),self.before)

    def test_decoder_rejects_external_text_and_unknown_fields(self):
        for value in (SECRET,json.dumps({'version':n.VERSION,'phase':'request','category':'timeout',
                      'legacy_failure':'transport_or_capture_uncertain','exception':SECRET}),None):
            result=n.detail(value)
            self.assertEqual(result['availability'],'unavailable')
            self.assertNotIn('FICTIONAL_SECRET',json.dumps(result))
            self.assertFalse(result['retry_permitted']);self.assertFalse(result['release_permitted'])


if __name__=='__main__':unittest.main()
