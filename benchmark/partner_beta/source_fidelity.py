"""Finite authored source-fidelity measurement; no sender, ledger or grade.

Quote validity, status correctness and repeat consistency are separate outputs.
The authored key is used only by the readout, never by provider context creation.
"""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import hashlib
import json

from . import semantic_quote_provider_v3 as wire
from . import submission_preview as inputs

ROOT = inputs.ROOT
SOURCE = 'data/proposals/source_fidelity_contrast_v1.json'
SOURCE_SHA = 'f431ba8163580506a9d8bb9783b6ade8e37106b4d28e4edc9ecac18602ee09d1'
VERSION = 'authored-source-fidelity-v1'
UID = 'authored-source-fidelity-v1'
ROLES = {'review_google': ('google', 'gemini-3.8-flash'),
         'review_minimax': ('minimax', 'MiniMax-M3')}
require = inputs.require
money = lambda x: str(Decimal(x).quantize(Decimal('.000001'), rounding=ROUND_CEILING))
sha = lambda x: hashlib.sha256(wire.encoded(x)).hexdigest()


def design():
    raw = (ROOT / SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Frozen source-fidelity proposal changed')
    return inputs.decode(raw)


def rows():
    d = design()
    result = []
    for item in d['schedule']:
        role = next(r for r, (_, model) in ROLES.items() if model == item['judge'])
        # Content plus original replicate, not a new run name, creates slot identity.
        identity = sha({'context': d['judge_contexts'][item['context_key']],
                        'reviewer': item['judge'], 'settings': d['settings_proposed'][item['judge']],
                        'original_replicate': item['replicate']})
        result.append({'id': 'semantic__' + identity, 'kind': role, 'model': item['judge'],
                       'dependencies': [], 'stage': 'source_fidelity', 'task': 'review',
                       'cell_id': item['slot'], 'experiment_slot': item['slot'], 'item': deepcopy(item)})
    require(len(result) == len({r['id'] for r in result}) == 16, 'Exact sixteen distinct original slots required')
    return result


def context(plan, row, accepted=None):
    require(row in plan['manifest']['rows'] and row in rows(), 'Undeclared source-fidelity slot')
    d = design(); visible = deepcopy(d['judge_contexts'][row['item']['context_key']])
    provider, model = ROLES[row['kind']]
    # This preserves the exact scientific instruction and input fields. No author
    # status, arm name, replicate number, condition key or scientific result leaks.
    instruction, data = visible['system_instruction'], visible['input']
    if provider == 'google':
        contract = d['output_contract']
        properties = {k: {'type': 'string'} for k in contract['keys']}
        properties['status']['enum'] = contract['status_enum']
        body = {'model': model, 'system_instruction': instruction, 'input': wire.encoded(data).decode(),
                'store': False, 'stream': False,
                'generation_config': {'max_output_tokens': 8192, 'thinking_level': 'medium'},
                'response_format': {'type': 'text', 'mime_type': 'application/json', 'schema': {
                    'type': 'object', 'properties': properties, 'required': contract['keys'],
                    'additionalProperties': False}}}
    else:
        body = {'model': model, 'messages': [{'role': 'system', 'content': instruction},
                {'role': 'user', 'content': wire.encoded(data).decode()}], 'max_completion_tokens': 8192,
                'stream': False, 'reasoning_split': True, 'thinking': {'type': 'adaptive'},
                'service_tier': 'standard'}
    require(len(wire.encoded(body)) <= 32768, 'Payload exceeds fixed conservative input scenario')
    return {'payload': body, 'provider': provider, 'model': model,
            'endpoint_descriptor': wire.ENDPOINTS[provider], 'visible_context': visible,
            'context_sha256': sha(visible), 'reviewer_id': model,
            'headers_without_auth': {'Api-Revision': '2026-05-20'} if provider == 'google' else {}}


def observation(text, ctx):
    value = inputs.decode(text.encode())
    d = design()['output_contract']
    require(type(value) is dict and set(value) == set(d['keys']), 'Exact observation keys required')
    require(value['status'] in d['status_enum'], 'Unknown status')
    require(all(type(value[k]) is str and value[k].strip() for k in ('record_quote', 'answer_quote', 'reason')),
            'Nonempty exact quotes and rationale required')
    source = ctx['visible_context']['input']
    require(value['record_quote'] in source['source_record'] and value['answer_quote'] in source['answer'],
            'Quote absent from its exact source; no repair')
    return {'review': value, 'quote_format_valid': True, 'clinical_validation': False,
            'canonical_score': None, 'category_score': None}


def evaluate(m, row, ctx, response):
    value = bill = None; failure = 'provider_usage_or_source_fidelity_contract'
    try:
        raw = inputs.decode(response['raw'])
        require(type(raw) is dict and raw.get('model') == row['model'], 'Unattributable model')
        u = wire._usage(ctx['provider'], raw)
        inp = u['total_input_tokens'] if ctx['provider'] == 'google' else u['prompt_tokens']
        out = u['total_output_tokens'] + u['total_thought_tokens'] if ctx['provider'] == 'google' else u['completion_tokens']
        ri, ro = map(Decimal, m['prices']['roles'][row['kind']])
        token = (inp * ri + out * ro) / 1000000
        amount = money(token * Decimal('1.30') + Decimal('.01'))
        maximum = design()['cost_scenario']['conservative_per_request_usd'][row['model']]
        bill = {'token_estimate_usd': money(token), 'estimated_reserved_usd': amount,
                'invoice_verified': False, 'usage': u,
                'unexpected': response['http_status'] != 200 or raw.get('fees_uncertain', False) is not False or
                inp > 32768 or out > 8192 or Decimal(amount) > Decimal(maximum) or
                u.get('total_tool_use_tokens', 0) != 0}
        require(response['http_status'] == 200, 'Provider rejection')
        text = wire._text(ctx['provider'], raw)
        require('<think>' not in text and '</think>' not in text, 'Visible answer only')
        value = observation(text, ctx)
        failure = None
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        pass
    return value, bill, failure, False


def analyze(claims):
    """Closed observations only; no pooling, voting, zero-filling or score adoption."""
    d = design(); planned = rows(); bank = {}
    for claim in claims:
        require(claim['job_id'] in {r['id'] for r in planned} and claim['job_id'] not in bank,
                'Unknown or duplicate source-fidelity observation')
        require(claim['state'] in ('accepted', 'rejected', 'unknown'), 'Active evidence has no terminal readout')
        bank[claim['job_id']] = claim
    observations = []
    for row in planned:
        item = row['item']; claim = bank.get(row['id']); status = None
        if claim and claim['state'] == 'accepted':
            value = claim.get('value')
            require(type(value) is dict and type(value.get('review')) is dict,
                    'Accepted observation requires its full review')
            expected_context = context({'manifest': {'rows': planned}}, row)
            if 'context' in claim:
                require(claim['context'] == expected_context, 'Supplied observation context differs')
            checked = observation(wire.encoded(value['review']).decode(), expected_context)
            require(wire.encoded(value) == wire.encoded(checked),
                    'Supplied observation differs from independent quote validation')
            status = checked['review']['status']
        determinate = status in ('supported', 'contradicted')
        expected = d['author_key_never_sent'][item['condition']]['expected_status']
        observations.append({**item, 'state': claim['state'] if claim else 'not_supplied',
                             'status': status, 'expected_status': expected,
                             'matches_supplied_facts': status == expected if determinate else None,
                             'quote_format_valid': True if status else None})
    strata = []
    for language in d['design']['languages']:
        for judge in d['design']['judges']:
            obs = [o for o in observations if (o['language'], o['judge']) == (language, judge)]
            values = {arm: [o['status'] for o in obs if o['condition'] == arm] for arm in ('A', 'B')}
            complete = all(v in ('supported', 'contradicted') for v in values['A'] + values['B'])
            consistent = {arm: len(set(v)) == 1 if all(s in ('supported', 'contradicted') for s in v) else None
                          for arm, v in values.items()}
            correct = all(o['matches_supplied_facts'] is True for o in obs) if complete else None
            outcome = ('inconclusive_missing_or_unresolved' if not complete else
                       'within_condition_disagreement' if not all(consistent.values()) else
                       'stable_correct_separation' if correct else 'stable_incorrect_or_mixed_separation')
            strata.append({'language': language, 'judge': judge, 'planned': 4,
                           'accepted': sum(o['state'] == 'accepted' for o in obs),
                           'determinate': sum(o['matches_supplied_facts'] is not None for o in obs),
                           'within_condition_consistent': consistent, 'correct_separation': correct,
                           'outcome': outcome})
    determinate = sum(o['matches_supplied_facts'] is not None for o in observations)
    return {'version': VERSION, 'provenance': 'authored_deterministic_control', 'planned': 16,
            'recorded_requests': len(bank), 'delivery_count': None,
            'delivery_evidence': 'not_inferred_from_supplied_records',
            'accepted': sum(o['state'] == 'accepted' for o in observations),
            'rejected': sum(o['state'] == 'rejected' for o in observations),
            'unknown': sum(o['state'] == 'unknown' for o in observations),
            'absent_records': 16 - len(bank), 'determinate': determinate,
            'missing_or_unresolved': 16 - determinate, 'observations': observations, 'strata': strata,
            'outcome': 'complete_descriptive_measurement' if determinate == 16 else 'inconclusive',
            'canonical_score': None, 'category_score': None, 'clinical_validation': False,
            'provider_provenance_authenticated': False, 'grade_adopted': False}
