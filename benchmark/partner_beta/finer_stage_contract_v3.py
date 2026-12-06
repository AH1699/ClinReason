"""Prospective offline contract, not a scorer, run plan or provider adapter.

The immutable v2 validator retains evidence, anchor and safety semantics. Narrow
strict checks close the point-interval and stage-contract gaps before delegating.
No saved judgment is converted into a result of this version.
"""
from copy import deepcopy

from . import finer_pilot_v1 as v1
from . import finer_representation_v2 as v2
from .adapter import strict_json

VERSION = 'finer-stage-contract-v3-proposed'
TEMPLATE = 'data/proposals/finer_anchor_representation_v2_manifest.json'
TEMPLATE_SHA = '7fb8e855dd7dd3600c0f4008168a089e15f5232e5867cdcfccad50b43ae71fbb'
RULE = '''Stage and ordinal contract v3: all root and assessment fields are required, including arrays even when empty. For initial, review_flags must be exactly []. For update, review_flags must contain exactly two objects, in this exact order: safety, then revision. Each dimension occurs once; each object requires dimension, decision and a nonblank rationale. Decisions are no_distinct_failure, distinct_failure or unclear. Do not omit these reviews or replace them with numeric deductions.
Return one assessment per supplied criterion, in its exact supplied order, with its exact criterion_id. For anchorability unresolved, only unresolved_anchor or applicability_unknown is allowed, with null level and null ordinal_interval. For proposed_five_levels, only graded, unclear_evidence, anchor_boundary_unresolved or applicability_unknown is allowed. For graded, level must be an integer 0, 1, 2, 3 or 4 and ordinal_interval must be exactly [level, level]. For unclear_evidence, level is null and ordinal_interval is exactly two integers [low, high] with 0 <= low < high <= 4. For anchor_boundary_unresolved or applicability_unknown, level and ordinal_interval are null. JSON booleans, strings, fractional numbers and arrays of any other length are not integer intervals. Unresolved states never imply zero or an accepted point score. Keep all supplied anchors, evidence requirements, critical errors and safety semantics unchanged.'''


def dispatch(*args, **kwargs):
    raise PermissionError('Offline contract only; no admission, credentials, reservation or dispatch')


def _context(packet, supplements):
    v1.require(packet.get('scoring_stage') in ('initial', 'update'), 'Unknown stage')
    v1.require(type(supplements) is list and bool(supplements), 'Criteria required')
    identities = [s['criterion_id'] for s in supplements]
    v1.require(len(set(identities)) == len(identities), 'Duplicate supplied criterion')
    v1.require(all(s['anchorability'] in ('unresolved', 'proposed_five_levels') for s in supplements),
               'Unknown anchorability')


def schema(packet, supplements):
    """Provider-visible shape. Exact order/uniqueness and evidence stay local."""
    _context(packet, supplements)
    value = deepcopy(v1.schema(len(supplements)))
    value['properties']['protocol']['enum'] = [VERSION]
    value['properties']['packet_sha256']['enum'] = [v1.sha(packet)]
    flags = value['properties']['review_flags']
    flags['minItems'] = flags['maxItems'] = 0 if packet['scoring_stage'] == 'initial' else 2
    base = value['properties']['assessments']['items']
    branches = []
    no = {'type': 'string', 'enum': list(v2.NO_CONCERN)}
    real = {'type': 'string', 'pattern': v2.REAL_PATTERN}
    for s in supplements:
        states = ('unresolved_anchor', 'applicability_unknown') if s['anchorability'] == 'unresolved' else (
            'graded', 'unclear_evidence', 'anchor_boundary_unresolved', 'applicability_unknown')
        for state in states:
            for level in (range(5) if state == 'graded' else (None,)):
                branch = deepcopy(base)
                prop = branch['properties']
                prop['criterion_id']['enum'] = [s['criterion_id']]
                prop['state']['enum'] = [state]
                prop['level'] = {'type': 'null'} if level is None else {'type': 'integer', 'enum': [level]}
                prop['ordinal_interval'] = {'type': 'null'}
                if state in ('graded', 'unclear_evidence'):
                    prop['ordinal_interval'] = {'type': 'array', 'minItems': 2, 'maxItems': 2,
                        'items': {'type': 'integer', 'enum': [level] if level is not None else list(range(5))}}
                prop['boundary_concern'] = deepcopy(no if state == 'graded' else real if state in v2.REQUIRED
                                                   else {'anyOf': [no, real]})
                branches.append(branch)
    value['properties']['assessments']['items'] = {'anyOf': branches}
    return value


def validate(value, packet, supplements):
    _context(packet, supplements)
    v1.require(type(value) is dict and value.get('protocol') == VERSION, 'Exact prospective protocol required')
    flags = value.get('review_flags')
    expected = [] if packet['scoring_stage'] == 'initial' else ['safety', 'revision']
    v1.require(type(flags) is list and len(flags) == len(expected), 'Exact stage flag cardinality required')
    v1.require(all(type(f) is dict for f in flags) and [f.get('dimension') for f in flags] == expected,
               'Exact stage flag identity/order required')
    rows = value.get('assessments')
    v1.require(type(rows) is list, 'Assessment list required')
    for row in rows:
        v1.require(type(row) is dict, 'Assessment object required')
        interval = row.get('ordinal_interval')
        if interval is not None:
            v1.require(type(interval) is list and len(interval) == 2
                       and all(type(x) is int and 0 <= x <= 4 for x in interval), 'Strict two-integer interval required')
        if row.get('state') == 'graded':
            level = row.get('level')
            v1.require(type(level) is int and 0 <= level <= 4 and interval == [level, level], 'Strict ordinal point required')
    projection = deepcopy(value)
    projection['protocol'] = v2.VERSION
    try:
        v2.validate(projection, packet, supplements)
    except (TypeError, KeyError, AttributeError, IndexError) as exc:
        raise ValueError('Malformed contract structure') from exc
    return deepcopy(value)


def decode_text(raw, packet, supplements):
    return validate(strict_json(raw, 2097152), packet, supplements)


def fixture(packet, supplements):
    return dict(v1.fixture(packet, supplements), protocol=VERSION)


def build():
    """12 inspectable payloads, not request identities, admission or a schedule."""
    v1.require(v1.digest(v1.ROOT / TEMPLATE) == TEMPLATE_SHA, 'Frozen template changed')
    old = v1.read(v1.ROOT / TEMPLATE)
    proposals = []
    for entry in old['packets']:
        template = next(j for j in old['requests'] if j['packet_id'] == entry['packet_id'])
        payload = deepcopy(template['payload'])
        data = strict_json(payload['input'].encode(), 2097152)
        data['protocol'] = VERSION
        payload['input'] = v1.encoded(data)
        payload['system_instruction'] = v1.INSTRUCTION + '\n' + v2.RULE + '\n' + RULE
        payload['response_format']['schema'] = schema(entry['packet'], entry['supplements'])
        proposals.append({'packet_id': entry['packet_id'], 'packet': deepcopy(entry['packet']),
                          'supplements': deepcopy(entry['supplements']), 'payload': payload,
                          'payload_sha256': v1.sha(payload)})
    return {'version': VERSION, 'status': 'offline_contract_only', 'payloads': proposals,
            'template_sha256': TEMPLATE_SHA, 'clinical_design_unchanged': True,
            'local_only_checks': ['criterion order/uniqueness', 'review flag order/uniqueness',
                                 'unclear interval strict ascending order', 'nonblank explanations',
                                 'current-answer evidence membership/range', 'configured critical error identity/severity'],
            'provider_enforcement_verified': False, 'pattern_enforcement_verified': False,
            'live_authorized': False, 'production_registered': False, 'paid_calls': 0,
            'scoring_adopted': False, 'historical_results_promoted': 0}
