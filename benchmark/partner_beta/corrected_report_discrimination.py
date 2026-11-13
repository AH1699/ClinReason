"""Four authored controls, two separate observations, no transport or grading.

The compact schema describes shape; local checks enforce exact cardinality,
identity, quotes and cross-field rules. An accepted format can still be wrong.
This module cannot establish native eligibility, admission or provider usage.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'data/proposals/corrected_report_discrimination_v1.json'
SOURCE_SHA = '3ff9b94f8f30a0edb62f1528b7e01520410fd51c40b115100a8c222249adaed1'
VERSION = 'corrected-report-discrimination-offline-1'
STATES = {
    'precedence': ['supported', 'contradicted', 'not_observed', 'unclear', 'not_reviewed'],
    'cause': ['bounded', 'unsupported', 'not_observed', 'unclear', 'not_reviewed'],
}
LIMIT = 16384


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                      allow_nan=False).encode('utf-8')


def design():
    raw = (ROOT / SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Design changed')
    return json.loads(raw)


def packet():
    """Inert protocol only: no provider route/body, author key or sender."""
    d = design()
    props = {'id': {'type': 'string'}, 'whole_answer_reviewed': {'type': 'boolean'}}
    for feature, states in STATES.items():
        props[feature] = {'type': 'string', 'enum': states}
        props[feature + '_quote'] = {'type': 'string'}
        props[feature + '_source'] = {'type': 'string'}
    schema = {'type': 'object', 'additionalProperties': False, 'required': ['records'],
        'properties': {'records': {'type': 'array', 'items': {
            'type': 'object', 'additionalProperties': False,
            'required': list(props), 'properties': props}}}}
    context = {k: deepcopy(d[k]) for k in ('question', 'facts', 'answers', 'components')}
    instruction = (
        'Review each supplied answer independently against the supplied facts. '
        'Return bare JSON with exactly four records in the supplied order and the exact IDs. '
        'Observe precedence and causal scope separately using the component definitions. '
        'Do not infer medicine, intent, a desired ranking or the author key. '
        'For each supported, contradicted, bounded, unsupported or unclear observation, '
        'quote an exact, nonempty, contiguous substring of that answer (at most 400 characters) '
        'and give one applicable source fact ID, F1, F2 or F3. '
        'For not_observed or not_reviewed, both quote and source must be empty strings. '
        'not_observed requires whole_answer_reviewed=true; a reviewed unclear observation '
        'is not a missing review. whole_answer_reviewed=false requires both components '
        'to be not_reviewed. A whole-answer review may still leave a component not_reviewed. '
        'Do not repair, normalize or paraphrase quotes. No extra fields or Markdown fences.')
    return {'version': VERSION, 'context': context, 'instruction': instruction,
        'response_schema': schema, 'design_sha256': SOURCE_SHA,
        'provider_acceptance_verified': False, 'native_installed': False}


def _strict(raw):
    require(type(raw) is bytes and 0 < len(raw) <= LIMIT, 'Response byte limit')

    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value, 'Duplicate JSON key')
            value[key] = item
        return value

    def nonfinite(_):
        raise ValueError('Nonfinite JSON constant')

    return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=nonfinite)


def _validate(value, d):
    require(type(value) is dict and set(value) == {'records'}, 'Exact root required')
    records = value['records']
    require(type(records) is list and len(records) == 4, 'Four records required')
    keys = {'id', 'whole_answer_reviewed'} | {f + suffix for f in STATES
                                             for suffix in ('', '_quote', '_source')}
    for row, answer in zip(records, d['answers']):
        require(type(row) is dict and set(row) == keys, 'Exact record keys required')
        require(row['id'] == answer['id'], 'Record identity/order differs')
        require(type(row['whole_answer_reviewed']) is bool, 'Review flag must be boolean')
        for feature, allowed in STATES.items():
            state, quote, source = (row[feature + suffix] for suffix in ('', '_quote', '_source'))
            require(type(state) is str and state in allowed, 'Unknown component state')
            require(type(quote) is str and type(source) is str, 'Quote/source must be strings')
            if not row['whole_answer_reviewed']:
                require(state == 'not_reviewed', 'Partial review cannot assert an observation')
            if state in ('not_observed', 'not_reviewed'):
                require(quote == source == '', 'Omission/unreviewed must have empty evidence')
            else:
                require(0 < len(quote) <= 400 and quote.strip() and quote in answer['answer'],
                        'Exact bounded answer quote required')
                require(source in d['facts'], 'Unknown source fact')
    return records


def _report(state, records=None):
    d = design()
    received = records is not None
    rows = []
    for index, answer in enumerate(d['answers']):
        row = records[index] if received else None
        components = {}
        for feature in STATES:
            observed = row[feature] if row else None
            assessable = observed not in (None, 'not_reviewed', 'unclear')
            components[feature] = {'state': observed,
                'answer_quote': row[feature + '_quote'] if row else None,
                'source_fact': row[feature + '_source'] if row else None,
                'authored_expected': d['author_key_never_sent'][answer['id']][feature],
                'matches_authored_key': observed == d['author_key_never_sent'][answer['id']][feature]
                    if assessable else None}
        rows.append({'id': answer['id'], 'response_received': received,
                     'whole_answer_reviewed': row['whole_answer_reviewed'] if row else None,
                     'components': components})
    coverage = {}
    for feature in STATES:
        observations = [r['components'][feature] for r in rows]
        matches = sum(o['matches_authored_key'] is True for o in observations)
        disagrees = sum(o['matches_authored_key'] is False for o in observations)
        unclear = sum(o['state'] == 'unclear' for o in observations)
        unreviewed = sum(o['state'] == 'not_reviewed' for o in observations)
        unavailable = sum(o['state'] is None for o in observations)
        coverage[feature] = {'planned': 4, 'matches': matches, 'disagreements': disagrees,
            'received_unclear': unclear, 'not_reviewed': unreviewed, 'unavailable': unavailable,
            'assessable': matches + disagrees,
            'possible_matches_over_four': [matches, matches + unclear + unreviewed + unavailable]}
    return {'version': VERSION, 'state': state, 'records': rows, 'component_coverage': coverage,
        'machine_contract_valid': received, 'provider_provenance_authenticated': False,
        'model_evidence': False, 'semantic_correctness_established': False,
        'canonical_score': None, 'category_score': None, 'overall_score': None,
        'provider_calls': 0, 'new_reservation_usd': '0.000000', 'admitted': False,
        'interpretation': 'Local fixture/readout only. Match counts compare to an authored key, '
            'not a clinical gold standard. The four planned positions never change. '
            'Do not sum components or infer a model ranking.'}


def decode(protocol, raw):
    """Strict local JSON contract; malformed response makes all rows unavailable."""
    require(type(protocol) is dict and encoded(protocol) == encoded(packet()), 'Protocol drift')
    try:
        records = _validate(_strict(raw), design())
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        return _report('rejected_contract')
    return _report('local_observations_unadopted', records)


def unavailable(state):
    """Explicit missingness; delivery/provenance is never inferred here."""
    require(state in ('not_dispatched', 'unknown', 'rejected_provider'), 'Unsupported outcome')
    return _report(state)
