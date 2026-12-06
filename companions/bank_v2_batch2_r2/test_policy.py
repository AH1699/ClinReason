import unittest
from . import policy,scoring
from companions.bank_v2_batch2_m5.test_scoring import record,accepted,lost
from companions.bank_v2_m5.test_policy import plan
class PolicyTests(unittest.TestCase):
 def test_both_judges_pause_on_seventh_residual_and_latch(self):
  for provider in ('google','minimax'):
   rows=[]
   for i in range(7):
    rows += [record(i,'format_reject',provider),record(i,'format_reject',provider,True)]
    self.assertEqual(policy.judge_pauses(rows)[provider]['pause_required'],i==6)
   self.assertFalse(policy.stop_reasons(rows,10000))
   rows += [record(i,provider=provider) for i in range(7,61)]
   r=policy.judge_pauses(rows)[provider];self.assertTrue(r['pause_required']);self.assertEqual(r['residual_failures'],0)
   self.assertFalse(policy.judge_pauses(rows,{provider:r['last_trigger_order']})[provider]['pause_required'])
 def test_all_cause_seven_acknowledgement_does_not_reset(self):
  rows=[record(i,level=None) for i in range(6)];self.assertFalse(policy.judge_pauses(rows)['minimax']['pause_required'])
  rows.append(record(6,'provider_content_block'));r=policy.judge_pauses(rows)['minimax'];self.assertTrue(r['pause_required']);ack={'minimax':r['last_trigger_order']}
  rows.append(record(7));self.assertFalse(policy.judge_pauses(rows,ack)['minimax']['pause_required']);rows.append(record(8,level=None));self.assertTrue(policy.judge_pauses(rows,ack)['minimax']['pause_required'])
 def test_any_judge_zero_visible_without_changing_score_or_denominator(self):
  p=plan();states={s['id']:{'state':'pending','level':None} for s in p['slots']}
  for i,a,b in ((0,0,4),(1,0,0),(2,None,0),(3,4,4)):
   states[f'f{i}-m0-en-google']=accepted(a);states[f'f{i}-m0-en-minimax']=accepted(b)
  r=scoring.report(p['slots'],states)['model_language_lanes']['m0|en'];self.assertEqual(r['answers_either_judge_level_0'],3);self.assertEqual(r['planned'],36)
  self.assertEqual(scoring.combine(accepted(0),accepted(4))['score'],2)
 def test_answer_fourth_loss_and_hard_stops_unchanged(self):
  p=plan();states={s['id']:{'state':'pending','level':None} for s in p['slots']}
  for i in range(4):
   states[f'f{i}-m0-en-google']=lost();states[f'f{i}-m0-en-minimax']=lost();self.assertEqual(policy.coverage(p['slots'],states)['m0|en']['pause_required'],i==3)
  rs=[record(i,'transport_unknown','google',kind='candidate') for i in range(3)]
  self.assertIn('three_new_transport_unknowns:google',policy.stop_reasons(rs,100));self.assertIn('UNKNOWN_delivery_or_accounting',policy.stop_reasons([record(0,'unknown')],100))
if __name__=='__main__':unittest.main()
