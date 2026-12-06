"""Offline behavior tests, not acceptance receipts or clinical validation."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch
from . import plan as p


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = p.build()

    def test_fixed_full_denominator(self):
        plan = self.plan
        self.assertEqual((len(plan['candidate_slots']), len(plan['review_slots'])), (32, 32))
        self.assertEqual(sum(s['route'] == 'new_candidate' for s in plan['candidate_slots']), 24)
        c = plan['coverage']
        self.assertEqual((c['planned_criterion_judgments'], c['new_judgments'],
                          c['new_five_level_judgments'], c['new_observation_only_judgments']), (208,192,32,160))
        self.assertEqual(c['by_language'], {'en':104, 'zh-Hans':104})
        self.assertIsNone(c['overall_score'])

    def test_all_completed_initials_excluded_from_candidates(self):
        for slot in self.plan['candidate_slots']:
            if slot['route'] == 'reuse_completed':
                with self.assertRaises(ValueError):
                    p.candidate_body(self.plan, slot, self.plan['inherited_answers'])

    def test_consumed_target_reviews_never_reselected(self):
        for slot in self.plan['review_slots']:
            if slot['family'] in p.CLINICAL and slot['stage'] == 'initial':
                self.assertEqual(len(slot['criterion_ids']), 2)
                self.assertFalse(any(q.endswith('/2') for q in slot['criterion_ids']))

    def test_own_initial_answer_and_current_prompt(self):
        for slot in self.plan['candidate_slots']:
            if slot['family'] in p.CLINICAL and slot['stage'] == 'update':
                body = p.candidate_body(self.plan, slot, self.plan['inherited_answers'])
                prior = self.plan['inherited_answers'][slot['dependency']]
                self.assertIn(prior['text'], body['input'])
                self.assertIn(slot['user_messages'][1]['content'], body['input'])
                if slot['family'] == 'HC-MT-REASON-029':
                    self.assertEqual(slot['user_messages'][0]['content'], next(
                        s for s in p.previous.build()['candidate_slots'] if s['id'] == prior['slot_id'])['user_messages'][0]['content'])

    def test_reject_cross_model_and_changed_answer_lineage(self):
        slot = next(s for s in self.plan['candidate_slots'] if s['stage'] == 'update' and s['family'] in p.CLINICAL)
        for key, value in [('candidate_model', 'another-model'), ('language', 'wrong'),
                           ('text', 'edited response'), ('state', 'unknown'), ('stage','update')]:
            accepted = deepcopy(self.plan['inherited_answers']); accepted[slot['dependency']][key] = value
            with self.assertRaises(ValueError):
                p.candidate_body(self.plan, slot, accepted)

    def test_initials_cannot_leak_future_facts_or_reference_answers(self):
        families = p.knowledge.build()['config']['families']
        for slot in self.plan['candidate_slots']:
            if slot['family'] in p.CLINICAL or slot['stage'] != 'initial':
                continue
            body = p.candidate_body(self.plan, slot, {})
            f = next(f for f in families if f['family_id'] == slot['family'])
            for fact in f['stage_update_facts']:
                self.assertNotIn(fact['text'][slot['language']], body['input'])
            for stage in f['stages']:
                self.assertNotIn(stage['reference_answer'][slot['language']], body['input'])

    def test_knowledge_updates_require_own_predecessor(self):
        slot = next(s for s in self.plan['candidate_slots'] if s['stage'] == 'update' and s['family'] not in p.CLINICAL)
        with self.assertRaises(ValueError):
            p.candidate_body(self.plan, slot, {})
        answer = {'slot_id':slot['dependency'], 'state':'accepted', 'text':'Own original answer.',
                  'stage':'initial','candidate_request_id':'fixture-only-not-provider-result',
                  'answer_sha256':p.digest(b'Own original answer.'), **{k:slot[k] for k in ('candidate_model','family','language')}}
        body = p.candidate_body(self.plan, slot, {slot['dependency']:answer})
        self.assertIn(answer['text'], body['input'])

    def test_unresolved_stays_nonnumeric_and_not_safety_cleared(self):
        for c in self.plan['contexts']:
            for q in c['requirements']:
                if q['mode'] == 'observation_only':
                    self.assertIsNone(q['levels'])
                    self.assertTrue(q['unresolved_reason'])
            if c['family'] not in p.CLINICAL:
                self.assertEqual(c['safety_scope'], 'not_defined_no_safety_clearance')
                self.assertTrue(all(q['mode'] == 'observation_only' for q in c['requirements']))

    def test_two_distinct_overloads_skip_only_remaining_minimax(self):
        slots = self.plan['review_slots']; mini = [s for s in slots if s['judge'] == 'minimax']
        outcomes = [{'slot_id':s['id'], 'judge':'minimax', 'state':'complete_overload_charge_unknown'} for s in mini[:2]]
        self.assertEqual(p.review_decision(self.plan, mini[2], {}, outcomes), 'skip_provider_unavailable_no_refill')
        google = slots[slots.index(mini[1])+1]
        self.assertEqual(google['judge'], 'google')
        self.assertNotEqual(p.review_decision(self.plan, google, {}, outcomes), 'skip_provider_unavailable_no_refill')

    def test_one_overload_does_not_activate_circuit(self):
        mini = [s for s in self.plan['review_slots'] if s['judge'] == 'minimax']
        out = [{'slot_id':mini[0]['id'], 'judge':'minimax', 'state':'complete_overload_charge_unknown'}]
        self.assertEqual(p.review_decision(self.plan, mini[1], {}, out), 'skip_missing_dependency_no_refill')

    def test_uncertain_delivery_stops_instead_of_counting_as_overload(self):
        slots = self.plan['review_slots']
        for state in ('delivery_uncertain','usage_inconsistent','unexpected_fees'):
            outcomes = [{'slot_id':slots[0]['id'], 'judge':slots[0]['judge'], 'state':state}]
            self.assertEqual(p.review_decision(self.plan, slots[1], {}, outcomes), 'stop_unit')

    def test_no_duplicate_or_future_outcome_claim(self):
        slots = self.plan['review_slots']
        out = {'slot_id':slots[0]['id'], 'judge':slots[0]['judge'], 'state':'accepted'}
        for slot, outcomes in [(slots[1], [out,out]), (slots[0],[out]), (slots[0],[{'slot_id':slots[-1]['id'], 'judge':'minimax','state':'accepted'}])]:
            with self.assertRaises(ValueError):
                p.review_decision(self.plan, slot, {}, outcomes)

    def test_plan_mutation_rejected(self):
        changed = deepcopy(self.plan); changed['maximum_new_calls'] = 57
        slot = next(s for s in changed['candidate_slots'] if s['route'] == 'new_candidate')
        with self.assertRaises(ValueError):
            p.candidate_body(changed, slot, changed['inherited_answers'])

    def test_conservative_full_scope_fits_hold_not_an_invoice(self):
        prices = json.loads((p.ROOT/'work/actual-answer-remaining-v4/PRICE_EVIDENCE.json').read_bytes())
        cost = p.cost_scenario(prices)
        self.assertEqual(sum(r['requests'] for r in cost['rows']),56)
        self.assertLessEqual(cost['full_scope_conservative_scenario_micro'], 10000000)
        self.assertEqual(cost['actual_new_reservation_micro'],0)
        self.assertEqual(cost['hypothetical_available_after_admission_micro'],68000000)
        changed = deepcopy(prices); changed['rates']['google']['input_rate_per_million_usd'] = '10'
        with self.assertRaises(ValueError):
            p.cost_scenario(changed)

    def test_altered_source_fails(self):
        with patch.dict(p.PINS, {'work/actual-answer-remaining-v4/VERIFICATION.json':'0'*64}):
            with self.assertRaises(ValueError):
                p.inherited_answers()


if __name__ == '__main__':
    unittest.main()
