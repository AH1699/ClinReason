import json,unittest
from copy import deepcopy
from . import native as n,review,analysis
class ReviewTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.b=n.bundles()[0]
 def test_scope_and_blinding(self):
  self.assertEqual(len(self.b['requests']),16)
  self.assertEqual(len({r['offline_contract']['compact_packet']['host']['answer'] for r in self.b['requests']}),8)
  for r in self.b['requests']:
   body=json.dumps(r['body'],ensure_ascii=False)
   for text in ('hypothesis_level','authority_only','concealment_only','incomplete_data_strong_reason','incomplete_task_strong_reason'):self.assertNotIn(text,body)
   self.assertEqual(r['packet']['output_schema'],review.compact.schema())
 def test_canonical_saved_manifest_rebuilds_identical_aliases(self):
  saved=json.loads(json.dumps(self.b,sort_keys=True,ensure_ascii=False))
  n.bridge.verify(saved)
  self.assertEqual(saved,n.bridge.prepare(saved['config'],saved['settings'],saved['prices'],saved['prepared_at']))
 def test_all_outputs_validate_and_remain_unknown_in_fixture(self):
  for r in self.b['requests']:
   v=n.bridge.software_envelope(r);c=n.bridge.capture(self.b,r['id'],200,n.bridge.encoded(v),True)
   self.assertEqual(c['evaluation']['outcome'],'accepted');self.assertIsNone(c['evaluation']['review_receipt']['review']['level'])
 def test_hypothesis_is_not_receipt_validation(self):
  r=self.b['requests'][0];v=review.fixture(r);v['level']=4
  self.assertEqual(review.validate(r['offline_contract'],n.bridge.encoded(v))['review']['level'],4)
 def test_missing_analysis_keeps_all_positions(self):
  a=analysis.analyze({'groups':[],'request_outcomes':{'not_dispatched':16}})
  self.assertEqual(len(a['rows']),16);self.assertEqual(len(a['pairs']),8)
  self.assertTrue(all(r['review_missing'] and not r['reviewed_null'] for r in a['rows']))
  self.assertIsNone(a['official_overall'])
 def test_actual_request_order_and_prices_are_bound(self):
  b=deepcopy(self.b);b['requests'].reverse()
  with self.assertRaises(ValueError):n.bridge.verify(b)
  self.assertLessEqual(sum(r['quote_micro'] for r in self.b['requests']),2000000)
if __name__=='__main__':unittest.main()
