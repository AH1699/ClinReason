"""Narrow, prospective exception. Never infer a block from prose or status alone."""
import base64
from .common import PROVIDERS
from companions.openrouter_candidate_v2 import bridge as wire

CODE='content_blocked'
OUTCOME='provider_content_block'


def evidence(request,status,raw,complete):
    if request['provider'] not in PROVIDERS or complete is not True or type(status) is not int or not 100<=status<=599:
        return None
    if type(raw) is not bytes or len(raw)>wire.LIMIT:return None
    try:data=wire.strict(raw)
    except (ValueError,TypeError,UnicodeError,RecursionError):return None
    if type(data) is not dict or type(data.get('error')) is not dict or data['error'].get('code')!=CODE:return None
    if data.get('model',request['model'])!=request['model']:return None
    if any(k in data for k in ('steps','choices','outputs','output','answer')):return None
    def has_usage(value):
        if isinstance(value,dict):
            return any('usage' in str(k).lower() or str(k).lower() in ('total_tokens','prompt_tokens','completion_tokens','input_tokens','output_tokens')
                or has_usage(v) for k,v in value.items())
        return isinstance(value,list) and any(has_usage(v) for v in value)
    if has_usage(data):return None
    return {'provider':request['provider'],'code':CODE,'complete_http_response':True,'usage_field_absent':True,
        'actual_charge_unknown':True,'full_reserve_required':True,'never_resend':True}


def capture(request,status,raw,complete):
    proof=evidence(request,status,raw,complete)
    if proof is None:return None
    return {'saved':{'format':'provider-content-block-v1','request_id':request['id'],
        'request_body_sha256':request['payload_sha256'],'http_status':status,'complete':complete,
        'raw_base64':base64.b64encode(raw).decode(),'raw_sha256':wire.digest(raw),'block_evidence':proof},
        'outcome':OUTCOME,'cost':None,'format_reject':False,'transport_error':False,'answer':None,'review':None}
