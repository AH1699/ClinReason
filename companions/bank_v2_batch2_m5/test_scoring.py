import unittest
from . import scoring,policy
from companions.bank_v2_m5.test_policy import plan

def accepted(n):return {'state':'accepted','level':n}
def lost():return {'state':'lost','level':None}
def record(i,outcome='accepted',provider='minimax',replacement=False,level=4,kind='judge'):
 return {'slot_id':str(i),'kind':kind,'provider':provider,'replacement':replacement,'outcome':outcome,'cost_micro':1,'transport_error':False,'accepted_level':level,'completed_order':i*2+int(replacement)+1}
class ScoringTests(unittest.TestCase):
 def test_all_numeric_pairs_and_half_level_thresholds(self):
  for a in range(5):
   for b in range(5):
    r=scoring.combine(accepted(a),accepted(b));self.assertEqual(r['score'],(a+b)/2);self.assertEqual(r['at_least_3'],a+b>=6);self.assertEqual(r['at_4'],a+b==8)
  self.assertEqual(scoring.combine(accepted(0),accepted(4))['score'],2)
 def test_one_neither_null_and_pending(self):
  self.assertEqual(scoring.combine(accepted(3),lost())['mode'],'google_only')
  self.assertEqual(scoring.combine(accepted(None),accepted(2))['mode'],'minimax_only')
  self.assertEqual(scoring.combine(accepted(None),lost())['mode'],'missing')
  self.assertEqual(scoring.combine(lost(),lost())['mode'],'missing')
  self.assertEqual(scoring.combine(accepted(4),{'state':'replacement_pending'})['mode'],'pending')
  for x in ('4',True,5,-1):
   with self.assertRaises(ValueError):scoring.combine(accepted(x),lost())
 def test_fixed_denominators_and_fourth_answer_loss(self):
  p=plan();states={s['id']:{'state':'pending','level':None} for s in p['slots']}
  for i in range(4):
   states[f'f{i}-m0-en-google']=accepted(4);states[f'f{i}-m0-en-minimax']=lost()
  self.assertFalse(policy.coverage(p['slots'],states)['m0|en']['pause_required'])
  r=scoring.report(p['slots'],states)['model_language_lanes']['m0|en'];self.assertEqual(r['planned'],36);self.assertEqual(r['counts_by_mode']['google_only'],4);self.assertEqual(r['combined']['n'],4);self.assertEqual(r['complete_pair_agreement']['n'],0)
  for i in range(3):states[f'f{i}-m0-en-google']=lost()
  self.assertFalse(policy.coverage(p['slots'],states)['m0|en']['pause_required'])
  states['f3-m0-en-google']=accepted(None)
  self.assertTrue(policy.coverage(p['slots'],states)['m0|en']['pause_required'])
 def test_E7_is_latched_pause_pending_first_excluded(self):
  rows=[record(i,'format_reject') for i in range(5)]
  self.assertFalse(policy.judge_pauses(rows)['minimax']['pause_required'])
  rows=[]
  for i in range(5):rows.extend([record(i,'format_reject'),record(i,'format_reject',replacement=True)])
  self.assertFalse(policy.stop_reasons(rows,10000));r=policy.judge_pauses(rows)['minimax'];self.assertTrue(r['pause_required']);self.assertEqual(r['residual_failures'],5)
  rows.extend(record(i) for i in range(5,60))
  r=policy.judge_pauses(rows)['minimax'];self.assertTrue(r['pause_required']);self.assertEqual(r['residual_failures'],0)
  self.assertFalse(policy.judge_pauses(rows,{'minimax':r['last_trigger_order']})['minimax']['pause_required'])
 def test_all_cause_judge_pause_cannot_silently_disable_judge(self):
  rows=[record(i,level=None) for i in range(5)];r=policy.judge_pauses(rows)['minimax'];self.assertTrue(r['pause_required']);self.assertEqual(r['residual_failures'],0)
  self.assertFalse(policy.judge_pauses(rows)['google']['pause_required'])
  ack={'minimax':r['last_trigger_order']};rows.append(record(5));self.assertFalse(policy.judge_pauses(rows,ack)['minimax']['pause_required'])
  rows.append(record(6,'provider_content_block'));self.assertTrue(policy.judge_pauses(rows,ack)['minimax']['pause_required'])
 def test_transport_batch_scope_unknown_and_forecast(self):
  rows=[record(i,'transport_unknown','google',kind='candidate') for i in range(3)]
  self.assertIn('three_new_transport_unknowns:google',policy.stop_reasons(rows,100))
  self.assertEqual(policy.counters(rows)['google']['lifetime_transport_unknowns'],4)
  self.assertEqual(policy.counters([])['google']['batch_transport_unknowns'],0)
  self.assertIn('UNKNOWN_delivery_or_accounting',policy.stop_reasons([record(0,'unknown')],100))
  r=record(0);r['cost_micro']=150;self.assertFalse(policy.stop_reasons([r],100));r['cost_micro']=151
  self.assertIn('estimated_spend_above_1_5_forecast',policy.stop_reasons([r],100))
if __name__=='__main__':unittest.main()
