import unittest
from .prices import google_schedule

def page(inp,out):
 def section(model,a,b):return f'id="{model}"\n tab title="Standard"\n* Input price\n{a}\n---\n* Output price\n{b}\n---\n{{% /tab %}}\n'
 return section('gemini-4-argon',inp,out)+section('gemini-3.6-flash','$0.75 through December; $1.50 later','$3.75 through December; $7.50 later')+section('gemini-3.8-flash','$0.75 through December; $1.50 later','$3.75 through December; $7.50 later')
class PriceTests(unittest.TestCase):
 def test_current_two_value_schedule_keeps_ceiling(self):
  gs,_=google_schedule(page('$2.00 through November 30, 2026. $4.00 starting December 1, 2026.','$10.00 through November 30, 2026. $20.00 starting December 1, 2026.'))
  self.assertEqual(gs['gemini-4-argon'],['4.00','20.00'])
 def test_single_reviewed_ceiling_keeps_same_quote(self):
  gs,_=google_schedule(page('$4.00','$20.00'));self.assertEqual(gs['gemini-4-argon'],['4.00','20.00'])
 def test_every_other_shape_refuses(self):
  for inp,out in [('$2.00','$10.00'),('$4.01','$20.00'),('$4.00','$21.00'),('$3.00 $4.00','$10.00 $20.00'),('$2.00 $4.00 $4.00','$10.00 $20.00'),('$4.00 $2.00','$20.00 $10.00'),('$2.00 $4.00','$20.00'),('','$20.00')]:
   with self.subTest(inp=inp,out=out),self.assertRaises(ValueError):google_schedule(page(inp,out))
if __name__=='__main__':unittest.main()
