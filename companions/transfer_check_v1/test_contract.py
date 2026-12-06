import json,unittest
from pathlib import Path
from fractions import Fraction
from . import plan,review
class TransferContract(unittest.TestCase):
 def test_exact_saved_tasks_answers_and_allowlisted_anchor_changes(self):
  old=json.loads((plan.ROOT/'work/judge-revision-check-v1/SAVED_CHECK.json').read_text())['items'];new=plan.material()['items'];self.assertEqual(len(new),24)
  for a,b in zip(old,new):
   self.assertEqual(a['answer'],b['answer']);x=json.loads(json.dumps(a['parent_host']));y=json.loads(json.dumps(b['parent_host']))
   for h in [x,y]:
    for k in ['verified_constraints','completed_action_defeat']:h['anchor'].pop(k,None)
   self.assertEqual(x,y)
 def test_all48_payloads_do_not_leak_expected_or_baseline(self):
  p=plan.build()
  for s in p['review_slots']:
   r=review.prepare(p,s,p['inherited_answers']);v=r['compact_packet'];self.assertNotIn('baseline',v['parent']['payload']);self.assertNotIn('expected_band',v['parent']['payload']);self.assertNotIn('machine_forbidden_literals',v['parent']['host']['anchor'])
 def test_derived_bound_matches_exact_supplied_formula(self):
  vals=[Fraction(80,90+x) for x in range(801)];self.assertEqual(min(vals),Fraction(8,89));self.assertEqual(max(vals),Fraction(8,9))
