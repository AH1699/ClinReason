import unittest
from .test_panel import PanelTests
from . import native as n
class OverloadPath(PanelTests):
 def test_recognized_overload_retains_quote_above_old_cap(self):
  target=next(t['slot_id'] for t in self.m['templates'] if t['kind']=='judge' and t['provider']=='minimax')
  def send(r):
   if r['slot_id']!=target:return self.fake(r)
   self.sent.append(r['id']);self.quote=r['quote_micro']
   return 529,n.bridge.encoded({'type':'error','error':{'type':'overloaded_error','message':'Temporary overload','http_code':'529'},'request_id':'fixture-only'}),True
  c=self.run_unit(send)
  self.assertEqual(c['request_outcomes']['unknown'],1)
  self.assertEqual(len(self.sent),len(set(self.sent)))
  self.assertEqual(c['fresh_retained_micro'],133800000)
  e=next(x for x in c['retained_exposure']['units'] if x['unit']==n.UNIT)
  self.assertEqual(e['unresolved_reserve_inside_hold_micro'],self.quote)
  self.assertEqual(e['retained_micro'],17600000)
def load_tests(loader,tests,pattern):return unittest.TestSuite([OverloadPath('test_recognized_overload_retains_quote_above_old_cap')])
