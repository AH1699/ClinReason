"""One prospective unscored five-profile EN/ZH smoke, never a benchmark row."""
from pathlib import Path
from copy import deepcopy
import json,base64
from decimal import Decimal
from companions.comparable_panel_v1.plan import ROOT,judges,wire,require,sha,digest
from companions.openrouter_candidate_v1 import bridge as router,native_candidate
VERSION='broader-smoke-canonical-v1';WORK=ROOT/'work/broader-smoke-canonical-v1'
from companions.broader_smoke_policy_v1 import plan as origin
from companions.openrouter_candidate_v2 import bridge as router
def material():return json.loads((WORK/'MATERIAL.json').read_bytes())
def profiles():return origin.profiles()
def profile(model):return origin.profile(model)
def verify_profiles():return origin.verify_profiles()
def build():
 p=origin.build();record=json.loads((WORK/'SAVED_DEEPSEEK_RECONCILIATION.json').read_bytes())
 source=ROOT/'work/broader-smoke-policy-v1'
 require(record['origin_request_sha256']==digest((source/'run/request-00.json').read_bytes()) and record['origin_capture_sha256']==digest((source/'run/capture-00.json').read_bytes()),'Exact saved request/response')
 require(record['adapter_sha256']==digest((ROOT/'companions/openrouter_candidate_v2/bridge.py').read_bytes()),'Tested canonical reconciliation code')
 require(record['strict_reconciled_capture']['state']=='accepted' and record['original_unknown_preserved'],'No repair of historical outcome')
 saved_request=json.loads((source/'run/request-00.json').read_bytes());saved_capture=json.loads((source/'run/capture-00.json').read_bytes())['capture']
 replay=router.capture(saved_request['openrouter_request'],saved_capture['http_status'],base64.b64decode(saved_capture['raw_base64'],validate=True),saved_capture['complete'])
 require(replay==record['strict_reconciled_capture'],'Independent exact-byte reconciliation replay')
 require(record['accepted_answer']=={**replay['answer'],'slot_id':saved_request['slot_id'],'stage':'single','state':'accepted'},'Inherited answer must equal strict parsed response')
 for key,name in [('origin_verification_sha256','VERIFICATION.json'),('origin_closeout_sha256','CLOSEOUT.json'),('exact_public_catalog_sha256','catalog-public.json'),('endpoint_evidence_sha256','deepseek-public.json')]:require(record[key]==digest((source/name).read_bytes()),'Bound reconciliation evidence')
 inherited=deepcopy(p['inherited_answers']);answer=record['accepted_answer'];require(answer['slot_id']==p['candidate_slots'][0]['id'] and digest(answer['text'].encode())==answer['answer_sha256'],'First saved DeepSeek answer only');inherited[answer['slot_id']]=answer
 result={'version':VERSION,'candidate_slots':deepcopy(p['candidate_slots'][1:]),'review_slots':deepcopy(p['review_slots']),'inherited_answers':inherited,'maximum_new_calls':25,'maximum_new_candidate_calls':5,'maximum_new_review_calls':20,'proposed_hold_micro':5000000,'window_seconds':14400,'coverage':{'planned_criterion_judgments':20,'new_judgments':20},'material_sha256':sha(material()),'origin_plan_sha256':sha(p),'reconciliation_sha256':digest((WORK/'SAVED_DEEPSEEK_RECONCILIATION.json').read_bytes()),'not_scored_benchmark':True}
 require(len(result['candidate_slots'])==5 and len(inherited)==5,'Only25verified unsent slots');result['plan_sha256']=sha(result);return result
def candidate_request(plan,slot,evidence,now):
 require(plan==build() and slot in plan['candidate_slots'],'Fixed smoke task/profile')
 s={k:slot[k] for k in ('id','family','language')};p=slot['profile']
 if slot['provider']=='openrouter':
  r=router.compile_request(p,s,slot['system_instruction'],slot['prompt'],now)
  return {**r,'slot_id':slot['id'],'family':slot['family'],'language':slot['language'],'stage':'single','openrouter_request':r}
 return native_candidate.compile_request(p,s,slot['system_instruction'],slot['prompt'],evidence,now)
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Fixed smoke review')
 if any(x['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for x in outcomes):return 'stop_unit'
 return 'eligible_pending_native_guards' if all(x in accepted for x in slot['answer_slots']) else 'skip_missing_dependency_no_refill'
