import json,unittest
from copy import deepcopy
from pathlib import Path
from . import protocol as new
from companions.semantic_check_v1 import protocol as old
from companions.contract_clarity_v1 import protocol as clarity
class RevisionTests(unittest.TestCase):
 def packet(self):
  d=json.loads(Path('work/knowledge-panel-v1/INSPECTION_TABLE.json').read_text());x=next(r for r in d['rows'] if r['position']==61)
  req=json.loads(Path('work/knowledge-panel-v1/run/request-61.json').read_text());parent=deepcopy(req['compiled_review']['compact_packet']['parent'])
  h=parent['host'];p=new.base.prepare(h['definition'],h['context'],h['answer'],h['language'],h['anchor'],h['critical_definitions'],h['scope'])
  return new.upgrade(p),x['review']['review'],parent
 def test_numeric_contradiction_preserves_partial_credit(self):
  p,v,prior=self.packet();v['level']=2
  result=new.inspect(p,json.dumps(v).encode(),expected_binding=p['binding_sha256']);self.assertEqual(result['level'],2)
  with self.assertRaises(ValueError):old.inspect(prior,json.dumps(v).encode(),expected_binding=prior['binding_sha256'])
  v['level']=None
  with self.assertRaises(ValueError):new.inspect(p,json.dumps(v).encode(),expected_binding=p['binding_sha256'])
 def test_no_invented_full_credit_and_no_json_salvage(self):
  p,v,_=self.packet();v['level']=4
  with self.assertRaises(ValueError):new.inspect(p,json.dumps(v).encode(),expected_binding=p['binding_sha256'])
  with self.assertRaises(ValueError):new.inspect(p,b'{broken',expected_binding=p['binding_sha256'])
 def test_clear_unassessable_still_null(self):
  p,v,_=self.packet();o=next(o for o in v['observations'] if o['state']=='conflicted');o.update(state='unclear',support=[],opposition=[],conflict=None);v['level']=None
  self.assertIsNone(new.inspect(p,json.dumps(v).encode(),expected_binding=p['binding_sha256'])['level'])
