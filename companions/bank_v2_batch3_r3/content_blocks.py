"""Prospective Google safety-block shape only; shared sealed classifier untouched."""
from benchmark.partner_beta import unified_provider_bridge_v1 as wire


def google_safety_evidence(request,status,raw,complete):
    if request.get('provider')!='google' or complete is not True or type(status) is not int or status!=400:
        return None
    if type(raw) is not bytes or len(raw)>wire.LIMIT:return None
    try:data=wire.strict_json(raw,wire.LIMIT)
    except (ValueError,TypeError,UnicodeError,RecursionError):return None
    if type(data) is not dict or type(data.get('error')) is not dict or data['error'].get('code')!='safety':return None
    if data.get('model',request['model'])!=request['model']:return None
    def excluded(value):
        if isinstance(value,dict):
            return any('usage' in k.lower() or k.lower() in (
                'total_tokens','prompt_tokens','completion_tokens','input_tokens','output_tokens',
                'answer','answers','content','contents','candidate','candidates','text','steps','choices','output','outputs'
            ) or excluded(v) for k,v in value.items())
        return isinstance(value,list) and any(excluded(v) for v in value)
    if excluded(data):return None
    return {'provider':'google','code':'safety','status':400,'complete_http_response':True,
            'usage_answer_content_candidate_fields_absent':True,'actual_charge_unknown':True,
            'full_reserve_required':True,'never_resend':True,'prospective_revision':3}
