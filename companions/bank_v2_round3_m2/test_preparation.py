"""Targeted freeze, rule, hold and approval checks. No model/transport fixtures."""
from copy import deepcopy
from pathlib import Path
import tempfile
import time
import unittest
from .common import ROOT,WORK,M1,PARENT,read,sha,digest
from .prepare import build
from .runtime import owner_observations
from companions.bank_v2_round2_m2_r1 import requests
from companions.bank_v2_pilot_c2.store import Store,stop_rule

class PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.a=build()
    def test_frozen_bytes_and_exact_reconstruction(self):
        for path,item in read(WORK/'FROZEN_INPUTS.json')['files'].items():self.assertEqual(digest(ROOT/path),digest(ROOT/item['source']))
        for path,value in self.a.items():self.assertEqual(value,read(WORK/path),path)
        self.assertEqual(len(self.a['BANK.json']['families']),6)
    def test_only_P1_and_final_round_decision_amended(self):
        old=read(PARENT/'PASS_CRITERIA.json');new=read(WORK/'PASS_CRITERIA.json')
        for key in ('P2','P3','P4','P5','P6'):
            self.assertEqual(old['criteria'][key],new['criteria'][key]);self.assertEqual(old['rules'][key],new['rules'][key])
        for key in ('P1','missingness','replacement_selection','reporting'):self.assertEqual(old['rules'][key],new['rules'][key])
        self.assertEqual(old['planned_denominators'],new['planned_denominators']);self.assertEqual(old['scaled_counts'],new['scaled_counts'])
        self.assertEqual(new['P1_numeric_bounds'],{'pooled_pair_mean_min':'2.6','pooled_pair_mean_max':'3.5','score4_fraction_max':'0.70'})
        self.assertTrue(new['no_fourth_round']);self.assertIn('Batch 2',new['M6_early_read']['scope'])
        self.assertEqual(self.a['BASELINE_COMPARISON.json']['complete_numeric_pairs'],23)
    def test_original_contract_single_identical_wire_E8(self):
        for r in self.a['ANCHOR_REQUESTS.json'].values():
            self.assertEqual(r['compiled_review']['compact_packet']['version'],requests.protocol.VERSION)
            other=requests.replacement(r,r['id'])
            self.assertEqual(other['request_bytes_base64'],r['request_bytes_base64']);self.assertEqual(other['body'],r['body'])
            self.assertNotEqual(other['id'],r['id'])
            with self.assertRaises(ValueError):requests.replacement(other,other['id'])
        self.assertEqual(self.a['PLAN.json']['output_contracts'],{'google':requests.protocol.VERSION,'minimax':requests.protocol.VERSION})
    def test_exact_counts_bounds_and_budget_fit(self):
        p=self.a['PLAN.json'];b=self.a['BUDGET.json']
        self.assertEqual((len(p['slots']),p['planned_candidates'],p['planned_candidate_reviews'],p['planned_anchor_reviews']),(156,36,72,48))
        self.assertEqual(p['maximum_physical_calls'],276)
        self.assertEqual(sum(p['maximum_hold_by_provider_micro'].values()),p['maximum_hold_micro'])
        self.assertEqual(p['maximum_hold_micro'],87623892);self.assertEqual(b['margin_micro'],7723455)
        self.assertEqual(b['aggregate_if_admitted_micro']+b['margin_micro'],300000000)
        for provider,amount in p['maximum_hold_by_provider_micro'].items():self.assertGreaterEqual(self.a['BALANCE_PREFLIGHT.json']['minimum_micro'][provider],amount)
        for r in self.a['ANCHOR_REQUESTS.json'].values():self.assertLessEqual(len(__import__('base64').b64decode(r['request_bytes_base64']))+4096,r['quote']['input_scenario_tokens'])
    def record(self,slot='x',provider='google',outcome='accepted',replacement=False):
        return {'slot':slot,'provider':provider,'kind':'judge','outcome':outcome,'replacement':replacement,
            'format_reject':outcome=='rejected','transport_error':outcome in ('unknown','transport_unknown'),
            'cost':None if outcome in ('unknown','transport_unknown','provider_content_block') else 1}
    def test_exact_counter_scope_and_all_stop_rules(self):
        p=self.a['PLAN.json'];blocks=p['prior_content_blocks'];unknowns=p['prior_transport_unknowns']
        self.assertEqual(blocks,{'google':2,'minimax':0,'openrouter':0});self.assertEqual(unknowns,{'google':1,'minimax':0,'openrouter':0})
        self.assertEqual(p['prior_transport_error_tail'],{x:[False,False,False] for x in blocks})
        self.assertIsNone(stop_rule([],9000000,blocks,unknowns))
        self.assertEqual(stop_rule([self.record(outcome='provider_content_block')],9000000,blocks,unknowns),'three_provider_content_blocks:google')
        self.assertIsNone(stop_rule([self.record(outcome='transport_unknown')],9000000,blocks,unknowns))
        self.assertEqual(stop_rule([self.record(str(i),outcome='transport_unknown') for i in range(2)],9000000,blocks,unknowns),'three_transport_unknowns:google')
        self.assertIn('UNKNOWN',stop_rule([self.record(outcome='unknown')],9000000,blocks,unknowns))
        rows=[]
        for i in range(5):rows.extend([self.record(str(i),'minimax','rejected'),self.record(str(i),'minimax','rejected',True)])
        self.assertIn('five_residual',stop_rule(rows,9000000,blocks,unknowns))
        self.assertIsNone(stop_rule(rows+[self.record('ok'+str(i),'minimax') for i in range(50)],9000000,blocks,unknowns))
        errors=[{**self.record(str(i),'openrouter'),'transport_error':True} for i in range(3)]
        self.assertIn('three_consecutive',stop_rule(errors,9000000,blocks,unknowns))
        self.assertIn('1_5_forecast',stop_rule([{**self.record(),'cost':13500001}],9000000,blocks,unknowns))
    def test_unknown_retains_full_hold_and_cannot_resend(self):
        with tempfile.TemporaryDirectory() as name:
            d=Path(name);a=deepcopy(self.a['AUTHORITY_PROPOSAL.json']);a['shared_lock_paths']=[str(d/'l1'),str(d/'l2')]
            p=self.a['PLAN.json'];s=next(s for s in p['slots'] if s['kind']=='candidate');r=self.a['CANDIDATE_REQUESTS.json'][s['id']]
            store=Store(d/'book.sqlite',a,p)
            with store.lease():
                store.create();before=store.replay()['pilot_committed_micro'];store.claim(s['id'],r)
                store.settle(r['id'],{'outcome':'unknown','cost':None,'format_reject':False,'transport_error':True},'a'*64)
                self.assertEqual(store.replay()['pilot_committed_micro'],before)
                with self.assertRaises(ValueError):store.claim(s['id'],r)
    def test_owner_yes_records_minimum_at_go_message_time_only(self):
        minimum=self.a['BALANCE_PREFLIGHT.json']['minimum_micro'];at=time.time()-30
        go={'owner_balance_confirmation':True,'go_message_at':at,'confirmed_minimum_micro':minimum,'no_competing_spend':True,'owner_evidence':'fixture go message'}
        out=owner_observations(go,minimum)
        for provider,m in minimum.items():self.assertEqual((out[provider]['remaining_micro'],out[provider]['observed_at']),(m,at))
        for edit in ({'owner_balance_confirmation':False},{'go_message_at':None},{'go_message_at':time.time()+100},{'confirmed_minimum_micro':{}},{'no_competing_spend':False}):
            with self.assertRaises(ValueError):owner_observations({**go,**edit},minimum)

if __name__=='__main__':unittest.main()
