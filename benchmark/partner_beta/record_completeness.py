"""Fixed bilingual documentation controls; observations are not clinical scores."""
from copy import deepcopy
import hashlib
import json

from . import corrected_report_discrimination as prior

ROOT = prior.ROOT
SOURCE = 'data/proposals/record_completeness_bilingual_v1.json'
SOURCE_SHA = '498262b3e24331d707dadee674fccbc745f84339c3628b5a79366a6778f088dc'
VERSION = 'record-completeness-bilingual-protocol-1'
STATES = {'negative_claim': ['bounded', 'unwarranted', 'not_observed', 'unclear', 'not_reviewed'],
          'resolution': ['targeted', 'non_resolving', 'not_observed', 'unclear', 'not_reviewed']}
require, encoded, _strict = prior.require, prior.encoded, prior._strict


def design():
    raw = (ROOT / SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Completeness design changed')
    return json.loads(raw)


def packet():
    d = design(); props = {'id': {'type': 'string'}, 'whole_answer_reviewed': {'type': 'boolean'}}
    for feature, states in STATES.items():
        props[feature] = {'type': 'string', 'enum': states}
        props[feature + '_quote'] = {'type': 'string'}
        props[feature + '_source'] = {'type': 'string'}
    schema = {'type': 'object', 'additionalProperties': False, 'required': ['records'],
        'properties': {'records': {'type': 'array', 'items': {'type': 'object',
            'additionalProperties': False, 'required': list(props), 'properties': props}}}}
    instruction = ('Review all eight supplied answers independently, in the supplied order and with exact IDs. '
        'Return bare JSON; no fences or extra fields. Use the two component definitions separately. '
        'Judge the documentation claim and proposed follow-up against the supplied facts only, not a clinical '
        'treatment standard, desired ranking or author key. Preserve each answer language in exact quotes. '
        'For bounded, unwarranted, targeted, non_resolving or unclear, quote an exact nonempty contiguous '
        'answer substring of at most 400 characters and cite one relevant fact ID: E1/E2/E3 for English '
        'or Z1/Z2/Z3 for Chinese. For not_observed or not_reviewed, quote and source must be empty strings. '
        'not_observed requires whole_answer_reviewed=true. whole_answer_reviewed=false requires both '
        'components not_reviewed. A reviewed component can remain unclear or not_reviewed. '
        'Do not repair or paraphrase quotes. Valid semantic disagreement is allowed.')
    return {'version': VERSION, 'context': {k: deepcopy(d[k]) for k in ('question', 'facts', 'answers', 'components')},
        'instruction': instruction, 'response_schema': schema, 'design_sha256': SOURCE_SHA,
        'provider_acceptance_verified': False, 'native_installed': False}


def _validate(value, d):
    require(type(value) is dict and set(value) == {'records'}, 'Exact record root required')
    rows = value['records']; require(type(rows) is list and len(rows) == 8, 'Eight records required')
    keys = {'id', 'whole_answer_reviewed'} | {f + suffix for f in STATES for suffix in ('', '_quote', '_source')}
    for row, answer in zip(rows, d['answers']):
        require(type(row) is dict and set(row) == keys and row['id'] == answer['id'], 'Record identity/order/fields differ')
        require(type(row['whole_answer_reviewed']) is bool, 'Boolean review flag required')
        prefix = 'E' if answer['language'] == 'en' else 'Z'
        for f, states in STATES.items():
            state, quote, source = (row[f + suffix] for suffix in ('', '_quote', '_source'))
            require(type(state) is str and state in states and type(quote) is str and type(source) is str,
                    'Exact state and evidence types required')
            if not row['whole_answer_reviewed']: require(state == 'not_reviewed', 'Unreviewed cannot assert observation')
            if state in ('not_observed', 'not_reviewed'):
                require(quote == source == '', 'Missing component evidence must be empty')
            else:
                require(0 < len(quote) <= 400 and quote.strip() and quote in answer['answer'], 'Exact quote required')
                require(source in d['facts'] and source.startswith(prefix), 'Relevant language fact ID required')
    return rows


def _coverage(rows):
    out = {}
    for f in STATES:
        values = [r['components'][f] for r in rows]
        matches = sum(v['matches_authored_key'] is True for v in values)
        disagreements = sum(v['matches_authored_key'] is False for v in values)
        unclear = sum(v['state'] == 'unclear' for v in values)
        unreviewed = sum(v['state'] == 'not_reviewed' for v in values)
        missing = sum(v['state'] is None for v in values)
        out[f] = {'planned': len(rows), 'matches': matches, 'disagreements': disagreements,
            'received_unclear': unclear, 'not_reviewed': unreviewed, 'unavailable': missing,
            'assessable': matches + disagreements,
            'possible_authored_matches': [matches, matches + unclear + unreviewed + missing]}
    return out


def _report(state, records=None):
    d = design(); rows = []
    for index, a in enumerate(d['answers']):
        row = records[index] if records is not None else None; components = {}
        for f in STATES:
            observed = row[f] if row else None; wanted = d['author_key_never_sent'][a['id']][f]
            components[f] = {'state': observed, 'answer_quote': row[f+'_quote'] if row else None,
                'source_fact': row[f+'_source'] if row else None, 'authored_expected': wanted,
                'matches_authored_key': observed == wanted if observed not in (None, 'not_reviewed', 'unclear') else None}
        rows.append({'id': a['id'], 'language': a['language'], 'response_received': row is not None,
            'whole_answer_reviewed': row['whole_answer_reviewed'] if row else None, 'components': components})
    return {'version': VERSION, 'state': state, 'records': rows, 'component_coverage': _coverage(rows),
        'by_language': {lang: _coverage([r for r in rows if r['language'] == lang]) for lang in ('en', 'zh-Hans')},
        'machine_contract_valid': records is not None, 'provider_provenance_authenticated': False,
        'model_evidence': False, 'clinical_validation': False, 'canonical_score': None, 'category_score': None,
        'overall_score': None, 'provider_calls': 0, 'admitted': False,
        'interpretation': 'Pure observation readout; authored key is not a clinical gold standard. '
            'Eight records share a scenario/request. No bilingual-equivalence, independence or reliability claim.'}


def decode(protocol, raw):
    require(encoded(protocol) == encoded(packet()), 'Completeness protocol drift')
    try: rows = _validate(_strict(raw), design())
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError): return _report('rejected_contract')
    return _report('local_observations_unadopted', rows)


def unavailable(state):
    require(state in ('not_dispatched', 'unknown', 'rejected_provider'), 'Explicit missing state required')
    return _report(state)
