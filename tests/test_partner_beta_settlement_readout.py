"""Synthetic billing only; separate temporary SQLite journal, no real release."""
from contextlib import ExitStack
from copy import deepcopy
import http.client
import json
from pathlib import Path
import socket
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import settlement_readout_v1 as u, budget, capture_import, runner


class SettlementReadoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.production_before=capture_import.accounting(runner.ROOT)
        cls.snapshot=runner.read(runner.ROOT/u.SNAPSHOT)

    @classmethod
    def tearDownClass(cls):
        assert capture_import.accounting(runner.ROOT)==cls.production_before
        assert runner.digest(runner.ROOT/u.SNAPSHOT)==u.SNAPSHOT_SHA

    def setUp(self):
        self.stack=ExitStack();self.addCleanup(self.stack.close)
        for obj, name in [(socket.socket,'connect'),(socket,'create_connection'),(socket,'getaddrinfo'),
                          (http.client.HTTPSConnection,'request'),(budget.Ledger,'transaction')]:
            self.stack.enter_context(patch.object(obj,name,side_effect=AssertionError('Network/ledger writer forbidden')))
        self.stack.enter_context(patch('benchmark.local_settings.read_setting',side_effect=AssertionError('Credentials forbidden')))
        path_open=Path.open
        def guarded_open(path,*args,**kwargs):
            if path.name.startswith('.env') or path.name in ('credentials','credentials.json'):
                raise AssertionError('Credential file forbidden')
            return path_open(path,*args,**kwargs)
        self.stack.enter_context(patch.object(Path,'open',guarded_open))
        self.temp=tempfile.TemporaryDirectory(prefix='clinreason-settlement-fixture-');self.addCleanup(self.temp.cleanup)
        self.journal=Path(self.temp.name)/'synthetic-billing.sqlite'
        with sqlite3.connect(self.journal) as db:
            db.execute('CREATE TABLE billing_events(sequence INTEGER PRIMARY KEY,event TEXT NOT NULL)')
            db.execute('CREATE TABLE historical_snapshot(value TEXT NOT NULL)')
            db.execute('INSERT INTO historical_snapshot VALUES (?)',(json.dumps(self.snapshot),))
        self.s=deepcopy(self.snapshot);self.s['fixture_only']=True
        self.sources={};self.reviews={}

    def receipt(self,index=0,kind='final_all_component'):
        d=self.s['deliveries'][index]
        keys=('logical_id','attempt_id','provider','model','endpoint','payload_sha256','raw_sha256','provider_response_id','usage')
        r={k:deepcopy(d[k]) for k in keys}
        source='SYNTHETIC TEST ONLY. Not a provider bill. '+d['attempt_id']+' '+kind
        digest=u.digest_bytes(source.encode());self.sources[digest]=source
        residual='SYNTHETIC independent residual allowance, not an account term.'
        residual_digest=u.digest_bytes(residual.encode());self.sources[residual_digest]=residual
        r.update(version=u.VERSION+'-receipt',fixture_only=True,
                 account_project={'account_ref':'synthetic-account','project_ref':'synthetic-project'},
                 period_start='2026-11-06T04:00:00Z',period_end='2026-11-06T15:00:00Z',
                 currency='USD',kind=kind,metered_usd='0.100000',fees_usd='0.010000',taxes_usd='0.005000',credits_usd='0.005000',
                 residual_upper_usd='0.500000' if kind=='metered_plus_residual' else '0.000000',
                 residual_components=['remaining invoice tax/fees'] if kind=='metered_plus_residual' else [],
                 total_liability_usd='0.610000' if kind=='metered_plus_residual' else '0.110000',
                 source_sha256=digest,account_binding_source_sha256=digest,
                 residual_evidence_source_sha256=residual_digest if kind=='metered_plus_residual' else None,
                 supersedes_receipt_sha256=None)
        return r

    def review(self,r):
        self.reviews[u.sha(r)]={'fixture_only':True,'receipt_sha256':u.sha(r),
            'source_sha256':r['source_sha256'],'account_binding_source_sha256':r['account_binding_source_sha256'],
            'residual_evidence_source_sha256':r['residual_evidence_source_sha256'],'snapshot_sha256':u.sha(self.s),
            'account_project':deepcopy(r['account_project']),'all_components_reviewed':True,
            'review_id':'synthetic-review','reviewer_ref':'synthetic-reviewer','authority_ref':'test-only-not-real-authority',
            'acquisition_record':'synthetic local fixture','origin_verification':'synthetic source, not authentic provider evidence',
            'attribution_basis':'synthetic exact request/project/time/usage match',
            'fees_taxes_credits_basis':'synthetic all components','residual_basis':'synthetic independently bounded residual or none',
            'reviewed_at':'2026-11-06T15:00:00Z','verification_method':'synthetic_fixture'}
        return r

    def append(self,r):
        events=self.events()
        event={'sequence':len(events)+1,'previous_sha256':events[-1]['event_sha256'] if events else u.sha(self.s),
               'receipt':r,'receipt_sha256':u.sha(r)}
        event['event_sha256']=u.sha(event)
        with sqlite3.connect(self.journal) as db:
            db.execute('INSERT INTO billing_events VALUES (?,?)',(event['sequence'],json.dumps(event)))

    def events(self):
        with sqlite3.connect(self.journal.as_uri()+'?mode=ro',uri=True) as db:
            return [json.loads(r[0]) for r in db.execute('SELECT event FROM billing_events ORDER BY sequence')]

    def evaluate(self):
        with sqlite3.connect(self.journal.as_uri()+'?mode=ro',uri=True) as db:
            self.assertEqual(json.loads(db.execute('SELECT value FROM historical_snapshot').fetchone()[0]),self.snapshot)
        before=runner.digest(self.journal)
        result=u.interpret(self.s,self.events(),self.sources,reviews=self.reviews,fixture=True)
        self.assertEqual(runner.digest(self.journal),before)
        self.assertFalse(result['paid_admission']);self.assertFalse(result['production_release_applied'])
        self.assertFalse(result['resend_permitted']);self.assertEqual(result['provider_calls'],0)
        return result

    def test_production_six_deliveries_23_retained_27_available_no_credentials(self):
        r=u.report();self.assertEqual(r['interpreted_liability_usd'],'23.000000')
        self.assertEqual(r['remaining_under_owner_cap_usd'],'27.000000');self.assertEqual(r['complete_deliveries'],6)
        self.assertEqual(r['trusted_production_reviews'],0);self.assertFalse(r['production_ledger_written'])

    def test_absent_evidence_retains_full_holds(self):
        self.assertEqual(self.evaluate()['interpreted_liability_usd'],'23.000000')

    def test_supported_subset_does_not_release_other_holds(self):
        for i in (0,1):self.append(self.review(self.receipt(i)))
        r=self.evaluate();self.assertEqual(r['interpreted_liability_usd'],'15.220000')
        self.assertEqual(r['known_settled_call_count'],2)

    def test_all_six_supported_final_synthetic_only(self):
        for i in range(6):self.append(self.review(self.receipt(i)))
        r=self.evaluate();self.assertEqual(r['interpreted_liability_usd'],'0.660000')
        self.assertEqual(r['known_settled_call_count'],6);self.assertTrue(r['fixture_only'])

    def test_supported_metered_plus_residual_retains_residual(self):
        self.append(self.review(self.receipt(kind='metered_plus_residual')))
        r=self.evaluate();self.assertEqual(r['interpreted_liability_usd'],'18.610000');self.assertEqual(r['known_settled_call_count'],0)

    def test_partial_then_final_replaces_not_double_counts(self):
        partial=self.review(self.receipt(kind='metered_plus_residual'));self.append(partial)
        final=self.receipt();final['supersedes_receipt_sha256']=u.sha(partial);self.append(self.review(final))
        r=self.evaluate();self.assertEqual(r['interpreted_liability_usd'],'18.110000');self.assertEqual(r['supported_dispositions'],1)

    def test_duplicate_receipt_denies_release(self):
        r=self.review(self.receipt());self.append(r);self.append(r)
        result=self.evaluate();self.assertEqual(result['interpreted_liability_usd'],'23.000000');self.assertTrue(result['adverse_liability_halt'])

    def test_equivalent_money_format_is_not_a_contradictory_charge(self):
        partial=self.review(self.receipt(kind='metered_plus_residual'));self.append(partial)
        final=self.receipt();final['metered_usd']='0.1';final['supersedes_receipt_sha256']=u.sha(partial)
        self.append(self.review(final));self.assertEqual(self.evaluate()['interpreted_liability_usd'],'18.110000')

    def test_conflicting_final_receipts_restore_hold(self):
        r=self.review(self.receipt());self.append(r)
        other=deepcopy(r);other['supersedes_receipt_sha256']=u.sha(r);other['metered_usd']='0.200000';other['total_liability_usd']='0.210000'
        self.append(self.review(other));self.assertEqual(self.evaluate()['interpreted_liability_usd'],'23.000000')

    def test_excess_charge_retained_and_owner_cap_halts(self):
        r=self.receipt();r['metered_usd']='60.000000';r['total_liability_usd']='60.010000';self.append(self.review(r))
        result=self.evaluate();self.assertEqual(result['interpreted_liability_usd'],'78.010000')
        self.assertEqual(result['over_cap_usd'],'28.010000');self.assertEqual(result['remaining_under_owner_cap_usd'],'0.000000')
        self.assertTrue(result['adverse_liability_halt'])

    def test_excess_later_charge_not_hidden_by_another_invalid_receipt(self):
        r=self.receipt();r['metered_usd']='8.000000';r['total_liability_usd']='8.010000';self.append(self.review(r))
        bad=self.receipt(1);self.append(bad)
        self.assertEqual(self.evaluate()['interpreted_liability_usd'],'26.010000')

    def test_final_exceeds_supported_residual_halts_even_under_original_hold(self):
        old=self.review(self.receipt(kind='metered_plus_residual'));self.append(old)
        new=self.receipt();new['fees_usd']='1.010000';new['total_liability_usd']='1.110000';new['supersedes_receipt_sha256']=u.sha(old)
        self.append(self.review(new));r=self.evaluate();self.assertTrue(r['adverse_liability_halt']);self.assertEqual(r['interpreted_liability_usd'],'23.000000')

    def test_wrong_attribution_fields_rejected_even_with_synthetic_review(self):
        for key,value in [('logical_id','wrong'),('attempt_id','wrong'),('provider','wrong'),('model','wrong'),
                          ('payload_sha256','0'*64),('raw_sha256','0'*64),('provider_response_id','wrong'),
                          ('usage',{'total_tokens':1}),('endpoint','https://example.invalid'),('currency','EUR'),
                          ('period_start','2026-11-07T00:00:00Z')]:
            with self.subTest(key=key):
                r=self.receipt();r[key]=value;self.review(r)
                event={'sequence':1,'previous_sha256':u.sha(self.s),'receipt':r,'receipt_sha256':u.sha(r)};event['event_sha256']=u.sha(event)
                result=u.interpret(self.s,[event],self.sources,reviews={u.sha(r):self.reviews[u.sha(r)]},fixture=True)
                self.assertEqual(result['interpreted_liability_usd'],'23.000000');self.assertTrue(result['billing_errors'])

    def test_wrong_project_does_not_match_review(self):
        r=self.review(self.receipt());r['account_project']['project_ref']='wrong';self.append(r)
        with self.assertRaisesRegex(ValueError,'history omitted'):self.evaluate()

    def test_missing_components_or_residual_deny_release(self):
        for key in ('fees_usd','taxes_usd','credits_usd','residual_upper_usd','residual_components'):
            with self.subTest(key=key):
                r=self.receipt(kind='metered_plus_residual');del r[key];self.review(r)
                with self.assertRaises(ValueError):u.validate_receipt(r,self.s['deliveries'][0],self.sources,self.reviews,True)

    def test_partial_without_independent_residual_bound_rejected(self):
        r=self.receipt(kind='metered_plus_residual');r['residual_upper_usd']='0.000000';r['total_liability_usd']='0.110000'
        self.append(self.review(r));self.assertEqual(self.evaluate()['interpreted_liability_usd'],'23.000000')

    def test_missing_or_forged_source_bytes_rejected(self):
        r=self.review(self.receipt());self.append(r);self.sources[r['source_sha256']]='changed'
        self.assertTrue(self.evaluate()['billing_errors'])

    def test_digest_without_trusted_provenance_is_not_proof(self):
        self.append(self.receipt());r=self.evaluate();self.assertEqual(r['potential_release_not_applied_usd'],'0.000000')

    def test_authenticated_boolean_is_not_proof(self):
        r=self.receipt();r['authenticated']=True;self.append(r);self.assertTrue(self.evaluate()['billing_errors'])

    def test_incomplete_review_provenance_rejected(self):
        r=self.review(self.receipt());self.reviews[u.sha(r)]['origin_verification']='';self.append(r)
        self.assertTrue(self.evaluate()['billing_errors'])

    def test_caller_cannot_create_production_trust(self):
        with self.assertRaisesRegex(ValueError,'production trust'):u.interpret(self.snapshot,reviews=self.reviews)

    def test_synthetic_receipt_cannot_enter_production_view(self):
        r=self.review(self.receipt())
        event={'sequence':1,'previous_sha256':u.sha(self.snapshot),'receipt':r,'receipt_sha256':u.sha(r)};event['event_sha256']=u.sha(event)
        result=u.interpret(self.snapshot,[event],self.sources)
        self.assertEqual(result['interpreted_liability_usd'],'23.000000');self.assertTrue(result['billing_errors'])

    def test_chain_tampering_rejected(self):
        self.append(self.review(self.receipt()));events=self.events();events[0]['previous_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'chain'):u.interpret(self.s,events,self.sources,reviews=self.reviews,fixture=True)

    def test_invalid_money_and_components(self):
        for key,value in [('metered_usd','-1'),('fees_usd',0.01),('taxes_usd','NaN'),('fees_usd','0.0000001'),
                          ('credits_usd','1'),('total_liability_usd','0')]:
            with self.subTest(key=key,value=value):
                r=self.receipt();r[key]=value;self.review(r)
                with self.assertRaises(ValueError):u.validate_receipt(r,self.s['deliveries'][0],self.sources,self.reviews,True)

    def test_pending_and_ambiguous_liabilities_not_omitted(self):
        row=deepcopy(self.s['accounting']['requests'][0]);row.update(id='fixture-pending',state='reserved',actual=None,bound=3000000)
        self.s['accounting']['requests'].append(row);self.s['accounting']['meta']['baseline']['ambiguous_liability_usd']='2'
        r=self.evaluate();self.assertEqual(r['interpreted_liability_usd'],'28.000000');self.assertEqual(r['remaining_under_owner_cap_usd'],'22.000000')

    def test_owner_cap_baseline_allocation_or_closure_cannot_change(self):
        for change in ('cap','boundary','allocation','paid','closed'):
            s=deepcopy(self.s);m=s['accounting']['meta']
            if change=='cap':m['cap']=60000000
            if change=='boundary':m['baseline']['approval_at']='2026-11-07T00:00:00Z'
            if change=='allocation':m['allocations']['partner']=0
            if change=='paid':m['paid_admission']=True
            if change=='closed':m['partner_beta_recovery_live_v1']['closed']=False
            with self.subTest(change=change),self.assertRaises(ValueError):u.interpret(s,reviews={},fixture=True)

    def test_duplicate_dispatch_or_changed_historical_delivery_rejected(self):
        s=deepcopy(self.s);s['accounting']['events'].append(next(e for e in s['accounting']['events'] if e['action']=='dispatch_intent'))
        with self.assertRaises(ValueError):u.interpret(s,reviews={},fixture=True)
        s=deepcopy(self.s);s['deliveries'][0]['payload_sha256']='0'*64
        with self.assertRaises(ValueError):u.interpret(s,reviews={},fixture=True)

    def test_legacy_settlement_cannot_silently_rewrite_snapshot(self):
        rid=self.s['deliveries'][0]['attempt_id']
        row=next(r for r in self.s['accounting']['requests'] if r['id']==rid);row.update(state='settled',actual=1)
        with self.assertRaises(ValueError):self.evaluate()

    def test_changed_raw_payload_or_frozen_source_blocks_production(self):
        original=runner.digest
        targets=[capture_import.CAPTURE+'/transport/raw.bin',capture_import.CAPTURE+'/transport/request.json','benchmark/partner_beta/budget.py']
        for target in targets:
            def changed(path):return '0'*64 if str(path).endswith(target) else original(path)
            with self.subTest(target=target),patch.object(runner,'digest',side_effect=changed),self.assertRaises(ValueError):u.report()

    def test_report_is_repeatable_without_any_ledger_writer(self):
        self.assertEqual(u.report(),u.report())

    def test_truncated_reviewed_history_cannot_hide_an_adverse_tail(self):
        first=self.review(self.receipt());self.append(first)
        tail=self.receipt(1);tail['metered_usd']='60';tail['total_liability_usd']='60.010000';self.append(self.review(tail))
        with self.assertRaisesRegex(ValueError,'history omitted'):
            u.interpret(self.s,self.events()[:1],self.sources,reviews=self.reviews,fixture=True)

    def test_review_for_other_snapshot_does_not_grant_release(self):
        r=self.review(self.receipt());self.reviews[u.sha(r)]['snapshot_sha256']='0'*64;self.append(r)
        self.assertTrue(self.evaluate()['billing_errors'])

    def test_residual_source_must_exist_and_match_review(self):
        r=self.review(self.receipt(kind='metered_plus_residual'));self.append(r)
        del self.sources[r['residual_evidence_source_sha256']]
        self.assertEqual(self.evaluate()['interpreted_liability_usd'],'23.000000')

    def test_real_looking_untrusted_receipt_is_not_authenticated(self):
        r=self.receipt();r['fixture_only']=False
        event={'sequence':1,'previous_sha256':u.sha(self.snapshot),'receipt':r,'receipt_sha256':u.sha(r)};event['event_sha256']=u.sha(event)
        result=u.interpret(self.snapshot,[event],self.sources)
        self.assertEqual(result['potential_release_not_applied_usd'],'0.000000')
        self.assertIn('trusted review',result['billing_errors'][0]['reason'])

    def test_changed_permanent_claim_cannot_allow_resend(self):
        self.s['claims'][0]['state']='reserved'
        with self.assertRaisesRegex(ValueError,'claim'):self.evaluate()

    def test_evidence_file_cannot_supply_its_own_trust_registry(self):
        path=Path(self.temp.name).resolve()/'synthetic-envelope.json'
        path.write_text(json.dumps({'events':[],'sources':{},'reviews':{'forged':True}}))
        with self.assertRaisesRegex(ValueError,'caller-controlled'):u.report(evidence=path)

    def test_boolean_usage_cannot_masquerade_as_integer_zero(self):
        r=self.receipt();r['usage']['total_characters']=False;self.append(self.review(r))
        self.assertTrue(self.evaluate()['billing_errors'])

    def test_boolean_sequence_is_not_a_valid_journal_position(self):
        self.append(self.review(self.receipt()));events=self.events();events[0]['sequence']=True
        events[0]['event_sha256']=u.sha({k:v for k,v in events[0].items() if k!='event_sha256'})
        with self.assertRaisesRegex(ValueError,'chain'):u.interpret(self.s,events,self.sources,reviews=self.reviews,fixture=True)


if __name__=='__main__':unittest.main()
