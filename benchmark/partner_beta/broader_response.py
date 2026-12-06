"""Pure response/usage adapter for the fixed broader development panel.

No transport, credentials, database or history regrading. Exact captured bytes
are parsed once; malformed responses are not normalized or repaired.
"""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import hashlib, math
from . import broader_preparation as prep
from . import semantic_quote_provider_v3 as original_wire

VERSION = 'broader-response-usage-v1'
require = prep.require


def finite_json(value):
    if isinstance(value, float):require(math.isfinite(value),'nonfinite_json_number')
    elif isinstance(value, dict):
        for child in value.values():finite_json(child)
    elif isinstance(value, list):
        for child in value:finite_json(child)


def counters(usage, keys):
    require(all(type(usage.get(k)) is int and usage[k]>=0 for k in keys),'invalid_usage_counter')


def text_modality(value, expected):
    require(type(value) is list and len(value)==1 and type(value[0]) is dict
        and set(value[0])=={'modality','tokens'} and value[0]['modality']=='text'
        and type(value[0]['tokens']) is int and value[0]['tokens']==expected,'modality_usage_mismatch')


def account(row, data):
    """Input and thinking accounting are provider-specific; never double-add."""
    require(data.get('model')==row['model'],'wrong_usage_model')
    require(data.get('service_tier') in (None,'standard'),'unexpected_tier')
    require(data.get('fees_uncertain',False) is False,'unknown_fees')
    require(not any(any(s in k.lower() for s in ('fee','charge','billing','cost'))
                    for k in data if k!='fees_uncertain'),'unexpected_fee_metadata')
    u=data.get('usage');require(type(u) is dict,'missing_usage')
    if row['judge']=='google':
        core={'total_tokens','total_input_tokens','total_output_tokens','total_thought_tokens','total_cached_tokens','total_tool_use_tokens','input_tokens_by_modality'}
        require(core<=set(u)<=core|{'initial_input_tokens','output_tokens_by_modality'},'unhandled_usage_fields')
        counters(u,core-{'input_tokens_by_modality'})
        inp=u['total_input_tokens'];visible=u['total_output_tokens'];thinking=u['total_thought_tokens'];out=visible+thinking
        require(u['total_tokens']==inp+out,'inconsistent_total_tokens')
        require(u['total_tool_use_tokens']==0 and u['total_cached_tokens']<=inp,'unexpected_tool_or_cache_usage')
        text_modality(u['input_tokens_by_modality'],inp)
        if 'initial_input_tokens' in u:
            counters(u,['initial_input_tokens']);require(u['initial_input_tokens']==inp,'initial_input_mismatch')
        if 'output_tokens_by_modality' in u:text_modality(u['output_tokens_by_modality'],visible)
    else:
        core={'prompt_tokens','completion_tokens','total_tokens'}
        require(core<=set(u)<=core|{'total_characters','prompt_tokens_details','completion_tokens_details'},'unhandled_usage_fields')
        counters(u,core);inp=u['prompt_tokens'];out=u['completion_tokens']
        require(u['total_tokens']==inp+out,'inconsistent_total_tokens')
        if 'total_characters' in u:
            counters(u,['total_characters']);require(u['total_characters']==0,'unhandled_character_charge')
        for name,key,ceiling in [('prompt_tokens_details','cached_tokens',inp),('completion_tokens_details','reasoning_tokens',out)]:
            if name in u:
                require(type(u[name]) is dict and set(u[name])=={key},'unhandled_token_detail')
                counters(u[name],[key]);require(u[name][key]<=ceiling,'token_detail_exceeds_total')
    q=row['quote']
    token=(inp*Decimal(q['input_rate_per_million_usd'])+out*Decimal(q['output_rate_per_million_usd']))/1000000
    estimated=(token*Decimal('1.30')+Decimal('.01')).quantize(Decimal('.000001'),rounding=ROUND_CEILING)
    within=(inp<=q['input_scenario_tokens'] and out<=q['billed_output_scenario_tokens']
            and estimated<=Decimal(q['conservative_reservation_scenario_usd']))
    return {'state':'consistent_conservative_estimate' if within else 'outside_reserved_scenario','input_tokens':inp,'billed_output_tokens':out,
            'token_estimate_usd':str(token),'estimated_exposure_usd':str(estimated),
            'estimate_micro':int(estimated*1000000),'raw_usage':deepcopy(u),
            'reasoning_counted_twice':False,'cached_discount_applied':False,'invoice_verified':False}


def evaluate(row, status, raw):
    plan=prep.load();expected=next((r for r in plan['planned_reviews'] if r['position']==row.get('position')),None)
    require(row==expected,'fixed_request_drift')
    require(type(raw) is bytes and type(status) is int,'exact_capture_required')
    result={'adapter':VERSION,'state':'rejected','raw_sha256':hashlib.sha256(raw).hexdigest(),
            'http_status':status,'review':None,'component_result':None,'accounting':None,
            'review_error':None,'accounting_error':None,'stop':True,'actual_charges_unknown':True,
            'canonical_score':None,'category_score':None,'adopted':False}
    try:
        data=prep.strict_json(raw,2097152);require(type(data) is dict,'response_object_required');finite_json(data)
    except (ValueError,TypeError,UnicodeError,RecursionError):
        result['review_error']='invalid_response_json';result['accounting_error']='unknown_usage';return result
    try:result['accounting']=account(row,data)
    except (ValueError,TypeError,KeyError):result['accounting_error']='usage_or_fees_unclassified'
    try:
        require(status==200,'http_failure');require(data.get('model')==row['model'],'wrong_model')
        text=original_wire._text(row['judge'],data)
        sample=next(s for s in plan['samples'] if s['sample_id']==row['sample_id'])
        result['review']=prep.decode(sample,row['judge'],text.encode())
        result['component_result']=prep.evaluate_review(sample['sample_id'],row['judge'],text.encode())
        result['state']='accepted'
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError):result['review_error']='provider_or_review_contract_rejected'
    result['stop']=(result['state']!='accepted' or result['accounting'] is None
                    or result['accounting']['state']!='consistent_conservative_estimate')
    return result
