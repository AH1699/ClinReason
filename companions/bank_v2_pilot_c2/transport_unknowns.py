"""Qualify only witnessed sends that failed to obtain a complete HTTP response."""
from .common import FIELDS

OUTCOME='transport_unknown'
FAILURES={'AbsoluteTransportDeadline','TimeoutError','ConnectionResetError','ConnectionAbortedError',
          'BrokenPipeError','RemoteDisconnected','IncompleteRead','SSLEOFError'}


def evidence(request,status,raw,complete,proof):
    if complete is not False or type(proof) is not dict:return None
    if proof.get('version')!='sent-http-witness-v1' or proof.get('request_send_completed') is not True:return None
    if proof.get('complete_http_response_seen') is not False:return None
    if any(proof.get(k)!=request[k] for k in FIELDS):return None
    reason=proof.get('reason');error=proof.get('error_class')
    if reason=='transport_exception':
        if error not in FAILURES:return None
    elif reason=='short_http_body':
        if error is not None or type(status) is not int or not 100<=status<=599:return None
        if type(proof.get('expected_body_bytes')) is not int or proof['expected_body_bytes']<=len(raw):return None
        if proof.get('received_body_bytes')!=len(raw) or proof.get('within_response_limit') is not True:return None
    else:return None
    return {**proof,'full_reserve_required':True,'never_resend':True,'actual_charge_unknown':True}
