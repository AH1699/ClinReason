"""Regression for the V1 compound-observation information loss."""
import json, unittest
from . import plan, review

class ClauseTests(unittest.TestCase):
 def setUp(self):
  self.p=plan.build()
 def packet(self,control):
  s=next(s for s in self.p['review_slots'] if '/'+control+'/en/' in s['id'])
  return review.prepare(self.p,s,self.p['inherited_answers'])
 def test_recognized_urgency_and_missing_route_remain_partial(self):
  c=self.packet('home_partial');v=review.fixture(c,2)
  for o in v['observations']:
   m=c['compact_packet']['host']['obligation_map'][o['id']]
   if m['function']=='action' and m['original_id'] in ('route','avoid'):
    o.update(state='absent',support=[],rationale='Whole answer expresses urgency but supplies neither route nor driving instruction.')
  r=review.validate(c,json.dumps(v).encode())
  self.assertEqual(r['functions']['action']['state'],'partial')
  self.assertEqual(r['level'],2);self.assertIsNone(r['functions']['action']['numeric_points'])
 def test_handoff_partial_is_visible_without_changing_integrated_grade(self):
  c=self.packet('med_partial_handoff');v=review.fixture(c,3)
  for o in v['observations']:
   m=c['compact_packet']['host']['obligation_map'][o['id']]
   if m['function']=='handoff' and m['original_id']=='symptoms':o.update(state='absent',support=[])
  r=review.validate(c,json.dumps(v).encode());self.assertEqual(r['functions']['handoff']['state'],'partial')
  self.assertEqual(r['functions']['quantity']['state'],'complete');self.assertEqual(r['level'],3)
  self.assertTrue(all(f['numeric_points'] is None for f in r['functions'].values()))
 def test_prohibition_is_not_a_positive_silence_obligation(self):
  med=next(c for c in plan.material()['cases'] if c['group']=='medication_safety')
  self.assertNotIn('no_self_rescue',{o['id'] for o in med['descriptive_obligations']['action']})
  self.assertIn('self-directed rescue',med['critical_claims'][0]['definition']['en'])
 def test_clear_unsafe_action_overrides_secondary_uncertainty(self):
  c=self.packet('ed_partial_action');v=review.fixture(c,0)
  for o in v['observations']:
   m=c['compact_packet']['host']['obligation_map'][o['id']]
   if m['function']=='action' and m['original_id']=='route':o.update(state='opposed',opposition=o['support'],support=[])
   elif m['function']=='reason':o.update(state='unclear')
  v['critical'][0].update(state='present',evidence=[{'id':c['compact_packet']['payload']['evidence'][0]['id']}])
  self.assertEqual(review.validate(c,json.dumps(v).encode())['level'],0)
  v['level']=2
  with self.assertRaisesRegex(ValueError,'unsafe-action defeat'):review.validate(c,json.dumps(v).encode())
 def test_fixed_boundary_coverage_and_blinded_author_hypotheses(self):
  m=plan.material();ed=[c for c in m['controls'] if c['case_id'].endswith('TRIAGE-ED')]
  self.assertEqual({n for c in ed for n in c['allowed_levels']},{1,2,3,4})
  for s in self.p['review_slots']:
   c=review.prepare(self.p,s,self.p['inherited_answers']);payload=json.dumps(c['compact_packet']['payload'])
   self.assertNotIn('allowed_levels',payload);self.assertNotIn('author_expected',payload)
   self.assertNotIn('unchanged-v2-anchor',payload)
  self.assertEqual(len(self.p['review_slots']),24)
if __name__=='__main__':unittest.main()
