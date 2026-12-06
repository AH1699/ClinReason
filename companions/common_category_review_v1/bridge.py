"""Fixed24 first reviews. Capture/accounting reused unchanged from tested bridge."""
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import base64
from benchmark.partner_beta.adapter import strict_json
from companions.common_category_cohort_v1 import package,review
from companions.category_boundary_v1 import bridge as saved
old=saved.old;require=saved.require;sha=saved.sha;encoded=saved.encoded;digest=saved.digest
ROOT=package.ROOT;VERSION='common-category-review-v1';material=package.read_material

def prepare(config,settings,prices,now):
 require(config==material() and settings==review.settings.settings(),'Exact material/reviewer settings')
 requests=[]
 for row in review.packets(config):
  setting=row['settings'];q=old.quote(setting,prices,now);body=deepcopy(row['body'])
  if row['judge']=='google':body['response_format']['schema']=saved.native_shape(row['packet']['output_schema'])
  raw=encoded(body);require(len(raw)+4096<=q['input_scenario_tokens'],'Bounded whole packet')
  semantic=sha({'purpose':'independent_common_cohort_source_anchor_review','family':row['family'],'model':setting['model'],'payload':row['packet']})
  r={'id':row['identity_sha256'],'logical':sha({'semantic':semantic,'protocol':VERSION}),'semantic':semantic,'payload_sha256':digest(raw),'provider':row['judge'],'judge':row['judge'],'model':setting['model'],'endpoint':old.ENDPOINTS[row['judge']],'body':body,'request_bytes_base64':base64.b64encode(raw).decode(),'quote':q,'quote_micro':int(Decimal(q['conservative_reservation_scenario_usd'])*1000000),'review_token':row['review_token'],'packet':row['packet'],'criterion_id':row['family'],'language':'paired-en-zh-Hans','offline_contract':row}
  requests.append(r)
 require(len(requests)==24 and len({r['id'] for r in requests})==24,'Exact24 scope')
 out={'format':VERSION,'config':deepcopy(config),'settings':deepcopy(settings),'prices':deepcopy(prices),'prepared_at':now,'requests':requests,'maximum_calls':24,'planned_boundary_challenges':48,'planned_critique_observations':288};out['bundle_sha256']=sha(out);return out

def verify(b):require(b==prepare(b['config'],b['settings'],b['prices'],b['prepared_at']),'Bound review changed')
def receipt(r,text):
 out=review.validate(r['offline_contract'],text)
 return {'state':'accepted','request_id':r['id'],'review':out['review'],'clinical_validation':False,'response_envelope':{k:v for k,v in out['response_envelope'].items() if k!='value'}}

def capture(bundle,ident,status,raw,complete=True):
    verify(bundle);require(type(raw) is bytes and len(raw)<=old.LIMIT+1 and type(complete) is bool and type(status) is int and 100<=status<=599,'Bounded capture')
    require(len(raw)<=old.LIMIT or not complete,'Oversize complete response')
    r=next((r for r in bundle['requests'] if r['id']==ident),None);require(r is not None,'Unknown request')
    e={'outcome':'rejected','review_receipt':None,'accounting':None,'accounting_error':None,'stop_reasons':[],
       'can_continue':False,'accounting_is_provisional':not complete,'actual_charges_unknown':True,'hold_release_authorized':False}
    try:data=strict_json(raw,old.LIMIT);old.usage.finite_json(data);require(type(data) is dict,'Provider object')
    except (ValueError,TypeError,UnicodeError,RecursionError):data=None;e['accounting_error']='unavailable_or_invalid_usage'
    if data is not None:
        try:e['accounting']=old.usage.account({'judge':r['provider'],'model':r['model'],'quote':r['quote']},data)
        except (ValueError,TypeError,KeyError,ArithmeticError):e['accounting_error']='usage_or_fees_unclassified'
    if not complete:e['outcome']='unknown';e['stop_reasons'].append('incomplete_capture')
    elif status!=200 or data is None or data.get('model')!=r['model']:e['stop_reasons'].append('provider_envelope_rejected')
    else:
        try:e['review_receipt']=receipt(r,old.usage.original_wire._text(r['provider'],data).encode());e['outcome']='accepted'
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):e['stop_reasons'].append('token_or_output_rejected')
    if e['accounting'] is None:e['stop_reasons'].append('unknown_accounting')
    elif e['accounting']['state']!='consistent_conservative_estimate':e['stop_reasons'].append('outside_reserved_scenario')
    e['can_continue']=not e['stop_reasons']
    return {'format':VERSION+'-capture','bundle_sha256':bundle['bundle_sha256'],'request_id':ident,'request_body_sha256':r['payload_sha256'],
            'http_status':status,'complete':complete,'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':digest(raw),'evaluation':e}


def replay(bundle,captures):
 verify(bundle);seen=set();records=[];outcomes={}
 for c in captures:
  ident=c['request_id'];require(ident not in seen,'Duplicate capture');seen.add(ident)
  require(c==capture(bundle,ident,c['http_status'],base64.b64decode(c['raw_base64'],validate=True),c['complete']),'Changed capture')
  e=c['evaluation'];outcomes[ident]=e['outcome']
  if e['outcome']=='accepted' and e['accounting'] is not None and not e['accounting_is_provisional']:
   r=next(r for r in bundle['requests'] if r['id']==ident);records.append({'request_id':ident,'criterion_id':r['criterion_id'],'language':r['language'],'judge':r['judge'],'model':r['model'],'review':e['review_receipt']['review']})
 return {'planned_requests':24,'records':records,'outcomes':{r['id']:outcomes.get(r['id'],'no_saved_capture') for r in bundle['requests']},'provider_calls_made_by_replay':0,'historical_scores_changed':False}

def software_envelope(r,positive=False):
 v={'review_token':r['review_token'],'whole_packet_reviewed':True,'critiques':{k:{'status':'acceptable' if positive else 'unclear','rationale':'Software fixture, not semantic evidence.'} for k in review.TOPICS},'case_verdict':'usable_as_draft' if positive else 'insufficient_information','ordinal_verdict':'usable_as_draft' if positive else 'insufficient_information','boundary_challenges':{b:{'state':'assessable' if positive else 'unassessable','en':'Software fixture.' if positive else None,'zh-Hans':'软件测试占位。' if positive else None,'possible_levels':[int(b[0])] if positive else [],'rationale':'Software fixture only.'} for b in ('2_3','3_4')}}
 text=encoded(v).decode();d={'model':r['model'],'service_tier':'standard'}
 if r['provider']=='google':d.update(status='completed',steps=[{'type':'model_output','content':[{'type':'text','text':text}]}],usage={'total_tokens':140,'total_input_tokens':100,'total_output_tokens':30,'total_thought_tokens':10,'total_cached_tokens':0,'total_tool_use_tokens':0,'input_tokens_by_modality':[{'modality':'text','tokens':100}]})
 else:d.update(object='chat.completion',choices=[{'finish_reason':'stop','message':{'role':'assistant','content':text}}],usage={'prompt_tokens':100,'completion_tokens':40,'total_tokens':140,'completion_tokens_details':{'reasoning_tokens':10}})
 return d
