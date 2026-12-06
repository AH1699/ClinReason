import json,unittest
from .cleanup import clean,inspect
from pathlib import Path
class CleanupTests(unittest.TestCase):
 def test_enum_only(self):
  raw=b'{"state":" absent", "rationale":" absent", "level":" 4", "extra":" absent"}'
  s={'properties':{'state':{'enum':['absent','present']},'level':{'enum':[0,1,2,3,4,None]}}}
  out,a=clean(raw,s);x=json.loads(out)
  self.assertEqual(x,{'state':'absent','rationale':' absent','level':' 4','extra':' absent'})
  self.assertEqual(len(a['changes']),1)
 def test_no_guessing(self):
  for x in ['Absent','ab sent','absent.','unknown','']:
   raw=json.dumps({'state':x}).encode();self.assertEqual(clean(raw,{'properties':{'state':{'enum':['absent']}}})[0],raw)
 def test_reject_json(self):
  for raw in (b'{"state":"absent","state":"present"}',b'{"state":" absent",}',b'```json\n{}\n```'):
   with self.assertRaises(ValueError):clean(raw,{})
 def test_nested_and_idempotent(self):
  s={'properties':{'rows':{'items':{'properties':{'state':{'enum':['absent']},'id':{'enum':['a.s0']}}}}}}
  out,a=clean(json.dumps({'rows':[{'state':' absent\t','id':' a.s0 '}]}).encode(),s)
  self.assertEqual(len(a['changes']),2);self.assertEqual(clean(out,s),(out,{**a,'raw_sha256':a['cleaned_sha256'],'changes':[]}))
 def test_existing_strict_validator(self):
  root=Path(__file__).resolve().parents[2]
  request=json.loads((root/'work/broader-next-batch-3/run/request-36.json').read_bytes())
  p=request['compiled_review']['compact_packet']
  table=json.loads((root/'work/broader-next-batch-3/INSPECTION_TABLE.json').read_bytes())
  review=table['rows'][0]['assessment']['review']
  raw=json.dumps(review).encode(); baseline=inspect(p,raw,expected_binding=p['binding_sha256'])
  review['observations'][0]['state']=' supported '
  result=inspect(p,json.dumps(review).encode(),expected_binding=p['binding_sha256'])
  self.assertEqual(result['receipt']['review'],baseline['receipt']['review'])
  review['level']=4
  with self.assertRaises(ValueError):inspect(p,json.dumps(review).encode(),expected_binding=p['binding_sha256'])
if __name__=='__main__':unittest.main()
