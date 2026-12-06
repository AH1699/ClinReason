from copy import deepcopy
import json
from . import plan as design
from companions.semantic_check_v1 import protocol as base
from companions.contract_clarity_v1 import protocol as compact
from companions.compact_review_v1 import demo
from companions.category_boundary_v1 import bridge as saved
wire=design.wire;require=design.require

def anchor(case,lang):
 return {'criterion_id':case['criterion']['id'],'version':design.VERSION+'-prospective-clause-anchor','boundary_mode':'five_levels','positive_prerequisites':deepcopy(case['positive_prerequisites']),'critical_defeat_functions':{e['id']:e['defeat_function'] for e in case['critical_claims']},'defeat_function':case.get('defeat_function','action'),'levels':{k:v[lang] for k,v in case['criterion']['levels'].items()},'original_components':{k:v['definition'][lang] for k,v in case['components'].items()},'scope_prohibitions':[x['definition'][lang] for x in case.get('scope_prohibitions',[])],'scope_prohibition_policy':'These are scope boundaries, not positive ALL obligations. Silence is not failure and no new critical penalty is inferred.','scope':case['criterion']['scope'][lang],'source_claims':deepcopy(case['source_claims']),'observation_policy':'Descriptive split only. Original function definitions and integrated anchors control. Meaningful implicit coverage counts; atoms carry no points. Current unresolved contradictions remain null.'}

def prepare(plan,slot,accepted):
 require(design.review_decision(plan,slot,accepted,[])=='eligible_pending_native_guards','One complete candidate required')
 case=next(c for c in design.material()['cases'] if c['id']==slot['family']);lang=slot['language'];a=accepted[slot['answer_slots'][0]];setting=design.judges.settings()[slot['judge']]
 definition={'version':base.prior.VERSION,'composition':{k:'ALL' for k in sorted(case['descriptive_obligations'])},'components':{k:[{'id':o['id'],'definition':o['definition'][lang],'target_polarity':'required_function'} for o in case['descriptive_obligations'][k]] for k in sorted(case['descriptive_obligations'])}}
 errors={e['id']:e['definition'][lang] for e in sorted(case['critical_claims'],key=lambda x:x['id'])}
 parent=base.prepare(definition,case['prompt'][lang],a['text'],lang,anchor(case,lang),errors,{'judge':slot['judge'],'model':setting['model'],'settings_sha256':base.sha(setting),'purpose':'independent prospective single-answer evaluation using original-span selection; no historical regrading'})
 # Canonical JSON key order before schema construction preserves enum order across saved replay.
 parent=json.loads(wire.encoded(parent))
 cp=compact.upgrade(parent)
 p={'instruction':cp['instruction'],'payload':cp['payload'],'output_schema':cp['output_schema'],'review_token':parent['token']}
 body=wire._body(p,setting)
 if slot['judge']=='google':body['response_format']['schema']=saved.native_shape(cp['output_schema'])
 return {'slot':deepcopy(slot),'compact_packet':cp,'settings':setting,'body':body,'identity_sha256':base.sha({'binding':cp['binding_sha256'],'body':body}),'host_map':{slot['answer_slots'][0]:{'answer_sha256':a['answer_sha256'],'candidate_request_id':a['candidate_request_id']}}}

def validate(compiled,text):
 from companions.enum_trim_v1.cleanup import clean
 p=compiled['compact_packet'];cleaned,audit=clean(text,p['output_schema'])
 return {**compact.inspect(p,cleaned,expected_binding=p['binding_sha256']),'enum_cleanup':audit,'cleaned_reply_utf8':cleaned.decode()}
def provider_body(compiled):return deepcopy(compiled['body'])
def fixture(compiled,level=None):
 cp=compiled['compact_packet']['parent'];e=cp['payload']['evidence'][0]['id']
 return {'whole_answer_reviewed':True,'observations':[{'id':o['id'],'state':'supported','conflict':None,'support':[{'id':e}],'opposition':[],'rationale':'Authored software fixture only.'} for o in cp['payload']['obligations']],'level':level,'rationale':'Authored software fixture only.','critical':[{'id':k['id'],'state':'absent','evidence':[],'rationale':'Authored software fixture only.'} for k in cp['payload']['critical_errors']]}

