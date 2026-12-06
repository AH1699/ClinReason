"""One fixed mixed diagnostic; authored controls are never model performance."""
from decimal import Decimal,ROUND_CEILING
from copy import deepcopy
import hashlib,json
from pathlib import Path
from . import readiness_finer_v1 as finer,readiness_category_v1 as category,broader_response as usage
from .adapter import strict_json
ROOT=Path(__file__).resolve().parents[2];SOURCE=finer.SOURCE;SOURCE_SHA=finer.SOURCE_SHA
VERSION='beta-readiness-panel-v1';MODELS=category.MODELS
require=category.require;encoded=category.encoded;sha=category.sha;text_sha=category.text_sha

def load():
    p=finer.load();require(p['category_material_sha256']==category.SOURCE_SHA,'Category material changed');category.load();return p

def sample(sid):return next(x for x in load()['samples'] if x['sample_id']==sid)
def schedule():
    rows=[]
    for s in load()['samples']:
        for provider in ('google','minimax'):
            row={'slot':len(rows),'kind':'review','provider':provider,'judge':provider,'model':MODELS[provider],'sample_id':s['sample_id'],'language':s['language'],'mode':s['kind'],'parent_slot':None}
            row['id']=sha({'unit':VERSION,'row':row});rows.append(row)
    return rows

def category_request(s,provider):
    row=next(x for x in category.schedule() if x['kind']=='review' and x['provider']==provider and x['candidate_provider']=='google' and x['case_id']==s['case_id'])
    return category.request(row,s['answer']['text'])

def body(row):
    s=sample(row['sample_id'])
    if s['kind']=='category':return category_request(s,row['provider'])['payload']
    b=finer.compose(s,row['provider'])
    if row['provider']=='google':b['generation_config'].update(max_output_tokens=8192,temperature=1)
    else:b.update(max_completion_tokens=32768,service_tier='standard',thinking={'type':'adaptive'})
    return b

def quote(row):
    inp=65536;out=8192 if row['provider']=='google' else 32768
    ir,orr=(Decimal('.75'),Decimal('3.75')) if row['provider']=='google' else (Decimal('.45'),Decimal('1.80'))
    token=(inp*ir+out*orr)/1000000;reserve=(token*Decimal('1.30')+Decimal('.01')).quantize(Decimal('.000001'),rounding=ROUND_CEILING)
    return {'input_scenario_tokens':inp,'billed_output_scenario_tokens':out,'input_rate_per_million_usd':str(ir),'output_rate_per_million_usd':str(orr),'token_scenario_usd':str(token),'conservative_reservation_scenario_usd':str(reserve),'hard_bound':False}

def request(row,answer=None):
    require(row==schedule()[row['slot']],'Fixed row changed');s=sample(row['sample_id']);target=s['answer']['text'];require(answer is None or answer==target,'Target substitution')
    b=body(row);q=quote(row);require(len(encoded(b).encode())+4096<=q['input_scenario_tokens'],'Input exceeds reserved scenario')
    semantic=sha({'role':'review','model':row['model'],'answer_sha256':text_sha(target),'context':s.get('context_sha256',sha(category.variant(s['case_id'])['case']) if s['kind']=='category' else None),'contract':VERSION})
    return {'id':row['id'],'row':row,'answer':target,'payload':b,'payload_sha256':sha(b),'semantic':semantic,'logical':sha({'semantic':semantic,'settings':b.get('generation_config',b.get('max_completion_tokens'))}),'quote':q,'quote_micro':int(Decimal(q['conservative_reservation_scenario_usd'])*1000000)}

def evaluate(req,status,raw,complete=True):
    require(req==request(req['row'],req['answer']),'Request changed');row=req['row'];s=sample(row['sample_id'])
    result={'state':'rejected','data':None,'accounting':None,'error':None,'accounting_error':None,'continue':False,'actual_charges_unknown':True}
    try:data=strict_json(raw,2097152);usage.finite_json(data);require(type(data) is dict,'Response object')
    except (ValueError,TypeError,UnicodeError,RecursionError):result.update(error='invalid_response_json',accounting_error='unknown_usage');return result
    try:result['accounting']=usage.account({**row,'quote':req['quote']},data)
    except (ValueError,TypeError,KeyError):result['accounting_error']='usage_or_fees_unclassified'
    provider_complete=False
    try:
        require(status==200 and data.get('model')==row['model'] and complete,'Incomplete or wrong provider response');text=usage.original_wire._text(row['provider'],data);provider_complete=True
        if s['kind']=='finer':review,grade=finer.decode(s,row['provider'],text.encode())
        else:review=category.decode(category_request(s,row['provider']),text);grade=None
        result.update(state='accepted',data={'review':review,'component_result':grade})
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError) as exc:result['error']=str(exc)
    result['continue']=provider_complete and result['accounting'] is not None and result['accounting']['state']=='consistent_conservative_estimate'
    return result
