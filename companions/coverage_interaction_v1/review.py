"""New authored interaction question; neutral single-answer review packets."""
import json,hashlib
from copy import deepcopy
from pathlib import Path
from companions.compact_review_v1 import protocol as compact,demo
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from benchmark.partner_beta import unified_five_level_panel_v1 as settings
ROOT=compact.prior.ROOT
VERSION='coverage-interaction-v1'
MATERIAL_SHA='775c320d702e4509019840c94c8b2041932a399853b37f82ea3263ac529122b1'

def material():
 raw=(ROOT/'companions/coverage_interaction_v1/material.json').read_bytes();compact.require(hashlib.sha256(raw).hexdigest()==MATERIAL_SHA,'Fixed stimulus source')
 return json.loads(raw)

def packets(config):
 compact.require(config==material(),'Fixed design');out=[]
 # Aliases must survive canonical JSON persistence, which sorts object keys.
 config=json.loads(json.dumps(config,sort_keys=True,ensure_ascii=False))
 for stimulus in config['stimuli']:
  lang=stimulus['language'];definition={'version':compact.prior.VERSION,'composition':{k:'ALL' for k in config['atomic_functions'][lang]},'components':{k:[{'id':oid,'definition':text,'target_polarity':'required_function'} for oid,text in rows] for k,rows in config['atomic_functions'][lang].items()}}
  anchor={'criterion_id':config['anchor']['id'],'version':'prospective-resolution-v1','boundary_mode':'five_levels','levels':{k:v[lang] for k,v in config['anchor']['levels'].items()},'unresolved_routes':config['anchor']['unresolved_routes'],'action_claim_precedence':config['action_claim_precedence'],'grade_observation_relationship':'Use the complete proposed criterion; atoms are descriptive, not points. Valid implicit meaning counts. Do not require exact keywords or assume absent solely because wording differs.'}
  errors={r['id']:r['definition'][lang] for r in config['task']['critical_claims']}
  for judge,setting in settings.settings().items():
   scope={'judge':judge,'model':setting['model'],'settings_sha256':compact.sha(setting),'purpose':'prospective non-compensation of independent function requirements'}
   cp=compact.prepare(definition,config['task']['prompt'][lang],stimulus['answer'],lang,anchor,errors,scope)
   instruction=cp['instruction']+' These are authored development answers. Judge their meaning in the full context, including reasonable implicit meaning; no author expected result is supplied. Assess the declared integrated five-level proposal, not a count of satisfied atoms. Explain the limiting function and justify any uncertain interpretation in the grade rationale.'
   packet={'instruction':instruction,'payload':cp['payload'],'review_token':cp['token'],'output_schema':cp['output_schema']}
   ident=compact.sha({'purpose':VERSION,'stimulus':stimulus['answer_sha256'],'context':cp['host']['context'],'definition':definition,'anchor':anchor,'settings':setting,'protocol':cp['version']})
   out.append({'identity_sha256':ident,'family':stimulus['id'],'judge':judge,'language':lang,'settings':deepcopy(setting),'review_token':cp['token'],'packet':packet,'compact_packet':cp,'body':wire._body(packet,setting)})
 return out

def validate(row,raw):
 result=compact.inspect(row['compact_packet'],raw,expected_binding=row['compact_packet']['binding_sha256'])
 return {'review':result['review'],'response_envelope':result['response_envelope'],'clinical_validation':False,'numeric_adoption':False}

def fixture(r):
 return demo.response(r['offline_contract']['compact_packet'])
