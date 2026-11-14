"""Exact prospective Google envelope around the separate four-record contract.

Pure composition/decoding only. No provider, credential or ledger access.
"""
from copy import deepcopy
import hashlib

from . import corrected_report_discrimination as local
from . import action_observation_batch as prior

VERSION = 'corrected-report-wire-1'
MODEL = 'gemini-3.8-flash'
SPEC_PATH, SPEC_SHA256 = local.SOURCE, local.SOURCE_SHA
wire, inherited, q = prior.wire, prior.inherited, prior.q


def compose():
    packet = local.packet()
    body = {'model': MODEL, 'input': local.encoded(packet['context']).decode(),
        'system_instruction': packet['instruction'], 'store': False, 'stream': False,
        'generation_config': {'max_output_tokens': 8192, 'thinking_level': 'low'},
        'response_format': {'type': 'text', 'mime_type': 'application/json', 'schema': packet['response_schema']}}
    q.require(len(wire.encoded(body)) < 32768, 'Request exceeds finite input byte scenario')
    return {'version': VERSION, 'provider': 'google', 'model': MODEL, 'body': body,
        'endpoint': wire.ENDPOINTS['google'], 'headers_without_auth': {'Content-Type': 'application/json',
        'Api-Revision': '2026-05-20'}, 'body_sha256': hashlib.sha256(wire.encoded(body)).hexdigest(),
        'local_packet': packet, 'dispatch_authorized': False}


def _empty(request, state):
    q.require(wire.encoded(request) == wire.encoded(compose()), 'Corrected-report request drift')
    report = local.unavailable(state if state in ('not_dispatched', 'unknown') else 'rejected_provider')
    return {'version': VERSION, 'state': state, 'component_report': report,
        'coverage': {'planned_records': 4, 'valid_records': 0, 'unavailable_records': 4},
        'machine_checkable': False, 'usage': None, 'usage_state': 'unknown',
        'usage_model_attributable': False, 'unclassified_usage_fields': [],
        'usage_within_planning_bounds': False, 'raw_sha256': None, 'failure_layer': None,
        'canonical_score': None, 'category_score': None, 'historical_regrade': False,
        'provenance_authenticated': False}


def unavailable(request, state):
    q.require(state in ('not_dispatched', 'unknown'), 'Explicit unavailable state required')
    return _empty(request, state)


def decode(request, http_status, raw):
    out = _empty(request, 'rejected_response')
    out['raw_sha256'] = hashlib.sha256(raw).hexdigest() if type(raw) is bytes else None
    layer = 'response_json'
    try:
        data = inherited._strict(raw)
        q.require(type(data) is dict, 'Provider response object required')
        try:
            out['usage'] = wire._usage('google', data)
            out['usage_state'] = 'reported_totals_consistent_not_invoice'
            out['unclassified_usage_fields'] = sorted(set(out['usage']) - set(prior.USAGE_FIELDS))
        except ValueError:
            pass
        layer = 'provider_envelope'
        q.require(type(http_status) is int and http_status == 200 and data.get('model') == MODEL,
                  'Exact successful model required')
        layer = 'token_usage'
        q.require(out['usage'] is not None, 'Usage unavailable')
        out['usage_model_attributable'] = True
        usage = out['usage']
        out['usage_within_planning_bounds'] = (usage['total_input_tokens'] <= 32768 and
            usage['total_output_tokens'] + usage['total_thought_tokens'] <= 8192)
        q.require(out['usage_within_planning_bounds'], 'Out-of-scenario usage')
        layer = 'provider_envelope'
        text = wire._text('google', data)
        layer = 'review_contract'
        report = local.decode(request['local_packet'], text.encode('utf-8'))
        q.require(report['machine_contract_valid'], 'Strict four-record contract failed')
        out.update(state='decoded_observations_unadopted', component_report=deepcopy(report),
            machine_checkable=True, coverage={'planned_records': 4, 'valid_records': 4, 'unavailable_records': 0})
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        out['failure_layer'] = layer
    return out
