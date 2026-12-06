"""Existing accounting and strict review validation, with the new output contract."""
from copy import deepcopy
from decimal import Decimal
import base64
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from companions.category_boundary_v1.bridge import native_shape
from companions.cache_usage_v1 import accounting
from . import protocol
from .common import sha, require


def compile_review(original, prices, now):
    result = deepcopy(original)
    compiled = result['compiled_review']
    packet = protocol.upgrade(compiled['compact_packet']['parent'])
    settings = compiled['settings']
    body = wire._body(packet, settings)
    if result['provider'] == 'google':
        body['response_format']['schema'] = native_shape(packet['output_schema'])
    identity = sha({'binding': packet['binding_sha256'], 'body': body})
    compiled.update(compact_packet=packet, body=body, identity_sha256=identity)
    host = packet['parent']['host']
    semantic = sha({'role': 'prospective_evidence_entailment_diagnostic',
        'protocol_version': protocol.VERSION, 'output_schema_sha256': sha(packet['output_schema']),
        'settings': settings, 'instruction_sha256': wire.digest(packet['instruction'].encode()),
        'model': settings['model'], **{k:host[k] for k in ('answer','anchor','definition','context','language')}})
    raw = wire.encoded(body)
    q = wire.quote(settings, prices, now)
    require(len(raw) + 4096 <= q['input_scenario_tokens'], 'Whole payload exceeds scenario')
    result.update(id=identity, logical=sha({'semantic': semantic, 'protocol': protocol.VERSION}),
        semantic=semantic, payload_sha256=wire.digest(raw), body=body,
        request_bytes_base64=base64.b64encode(raw).decode(), quote=q,
        quote_micro=int(Decimal(q['conservative_reservation_scenario_usd']) * 1000000))
    return result


def capture(request, status, raw, complete):
    require(type(raw) is bytes and len(raw) <= wire.LIMIT+1 and type(complete) is bool,
            'Bounded raw capture')
    require(type(status) is int and 100 <= status <= 599 and (len(raw) <= wire.LIMIT or not complete), 'Bounded envelope')
    e = dict(outcome='unknown', review_receipt=None, accounting=None,
             validation_error=None, accounting_error=None, actual_charges_unknown=True,
             hold_release_authorized=False)
    data = None
    try:
        data = wire.strict_json(raw, wire.LIMIT)
        wire.usage.finite_json(data)
        e['accounting'] = accounting.account({'judge': request['provider'], 'model': request['model'], 'quote': request['quote']}, data)
    except (ValueError, TypeError, KeyError, ArithmeticError, UnicodeError, RecursionError):
        e['accounting_error'] = 'usage_or_fees_unclassified'
    known = complete and e['accounting'] is not None and e['accounting']['state'] == 'consistent_conservative_estimate'
    if known: e['outcome'] = 'rejected'
    try:
        require(complete and status == 200 and isinstance(data, dict) and data.get('model') == request['model'], 'Complete matching envelope')
        text = wire.usage.original_wire._text(request['provider'], data)
        receipt = protocol.validate(request['compiled_review'], text.encode())
        if known:
            e['review_receipt'] = receipt
            e['outcome'] = 'accepted'
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError, RecursionError) as exc:
        e['validation_error'] = str(exc)[:200] if isinstance(exc, ValueError) else type(exc).__name__
    e['accounting_known'] = known
    # One attempt per planned review. A known format rejection does not resend
    # itself or prevent independent planned reviews; uncertainty closes the unit.
    e['can_continue'] = known and status == 200
    return dict(format=protocol.VERSION+'-capture', request_id=request['id'],
                request_body_sha256=request['payload_sha256'], http_status=status,
                complete=complete, raw_base64=base64.b64encode(raw).decode(),
                raw_sha256=wire.digest(raw), evaluation=e)
