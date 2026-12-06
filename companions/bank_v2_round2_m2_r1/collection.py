"""Original Batch1 validation with usage-first accounting, without grade salvage.

The preserved output_reliability_v1 collection extracts a proposed grade after
rejection. R1 reuses its exact protocol/validator, not that extraction branch.
"""
import base64
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from companions.cache_usage_v1 import accounting
from companions.output_reliability_v1 import protocol, review
from .common import require
from . import tuple_contract


def capture(request,status,raw,complete):
    require(type(raw) is bytes and len(raw)<=wire.LIMIT+1 and type(complete) is bool,'Bounded raw capture')
    require(type(status) is int and 100<=status<=599 and (len(raw)<=wire.LIMIT or not complete),'Bounded envelope')
    e=dict(outcome='unknown',review_receipt=None,accounting=None,validation_error=None,
           accounting_error=None,actual_charges_unknown=True,hold_release_authorized=False)
    data=None
    try:
        data=wire.strict_json(raw,wire.LIMIT);wire.usage.finite_json(data)
        e['accounting']=accounting.account({'judge':request['provider'],'model':request['model'],'quote':request['quote']},data)
    except (ValueError,TypeError,KeyError,ArithmeticError,UnicodeError,RecursionError):
        e['accounting_error']='usage_or_fees_unclassified'
    known=complete and e['accounting'] is not None and e['accounting']['state']=='consistent_conservative_estimate'
    if known:e['outcome']='rejected'
    try:
        require(complete and status==200 and isinstance(data,dict) and data.get('model')==request['model'],'Complete matching envelope')
        text=wire.usage.original_wire._text(request['provider'],data)
        version=request['compiled_review']['compact_packet']['version']
        require(version in (tuple_contract.VERSION,protocol.VERSION),'Sealed output contract required')
        receipt=(tuple_contract.validate if version==tuple_contract.VERSION else review.validate)(request['compiled_review'],text.encode())
        if known:e.update(review_receipt=receipt,outcome='accepted')
    except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,RecursionError) as exc:
        e['validation_error']=str(exc)[:200] if isinstance(exc,ValueError) else type(exc).__name__
    e.update(accounting_known=known,can_continue=known and status==200)
    return dict(format=request['compiled_review']['compact_packet']['version']+'-capture',request_id=request['id'],
        request_body_sha256=request['payload_sha256'],http_status=status,complete=complete,
        raw_base64=base64.b64encode(raw).decode(),raw_sha256=wire.digest(raw),evaluation=e)
