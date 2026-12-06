from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from benchmark.partner_beta import budget as b,adapter as a,runner as r
from benchmark.partner_beta import bounds,transport,analysis


def quote(amount='1',payload=None):
    return {'maximum_usd':amount,'payload_sha256':b.sha(payload or {}),
            'valid_until':(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),
            'simulation':True,'bound_evidence_sha256':'a'*64,'covers_all_billable_components':True}


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name).resolve()/'budget.sqlite'
        self.ledger=b.Ledger.create(self.path,baseline={'reconciled':True,'ambiguous_liability_usd':'0'},simulation=True)

    def reserve(self,identity='a',amount='1',bucket='partner'):
        self.ledger.reserve(identity,bucket,b.sha({}),quote(amount))

    def test_exact_money_and_conservative_ceiling(self):
        self.assertEqual(b.ticks('0.0000001'),1)
        for x in [True,1.1,'NaN','Infinity','-1','bad']:
            with self.assertRaises(ValueError):b.ticks(x)

    def test_durable_reopen(self):
        self.reserve();self.assertEqual(b.Ledger(self.path).snapshot()['committed_usd'],'1.000000')

    def test_no_existing_ledger_reset(self):
        with self.assertRaises(FileExistsError):b.Ledger.create(self.path,baseline={},simulation=True)

    def test_no_duplicate_reservation(self):
        self.reserve()
        with self.assertRaisesRegex(ValueError,'Duplicate'):self.reserve()

    def test_allocation_protects_partner_reserve(self):
        with self.assertRaisesRegex(ValueError,'Allocation'):self.reserve(amount='12.000001',bucket='reference')
        self.assertEqual(self.ledger.snapshot()['committed_usd'],'0.000000')

    def test_aggregate_cap_includes_unknown_baseline(self):
        with self.ledger.transaction() as db:
            db.execute("UPDATE meta SET value=? WHERE key='baseline'",(b.encoded({'reconciled':True,'ambiguous_liability_usd':'49'}),))
        self.reserve()
        with self.assertRaisesRegex(ValueError,'Aggregate'):self.reserve('b','0.000001')

    def test_exact_aggregate_boundary(self):
        for bucket,n in [('partner','25'),('reference','12'),('calibration','6'),('contingency','7')]:self.reserve(bucket,n,bucket)
        self.assertEqual(self.ledger.snapshot()['remaining_usd'],'0.000000')
        with self.assertRaises(ValueError):self.reserve('extra','0.000001')

    def test_unknown_retains_maximum(self):
        self.reserve(amount='4');self.ledger.dispatched('a');self.ledger.unknown('a','timeout')
        snap=self.ledger.snapshot();self.assertEqual(snap['unresolved_reserved_usd'],'4.000000')
        self.assertEqual(snap['actual_settled_usd'],'0.000000')
        with self.assertRaises(ValueError):self.ledger.dispatched('a')

    def test_settlement_releases_only_verified_remainder(self):
        self.reserve(amount='4');self.ledger.dispatched('a')
        with self.assertRaises(ValueError):self.ledger.settle('a','0.1',reconciliation_sha256='')
        self.assertEqual(self.ledger.snapshot()['committed_usd'],'4.000000')
        self.ledger.settle('a','0.1',reconciliation_sha256='b'*64)
        self.assertEqual(self.ledger.snapshot()['committed_usd'],'0.100000')

    def test_bound_breach_records_charge_and_halts(self):
        self.reserve();self.ledger.dispatched('a');self.ledger.settle('a','2',reconciliation_sha256='b'*64)
        snap=self.ledger.snapshot();self.assertTrue(snap['halted']);self.assertEqual(snap['actual_settled_usd'],'2.000000')
        with self.assertRaisesRegex(ValueError,'halted'):self.reserve('b')

    def test_no_settle_before_send_or_double_settle(self):
        self.reserve()
        with self.assertRaises(ValueError):self.ledger.settle('a','0',reconciliation_sha256='b'*64)
        self.ledger.dispatched('a');self.ledger.settle('a','0',reconciliation_sha256='b'*64)
        with self.assertRaises(ValueError):self.ledger.settle('a','0',reconciliation_sha256='b'*64)

    def test_expiry_and_payload_binding(self):
        q=quote();q['valid_until']='2020-01-01T00:00:00+00:00'
        with self.assertRaises(ValueError):self.ledger.reserve('a','partner',b.sha({}),q)
        with self.assertRaises(ValueError):self.ledger.reserve('a','partner',b.sha({'changed':True}),quote())

    def test_concurrent_reservations_cannot_overspend(self):
        def reserve(i):
            try:self.reserve(str(i),'6');return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=8) as pool:accepted=list(pool.map(reserve,range(12)))
        self.assertEqual(sum(accepted),4);self.assertEqual(self.ledger.snapshot()['committed_usd'],'24.000000')

    def test_concurrent_duplicate_guard(self):
        def reserve(_):
            try:self.reserve();return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=8) as pool:accepted=list(pool.map(reserve,range(8)))
        self.assertEqual(sum(accepted),1)

    def test_live_admission_closed_even_for_supplied_quote(self):
        path=Path(self.tmp.name).resolve()/'live.sqlite';live=b.Ledger.create(path,baseline={'reconciled':True})
        q=quote();q['simulation']=False
        with self.assertRaisesRegex(ValueError,'Paid transport admission'):live.reserve('a','partner',b.sha({}),q)

    def test_unresolved_baseline_blocks(self):
        with self.ledger.transaction() as db:db.execute("UPDATE meta SET value=? WHERE key='baseline'",(b.encoded({'reconciled':False}),))
        with self.assertRaisesRegex(ValueError,'baseline'):self.reserve()

    def test_symlink_refused(self):
        p=Path(self.tmp.name).resolve()/'link.sqlite';p.symlink_to(self.path)
        with self.assertRaises(ValueError):b.Ledger(p)


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.config=deepcopy(r.FIXTURE_CONFIG)
        self.raw={'model':self.config['model'],'choices':[{'finish_reason':'stop','message':{'content':'Visible answer','reasoning_content':'SECRET_REASONING'}}],
                  'usage':{'prompt_tokens':3,'completion_tokens':2,'total_tokens':5}}

    def decode(self,value):return a.response(self.config,b.encoded(value).encode())

    def test_template_not_live_ready(self):
        with self.assertRaises(ValueError):a.configuration(self.config)
        self.assertEqual(a.configuration(self.config,fixture=True),self.config)

    def test_endpoint_embedded_secret_and_nonhttps_refused(self):
        for endpoint in ['http://example.com/chat','https://user:secret@example.com/chat','https://example.com/chat?key=secret']:
            cfg={**self.config,'endpoint':endpoint,'credentials_env':'PARTNER_KEY'}
            with self.assertRaises(ValueError):a.configuration(cfg)

    def test_no_labels_in_candidate_projection(self):
        p=a.request(self.config,[{'role':'user','content':'Question'}],'Instruction')
        self.assertEqual(set(p),{'model','messages','max_completion_tokens','stream','n'})
        with self.assertRaises(ValueError):a.request(self.config,[{'role':'user','content':'Question','labels':[]}],'Instruction')

    def test_private_reasoning_not_forwarded(self):
        out=self.decode(self.raw);self.assertNotIn('SECRET_REASONING',b.encoded(out));self.assertFalse(out['billing_verified'])

    def test_wrong_model_or_truncation_refused(self):
        for obj in [{**self.raw,'model':'wrong'},deepcopy(self.raw)]:
            if obj['model']!='wrong':obj['choices'][0]['finish_reason']='length'
            with self.assertRaises(ValueError):self.decode(obj)

    def test_tools_empty_multichoice_refused(self):
        for key,value in [('tool_calls',[{}]),('content',''),('function_call',{'name':'x'})]:
            raw=deepcopy(self.raw);raw['choices'][0]['message'][key]=value
            with self.assertRaises(ValueError):self.decode(raw)
        self.raw['choices']*=2
        with self.assertRaises(ValueError):self.decode(self.raw)

    def test_usage_unknown_nonfinite_and_duplicate_json_refused(self):
        for usage in [None,{'prompt_tokens':True,'completion_tokens':2,'total_tokens':3}, {'prompt_tokens':1,'completion_tokens':2,'total_tokens':4}]:
            with self.assertRaises(ValueError):self.decode({**self.raw,'usage':usage})
        for raw in [b'{"x":1,"x":2}',b'{"x":NaN}',b'not json']:
            with self.assertRaises(ValueError):a.strict_json(raw,100)

    def test_response_limit_and_unknown_config(self):
        with self.assertRaises(ValueError):a.strict_json(b'{}',1)
        with self.assertRaises(ValueError):a.configuration({**self.config,'api_key':'not-allowed'},fixture=True)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.directory=Path(self.tmp.name).resolve()/'run';self.manifest=r.initialize(self.directory)

    def test_exact_scope_schedule_and_source_freeze(self):
        self.assertEqual(len(self.manifest['cells']),68);self.assertEqual(len(self.manifest['rows']),408)
        self.assertEqual(Counter(x['kind'] for x in self.manifest['rows']),{'candidate':136,'judge_first':272})
        self.assertTrue(all(v for v in self.manifest['source_sha256'].values()))

    def test_full_panel_and_separate_judge_category_arithmetic(self):
        transport=r.FixtureTransport();status=r.execute(self.directory,transport)
        self.assertEqual(status['outcomes'],{'accepted':408});self.assertEqual(len(transport.calls),408)
        report=r.report(self.directory);self.assertIsNone(report['measured_model_scores'])
        self.assertTrue(report['simulation_only']);self.assertEqual(len(report['fixture_arithmetic_only']),2)
        for card in report['fixture_arithmetic_only']:
            self.assertEqual(card['headline']['point'],50)
            self.assertEqual({k:v['bilingual']['point'] for k,v in card['categories'].items()},dict.fromkeys(r.reporting.CATEGORIES,50))
        again=r.FixtureTransport();r.execute(self.directory,again);self.assertEqual(again.calls,[])
        self.assertEqual(report,r.report(self.directory))

    def test_continue_only_unattempted_jobs(self):
        first=r.FixtureTransport();r.execute(self.directory,first,limit=1)
        second=r.FixtureTransport();r.execute(self.directory,second,limit=1)
        self.assertEqual(len(first.calls),1);self.assertEqual(len(second.calls),1)
        self.assertTrue(set(first.calls).isdisjoint(second.calls))

    def test_interruption_retains_bound_and_never_resends(self):
        rid=self.manifest['rows'][0]['id'];t=r.FixtureTransport({rid:'interrupt'})
        with self.assertRaises(KeyboardInterrupt):r.execute(self.directory,t)
        self.assertEqual(r.status(self.directory)['budget']['unresolved_reserved_usd'],'0.010000')
        next_transport=r.FixtureTransport();r.execute(self.directory,next_transport,limit=1)
        self.assertNotIn(rid,next_transport.calls)
        self.assertEqual(r.read(self.directory/'jobs/0000/outcome.json')['status'],'unknown')
        report=r.report(self.directory)
        self.assertTrue(all(c['headline']['point'] is None for c in report['fixture_arithmetic_only']))

    def test_rejection_skips_dependents_without_refill(self):
        rid=self.manifest['rows'][0]['id'];t=r.FixtureTransport({rid:'malformed'});status=r.execute(self.directory,t,limit=2)
        self.assertEqual(status['outcomes'].get('rejected'),1)
        self.assertEqual(status['outcomes'].get('skipped'),5)
        self.assertNotIn(self.manifest['rows'][3]['id'],t.calls)

    def test_timeout_stops_and_preserves_liability(self):
        rid=self.manifest['rows'][0]['id'];t=r.FixtureTransport({rid:'timeout'});status=r.execute(self.directory,t)
        self.assertEqual(len(t.calls),1);self.assertEqual(status['budget']['unresolved_reserved_usd'],'0.010000')

    def test_no_live_callback_or_fresh_overwrite(self):
        with self.assertRaises(ValueError):r.execute(self.directory,lambda *_:None)
        with self.assertRaises(ValueError):r.initialize(self.directory)

    def test_stage_visibility_and_response_binding(self):
        r.execute(self.directory,r.FixtureTransport(),limit=4)
        initial=r.read(self.directory/'jobs/0000/request.json')['payload']
        update=r.read(self.directory/'jobs/0003/request.json')['payload']
        self.assertEqual(len(initial['messages']),2);self.assertEqual(len(update['messages']),4)
        self.assertNotIn('PRIVATE_FIXTURE_REASONING',b.encoded(update))
        j=r.read(self.directory/'jobs/0001/request.json')['packet']
        self.assertEqual(len(j['transcript']),2);self.assertEqual(j['scoring_stage'],'initial')

    def test_saved_result_tamper_fails_closed(self):
        r.execute(self.directory,r.FixtureTransport(),limit=1)
        p=self.directory/'jobs/0000/outcome.json';out=r.read(p);out['result']['text']='changed'
        # Mechanical corruption fixture only; never a production record edit.
        p.write_text(b.encoded(out))
        with self.assertRaises(ValueError):r.execute(self.directory,r.FixtureTransport(),limit=1)
        with self.assertRaises(ValueError):r.report(self.directory)

    def test_writer_lock_prevents_duplicate_worker(self):
        with r.writer_lock(self.directory):
            with self.assertRaisesRegex(ValueError,'writer'):r.execute(self.directory,r.FixtureTransport(),limit=1)


from collections import Counter


def price_fixture():
    now=datetime.now(timezone.utc)
    return {'review_status':'verified_complete','simulation':False,'currency':'USD',
            'source_urls':['https://fixture.invalid/not-real-evidence'],'evidence_sha256':'e'*64,
            'model':'fixture-model','verified_at':(now-timedelta(minutes=1)).isoformat(),
            'valid_until':(now+timedelta(hours=1)).isoformat(),
            'includes_thinking_and_hidden_billable_components':True,'fees_tax_and_rounding_bounded':True,
            'max_billable_input_tokens':1000,'max_billable_output_tokens':1000,
            'input_usd_per_million_upper':'1','output_usd_per_million_upper':'2','other_fees_usd_upper':'0.01',
            'endpoint':'https://fixture.invalid/chat','documented_endpoint':'https://fixture.invalid/chat','auth_style':'bearer',
            'api_shape':'chat_completions','output_limit_semantics':'combined_thought_and_visible','output_enforcement_proof_sha256':'e'*64}


class BoundAndTransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.ledger=b.Ledger.create(self.root/'budget.sqlite',baseline={'reconciled':True},simulation=True)
        self.profile=price_fixture();self.payload={'model':'fixture-model','messages':[{'role':'user','content':'test'}],'max_completion_tokens':1000}
        self.profile['input_envelope']={'payload_sha256':b.sha(self.payload),'endpoint':self.profile['endpoint'],'model':self.profile['model'],
            'method':'provider_verified_total_token_count','covers_entire_request_and_overhead':True,'proof_sha256':'f'*64,'billable_input_tokens_upper':500}

    def test_complete_bound_includes_fees_and_rounds_up(self):
        self.assertEqual(bounds.quote(self.payload,self.profile)['maximum_usd'],'0.013000')
        self.profile['other_fees_usd_upper']='0.00000001'
        self.assertEqual(bounds.quote(self.payload,self.profile)['maximum_usd'],'0.003001')

    def test_incomplete_thinking_or_fee_evidence_blocks(self):
        for key,value in [('includes_thinking_and_hidden_billable_components',False),('fees_tax_and_rounding_bounded',False),('review_status','incomplete'),('max_billable_output_tokens',None),('simulation',True)]:
            with self.assertRaises(ValueError):bounds.quote(self.payload,{**self.profile,key:value})

    def test_wrong_model_expired_currency_blocks(self):
        for key,value in [('model','other'),('valid_until','2020-01-01T00:00:00+00:00'),('currency','CNY')]:
            with self.assertRaises(ValueError):bounds.quote(self.payload,{**self.profile,key:value})

    def test_tools_storage_background_unpriced_tier_blocks(self):
        for key,value in [('tools',[{}]),('store',True),('background',True),('service_tier','priority'),('stream',True)]:
            with self.assertRaises(ValueError):bounds.quote({**self.payload,key:value},self.profile)

    def test_output_underreservation_rejected(self):
        with self.assertRaisesRegex(ValueError,'below requested'):bounds.quote(self.payload,{**self.profile,'max_billable_output_tokens':999})

    def test_actual_input_above_bound_rejected(self):
        profile=deepcopy(self.profile);profile['input_envelope']['billable_input_tokens_upper']=1001
        with self.assertRaisesRegex(ValueError,'exceeds'):bounds.quote(self.payload,profile)

    def test_payload_changed_since_input_proof_rejected(self):
        value=deepcopy(self.payload);value['messages'][0]['content']='new input'
        with self.assertRaisesRegex(ValueError,'different payload'):bounds.quote(value,self.profile)

    def test_byte_ratio_and_missing_overhead_are_not_proofs(self):
        for key,value in [('method','one_token_per_byte_assumption'),('covers_entire_request_and_overhead',False),('proof_sha256',None)]:
            profile=deepcopy(self.profile);profile['input_envelope'][key]=value
            with self.assertRaises(ValueError):bounds.quote(self.payload,profile)

    def test_separate_thinking_must_fit_total_bound(self):
        profile={**self.profile,'output_limit_semantics':'visible_with_separately_bounded_thoughts','max_billable_thought_tokens':100}
        with self.assertRaisesRegex(ValueError,'omits thinking'):bounds.quote(self.payload,profile)
        profile['max_billable_output_tokens']=1100
        self.assertEqual(bounds.quote(self.payload,profile)['maximum_usd'],'0.013200')

    def test_wrong_endpoint_or_api_shape_rejected(self):
        for key,value in [('documented_endpoint','https://other.invalid/chat'),('api_shape','gemini_interactions')]:
            with self.assertRaises(ValueError):bounds.quote(self.payload,{**self.profile,key:value})

    def test_ambiguous_multiple_output_limits_rejected(self):
        for extra in [{'max_tokens':1000},{'n':2},{'max_output_tokens':1000}]:
            with self.assertRaises(ValueError):bounds.quote({**self.payload,**extra},self.profile)

    def factory(self,status=200,body=b'{}',fault=None,length=0):
        calls=[]
        class Response:
            def __init__(self):self.status=status;self.length=length
            def read(self,n):
                if fault=='read':raise TimeoutError()
                return body[:n]
        class Connection:
            def request(self,*args,**kwargs):calls.append((args,kwargs))
            def getresponse(self):
                if fault=='interrupt':raise KeyboardInterrupt()
                if fault=='timeout':raise TimeoutError()
                return Response()
            def close(self):pass
        return lambda *_args,**_kwargs:Connection(),calls

    def exchange(self,factory):
        return transport.HTTPSAttempt(self.ledger,connection_factory=factory).exchange('id','partner',self.payload,self.profile,
                      self.root/'capture',credential='FIXTURE_SECRET_NOT_FOR_DISK')

    def test_one_post_capture_keeps_full_liability(self):
        factory,calls=self.factory();out=self.exchange(factory)
        self.assertEqual(len(calls),1);self.assertTrue(out['billing_reserve_retained'])
        self.assertEqual(self.ledger.snapshot()['unresolved_reserved_usd'],'0.013000')
        for p in (self.root/'capture').iterdir():self.assertNotIn(b'FIXTURE_SECRET_NOT_FOR_DISK',p.read_bytes())

    def test_429_not_retried_or_assumed_free(self):
        factory,calls=self.factory(status=429);out=self.exchange(factory)
        self.assertEqual(out['http_status'],429);self.assertEqual(len(calls),1)
        self.assertEqual(self.ledger.snapshot()['committed_usd'],'0.013000')

    def test_redirect_not_followed(self):
        factory,calls=self.factory(status=302);self.assertEqual(self.exchange(factory)['http_status'],302)
        self.assertEqual(len(calls),1)

    def test_timeout_preserves_unknown_and_no_secret_error(self):
        factory,calls=self.factory(fault='timeout')
        with self.assertRaisesRegex(ValueError,'unresolved') as error:self.exchange(factory)
        self.assertNotIn('FIXTURE_SECRET',str(error.exception));self.assertEqual(len(calls),1)
        self.assertEqual(self.ledger.snapshot()['requests'][0]['state'],'unknown')

    def test_interrupt_preserves_unknown(self):
        factory,_=self.factory(fault='interrupt')
        with self.assertRaises(KeyboardInterrupt):self.exchange(factory)
        self.assertTrue((self.root/'capture/interruption.json').exists())
        self.assertEqual(self.ledger.snapshot()['unresolved_reserved_usd'],'0.013000')

    def test_incomplete_body_not_claimed_complete(self):
        factory,_=self.factory(length=100)
        with self.assertRaises(ValueError):self.exchange(factory)
        self.assertFalse((self.root/'capture/capture.json').exists())

    def test_live_socket_not_allowed_on_simulated_ledger(self):
        with patch('http.client.HTTPSConnection') as connect:
            with self.assertRaises(ValueError):transport.HTTPSAttempt(self.ledger).exchange('id','partner',self.payload,self.profile,self.root/'capture',credential='fixture')
            connect.assert_not_called()


class AnalysisTests(unittest.TestCase):
    def test_saved_calibration_not_new_grade(self):
        value=analysis.calibration_baseline()
        self.assertEqual(len(value['scores_unchanged']),48)
        self.assertEqual(value['summary_unchanged']['strictly_ordered_triplets'],16)
        self.assertEqual(value['new_grades'],0);self.assertFalse(value['calibration_complete_clinically'])

    def test_no_endless_calibration_loop(self):
        cap=analysis.calibration_baseline()['new_live_cycle_if_needed']
        self.assertEqual((cap['max_requests_total'],cap['max_cycles'],cap['max_revisions']),(24,2,1))

if __name__=='__main__':unittest.main()
