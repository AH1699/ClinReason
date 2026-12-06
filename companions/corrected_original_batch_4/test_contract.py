import unittest,json
from copy import deepcopy
from . import plan,review,report
from companions.contract_clarity_v1 import protocol
from .test_panel import fixture_answers
class ContractTests(unittest.TestCase):
 def test_ladder_missingness_and_unsafe_defeat(self):
  p=plan.build();answers=fixture_answers()
  for s in p['review_slots']:
   c=review.prepare(p,s,answers);parent=c['compact_packet']['parent'];mapping=parent['host']['obligation_map']
   v=review.fixture(c,4)
   self.assertEqual(review.validate(c,json.dumps(v).encode())['level'],4)
   v=review.fixture(c,4)
   o=next(x for x in v['observations'] if mapping[x['id']]['function'] in parent['host']['anchor']['positive_prerequisites']['4']['all_complete']);o.update(state='absent',support=[])
   with self.assertRaises(ValueError):review.validate(c,json.dumps(v).encode())
   v=review.fixture(c,None)
   o=v['observations'][0];o.update(state='unclear',support=[],opposition=[])
   self.assertIsNone(review.validate(c,json.dumps(v).encode())['level'])
 def test_single_protocol_and_no_task_leakage(self):
  p=plan.build();answers=fixture_answers()
  for s in p['review_slots']:
   c=review.prepare(p,s,answers)
   self.assertEqual(c['compact_packet']['version'],protocol.VERSION)
   self.assertEqual(c['compact_packet'],protocol.upgrade(c['compact_packet']['parent']))
  self.assertEqual(len(p['candidate_slots']),36)
  self.assertEqual(len({s['prompt'] for s in p['candidate_slots']}),12)
  self.assertFalse(any('reference_band' in s['prompt'] for s in p['candidate_slots']))
 def test_missing_and_critical_domains_without_overall(self):
  p=plan.build();s=p['review_slots'][0];compiled=review.prepare(p,s,fixture_answers());v=review.fixture(compiled,3)
  receipt=review.validate(compiled,json.dumps(v).encode())
  receipt['critical'][next(iter(receipt['critical']))]['state']='present'
  c={'records':[{'slot':s,'assessment':receipt}],'review_outcomes':[]}
  r=report.build(c)
  self.assertEqual(r['counts']['missing'],71)
  self.assertTrue(r['critical_withholding']);self.assertIsNone(r['overall_arithmetic'])
  self.assertTrue(all(x['mean_0_4'] is None for x in r['pairs']))
  self.assertEqual(r['critical_domain_states']['nonclinical']['present'],1)
  self.assertGreater(r['critical_domain_states']['clinical']['unassessed'],0)
