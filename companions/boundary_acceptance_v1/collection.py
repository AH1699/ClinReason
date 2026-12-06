from companions.cache_usage_v1 import accounting as cache_accounting
from decimal import Decimal
import base64
from . import plan as design,review
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
judges=design.judges
from companions.coverage_interaction_v1 import bridge as tested
require=design.require

def quote(kind,model,provider,prices,now):
 setting=design.candidate_settings(model) if kind=='candidate' else judges.settings()[provider]
 require(setting['model']==model and setting['provider']==provider,'Fixed provider/model')
 sheet={**prices,'rates':{**prices['rates'],provider:prices['candidate_rates'][model]}} if kind=='candidate' else prices
 return wire.quote(setting,sheet,now)

def request(plan,template,accepted,prices,now):
 if template['kind']=='candidate':
  s=next(s for s in plan['candidate_slots'] if s['id']==template['slot_id']);body=design.candidate_body(plan,s,accepted);provider=s['provider'];model=s['candidate_model']
  meaning={'role':'candidate','provider':provider,'model':model,'family':s['family'],'language':s['language'],'stage':s['stage'],'input_sha256':design.digest(s['prompt'].encode()),'system_sha256':design.digest(s['system_instruction'].encode())}
  semantic=design.sha(meaning);logical=design.sha({k:meaning[k] for k in ('role','provider','model','family','language','stage')});ident=design.sha({'semantic':semantic,'settings':s['settings']});extra={k:s[k] for k in ('family','language','stage')}
 else:
  s=next(s for s in plan['review_slots'] if s['id']==template['slot_id']);compiled=review.prepare(plan,s,accepted);body=review.provider_body(compiled);provider=s['judge'];model=compiled['settings']['model'];ident=compiled['identity_sha256']
  semantic=design.sha({'role':'prospective_evidence_entailment_diagnostic','protocol_version':review.compact.VERSION,'output_schema_sha256':design.sha(compiled['compact_packet']['output_schema']),'settings':compiled['settings'],'instruction_sha256':design.digest(compiled['compact_packet']['instruction'].encode()),'model':model,'answer':compiled['compact_packet']['parent']['host']['answer'],'anchor':compiled['compact_packet']['parent']['host']['anchor'],'definition':compiled['compact_packet']['parent']['host']['definition'],'context':compiled['compact_packet']['parent']['host']['context'],'language':s['language']});logical=design.sha({'semantic':semantic,'protocol':review.compact.VERSION});extra={'compiled_review':compiled,'language':s['language']}
 q=quote(template['kind'],model,provider,prices,now);raw=wire.encoded(body);require(len(raw)+4096<=q['input_scenario_tokens'],'Whole payload exceeds reserved scenario; no truncation')
 return {'kind':template['kind'],'slot_id':template['slot_id'],'id':ident,'logical':logical,'semantic':semantic,'payload_sha256':wire.digest(raw),'provider':provider,'model':model,'body':body,'request_bytes_base64':base64.b64encode(raw).decode(),'endpoint':wire.ENDPOINTS[provider],'quote':q,'quote_micro':int(Decimal(q['conservative_reservation_scenario_usd'])*1000000),**extra}

def capture(r,status,raw,complete):
 require(type(raw) is bytes and len(raw)<=wire.LIMIT+1 and type(complete) is bool and type(status) is int and 100<=status<=599,'Bounded raw capture')
 require(len(raw)<=wire.LIMIT or not complete,'Oversized complete response')
 e={'outcome':'unknown' if not complete else 'rejected','answer':None,'review_receipt':None,'accounting':None,'accounting_error':None,'accounting_is_provisional':not complete,'can_continue':False,'stop_reasons':[],'actual_charges_unknown':True,'hold_release_authorized':False,'validation_error':None,'failure_kind':None,'proposed_level_not_score':None};data=None
 try:
  data=wire.strict_json(raw,wire.LIMIT);wire.usage.finite_json(data);require(type(data) is dict,'Provider object')
  e['accounting']=cache_accounting.account({'judge':r['provider'],'model':r['model'],'quote':r['quote']},data)
 except (ValueError,TypeError,KeyError,ArithmeticError,UnicodeError,RecursionError):e['accounting_error']='usage_or_fees_unclassified';e['stop_reasons'].append('unknown_accounting')
 try:
  require(complete and status==200 and data.get('model')==r['model'],'Complete matching envelope')
  text=wire.usage.original_wire._text(r['provider'],data)
  if r['kind']=='candidate':
   require(text.strip() and len(text.encode())<=32000,'Bounded whole candidate answer')
   e['answer']={'slot_id':r['slot_id'],'candidate_model':r['model'],'family':r['family'],'language':r['language'],'stage':r['stage'],'state':'accepted','text':text,'answer_sha256':wire.digest(text.encode()),'candidate_request_id':r['id'],'candidate_payload_sha256':r['payload_sha256']}
  else:e['review_receipt']=review.validate(r['compiled_review'],text.encode())
  e['outcome']='accepted'
 except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,RecursionError) as exc:
  e['stop_reasons'].append('envelope_or_output_rejected');e['validation_error']=str(exc)[:200] if isinstance(exc,ValueError) else type(exc).__name__
  e['failure_kind']='grade_anchor_prerequisite' if 'Grade-anchor' in e['validation_error'] else 'envelope_or_format'
  if r['kind']=='judge' and 'text' in locals():
   try:
    proposed=wire.strict_json(text.encode(),wire.LIMIT).get('level')
    e['proposed_level_not_score']=proposed if type(proposed) is int and 0<=proposed<=4 else None
   except (ValueError,TypeError,AttributeError,UnicodeError):pass
 if not complete:e['stop_reasons'].append('incomplete_capture')
 if e['accounting'] is not None and e['accounting']['state']!='consistent_conservative_estimate':e['stop_reasons'].append('outside_reserved_scenario')
 e['can_continue']=not e['stop_reasons']
 return {'format':design.VERSION+'-capture','request_id':r['id'],'request_body_sha256':r['payload_sha256'],'http_status':status,'complete':complete,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':wire.digest(raw),'evaluation':e}

def software_envelope(r,level=None):
 text='Authored disposable patient answer fixture for '+r['slot_id']+'.' if r['kind']=='candidate' else wire.encoded(review.fixture(r['compiled_review'],level)).decode()
 d={'model':r['model'],'service_tier':'standard'}
 if r['provider']=='google':d.update(status='completed',steps=[{'type':'model_output','content':[{'type':'text','text':text}]}],usage={'total_tokens':140,'total_input_tokens':100,'total_output_tokens':30,'total_thought_tokens':10,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':100}]})
 else:d.update(object='chat.completion',choices=[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],usage={'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':10}})
 return d
