from companions.cache_usage_v1 import accounting as cache_accounting
from decimal import Decimal
import base64
from . import plan as design,review
from companions.openrouter_candidate_v1 import native_candidate
from companions.openrouter_candidate_v2 import bridge as router
from companions.output_reliability_v1 import collection as judge_collection
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
judges=design.judges
from companions.coverage_interaction_v1 import bridge as tested
require=design.require

def quote(kind,model,provider,prices,now):
 if kind=='candidate':
  profile=design.profile(model)
  if provider=='openrouter':reserve=design.adapter(model).quote(profile,now)['reserve_micro']
  else:
   require(prices['native_observation'][provider]['rates_per_million_usd'][model]==[profile['rates_per_million']['prompt'],profile['rates_per_million']['completion']],'Fresh native profile rates')
   reserve=profile['conservative_quote_micro']
  return {'conservative_reservation_scenario_usd':str(Decimal(reserve)/1000000)}
 return judge_collection.quote(kind,model,provider,prices,now)

def request(plan,template,accepted,prices,now):
 require(template['kind']=='judge','Recovery contains no candidate calls')
 if template['kind']=='candidate':
  slot=next(s for s in plan['candidate_slots'] if s['id']==template['slot_id'])
  return design.candidate_request(plan,slot,prices['native_observation'],now)
 else:
  s=next(s for s in plan['review_slots'] if s['id']==template['slot_id']);compiled=review.prepare(plan,s,accepted);body=review.provider_body(compiled);provider=s['judge'];model=compiled['settings']['model'];ident=compiled['identity_sha256']
  semantic=design.sha({'role':'prospective_evidence_entailment_diagnostic','protocol_version':review.compact.VERSION,'output_schema_sha256':design.sha(compiled['compact_packet']['output_schema']),'settings':compiled['settings'],'instruction_sha256':design.digest(compiled['compact_packet']['instruction'].encode()),'model':model,'answer':compiled['compact_packet']['parent']['host']['answer'],'anchor':compiled['compact_packet']['parent']['host']['anchor'],'definition':compiled['compact_packet']['parent']['host']['definition'],'context':compiled['compact_packet']['parent']['host']['context'],'language':s['language']});logical=design.sha({'semantic':semantic,'protocol':review.compact.VERSION});extra={'compiled_review':compiled,'language':s['language']}
 q=quote(template['kind'],model,provider,prices,now);raw=wire.encoded(body);require(len(raw)+4096<=q['input_scenario_tokens'],'Whole payload exceeds reserved scenario; no truncation')
 result={'kind':template['kind'],'slot_id':template['slot_id'],'id':ident,'logical':logical,'semantic':semantic,'payload_sha256':wire.digest(raw),'provider':provider,'model':model,'body':body,'request_bytes_base64':base64.b64encode(raw).decode(),'endpoint':wire.ENDPOINTS[provider],'quote':q,'quote_micro':int(Decimal(q['conservative_reservation_scenario_usd'])*1000000),**extra}

 source=next(r for r in design.read(design.WORK/'SOURCE_REQUESTS.json')['requests'] if r['slot_id']==template['slot_id'])
 require(all(result[f]==source[f] for f in ('id','logical','semantic','payload_sha256','body','compiled_review','endpoint','provider','model')),'Original frozen request identity/body/settings changed')
 return result


def capture(r,status,raw,complete):
 if r['provider']!='openrouter':
  if r['kind']=='candidate':return native_candidate.capture(r,status,raw,complete)
  # Same accepted flat review; request carries its own packet and exact identity.
  return judge_collection.capture(r,status,raw,complete)
 inner=r['openrouter_request'];require(all(inner[k]==r[k] for k in ('id','logical','semantic','payload_sha256')) and inner['body']==r['body'],'Pinned OpenRouter inner request')
 c=design.adapter(r['model']).capture(inner,status,raw,complete);a=c['accounting'];answer=c['answer']
 if answer is not None:answer={**answer,'slot_id':r['slot_id'],'stage':'single','state':'accepted'}
 account=None if a is None else {**a,'estimate_micro':a['conservative_estimate_micro'],'token_estimate_usd':a['uncached_token_estimate_usd'],'state':'consistent_conservative_estimate'}
 known=account is not None and complete
 e={'outcome':c['state'],'answer':answer,'review_receipt':None,'accounting':account,'accounting_error':None if known else 'unclassified_openrouter_accounting','accounting_is_provisional':not complete,'can_continue':c['state']=='accepted' and known,'stop_reasons':[] if c['state']=='accepted' else [c['error']],'actual_charges_unknown':True,'hold_release_authorized':False,'validation_error':c['error'],'failure_kind':None,'proposed_level_not_score':None}
 return {'format':design.VERSION+'-openrouter-capture','request_id':r['id'],'request_body_sha256':r['payload_sha256'],'http_status':status,'complete':complete,'raw_base64':c['raw_base64'],'raw_sha256':c['raw_sha256'],'evaluation':e,'routing_metadata':c.get('routing_metadata'),'provider_request_id':c.get('provider_request_id')}

def software_envelope(r,level=None):
 text='Authored disposable patient answer fixture for '+r['slot_id']+'.' if r['kind']=='candidate' else wire.encoded(review.fixture(r['compiled_review'],level)).decode()
 if r['provider']=='openrouter':
  q=r['openrouter_request'];rates=q['quote']['rates_per_million'];cost=float((Decimal(100)*Decimal(rates['prompt'])+Decimal(40)*Decimal(rates['completion']))/1000000)
  return {'id':'offline-fixture','model':r['model'],'openrouter_metadata':{'requested':r['model'],'attempt':1,'is_byok':False,'endpoints':{'available':[{'model':q['profile']['canonical_model'],'provider':q['profile']['provider_name'],'selected':True}]}},'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],'usage':{'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':10},'cost':cost}}
 d={'model':r['model'],'service_tier':'standard'}
 if r['provider']=='google':d.update(status='completed',steps=[{'type':'model_output','content':[{'type':'text','text':text}]}],usage={'total_tokens':140,'total_input_tokens':100,'total_output_tokens':30,'total_thought_tokens':10,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':100}]})
 else:d.update(object='chat.completion',choices=[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],usage={'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':10}})
 return d
