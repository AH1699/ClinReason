from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import json, unittest
from . import bridge as b, plan
from .transport import Transport, FIELDS

P=plan.profile()

def request(lang='en'):
    return b.compile_request(P,{'id':'offline-ling/'+lang,'family':'offline-unscored','language':lang},'Answer the supplied task. No tools.','Summarize supplied facts.' if lang=='en' else '概述给定事实。',P['observed_at'])

def envelope(r):
    return {'id':'offline-only', 'model':r['model'], 'provider':'Ant Digital',
            'openrouter_metadata':{'requested':r['model'],'attempt':1,'is_byok':False,'endpoints':{'available':[{'model':P['canonical_model'],'provider':'Ant Digital','selected':True}]}},
            'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':'Complete answer.','reasoning':'Not the final answer.'}}],
            'usage':{'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':30},'prompt_tokens_details':{'cached_tokens':20},'cost':0.0000165}}

class LingTests(unittest.TestCase):
    def test_documented_enabled_reasoning_pinned_route_and_no_fallback(self):
        r=request(); b.validate_request(r)
        self.assertEqual(r['body']['reasoning'],{'enabled':True})
        self.assertNotIn('temperature',r['body'])
        self.assertEqual(r['body']['provider']['only'],['antdigital/fp8'])
        self.assertFalse(r['body']['provider']['allow_fallbacks'])
        self.assertTrue(r['body']['provider']['require_parameters'])
        self.assertEqual(r['body']['max_tokens'],16384)
        self.assertNotEqual(r['id'],request('zh-Hans')['id'])

    def test_exact_alias_or_canonical_and_raw_usage(self):
        for lang in ('en','zh-Hans'):
            r=request(lang)
            for model in (r['model'],P['canonical_model']):
                d=envelope(r);d['openrouter_metadata']['endpoints']['available'][0]['model']=model
                raw=b.encoded(d);z=b.capture(r,200,raw,True)
                self.assertEqual(z['state'],'accepted')
                self.assertEqual(z['raw_sha256'],b.digest(raw))
                self.assertEqual(z['accounting']['completion_tokens_including_reasoning'],40)
                self.assertEqual(z['accounting']['reasoning_tokens_subset'],30)
                self.assertNotIn('Not the final',z['answer']['text'])
                self.assertEqual(z,b.capture(r,200,raw,True))

    def test_wrong_route_revision_attempt_and_byok_protected_unknown(self):
        r=request()
        for mode in ('provider','canonical','attempt','byok','topmodel','missingmeta'):
            d=envelope(r);m=d['openrouter_metadata']
            if mode=='provider':m['endpoints']['available'][0]['provider']='Novita'
            if mode=='canonical':m['endpoints']['available'][0]['model']='inclusionai/ling-3.2-flash'
            if mode=='attempt':m['attempt']=2
            if mode=='byok':m['is_byok']=True
            if mode=='topmodel':d['model']=P['canonical_model']
            if mode=='missingmeta':d.pop('openrouter_metadata')
            self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown',mode)

    def test_usage_malformed_or_overcap_is_not_repaired(self):
        r=request()
        for mode in ('total','reasoning','charge','missing','outputcap'):
            d=envelope(r)
            if mode=='total':d['usage']['total_tokens']=141
            if mode=='reasoning':d['usage']['completion_tokens_details']['reasoning_tokens']=41
            if mode=='charge':d['usage']['cost']=2
            if mode=='missing':d.pop('usage')
            if mode=='outputcap':d['usage'].update(completion_tokens=16385,total_tokens=16485)
            self.assertEqual(b.capture(r,200,b.encoded(d),True)['state'],'unknown',mode)
        self.assertEqual(b.capture(r,200,b'{"usage":{},"usage":{}}',True)['state'],'unknown')

    def test_empty_reasoning_only_refusal_and_length_are_missing_answers(self):
        r=request()
        for mode in ('empty','refusal','length'):
            d=envelope(r)
            if mode=='empty':d['choices'][0]['message']['content']=''
            if mode=='refusal':d['choices'][0]['message']['refusal']='Refused'
            if mode=='length':d['choices'][0]['finish_reason']='length'
            z=b.capture(r,200,b.encoded(d),True)
            self.assertEqual(z['state'],'rejected');self.assertIsNone(z['answer']);self.assertIsNotNone(z['accounting'])

    def test_request_tamper_expiry_and_oversize_block(self):
        r=request();r['body']['reasoning']={'effort':'high'}
        with self.assertRaises(ValueError):b.validate_request(r)
        with self.assertRaises(ValueError):b.quote(P,P['expires_at'])
        with self.assertRaises(ValueError):b.compile_request(P,{'id':'x','family':'x','language':'en'},'System','x'*20000,P['observed_at'])
        p=deepcopy(P);p['provider_slug']='novita'
        with self.assertRaises(ValueError):b.compile_request(p,{'id':'x','family':'x','language':'en'},'System','Task',P['observed_at'])

    def test_transport_requires_claim_once_and_timeout_cannot_resend(self):
        r=request();seen=[]
        class Connection:
            def __init__(self,*a,**k):pass
            def request(self,method,path,body,headers):
                self.assertion=None;seen.append((method,path,body));raise TimeoutError()
            def close(self):pass
        t=Transport(Connection,lambda:'offline-only')
        with self.assertRaises(ValueError):t(r)
        t.authorize(r,{k:r[k] for k in FIELDS})
        with self.assertRaises(TimeoutError):t(r)
        with self.assertRaises(ValueError):t(r)
        self.assertEqual(len(seen),1);self.assertEqual(seen[0][2],b.encoded(r['body']))

    def test_exact_frozen_first_wave_prompts_and_rubric_ids(self):
        p=plan.build(True)
        old=[]
        for letter in 'abc':
            d=plan.read(plan.ROOT/'work'/f'broader-wave-{letter}-v1/run/MANIFEST.json')['plan']
            old += d['candidate_slots']
        refs={(s['family'],s['language']):s for s in old}
        self.assertEqual((len(p['candidate_slots']),len(p['review_slots']),p['maximum_new_calls']),(12,24,36))
        ids=[]
        for s in p['candidate_slots']:
            prior=refs[(s['family'],s['language'])]
            self.assertEqual(s['prompt'],prior['prompt']);self.assertEqual(s['system_instruction'],prior['system_instruction'])
            r=plan.candidate_request(s,P['observed_at']);ids.append(r['id']);b.validate_request(r)
        self.assertEqual(len(set(ids)),12)
        self.assertEqual({s['judge'] for s in p['review_slots']},{'google','minimax'})

    def test_roster_preserves_original_six_and_new_model_counts(self):
        new=plan.roster();self.assertEqual(len(new),7);self.assertEqual(new[-1]['model'],P['model'])
        old=plan.read(plan.ROOT/'work/broader-wave-c-v1/run/MANIFEST.json')['plan']['candidate_slots']
        by={s['candidate_model']:s for s in old}
        for s in new[:-1]:self.assertEqual(s['profile'],by[s['model']]['profile'])
        p=plan.build();self.assertEqual((len(p['candidate_slots']),len(p['review_slots']),p['maximum_new_calls']),(216,432,648))
        self.assertFalse(p['new_paid_admission_ready'])

    def test_all_full_panel_payloads_fit_and_no_duplicate_identities(self):
        identities={k:set() for k in FIELDS}
        for s in plan.build()['candidate_slots']:
            r=plan.candidate_request(s,P['observed_at'])
            for k in FIELDS:self.assertNotIn(r[k],identities[k]);identities[k].add(r[k])
        self.assertTrue(all(len(v)==216 for v in identities.values()))

    def test_catchup_and_full_panel_share_exact_request_identities(self):
        all_requests={s['id']:plan.candidate_request(s,P['observed_at']) for s in plan.build()['candidate_slots']}
        for s in plan.build(True)['candidate_slots']:
            self.assertEqual(plan.candidate_request(s,P['observed_at']),all_requests[s['id']])

    def test_forecast_math_and_no_live_authority_claim(self):
        x=plan.forecast();self.assertEqual(x['seven_model_panel']['calls'],4536)
        self.assertEqual(x['remaining_full_panel_including_smoke']['calls'],4536-216+6)
        self.assertEqual(x['remaining_large_batch1_including_smoke']['calls'],1512-216+6)
        self.assertEqual(x['new_holds_admitted_micro'],0)
        for key in ['two_language_smoke','six_family_catchup','future_seven_model_two_family_unit']:
            self.assertGreaterEqual(x[key]['hold_micro'],x[key]['quote_micro'])
        self.assertEqual(x['ling_candidate_quote_micro'],35560)

    def test_frozen_old_adapter_still_rejects_ling(self):
        from companions.openrouter_candidate_v2 import bridge as old
        with self.assertRaises(ValueError):old.compile_request(P,{'id':'offline','family':'x','language':'en'},'System','Task',P['observed_at'])

if __name__=='__main__':unittest.main()
