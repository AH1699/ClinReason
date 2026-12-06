import copy,unittest
from . import plan,review,protocol as p
class Tests(unittest.TestCase):
 def setUp(self):
  d=plan.build();self.c=review.prepare(d,d['review_slots'][4],d['inherited_answers']);self.packet=self.c['compact_packet']
 def conflict(self):
  v=review.fixture(self.c,4);v['level']=None;o=v['observations'][0];ref=o['support'];o.update(state='conflicted',opposition=copy.deepcopy(ref),conflict={'first':copy.deepcopy(ref),'second':copy.deepcopy(ref),'same_scope':'Same people, event and current denominator.','incompatibility':'Answer maintains both30% and40% as the same current baseline.'});return v
 def test_same_passage_two_assertions_resolved_by_host(self):
  r=review.validate(self.c,plan.wire.encoded(self.conflict()));o=r['functions']['baseline']['observations'][0];x=o['conflict_resolved']['first'][0]
  self.assertEqual(x['quote'],self.packet['host']['answer'][x['start']:x['end']]);self.assertFalse(r['semantic_truth_verified']);self.assertIsNone(r['level'])
 def test_no_judge_copied_quote(self):
  v=self.conflict();v['observations'][0]['conflict']['first'][0]['quote']='invented'
  with self.assertRaises(ValueError):review.validate(self.c,plan.wire.encoded(v))
 def test_unknown_and_reference_text_ids_rejected(self):
  for name in ['reference.s0','prompt.s0','a.s999']:
   v=self.conflict();v['observations'][0]['conflict']['first']=[{'id':name}]
   with self.assertRaises(ValueError):review.validate(self.c,plan.wire.encoded(v))
 def test_tampered_answer_or_offsets_rejected(self):
  for target in ['answer','offset']:
   c=copy.deepcopy(self.c)
   if target=='answer':c['compact_packet']['host']['answer']+=' changed'
   else:c['compact_packet']['host']['catalog']['entries'][0]['start']+=1
   with self.assertRaises(ValueError):review.validate(c,plan.wire.encoded(self.conflict()))
 def test_no_witness_for_nonconflict(self):
  v=self.conflict();v['observations'][0]['state']='supported'
  with self.assertRaises(ValueError):review.validate(self.c,plan.wire.encoded(v))
 def test_missing_witness_not_salvaged(self):
  v=self.conflict();v['observations'][0]['conflict']=None
  with self.assertRaises(ValueError):review.validate(self.c,plan.wire.encoded(v))
if __name__=='__main__':unittest.main()
