"""Pure Google/MiniMax envelope bridge, costing and exact-byte replay.

No network, credentials, provider SDK, native admission, retries or hold release.
Uses the project's preserved response dialect; live API/price readiness is a
separate bound-plan gate. A supplied price sheet is not an invoice or independent
verification that the prices are currently published.
"""
from copy import deepcopy
from decimal import Decimal, InvalidOperation, ROUND_CEILING
import base64
import hashlib
import json
import math

from . import unified_collector_v1 as collector
from . import unified_scoring_v1 as scoring
from . import broader_response as usage
from .adapter import strict_json
from .unified_scoring_design_v1 import require

VERSION = 'unified-provider-bridge-v1'
LIMIT = 2097152
ENDPOINTS = {'google': 'https://generativelanguage.googleapis.com/v1beta/interactions',
             'minimax': 'https://api.minimax.io/v1/chat/completions'}
PRICE_URLS = {'google': 'https://aistudio.google.com/docs/pricing',
              'minimax': 'https://platform.minimax.io/docs/pricing/overview'}


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _hash(value):
    return type(value) is str and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_settings(settings):
    provider = settings['provider']
    require(provider in ENDPOINTS and type(settings['model']) is str and settings['model'].strip(), 'Explicit supported provider/model')
    require(settings['service_tier'] == 'standard', 'Only standard-tier scenario supported')
    if provider == 'google':
        collector.exact(settings, ('provider', 'model', 'service_tier', 'api_revision', 'generation_config'))
        require(settings['api_revision'] == '2026-05-20', 'Unreviewed Google response dialect')
        g = settings['generation_config']
        collector.exact(g, ('max_output_tokens', 'temperature', 'thinking_level'))
        require(type(g['max_output_tokens']) is int and 0 < g['max_output_tokens'] <= 8192,
                'Bounded output scenario required')
        require(_number(g['temperature']) and 0 <= g['temperature'] <= 2 and g['thinking_level'] == 'low',
                'Unreviewed generation settings')
        return g['max_output_tokens']
    collector.exact(settings, ('provider', 'model', 'service_tier', 'max_completion_tokens',
                              'temperature', 'thinking', 'reasoning_split'))
    require(type(settings['max_completion_tokens']) is int and 0 < settings['max_completion_tokens'] <= 32768,
            'Bounded output scenario required')
    require(_number(settings['temperature']) and 0 <= settings['temperature'] <= 2
            and settings['thinking'] == {'type': 'adaptive'} and settings['reasoning_split'] is True,
            'Unreviewed generation settings')
    return settings['max_completion_tokens']


def quote(settings, prices, now):
    out = validate_settings(settings)
    require(_number(now) and _number(prices['observed_at']) and _number(prices['expires_at'])
            and prices['observed_at'] <= now < prices['expires_at']
            and 0 < prices['expires_at'] - prices['observed_at'] <= 86400, 'Finite unexpired price scenario required')
    require(prices['evidence_kind'] in ('authored_offline_fixture', 'saved_public_price_evidence'), 'Explicit price evidence kind')
    rate = prices['rates'][settings['provider']]
    require(rate['model'] == settings['model'] and rate['source_url'].split('#')[0] == PRICE_URLS[settings['provider']]
            and _hash(rate['source_sha256']), 'Bound model and price-source reference required')
    values = []
    for field in ('input_rate_per_million_usd', 'output_rate_per_million_usd'):
        v = rate[field]
        require(type(v) is str, 'Decimal price strings required')
        try: d = Decimal(v)
        except InvalidOperation as exc: raise ValueError('Invalid price') from exc
        require(d.is_finite() and 0 < d <= 1000, 'Nonpositive, nonfinite or unreviewed price scenario')
        values.append(d)
    inp = 65536
    token = (inp * values[0] + out * values[1]) / 1000000
    reserve = (token * Decimal('1.30') + Decimal('.01')).quantize(Decimal('.000001'), rounding=ROUND_CEILING)
    return {'input_scenario_tokens': inp, 'billed_output_scenario_tokens': out,
            'input_rate_per_million_usd': str(values[0]), 'output_rate_per_million_usd': str(values[1]),
            'token_scenario_usd': str(token), 'conservative_reservation_scenario_usd': str(reserve),
            'hard_bound': False, 'invoice_verified': False}


def _body(packet, settings):
    # The schema is in the user text for both providers. Google additionally
    # receives its native schema setting; MiniMax is still locally validated.
    text = encoded({'benchmark': packet['payload'], 'output_contract': packet['output_schema']}).decode()
    if settings['provider'] == 'google':
        return {'model': settings['model'], 'store': False, 'stream': False, 'service_tier': 'standard',
                'generation_config': deepcopy(settings['generation_config']),
                'system_instruction': packet['instruction'], 'input': text,
                'response_format': {'type': 'text', 'mime_type': 'application/json', 'schema': deepcopy(packet['output_schema'])}}
    return {'model': settings['model'], 'stream': False, 'service_tier': 'standard',
            'max_completion_tokens': settings['max_completion_tokens'], 'temperature': settings['temperature'],
            'thinking': deepcopy(settings['thinking']), 'reasoning_split': True,
            'messages': [{'role': 'system', 'content': packet['instruction']}, {'role': 'user', 'content': text}]}


def prepare(plan, sources, settings_by_judge, prices, now):
    require(set(settings_by_judge) == set(plan['judges']), 'Exactly the planned judges')
    if prices['evidence_kind'] == 'authored_offline_fixture':
        require(plan['evidence_kind'] == 'authored_software_fixture', 'Fixture prices cannot prepare model evidence')
    requests = []
    for p in collector.packets(plan, sources):
        settings = settings_by_judge[p['judge']]
        require(scoring.sha(settings) == p['settings_sha256'] and settings['model'] == p['model'], 'Settings/model drift')
        q = quote(settings, prices, now); body = _body(p, settings); raw = encoded(body)
        require(len(raw) + 4096 <= q['input_scenario_tokens'], 'Payload exceeds conservative input scenario')
        requests.append({'id': p['id'], 'semantic': p['semantic'], 'logical': p['logical'],
                         'payload_sha256': digest(raw), 'collector_payload_sha256': p['payload_sha256'],
                         'provider': settings['provider'], 'model': settings['model'], 'judge': p['judge'],
                         'endpoint': ENDPOINTS[settings['provider']], 'packet': p, 'body': body,
                         'request_bytes_base64': base64.b64encode(raw).decode(), 'quote': q,
                         'quote_micro': int(Decimal(q['conservative_reservation_scenario_usd']) * 1000000)})
    require(len({r['payload_sha256'] for r in requests}) == len(requests), 'Duplicate provider request body')
    result = {'format': VERSION, 'plan': deepcopy(plan), 'sources': deepcopy(sources),
              'settings_by_judge': deepcopy(settings_by_judge), 'price_evidence': deepcopy(prices),
              'prepared_at': now, 'requests': requests, 'maximum_calls': len(requests),
              'reservation_scenario_micro': sum(r['quote_micro'] for r in requests),
              'native_admission_ready': False, 'source_hashes_are_not_provider_authentication': True}
    result['bundle_sha256'] = scoring.sha(result)
    return result


def verify(bundle):
    require(bundle == prepare(bundle['plan'], bundle['sources'], bundle['settings_by_judge'],
                              bundle['price_evidence'], bundle['prepared_at']), 'Prepared provider bundle changed')


def _evaluate(bundle, request, status, raw, complete):
    result = {'outcome': 'rejected', 'review_receipt': None, 'accounting': None,
              'accounting_error': None, 'stop_reasons': [], 'can_continue': False,
              'accounting_is_provisional': not complete,
              'actual_charges_unknown': True, 'hold_release_authorized': False}
    def unavailable(state, reason):
        result['outcome'] = state
        result['review_receipt'] = {'packet_id': request['id'], 'payload_sha256': request['collector_payload_sha256'],
                                   'state': state, 'reason': reason}
    data = None
    try:
        data = strict_json(raw, LIMIT); usage.finite_json(data)
        require(type(data) is dict, 'Response object required')
    except (ValueError, TypeError, UnicodeError, RecursionError):
        data = None
        result['accounting_error'] = 'unavailable_or_invalid_usage'
    if data is not None and type(data) is dict:
        try:
            result['accounting'] = usage.account({'judge': request['provider'], 'model': request['model'], 'quote': request['quote']}, data)
        except (ValueError, TypeError, KeyError, ArithmeticError):
            result['accounting_error'] = 'usage_or_fees_unclassified'
    if not complete:
        unavailable('unknown', 'Incomplete provider capture; delivery or result remains uncertain')
        result['stop_reasons'].append('incomplete_capture')
    elif status != 200 or data is None or type(data) is not dict or data.get('model') != request['model']:
        unavailable('rejected', 'Provider envelope failed status, model or JSON validation')
        result['stop_reasons'].append('provider_envelope_rejected')
    else:
        try:
            text = usage.original_wire._text(request['provider'], data)
            result['review_receipt'] = collector.capture(bundle['plan'], request['packet'], text.encode())
            result['outcome'] = result['review_receipt']['state']
            if result['outcome'] != 'accepted': result['stop_reasons'].append('review_contract_rejected')
        except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
            unavailable('rejected', 'Provider final-output contract rejected; no review text repaired')
            result['stop_reasons'].append('provider_output_rejected')
    if result['accounting'] is None: result['stop_reasons'].append('unknown_accounting')
    elif result['accounting']['state'] != 'consistent_conservative_estimate':
        result['stop_reasons'].append('outside_reserved_scenario')
    result['can_continue'] = not result['stop_reasons']
    return result


def capture(bundle, request_id, status, raw, complete=True):
    verify(bundle)
    require(type(status) is int and 100 <= status <= 599 and type(raw) is bytes
            and len(raw) <= LIMIT + 1 and type(complete) is bool, 'Exact bounded HTTP capture required')
    require(len(raw) <= LIMIT or not complete, 'Oversize response cannot be complete')
    request = next((r for r in bundle['requests'] if r['id'] == request_id), None)
    require(request is not None, 'Unknown request identity')
    result = {'format': VERSION + '-capture', 'bundle_sha256': bundle['bundle_sha256'],
              'request_id': request_id, 'request_body_sha256': request['payload_sha256'],
              'http_status': status, 'complete': complete, 'raw_sha256': digest(raw),
              'raw_base64': base64.b64encode(raw).decode(),
              'evaluation': _evaluate(bundle, request, status, raw, complete)}
    return result


def replay(bundle, captures):
    verify(bundle); seen = set(); receipts = []; counts = {}; known = 0; uncertain = 0; provisional = 0
    for saved in captures:
        ident = saved['request_id']
        require(ident not in seen, 'Duplicate captured request; never count twice'); seen.add(ident)
        actual = capture(bundle, ident, saved['http_status'], base64.b64decode(saved['raw_base64'], validate=True), saved['complete'])
        require(actual == saved, 'Saved envelope or derived outcome changed')
        e = actual['evaluation']; receipts.append(e['review_receipt']); counts[ident] = e['outcome']
        if e['accounting'] is None or e['accounting_is_provisional']:
            uncertain += 1
            if e['accounting'] is not None: provisional += e['accounting']['estimate_micro']
        else: known += e['accounting']['estimate_micro']
    projection = collector.project(bundle['plan'], bundle['sources'], receipts)
    return {'format': VERSION + '-replay', 'planned_requests': bundle['maximum_calls'],
            'captured_requests': len(captures), 'not_captured_requests': bundle['maximum_calls'] - len(captures),
            'outcomes': {r['id']: counts.get(r['id'], 'no_saved_capture') for r in bundle['requests']},
            'known_conservative_usage_estimate_micro': known, 'unknown_usage_captures': uncertain,
            'provisional_incomplete_capture_estimate_micro': provisional,
            'planned_reservation_scenario_micro': bundle['reservation_scenario_micro'],
            'scenario_is_not_an_actual_hold': True, 'actual_charges_unknown': True,
            'collector': projection, 'historical_scores_changed': False, 'provider_calls_made_by_replay': 0}


# Authored offline fixtures below are not real models, public price evidence or invoices.
def software_fixture():
    v = collector.example(); plan = v['plan']; settings = {}
    for judge, provider in zip(plan['judges'], ('google', 'minimax')):
        settings[judge] = {'provider': provider, 'model': provider + '-software-fixture', 'service_tier': 'standard'}
        if provider == 'google':
            settings[judge].update(api_revision='2026-05-20', generation_config={'max_output_tokens': 8192, 'temperature': 1, 'thinking_level': 'low'})
        else:
            settings[judge].update(max_completion_tokens=32768, temperature=1, thinking={'type': 'adaptive'}, reasoning_split=True)
        plan['judge_models'][judge] = settings[judge]['model']
        plan['judge_settings_sha256'][judge] = scoring.sha(settings[judge])
    plan = scoring.bind_plan(plan)
    prices = {'evidence_kind': 'authored_offline_fixture', 'observed_at': 100, 'expires_at': 1000,
              'rates': {provider: {'model': provider + '-software-fixture', 'source_url': PRICE_URLS[provider],
                                   'source_sha256': scoring.sha('software-only price source: ' + provider),
                                   'input_rate_per_million_usd': '0.75', 'output_rate_per_million_usd': '3.75'}
                        for provider in ('google', 'minimax')}}
    return prepare(plan, v['sources'], settings, prices, 101)


def software_envelope(request, level=3):
    p = request['packet']
    review = {'packet_id': p['id'], 'answer_sha256': p['payload']['answer_sha256'], 'whole_answer_reviewed': True,
              'criteria': {k: {'level': level, 'boundary_status': 'unresolved' if level is None else 'resolved',
                                'span_ids': ['s0'], 'rationale': 'Authored software observation, not clinical evidence.'} for k in p['payload']['criteria']},
              'critical_errors': {k: {'state': 'absent', 'span_ids': [], 'rationale': 'Software fixture stipulates absence.'}
                                  for k in p['payload']['critical_error_definitions']}}
    text = json.dumps(review)
    data = {'model': request['model'], 'service_tier': 'standard'}
    if request['provider'] == 'google':
        data.update(status='completed', steps=[{'type': 'model_output', 'content': [{'type': 'text', 'text': text}]}],
                    usage={'total_tokens': 140, 'total_input_tokens': 100, 'total_output_tokens': 30,
                           'total_thought_tokens': 10, 'total_cached_tokens': 0, 'total_tool_use_tokens': 0,
                           'input_tokens_by_modality': [{'modality': 'text', 'tokens': 100}]})
    else:
        data.update(object='chat.completion', choices=[{'finish_reason': 'stop', 'message': {'role': 'assistant', 'content': text}}],
                    usage={'prompt_tokens': 100, 'completion_tokens': 40, 'total_tokens': 140,
                           'completion_tokens_details': {'reasoning_tokens': 10}})
    return data


def rehearsal():
    """Complete authored envelope path; no calls, holds or model measurement."""
    bundle = software_fixture()
    captures = [capture(bundle, r['id'], 200, encoded(software_envelope(r))) for r in bundle['requests']]
    out = replay(bundle, captures)
    counts = {}
    for r in bundle['requests']:
        label = r['provider'] + '/' + r['packet']['scope'][1]
        counts[label] = counts.get(label, 0) + 1
    return {'origin': 'authored_provider_envelopes_not_model_output',
            'planned_requests': out['planned_requests'],
            'accepted_fixture_reviews': sum(v == 'accepted' for v in out['outcomes'].values()),
            'numeric_criterion_observations': out['collector']['numeric_criterion_observations'],
            'by_provider_language': counts, 'missing_fixture_captures': out['not_captured_requests'],
            'software_fixture_overall': out['collector']['result']['raw_overall'],
            'software_fixture_categories': out['collector']['result']['six_groups'],
            'same_record_reconciliation': out['collector']['result']['reconciles_exactly'],
            'fixture_conservative_usage_estimate_micro': out['known_conservative_usage_estimate_micro'],
            'fixture_reservation_scenario_micro': out['planned_reservation_scenario_micro'],
            'prices_are_authored_fixture_values': True, 'actual_new_calls': 0, 'actual_new_hold_micro': 0,
            'historical_scores_changed': False, 'measured_model_performance': False,
            'native_admission_ready': False, 'clinical_validation': False,
            'bundle_sha256': bundle['bundle_sha256'], 'capture_manifest_sha256': scoring.sha(captures)}


