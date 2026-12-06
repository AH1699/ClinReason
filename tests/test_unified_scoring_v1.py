from copy import deepcopy
import unittest
from benchmark.partner_beta import unified_scoring_v1 as s


class UnifiedScoringTests(unittest.TestCase):
    def test_owner_adopted_same_record_result_is_explicitly_a_software_fixture(self):
        v=s.example();r=v['result']
        self.assertTrue(r['policy_adopted']);self.assertTrue(r['reconciles_exactly'])
        self.assertFalse(r['measured_model_performance']);self.assertFalse(r['historical_conversion'])
        self.assertEqual(r['raw_overall']['score'],75);self.assertEqual(len(r['six_groups']),6)
        self.assertEqual(r['policy']['adoption']['owner_response'],'Adopt this prospective package')

    def test_missing_rejected_uncertain_and_safety_are_separate(self):
        v=s.example()
        for state in ('rejected','unknown','not_dispatched','skipped'):
            js=deepcopy(v['judgments']);js[0].update(state=state,level=None)
            r=s.score(v['plan'],js,v['sources']);self.assertIsNone(r['raw_overall']['score'])
            self.assertEqual(sum(x['unscored_judgments'] for x in r['audit']['slices']),1)
        for state in ('present','unclear'):
            js=deepcopy(v['judgments']);js[0].update(critical_errors={'fixture-critical-error':state},safety_state='present' if state=='present' else 'unresolved')
            r=s.score(v['plan'],js,v['sources']);self.assertEqual(r['raw_overall']['score'],75);self.assertIsNone(r['eligible_overall'])

    def test_plan_anchor_answer_and_evidence_tampering_fail(self):
        original=s.example()
        for change in (lambda v:v['plan'].update(candidate_id='changed'),
                       lambda v:v['judgments'][0].update(anchor_sha256='a'*64),
                       lambda v:v['judgments'][0].update(judge_model='different'),
                       lambda v:v['judgments'][0].update(evidence=[{'start':0,'end':4,'quote':'fake'}]),
                       lambda v:v['judgments'][0].update(safety_state='present'),
                       lambda v:v['judgments'][0].update(protocol_version='legacy-alpha')):
            v=deepcopy(original);change(v)
            with self.assertRaises(ValueError):s.score(v['plan'],v['judgments'],v['sources'])

    def test_coarse_anchor_cannot_be_silently_promoted_by_rehashing(self):
        v=s.example();r=v['plan']['criteria'][0];old=r['anchor_sha256'];a=deepcopy(v['sources']['anchors'][old]);a['boundary_mode']='coarse_only'
        r['anchor_sha256']=s.sha(a);v['sources']['anchors'][r['anchor_sha256']]=a;v['plan']=s.bind_plan(v['plan'])
        with self.assertRaises(ValueError):s.score(v['plan'],v['judgments'],v['sources'])

    def test_one_vector_can_supply_two_criteria_without_counting_as_two_calls(self):
        v=s.example();r=deepcopy(v['plan']['criteria'][0]);r['criterion_id']='requirement-2'
        anchor=deepcopy(v['sources']['anchors'][r['anchor_sha256']]);anchor['criterion_id']=r['criterion_id'];r['anchor_sha256']=s.sha(anchor)
        v['sources']['anchors'][r['anchor_sha256']]=anchor;v['plan']['criteria'].append(r)
        for old in v['judgments'][:2]:
            j=deepcopy(old);j.update(r);j['judgment_id']+='-second-criterion';v['judgments'].append(j)
        v['plan']=s.bind_plan(v['plan'])
        for j in v['judgments']:j['plan_sha256']=v['plan']['plan_sha256']
        result=s.score(v['plan'],v['judgments'],v['sources'])
        self.assertEqual(result['distinct_review_requests'],24);self.assertEqual(result['raw_overall']['score'],75)
        self.assertEqual(sum(x['planned_judgments'] for x in result['audit']['slices']),26)
