from copy import deepcopy
import json,unittest
from . import plan,review,protocol

class FlatContractTests(unittest.TestCase):
 def setUp(self):
  self.p=plan.build();self.c=review.prepare(self.p,self.p['review_slots'][0],self.p['inherited_answers'])
 def test_all64_exact_sources_no_expected_scores_in_payload(self):
  old=json.loads((plan.ROOT/'work/boundary-acceptance-v1/SAVED_CHECK.json').read_text())
  self.assertEqual(plan.material()['items'][:24],old['items'])
  self.assertEqual(len(self.p['review_slots']),64)
  for slot in self.p['review_slots']:
   c=review.prepare(self.p,slot,self.p['inherited_answers'])
   self.assertNotIn('expected_band',c['compact_packet']['payload'])
   self.assertNotIn('baseline',c['compact_packet']['payload'])
   self.assertEqual(c['compact_packet']['parent']['host']['answer'],self.p['inherited_answers'][slot['answer_slots'][0]]['text'])
 def test_roundtrip_preserves_evidence_level_and_critical(self):
  value=review.fixture(self.c,3)
  self.assertEqual(protocol.flatten(protocol.expand(value)),value)
  receipt=review.validate(self.c,json.dumps(value).encode())
  self.assertEqual(receipt['level'],3);self.assertEqual(receipt['wire_review'],value)
  self.assertTrue(receipt['lossless_wire_expansion'])
 def test_conflict_witness_roundtrip_and_numeric_grade(self):
  value=review.fixture(self.c,2);row=value['observations'][0]
  row['state']='conflicted';row['opposition']=list(row['support'])
  row['conflict_scope']='Same current fictional subject and condition.'
  row['conflict_incompatibility']='The source endorses two incompatible current claims; fixture only.'
  receipt=review.validate(self.c,json.dumps(value).encode())
  self.assertEqual(receipt['level'],2);self.assertIsNotNone(receipt['review']['observations'][0]['conflict'])
  value['level']=4
  with self.assertRaises(ValueError):review.validate(self.c,json.dumps(value).encode())
 def test_rejects_missing_duplicate_extra_invalid_reference_without_repair(self):
  value=review.fixture(self.c,4);wire=json.dumps(value)
  for raw in (wire[:-1],wire[:-1]+',"level":4}',wire.replace('"rationale":','"rationale":"duplicated", "rationale":',1)):
   with self.assertRaises(ValueError):review.validate(self.c,raw.encode())
  for mode in ('missing','extra','unknown','nested_old','nonconflict_witness','boolean_grade'):
   v=deepcopy(value)
   if mode=='missing':v['observations'][0].pop('conflict_scope')
   if mode=='extra':v['extra']=0
   if mode=='unknown':v['observations'][0]['support']=['a.s999999']
   if mode=='nested_old':v['observations'][0]['support']=[{'id':'a.s0'}]
   if mode=='nonconflict_witness':v['observations'][0]['conflict_scope']='invented'
   if mode=='boolean_grade':v['level']=True
   with self.assertRaises(ValueError):review.validate(self.c,json.dumps(v).encode())
 def test_only_exact_enum_edge_whitespace_cleanup(self):
  v=review.fixture(self.c,4);v['observations'][0]['state']=' supported '
  r=review.validate(self.c,json.dumps(v).encode())
  self.assertEqual(len(r['enum_cleanup']['changes']),1)
  v['observations'][0]['state']='support ed'
  with self.assertRaises(ValueError):review.validate(self.c,json.dumps(v).encode())
 def test_original_google_prerequisite_failure_still_rejected(self):
  rows=json.loads((plan.ROOT/'work/boundary-acceptance-v1/INSPECTION_TABLE.json').read_text())['rows']
  original=next(x for x in rows if x['position']==32)
  raw=original['raw_final'];parsed=json.loads(raw)
  self.assertEqual(parsed['level'],3)
  slot=next(x for x in self.p['review_slots'] if x['selection_id']==original['slot']['selection_id'] and x['judge']=='google')
  c=review.prepare(self.p,slot,self.p['inherited_answers'])
  # Test the same states/prerequisite mismatch, not a recovered historical grade.
  for r in parsed['observations']:
   if r['conflict']:
    r['conflict']['first']=deepcopy(r['support']);r['conflict']['second']=deepcopy(r['opposition'])
  flat=protocol.flatten(parsed)
  with self.assertRaisesRegex(ValueError,'Grade-anchor'):review.validate(c,json.dumps(flat).encode())
 def test_no_old_serialization_instructions_or_nested_reference_schema(self):
  p=self.c['compact_packet'];s=p['output_schema']['properties']['observations']['items']['properties']
  self.assertEqual(s['support']['items']['type'],'string')
  self.assertNotIn('conflict',s);self.assertNotIn('For every observation include conflict:null',p['instruction'])
  self.assertIn('only where the anchor declares it',p['instruction'])

if __name__=='__main__':unittest.main()
