from copy import deepcopy
import hashlib
import unittest
from benchmark.partner_beta import unified_natural_plan_v1 as p


class UnifiedNaturalPlanTests(unittest.TestCase):
    def test_full_finite_dependency_traversal_without_saved_answers(self):
        plan=p.build();accepted={};bodies=[]
        for slot in plan['candidate_slots']:
            body=p.candidate_body(slot,accepted.get(slot['dependency']));bodies.append(body)
            self.assertNotIn('criterion_anchors',body['input'])
            text='Authored dependency fixture only for '+slot['id']
            accepted[slot['id']]={'slot_id':slot['id'],'state':'accepted','candidate_model':slot['candidate_model'],
                'family':slot['family'],'language':slot['language'],'text':text,'answer_sha256':hashlib.sha256(text.encode()).hexdigest()}
        self.assertEqual(len(bodies),16)
        self.assertEqual(len(plan['review_slots']),24)
        self.assertEqual((plan['planned_criterion_observations'],plan['reviewable_criterion_observations'],plan['unreviewable_criterion_observations']),(112,32,80))
        self.assertFalse(plan['live_admission_ready'])
    def test_update_refuses_missing_cross_model_uncertain_and_altered_predecessors(self):
        slot=next(s for s in p.build()['candidate_slots'] if s['stage']=='update')
        base={'slot_id':slot['dependency'],'state':'accepted','candidate_model':slot['candidate_model'],
              'family':slot['family'],'language':slot['language'],'text':'some answer','answer_sha256':hashlib.sha256(b'some answer').hexdigest()}
        for field,value in [('candidate_model','other'),('state','unknown'),('text','changed'),('language','other'),('slot_id','wrong')]:
            prior=deepcopy(base);prior[field]=value
            with self.assertRaises(ValueError):p.candidate_body(slot,prior)
        with self.assertRaises(ValueError):p.candidate_body(slot)
    def test_initial_has_exact_source_user_only_and_no_reference_labels(self):
        for slot in p.build()['candidate_slots']:
            if slot['stage']!='initial':continue
            b=p.candidate_body(slot)
            self.assertEqual(b['input'],'Conversation so far (reply only to the final user turn):\n\n<user turn="1">\n'+slot['user_messages'][0]['content']+'\n</user>')
            self.assertEqual(b['model'],slot['candidate_model'])
            with self.assertRaises(ValueError):p.candidate_body(slot,{'text':'old answer'})
    def test_cost_scenario_is_finite_and_not_a_reservation(self):
        c=p.cost_scenario()
        self.assertEqual(sum(r['calls'] for r in c['rows']),40)
        self.assertLess(c['conservative_total_micro'],5000000)
        self.assertEqual(c['actual_reservation_micro'],0)
