from companions.corrected_original_batch_4.collection import *
from companions.corrected_original_batch_4 import collection as origin, plan as original_plan
from . import plan as recovery_plan
def request(plan,template,accepted,prices,now):
 require(plan==recovery_plan.build() and template['kind']=='judge' and template['slot_id'] in {s['id'] for s in plan['review_slots']},'Only exact never-dispatched reviews')
 return origin.request(original_plan.build(),template,accepted,prices,now)

from companions.corrected_original_batch_4 import review
from companions.cache_usage_v1 import accounting as cache_accounting
design=recovery_plan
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
