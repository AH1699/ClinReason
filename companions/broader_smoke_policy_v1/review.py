from copy import deepcopy
from . import plan as design
from companions.output_reliability_v1 import protocol as compact
from companions.output_reliability_v1.review import validate,fixture
from companions.category_boundary_v1.bridge import native_shape
wire=design.wire
def prepare(plan,slot,accepted):
 design.require(design.review_decision(plan,slot,accepted,[])=='eligible_pending_native_guards','Saved candidate answer required')
 a=accepted[slot['answer_slots'][0]];lang=slot['language'];m=(design.json.loads((design.ROOT/'work/broader-smoke-v1/MATERIAL.json').read_bytes()) if slot['material_source']=='origin' else design.material());h=wire.strict_json(wire.encoded(m['rubrics'][lang]),wire.LIMIT)
 design.require(a['answer_sha256']==design.digest(a['text'].encode()),'Exact answer hash')
 setting=design.judges.settings()[slot['judge']]
 parent=compact.base.prepare(h['definition'],m['prompts'][lang],a['text'],lang,h['anchor'],h['critical_definitions'],{'judge':slot['judge'],'model':setting['model'],'settings_sha256':design.sha(setting),'purpose':'Unscored owner-authorized account-policy connectivity retest; no benchmark or historical grade'})
 packet=compact.upgrade(parent);body=wire._body({k:packet[k] for k in ('instruction','payload','output_schema')},setting)
 if slot['judge']=='google':body['response_format']['schema']=native_shape(packet['output_schema'])
 return {'slot':deepcopy(slot),'compact_packet':packet,'settings':setting,'body':body,'identity_sha256':design.sha({'binding':packet['binding_sha256'],'body':body}),'host_map':{slot['answer_slots'][0]:{'answer_sha256':a['answer_sha256'],'candidate_request_id':a['candidate_request_id']}}}
def provider_body(compiled):return deepcopy(compiled['body'])
