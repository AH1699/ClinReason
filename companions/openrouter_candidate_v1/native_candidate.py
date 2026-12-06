"""Prospective candidate profiles on the preserved Google/MiniMax endpoints.

No mutation of old settings/transport/judges. Pure offline request compilation
and capture replay; live admission belongs to the future bounded native unit.
"""
from copy import deepcopy
from decimal import Decimal
import base64
from . import bridge as shared
from companions.knowledge_panel_v1 import collection as saved_collection
from benchmark.partner_beta import unified_provider_bridge_v1 as old_wire
VERSION='broader-native-candidate-v1'
MODELS=('gemini-3.6-flash','gemini-3.8-flash','MiniMax-M3')
def compile_request(profile,slot,system,prompt,evidence,now):
 shared.require(profile['model'] in MODELS and slot['language'] in ('en','zh-Hans'),'Pinned native candidate/language')
 provider='minimax' if profile['model']=='MiniMax-M3' else 'google'
 shared.require(profile['route']==provider+'-native' and type(system) is str and type(prompt) is str and system.strip() and prompt.strip(),'Exact native route and task')
 shared.require(evidence['observed_at']<=now<evidence['observed_at']+86400,'Fresh native public evidence')
 rates=evidence[provider]['rates_per_million_usd'][profile['model']]
 shared.require(rates==[profile['rates_per_million']['prompt'],profile['rates_per_million']['completion']],'Exact observed rates')
 cap=32768 if provider=='minimax' else 16384
 shared.require(profile['input_cap']==65536 and profile['completion_cap_including_reasoning']==cap,'Fixed new candidate bounds')
 if provider=='google':
  shared.require(profile['settings']=={'thinking_level':'high','temperature':'omitted; deprecated','store':False,'service_tier':'standard'},'Fixed high reasoning profile')
  body={'model':profile['model'],'store':False,'stream':False,'service_tier':'standard','generation_config':{'max_output_tokens':cap,'thinking_level':'high'},'system_instruction':system,'input':prompt}
 else:
  shared.require(profile['settings']=={'thinking':{'type':'adaptive'},'temperature':1,'reasoning_split':True,'service_tier':'standard'},'Fixed adaptive reasoning profile')
  body={'model':profile['model'],'stream':False,'service_tier':'standard','messages':[{'role':'system','content':system},{'role':'user','content':prompt}],'temperature':1,'max_completion_tokens':cap,'thinking':{'type':'adaptive'},'reasoning_split':True}
 raw=shared.encoded(body);shared.require(len(raw)+4096<=65536,'No payload truncation')
 token=(Decimal(65536)*Decimal(rates[0])+Decimal(cap)*Decimal(rates[1]))/1000000;reserve=shared.micro(token*Decimal('1.30')+Decimal('.01'))
 shared.require(reserve==profile['conservative_quote_micro'],'Quote/model settings differ')
 q={'input_scenario_tokens':65536,'billed_output_scenario_tokens':cap,'input_rate_per_million_usd':rates[0],'output_rate_per_million_usd':rates[1],'token_scenario_usd':str(token),'conservative_reservation_scenario_usd':str(Decimal(reserve)/1000000),'hard_bound':False,'invoice_verified':False}
 meaning={'version':VERSION,'slot':slot,'model':profile['model'],'provider':provider,'body_sha256':shared.digest(raw)}
 return {'kind':'candidate','slot_id':slot['id'],'id':shared.sha(meaning),'logical':shared.sha({'version':VERSION,'slot':slot,'model':profile['model']}),'semantic':shared.sha({**meaning,'meaning_role':'candidate'}),'payload_sha256':shared.digest(raw),'provider':provider,'model':profile['model'],'body':body,'request_bytes_base64':base64.b64encode(raw).decode(),'endpoint':old_wire.ENDPOINTS[provider],'quote':q,'quote_micro':reserve,'family':slot['family'],'language':slot['language'],'stage':'single','profile':deepcopy(profile),'source_price_observation_sha256':shared.sha(evidence)}
def capture(request,status,raw,complete):
 shared.require(request['kind']=='candidate' and request['model'] in MODELS,'Candidate-only capture')
 shared.require(request['endpoint']==old_wire.ENDPOINTS[request['provider']] and shared.digest(shared.encoded(request['body']))==request['payload_sha256'],'Pinned route/body')
 result=saved_collection.capture(request,status,raw,complete)
 result['format']=VERSION+'-capture'
 return result
