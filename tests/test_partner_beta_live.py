"""Live-controller seams exercised ONLY with local fixtures and mocked sockets."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

from benchmark.partner_beta import budget as b,bounds,live,runner as r,transport
from tests import test_partner_beta as fixtures


def profile_for(payload,provider='minimax'):
    p=fixtures.price_fixture();p.update(provider=provider,model=payload['model'],
        max_billable_input_tokens=100000,max_billable_output_tokens=32768,
        endpoint='https://api.minimax.io/v1/chat/completions',usage_semantics_verified=True,
        completion_usage_includes_all_thoughts=True)
    p['documented_endpoint']=p['endpoint']
    if provider=='gemini':
        p.update(endpoint='https://generativelanguage.googleapis.com/v1beta/interactions',
                 documented_endpoint='https://generativelanguage.googleapis.com/v1beta/interactions',
                 auth_style='google_api_key',api_shape='gemini_interactions')
    p['input_envelope']={'payload_sha256':b.sha(payload),'endpoint':p['endpoint'],'model':p['model'],
        'method':'documented_provider_enforced_request_envelope','covers_entire_request_and_overhead':True,
        'proof_sha256':'f'*64,'billable_input_tokens_upper':100000}
    return p


class AdmissionFixture(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name).resolve()
        self.authority=r.read(r.ROOT/'data/audit/partner_beta_authority_v1.json')
        self.authority['operational_deadline_at']=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat()
        self.ledger=b.Ledger.create(self.path/'ledger.sqlite',baseline={'reconciled':True,
            'owner_message_id':self.authority['owner_message_id'],'approval_at':self.authority['owner_original_receipt_at']})
        self.payload={'model':'MiniMax-M3','messages':[{'role':'user','content':'fixture'}],'max_completion_tokens':32768}
        self.profile=profile_for(self.payload)


class AdmissionTests(AdmissionFixture):
    def test_only_exact_admitted_quote_can_reserve(self):
        q=self.ledger.admit_quote('a',self.payload,self.profile,self.authority)
        self.assertTrue(self.ledger.snapshot()['paid_admission'])
        with self.assertRaisesRegex(ValueError,'Exact request'):self.ledger.reserve('b','reference',b.sha(self.payload),q)
        with self.assertRaises(ValueError):self.ledger.reserve('a','reference',b.sha(self.payload),{**q,'maximum_usd':'0.000001'})
        self.ledger.reserve('a','reference',b.sha(self.payload),q)
        with self.assertRaises(ValueError):self.ledger.admit_quote('a',self.payload,self.profile,self.authority)

    def test_expired_or_changed_authority_blocks(self):
        for key,value in [('operational_deadline_at','2020-01-01T00:00:00Z'),('incremental_aggregate_cap_usd','51'),('overshoot_allowed',True),('owner_message_id','another')]:
            with self.assertRaises(ValueError):self.ledger.admit_quote('a',self.payload,self.profile,{**self.authority,key:value})
        self.assertFalse(self.ledger.snapshot()['paid_admission'])

    def test_provider_label_cannot_authorize_other_destination(self):
        p=deepcopy(self.profile);p['endpoint']=p['documented_endpoint']='https://other.invalid/chat'
        p['input_envelope']['endpoint']=p['endpoint']
        with self.assertRaisesRegex(ValueError,'endpoint'):self.ledger.admit_quote('a',self.payload,p,self.authority)

    def test_partner_requires_exact_action_time_confirmation(self):
        p={**self.profile,'provider':'partner'}
        with self.assertRaisesRegex(ValueError,'action-time'):self.ledger.admit_quote('a',self.payload,p,self.authority)
        auth={**self.authority,'partner_action_time_access_confirmation':{'endpoint':p['endpoint'],'model':p['model']}}
        self.assertEqual(self.ledger.admit_quote('a',self.payload,p,auth)['model'],p['model'])

    def test_input_boundary_must_match_approval(self):
        with self.assertRaisesRegex(ValueError,'boundary'):
            self.ledger.admit_quote('a',self.payload,self.profile,{**self.authority,'owner_original_receipt_at':'2020-01-01T00:00:00Z'})

    def test_usage_narrows_conservatively_not_invoice(self):
        raw={'model':'MiniMax-M3','usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}
        out=bounds.usage_upper(raw,self.payload,self.profile)
        self.assertEqual(out['conservative_charge_upper_usd'],'0.010200')
        self.assertFalse(out['provider_invoice_verified'])

    def test_unproven_or_out_of_envelope_usage_does_not_settle(self):
        for usage in [None,{'prompt_tokens':100001,'completion_tokens':0,'total_tokens':100001},
                      {'prompt_tokens':1,'completion_tokens':32769,'total_tokens':32770},
                      {'prompt_tokens':1,'completion_tokens':2,'total_tokens':4}]:
            with self.assertRaises(ValueError):bounds.usage_upper({'model':'MiniMax-M3','usage':usage},self.payload,self.profile)
        with self.assertRaises(ValueError):bounds.usage_upper({'model':'MiniMax-M3','usage':{}},self.payload,{**self.profile,'usage_semantics_verified':False})


class LiveOrchestrationTests(AdmissionFixture):
    def setUp(self):
        super().setUp()
        self.directory=self.path/'run'
        self.manifest=live.initialize(self.directory,{'provider':'minimax','model':'MiniMax-M3'})
        self.current=live.prepare(self.directory);self.profile=profile_for(self.current['context']['payload'])
        self.credential=Mock(return_value='MOCK_ONLY_CREDENTIAL')

    def step(self,profile=None):
        return live.step(self.directory,profile or self.profile,self.credential,ledger_path=self.path/'ledger.sqlite')

    def raw(self):
        return {'model':'MiniMax-M3','choices':[{'finish_reason':'stop','message':{'content':'Mock answer only','reasoning_content':'PRIVATE_MOCK'}}],
                'usage':{'prompt_tokens':100,'completion_tokens':50,'total_tokens':150}}

    def socket(self,raw=None,fault=None,status=200):
        return fixtures.BoundAndTransportTests.factory(self,status=status,body=b.encoded(raw if raw is not None else self.raw()).encode(),fault=fault)

    def test_incomplete_proof_has_zero_credential_or_socket_side_effects(self):
        with patch('http.client.HTTPSConnection') as connect:
            result=self.step({'review_status':'incomplete'})
        self.assertEqual(result['status'],'billing_proof_required');self.assertEqual(result['paid_calls'],0)
        self.credential.assert_not_called();connect.assert_not_called()
        self.assertEqual(self.ledger.snapshot()['requests'],[]);self.assertFalse((self.directory/'jobs/0000').exists())

    def test_known_pre_send_budget_refusal_does_not_consume_job(self):
        with self.ledger.transaction() as db:
            baseline=b.Ledger.meta(db)['baseline'];baseline['ambiguous_liability_usd']='50'
            db.execute("UPDATE meta SET value=? WHERE key='baseline'",(b.encoded(baseline),))
        with patch('http.client.HTTPSConnection') as connect:result=self.step()
        self.assertEqual(result,{'status':'blocked_not_sent','paid_calls':0,'job_unconsumed':True})
        connect.assert_not_called();self.assertFalse((self.directory/'jobs/0000').exists())
        self.assertEqual(live.prepare(self.directory)['request_id'],self.current['request_id'])
        self.assertEqual(self.ledger.snapshot()['requests'],[])

    def test_single_mocked_capture_replays_before_dependent_prepare(self):
        factory,calls=self.socket()
        with patch('http.client.HTTPSConnection',factory):result=self.step()
        self.assertEqual(result['status'],'accepted');self.assertEqual(len(calls),1)
        self.assertEqual(self.ledger.snapshot()['requests'][0]['state'],'settled')
        next_job=live.prepare(self.directory)
        self.assertEqual(next_job['row']['kind'],'judge_first')
        self.assertNotIn('PRIVATE_MOCK',b.encoded(next_job['context']))
        self.assertEqual(next_job['context']['provider'],'gemini')

    def test_saved_answer_tamper_blocks_reuse(self):
        factory,_=self.socket()
        with patch('http.client.HTTPSConnection',factory):self.step()
        p=self.directory/'jobs/0000/outcome.json';value=r.read(p);value['result']['text']='tampered';p.write_text(b.encoded(value))
        with self.assertRaisesRegex(ValueError,'parsed result'):live.prepare(self.directory)

    def test_timeout_is_unknown_full_reserve_and_never_resends(self):
        factory,calls=self.socket(fault='timeout')
        with patch('http.client.HTTPSConnection',factory):result=self.step()
        self.assertEqual(result['status'],'stopped_unknown_delivery_or_charge');self.assertEqual(len(calls),1)
        self.assertEqual(self.ledger.snapshot()['requests'][0]['state'],'unknown')
        with patch('http.client.HTTPSConnection') as connect:again=self.step()
        self.assertEqual(again['status'],'reconciliation_required');connect.assert_not_called()
        self.assertEqual(self.ledger.snapshot()['actual_settled_usd'],'0.000000')

    def test_missing_usage_stops_without_releasing_full_bound(self):
        raw=self.raw();raw.pop('usage');factory,calls=self.socket(raw)
        with patch('http.client.HTTPSConnection',factory):result=self.step()
        self.assertEqual(result['status'],'stopped_unknown_charge');self.assertEqual(len(calls),1)
        self.assertEqual(live.prepare(self.directory)['status'],'reconciliation_required')

    def test_malformed_answer_is_rejected_then_dependencies_skipped(self):
        raw=self.raw();raw['choices'][0]['finish_reason']='length';factory,_=self.socket(raw)
        with patch('http.client.HTTPSConnection',factory):result=self.step()
        self.assertEqual(result['status'],'rejected')
        self.assertEqual(live.prepare(self.directory)['status'],'dependency_skip')
        self.assertEqual(self.step()['paid_calls'],0)

    def test_interruption_has_no_automatic_resend(self):
        factory,_=self.socket(fault='interrupt')
        with patch('http.client.HTTPSConnection',factory):
            with self.assertRaises(KeyboardInterrupt):self.step()
        self.assertEqual(live.prepare(self.directory)['status'],'reconciliation_required')
        self.assertEqual(self.ledger.snapshot()['requests'][0]['state'],'unknown')

    def test_both_stages_and_judges_through_mocked_http_to_partial_report(self):
        for _ in range(6):
            current=live.prepare(self.directory);ctx=current['context']
            p=profile_for(ctx['payload'],ctx['provider'])
            if current['row']['kind']=='candidate':raw=self.raw()
            else:
                text=b.encoded(r.fixture_judgment(ctx['packet']))
                if ctx['provider']=='gemini':
                    raw={'model':ctx['model'],'status':'completed','steps':[{'type':'model_output','content':[{'type':'text','text':text}]}],
                         'usage':{'total_input_tokens':100,'total_output_tokens':40,'total_thought_tokens':10,'total_tokens':150}}
                else:
                    raw=self.raw();raw['choices'][0]['message']['content']=text
            factory,calls=self.socket(raw)
            with patch('http.client.HTTPSConnection',factory):self.assertEqual(self.step(p)['status'],'accepted')
            self.assertEqual(len(calls),1)
        out=live.report(self.directory)
        self.assertEqual(out['status']['outcomes'],{'accepted':6})
        for c in out['measured_model_scores']:
            self.assertEqual(c['headline']['point_cells'],1);self.assertIsNone(c['headline']['point'])
            self.assertEqual(sum(v['eligible'] for v in c['case_cells']),1)
        self.assertIsNone(out['rankings'])
        self.assertEqual(out['diagnostics']['judge_matched_cells'],1)
        self.assertEqual(out['diagnostics']['judge_mean_absolute_gap'],0)
        from benchmark.partner_beta import analysis
        self.assertIn('Unavailable',analysis.render(out,'EN'))
        self.assertIn('不可用',analysis.render(out,'ZH'))

    def test_empty_live_report_does_not_invent_zero_scores(self):
        out=live.report(self.directory)
        self.assertEqual(out['status']['recorded_jobs'],0)
        self.assertTrue(all(c['headline']['point'] is None for c in out['measured_model_scores']))
        self.assertIsNone(out['diagnostics']['judge_mean_absolute_gap'])

    def test_provider_denial_with_known_usage_persists_stop(self):
        factory,calls=self.socket(status=403)
        with patch('http.client.HTTPSConnection',factory):result=self.step()
        self.assertEqual(result['status'],'stopped_provider_access_or_rate_limit');self.assertEqual(len(calls),1)
        with patch('http.client.HTTPSConnection') as connect:again=self.step()
        self.assertEqual(again['status'],'stopped_provider_access_or_rate_limit');connect.assert_not_called()

    def test_partner_capture_limits_are_not_ignored(self):
        opts=live.capture_options({'provider':'partner-unverified'}, {'candidate':{'adapter':{
            'timeout_seconds':60,'max_response_bytes':4096}}})
        self.assertEqual(opts,{'timeout':60,'max_bytes':4096})

    def test_unknown_secret_bearing_candidate_fields_not_saved(self):
        p=self.path/'must-not-exist'
        with self.assertRaisesRegex(ValueError,'secret-bearing'):
            live.initialize(p,{'provider':'minimax','model':'MiniMax-M3','api_key':'MOCK_SECRET'})
        self.assertFalse(p.exists())


if __name__=='__main__':unittest.main()
