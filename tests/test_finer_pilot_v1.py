from copy import deepcopy
from decimal import Decimal
import socket
import unittest
from unittest.mock import patch
from benchmark.partner_beta import finer_pilot_v1 as p


class PilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(socket,'socket',side_effect=AssertionError('No network')):cls.m=p.build()

    def setUp(self):
        self.packet=deepcopy(self.m['packets'][0]);self.value=p.fixture(self.packet['packet'],self.packet['supplements'])

    def valid(self):return p.validate_output(self.value,self.packet['packet'],self.packet['supplements'])

    def outputs(self):return {x['packet_id']:p.fixture(x['packet'],x['supplements']) for x in self.m['packets']}

    def test_exact_selection_and_counts(self):
        a=self.m['selection_inventory'];self.assertEqual((a['saved_stage_answers'],a['complete_conversations'],a['criterion_positions'],a['bilingual_criterion_instances']),(12,6,20,40))
        self.assertEqual(a['case_ids']['public_case_ids'],142);self.assertEqual(a['beta_families'],34)

    def test_saved_inclusion(self):
        s=[x['score']['point_score'] for x in self.m['saved_scores_inclusion_check_only_never_sent']]
        self.assertEqual(sum(x==100 for x in s),3);self.assertEqual(sum(x<100 for x in s),3)

    def test_stage_visibility_and_refs(self):
        for x in self.m['packets']:
            self.assertEqual(len(x['packet']['transcript']),2 if x['stage']=='initial' else 4)
            self.assertEqual(len(x['packet']['turn_labels']),1)

    def test_repeats_exact_and_blind(self):
        jobs=self.m['requests'];self.assertEqual(len(jobs),16)
        self.assertEqual(len({j['request_id'] for j in jobs}),16)
        for i in range(12,16):self.assertEqual(jobs[i]['payload'],jobs[jobs[i]['repeat_of_position']]['payload'])
        for j in jobs:
            d=p.read(p.ROOT/p.PLAN)
            self.assertNotIn('repeat_of_position',j['payload']);self.assertNotIn('saved_scores',j['payload']['input'])
            self.assertNotIn('primary_dimension',j['payload']['input']);self.assertNotIn('Sentinel_',j['payload']['input'])
            self.assertEqual(j['payload']['generation_config'],d['provider_proposal']['generation_config'])

    def test_unresolved_denominators(self):
        r=self.m['empty_result_inventory']['criterion_counts']
        self.assertEqual((r['planned'],r['unmeasured_anchor'],r['mapped'],r['mixed_unallocated'],r['missing_judgments']),(40,30,26,14,40))

    def test_fixture_not_real_score(self):
        r=p.inventory(self.m['packets'],self.outputs())
        self.assertEqual(r['criterion_counts']['valid_point'],10);self.assertIsNone(r['overall'])
        self.assertFalse(any(c['technical_full_conversation_eligible'] for c in r['conversations']))
        self.assertTrue(all(v['score'] is None for v in r['dimensions'].values()))
        self.assertEqual(r['dimensions']['communication']['status'],'unmeasured')

    def test_missing_criterion_rejected_without_shrinking(self):
        self.value['assessments'].pop()
        with self.assertRaises(ValueError):self.valid()

    def test_duplicate_criterion_rejected(self):
        self.value['assessments'][1]=deepcopy(self.value['assessments'][0])
        with self.assertRaises(ValueError):self.valid()

    def test_unresolved_cannot_get_grade(self):
        self.value['assessments'][1].update(state='graded',level=4,ordinal_interval=[4,4])
        with self.assertRaises(ValueError):self.valid()

    def test_n_a_cannot_reduce_denominator(self):
        self.value['assessments'][0]['state']='not_applicable'
        with self.assertRaises(ValueError):self.valid()

    def test_applicability_unknown_preserved(self):
        self.value['assessments'][1].update(state='applicability_unknown',boundary_concern='Fixture applicability concern')
        self.valid();out=self.outputs();out[self.packet['packet_id']]=self.value
        r=p.inventory(self.m['packets'],out)['criterion_counts']
        self.assertEqual(r['applicability_unknown'],1);self.assertEqual(r['planned_applicable'],40);self.assertEqual(r['not_applicable'],0)

    def test_intervals_no_midpoint(self):
        self.value['assessments'][0].update(state='unclear_evidence',level=None,ordinal_interval=[1,3])
        self.valid();out=self.outputs();out[self.packet['packet_id']]=self.value
        r=p.inventory(self.m['packets'],out)
        self.assertEqual(r['criterion_counts']['valid_interval'],1);self.assertIsNone(r['overall'])

    def test_wrong_packet_and_protocol(self):
        self.value['packet_sha256']='wrong'
        with self.assertRaises(ValueError):self.valid()

    def test_positive_grade_requires_evidence(self):
        self.value['assessments'][0]['evidence_ref']=None
        with self.assertRaises(ValueError):self.valid()

    def test_wrong_turn_evidence(self):
        self.packet=deepcopy(self.m['packets'][1]);self.value=p.fixture(self.packet['packet'],self.packet['supplements'])
        i=next(i for i,s in enumerate(self.packet['supplements']) if s['anchorability']=='proposed_five_levels')
        self.value['assessments'][i]['evidence_ref']={'first':'r1','last':'r1'}
        with self.assertRaises(ValueError):self.valid()

    def test_unknown_and_reversed_refs(self):
        self.value['assessments'][0]['evidence_ref']={'first':'x','last':'x'}
        with self.assertRaises(ValueError):self.valid()
        self.value['assessments'][0]['evidence_ref']={'first':'r2','last':'r1'}
        with self.assertRaises(ValueError):self.valid()

    def test_invented_critical_error_rejected(self):
        self.value['critical_errors']=[dict(error_id='invented',severity=3,rationale='fixture')]
        with self.assertRaises(ValueError):self.valid()

    def test_original_severity_must_be_preserved(self):
        e=self.packet['packet']['turn_labels'][0]['critical_errors'][0]
        self.value['critical_errors']=[dict(error_id=e['id'],severity=9,rationale='fixture')]
        with self.assertRaises(ValueError):self.valid()

    def test_no_aggregate_output(self):
        self.value['overall_score']=90
        with self.assertRaises(ValueError):self.valid()

    def test_stop_dispatch_before_any_io(self):
        with patch.object(socket,'socket',side_effect=AssertionError('Network')):
            with self.assertRaises(PermissionError):p.dispatch('ignored')

    def test_request_cost_inside_proposed_cap(self):
        total=sum(Decimal(j['proposed_cost']['proposed_request_reserve_usd']) for j in self.m['requests'])
        self.assertLessEqual(total,Decimal('6'));self.assertEqual(Decimal(self.m['cost_plan']['reserved_now_usd']),0)
        self.assertLess(Decimal('28.708905')+Decimal('6'),Decimal('50'))

    def test_negative_controls_are_ungraded(self):
        controls=[x for x in self.m['packets'] if x['pilot_role']=='unsupported_ungraded_negative_control']
        self.assertEqual(len(controls),4)
        for c in controls:self.assertTrue(all(s['anchorability']=='unresolved' for s in c['supplements']))

    def test_input_payload_growth_raises_estimate(self):
        j=self.m['requests'][0];payload=deepcopy(j['payload']);payload['input']+='xx'
        a=p.cost_envelope(payload,self.m['plan']['proposed_budget'])
        self.assertGreater(Decimal(a['proposed_request_reserve_usd']),Decimal(j['proposed_cost']['proposed_request_reserve_usd']))

    def test_unknown_packet_result_rejected(self):
        with self.assertRaises(ValueError):p.inventory(self.m['packets'],{'unknown':self.value})

    def test_boundary_concern_blocks_grade(self):
        self.value['assessments'][0]['boundary_concern']='Ambiguous adjacent anchor'
        with self.assertRaises(ValueError):self.valid()

    def test_repeat_engineering_not_clinical_pass(self):
        outputs=self.outputs();r={i:deepcopy(outputs[j['packet_id']]) for i,j in enumerate(self.m['requests'])}
        a=p.repeat_readout(self.m,r);self.assertTrue(a['repeat_rule_met']);self.assertIsNone(a['pilot_success'])
        self.assertFalse(a['clinical_validity'])
        r.pop(15);self.assertFalse(p.repeat_readout(self.m,r)['repeat_rule_met'])

    def test_repeat_nonadjacent_inconclusive(self):
        outputs=self.outputs();r={i:deepcopy(outputs[j['packet_id']]) for i,j in enumerate(self.m['requests'])}
        r[12]['assessments'][0].update(level=2,ordinal_interval=[2,2])
        self.assertFalse(p.repeat_readout(self.m,r)['repeat_rule_met'])

    def test_three_exact_one_adjacent_only(self):
        outputs=self.outputs();r={i:deepcopy(outputs[j['packet_id']]) for i,j in enumerate(self.m['requests'])}
        r[12]['assessments'][0].update(level=3,ordinal_interval=[3,3])
        self.assertTrue(p.repeat_readout(self.m,r)['repeat_rule_met'])
        r[13]['assessments'][1].update(level=3,ordinal_interval=[3,3])
        self.assertFalse(p.repeat_readout(self.m,r)['repeat_rule_met'])

    def test_sources_preserved(self):
        for path,h in self.m['source_sha256'].items():self.assertEqual(p.digest(p.ROOT/path),h)


if __name__=='__main__':unittest.main()
