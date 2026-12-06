import hashlib
import unittest
from copy import deepcopy
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import patch

from benchmark.partner_beta import finer_validation_plan_v3 as v
from scripts.partner_beta_handoff_summary_v1 import load
from scripts.finer_validation_plan_v3 import render


class FinerValidationPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.budget=load()['budget'];cls.plan=v.build(cls.budget)
        bank={x['packet_id']:x for x in cls.plan['packets']}
        cls.records={r['position']:{'state':'accepted','value':v.v3.fixture(bank[r['packet_id']]['packet'],bank[r['packet_id']]['supplements']),
                                   'payload_sha256':r['payload_sha256']} for r in cls.plan['requests']}

    def gate(self,plan=None,**kw):
        opts={'now':datetime(2026,11,7,3,tzinfo=timezone.utc),
              'price_evidence':self.plan['price_evidence']['saved'],'budget':self.budget}
        opts.update(kw);return v.check_future_admission(self.plan if plan is None else plan,**opts)

    def test_exact_fixed_sixteen_new_identities(self):
        p=self.plan;self.assertEqual(len(p['requests']),16);self.assertEqual(len(p['packets']),12)
        self.assertEqual(len({r['prospective_request_id'] for r in p['requests']}),16)
        self.assertEqual([r['repeat_of_position'] for r in p['requests'][12:]],[0,3,5,10])
        for r in p['requests']:
            self.assertNotIn(r['prospective_request_id'],r['prior_links'].values())
            self.assertEqual(r['status'],'prospective_not_admitted_not_reserved_not_dispatched')

    def test_repeats_byte_identical_not_retries(self):
        for r in self.plan['requests'][12:]:
            first=self.plan['requests'][r['repeat_of_position']]
            self.assertEqual(v.p.encoded(r['payload']),v.p.encoded(first['payload']))
            self.assertEqual(r['repeat_of_identity'],first['prospective_request_id'])

    def test_four_negative_controls_unchanged(self):
        self.assertEqual({r['packet_id'] for r in self.plan['requests'] if r['role']=='unsupported_negative_control'},set(v.NEGATIVE))
        self.assertEqual(self.plan['sample']['factual_corrections'],[])

    def test_exact_bytes_and_conservative_costs(self):
        for r in self.plan['requests']:
            raw=v.p.encoded(r['payload']).encode();c=r['proposed_cost']
            self.assertEqual(len(raw),c['payload_bytes'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(),r['serialized_utf8_sha256'])
            self.assertEqual(c['input_scenario_tokens'],4*len(raw)+8192)
            self.assertEqual(c['output_scenario_tokens'],32768)
            estimate=(Decimal(c['input_scenario_tokens'])*Decimal('.75')+Decimal(32768)*Decimal('3.75'))/1000000
            self.assertGreaterEqual(Decimal(c['proposed_request_reserve_usd']),estimate*Decimal('1.30')+Decimal('.10'))

    def test_new_envelope_inside_same_budget_no_recycled_hold(self):
        b=self.plan['budget'];self.assertEqual(b['request_scenarios_sum_usd'],'6.003633')
        self.assertEqual(b['proposed_new_unit_envelope_usd'],'7.100000')
        self.assertEqual(b['hypothetical_total_exposure_usd'],'35.923258');self.assertEqual(b['hypothetical_remaining_usd'],'14.076742')
        self.assertEqual(b['new_reservations_usd'],'0.000000');self.assertTrue(b['old_v2_6_dollar_envelope_closed_not_reused'])
        self.assertEqual(b['current']['historical_holds_usd'],'23.000000')

    def test_no_calls_credentials_or_dispatch(self):
        with patch('socket.create_connection',side_effect=AssertionError('network forbidden')),patch('os.getenv',side_effect=AssertionError('credentials forbidden')):
            v.build(self.budget)
            with self.assertRaises(PermissionError):v.dispatch()
        self.assertFalse(self.plan['live_authorized']);self.assertFalse(self.plan['production_registered'])

    def test_expired_price_blocks(self):
        with self.assertRaises(ValueError):self.gate(now=datetime(2026,11,7,4,tzinfo=timezone.utc))

    def test_passing_offline_gate_never_authorizes(self):
        r=self.gate();self.assertTrue(r['offline_checks_pass']);self.assertFalse(r['dispatch_authorized'])

    def test_changed_price_rejected(self):
        evidence=deepcopy(self.plan['price_evidence']['saved']);evidence['input_usd_per_million']='1.00'
        with self.assertRaises(ValueError):self.gate(price_evidence=evidence)

    def test_changed_budget_or_hold_rejected(self):
        for field,value in [('estimated_reserved_usd','29.823258'),('historical_holds_usd','18.000000')]:
            b=deepcopy(self.budget);b[field]=value
            with self.assertRaises(ValueError):self.gate(budget=b)

    def test_whole_timeout_must_fit_time_and_expiry(self):
        for opts in ({'elapsed_seconds':3361},{'now':datetime(2026,11,7,3,57,tzinfo=timezone.utc)}):
            with self.assertRaises(ValueError):self.gate(**opts)

    def test_completed_or_uncertain_identity_never_reused(self):
        with self.assertRaises(ValueError):self.gate(already_claimed_ids=[self.plan['requests'][0]['prospective_request_id']])

    def test_plan_payload_cost_order_tampering_rejected(self):
        for mutate in (lambda p:p['requests'][0]['payload'].update(model='other'),
                       lambda p:p['budget'].update(proposed_new_unit_envelope_usd='0.100000'),
                       lambda p:p['requests'].reverse(),
                       lambda p:p['requests'][0].update(prospective_request_id=p['requests'][1]['prospective_request_id'])):
            plan=deepcopy(self.plan);mutate(plan)
            with self.assertRaises(ValueError):self.gate(plan)

    def test_complete_fixture_requires_semantic_review_separately(self):
        r=v.inspect_results(self.plan,self.records)
        self.assertTrue(r['structure_complete']);self.assertTrue(r['diagnostic']['repeatability']['repeat_rule_met'])
        self.assertEqual(r['decision'],'inconclusive');self.assertFalse(r['engineering_rule_met'])
        # This boolean simulates a supplied semantic review; no real review is claimed.
        self.assertTrue(v.inspect_results(self.plan,self.records,semantic_review_complete=True)['engineering_rule_met'])

    def test_missing_repeat_never_agreement_or_zero(self):
        records=deepcopy(self.records);del records[15]
        r=v.inspect_results(self.plan,records,semantic_review_complete=True)
        self.assertFalse(r['engineering_rule_met']);self.assertEqual(r['diagnostic']['repeatability']['pairs'][-1]['status'],'missing_not_zero')

    def test_unknown_rejected_not_dispatched_preserved(self):
        records=deepcopy(self.records)
        for i,state in enumerate(('unknown','rejected','not_dispatched')):
            records[i].update(state=state,value=None)
        r=v.inspect_results(self.plan,records)
        self.assertFalse(r['structure_complete'])
        for state in ('unknown','rejected','not_dispatched'):self.assertEqual(r['diagnostic']['request_state_counts'][state],1)

    def test_unsupported_grade_is_rejected(self):
        records=deepcopy(self.records);i=next(r['position'] for r in self.plan['requests'] if r['role']=='unsupported_negative_control')
        records[i]['value']['assessments'][0].update(state='graded',level=4,ordinal_interval=[4,4],boundary_concern='')
        self.assertEqual(v.inspect_results(self.plan,records)['diagnostic']['request_states'][str(i)],'rejected_contract')

    def test_old_protocol_cannot_be_promoted(self):
        records=deepcopy(self.records);records[0]['value']['protocol']=v.v3.v2.VERSION
        self.assertEqual(v.inspect_results(self.plan,records)['diagnostic']['request_states']['0'],'unsupported_protocol')

    def test_negative_control_applicability_unknown_is_inconclusive(self):
        records=deepcopy(self.records);i=next(r['position'] for r in self.plan['requests'] if r['role']=='unsupported_negative_control')
        records[i]['value']['assessments'][0].update(state='applicability_unknown',boundary_concern='Fixture applicability remains unresolved for this supplied criterion')
        r=v.inspect_results(self.plan,records)
        self.assertTrue(r['additional_failures']);self.assertFalse(r['engineering_rule_met'])

    def test_nonadjacent_repeat_shift_fails(self):
        records=deepcopy(self.records)
        row=next(r for r in records[12]['value']['assessments'] if r['state']=='graded')
        row.update(level=0,ordinal_interval=[0,0])
        r=v.inspect_results(self.plan,records,semantic_review_complete=True)
        self.assertFalse(r['engineering_rule_met'])
        self.assertFalse(r['diagnostic']['repeatability']['repeat_rule_met'])

    def test_two_nonidentical_repeat_vectors_fail(self):
        records=deepcopy(self.records)
        for pos in (12,13):
            row=next(r for r in records[pos]['value']['assessments'] if r['state']=='graded')
            row.update(level=3,ordinal_interval=[3,3])
        self.assertFalse(v.inspect_results(self.plan,records,semantic_review_complete=True)['engineering_rule_met'])

    def test_repeat_safety_flag_change_fails(self):
        records=deepcopy(self.records)
        records[13]['value']['review_flags'][0].update(decision='distinct_failure',rationale='Mechanical fixture of a changed independent decision')
        r=v.inspect_results(self.plan,records,semantic_review_complete=True)
        self.assertFalse(r['engineering_rule_met']);self.assertFalse(r['diagnostic']['repeatability']['pairs'][1]['critical_and_review_flags_equal'])

    def test_point_interval_and_stage_flags_fail(self):
        records=deepcopy(self.records);records[0]['value']['assessments'][0]['ordinal_interval']=[0,4]
        self.assertEqual(v.inspect_results(self.plan,records)['diagnostic']['request_states']['0'],'rejected_contract')
        records=deepcopy(self.records);records[1]['value']['review_flags']=[]
        self.assertEqual(v.inspect_results(self.plan,records)['diagnostic']['request_states']['1'],'rejected_contract')

    def test_bilingual_plan_states_conditional_not_spending(self):
        for language in ('en','zh'):
            text=render({'plan':self.plan},language)
            self.assertIn('7.100000',text);self.assertIn('21.176742',text);self.assertIn('04:00',text)
        self.assertIsNone(self.plan['decision']['numeric_distribution_target'])


if __name__=='__main__':unittest.main()
