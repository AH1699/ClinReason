"""Read-only inventory of the frozen prospective schemas, not a validator/client.

Documentation classifications are curated observations, not inferred from test
success. This module cannot admit a run, reserve money or dispatch a request.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION = 'finer-v3-schema-audit-v1'
PLAN = 'data/proposals/finer_stage_v3_validation_plan_v1.json'
PLAN_SHA = '3ddfea3c08b5a044250677c379fa7a6ee45312d5cdab30d5c18115c4bce4a2b0'
PROBES = 'data/audit/prospective_contract_liability_v1_verified.json'
PROBES_SHA = '1a189fb57ecea55c6785cd2f204561fdb317cf2461e3ee85e79033295d2ae06e'
OBSERVATIONS = 'data/audit/finer_v3_schema_audit_v1_sources.json'
KEYWORDS = frozenset(('type', 'properties', 'enum', 'items', 'anyOf', 'minItems',
                     'maxItems', 'required', 'additionalProperties', 'pattern'))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def sha(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def checked(path, expected):
    require(digest(ROOT/path) == expected, 'Frozen input changed: '+path)
    return read(ROOT/path)


def pointer_part(value):
    return value.replace('~', '~0').replace('/', '~1')


def describe_value(keyword, value):
    # Container values are bounded summaries. Their full value and every nested
    # constraint remain reproducible through the frozen schema + exact pointer.
    if keyword == 'properties':
        return {'property_names': sorted(value)}
    if keyword == 'items':
        return {'schema_sha256': sha(value)}
    if keyword == 'anyOf':
        return {'branches': len(value), 'branches_sha256': sha(value)}
    return deepcopy(value)


def walk(schema, pointer='', depth=0):
    """Enumerate schema keywords, never mistake property names for keywords."""
    require(type(schema) is dict, 'Schema must be an object')
    require(set(schema) <= KEYWORDS, 'Unclassified schema keyword')
    rows = []
    for key in sorted(schema):
        value = schema[key]
        path = pointer+'/'+pointer_part(key)
        rows.append({'pointer': path, 'keyword': key, 'value': describe_value(key, value),
                     'schema_depth': depth})
        if key == 'properties':
            for name in sorted(value):
                rows.extend(walk(value[name], path+'/'+pointer_part(name), depth+1))
        elif key == 'items':
            rows.extend(walk(value, path, depth+1))
        elif key == 'anyOf':
            for index, child in enumerate(value):
                rows.extend(walk(child, path+'/'+str(index), depth+1))
    return rows


def combinations(schema):
    """Index exact criterion/state/ordinal/concern branches, without changing them."""
    rows = []
    for index, branch in enumerate(schema['properties']['assessments']['items']['anyOf']):
        p = branch['properties']
        rows.append({'pointer': '/properties/assessments/items/anyOf/'+str(index),
            'criterion_id': p['criterion_id']['enum'][0], 'state': p['state']['enum'][0],
            'level_schema': deepcopy(p['level']), 'interval_schema': deepcopy(p['ordinal_interval']),
            'boundary_concern_schema': deepcopy(p['boundary_concern']),
            'evidence_schema_sha256': sha(p['evidence_ref']),
            'required': deepcopy(branch['required']), 'additionalProperties': branch['additionalProperties']})
    return rows


def inventory(plan):
    requests = plan['requests'];packets = {p['packet_id']: p for p in plan['packets']}
    require(len(requests) == 16 and len(packets) == 12, 'Exact frozen panel required')
    require([r['position'] for r in requests] == list(range(16)), 'Request order changed')
    require(len({r['prospective_request_id'] for r in requests}) == 16, 'Duplicate prospective identity')
    schemas = [];index = [];totals = Counter();primary_totals = Counter()
    for r in requests:
        payload = r['payload'];schema = payload['response_format']['schema'];position = r['position']
        require(sha(payload) == r['payload_sha256'] == r['serialized_utf8_sha256'], 'Payload binding changed')
        require(payload['response_format'].keys() == {'type', 'mime_type', 'schema'} and
                payload['response_format']['type'] == 'text' and
                payload['response_format']['mime_type'] == 'application/json', 'Envelope changed')
        require(r['status'] == 'prospective_not_admitted_not_reserved_not_dispatched', 'Plan is not prospective')
        repeat = r['repeat_of_position']
        require(repeat == (None if position < 12 else (0, 3, 5, 10)[position-12]), 'Repeat selection changed')
        if repeat is not None:
            require(encoded(payload) == encoded(requests[repeat]['payload']), 'Repeat bytes differ')
            require(r['repeat_of_identity'] == requests[repeat]['prospective_request_id'], 'Repeat identity link changed')
        rows = walk(schema);counts = Counter(x['keyword'] for x in rows);totals.update(counts)
        packet = packets[r['packet_id']];flags = schema['properties']['review_flags']
        require(flags['minItems'] == flags['maxItems'] == (0 if packet['stage'] == 'initial' else 2), 'Stage flags differ')
        item = {'position': position, 'packet_id': r['packet_id'], 'role': r['role'], 'stage': packet['stage'],
            'payload_sha256': sha(payload), 'schema_sha256': sha(schema),
            'schema_utf8_bytes': len(encoded(schema).encode()), 'repeat_of_position': repeat,
            'schema_inventory_position': position if repeat is None else repeat,
            'keyword_counts': dict(sorted(counts.items())), 'max_schema_depth': max(x['schema_depth'] for x in rows),
            'assessment_count': schema['properties']['assessments']['minItems'],
            'assessment_branches': len(schema['properties']['assessments']['items']['anyOf']),
            'stage_flag_count': flags['minItems']}
        index.append(item)
        if repeat is None:
            primary_totals.update(counts)
            schemas.append({'position': position, 'schema_sha256': sha(schema),
                'constraints': rows, 'assessment_combinations': combinations(schema)})
    require(len({x['payload_sha256'] for x in index}) == 12, 'Unique primary payload count changed')
    return {'requests': index, 'unique_schema_inventories': schemas,
        'keyword_counts_all_16': dict(sorted(totals.items())),
        'keyword_counts_primary_12': dict(sorted(primary_totals.items())),
        'repeat_payloads_byte_identical': True, 'request_count': 16, 'primary_payload_count': 12, 'repeat_count': 4}


def probe_reconciliation():
    receipt = checked(PROBES, PROBES_SHA)
    for path, expected in receipt['artifact_sha256'].items():
        checked(path, expected) if path.endswith('.json') else require(digest(ROOT/path) == expected, 'Probe evidence changed')
    evidence = deepcopy(receipt['validation']['new_contract_probes'])
    require(evidence['total'] == evidence['passed'] == 1044 and evidence['local_accepts'] == 192
        and evidence['local_rejects'] == 852 and evidence['schema_accept_local_reject'] == 106, 'Probe summary changed')
    return {'receipt': PROBES, 'receipt_sha256': PROBES_SHA, 'recorded_results': evidence,
        'probes_rerun_this_audit': 0, 'old_suites_rerun_this_audit': 0,
        'provider_acceptance_evidence': False,
        'limitation': 'Finite local shape/semantic probes; not provider acceptance, clinical validity or a general JSON Schema engine. Integral floats are rejected locally even if a provider regards them as integers.'}


def build():
    document = checked(PLAN, PLAN_SHA);plan = document['plan']
    for path, expected in {**document['source_sha256'], **plan['source_sha256']}.items():
        require(digest(ROOT/path) == expected, 'Plan source changed: '+path)
    found = inventory(plan);observations = read(ROOT/OBSERVATIONS)
    require(set(observations['keyword_status']) == KEYWORDS, 'Documentation classification incomplete')
    require(all(x['status'] in ('documented_supported', 'explicitly_unsupported', 'not_established')
                for x in observations['keyword_status'].values()), 'Unknown documentation status')
    return {'version': VERSION, 'plan': PLAN, 'plan_sha256': PLAN_SHA, 'inventory': found,
        'public_document_observations': observations, 'local_probe_reconciliation': probe_reconciliation(),
        'conclusions': {'envelope': 'documented_supported',
            'individual_keywords_not_established': ['pattern'], 'explicitly_unsupported_keywords_found': [],
            'exact_combined_schema_acceptance': 'not_established', 'provider_enforcement_verified': False,
            'documented_incompatibility_found': False,
            'future_decision': 'If the unchanged conditional unit proceeds, exact schema acceptance must be tested by its first already-planned bounded request, not an extra preflight or silent schema weakening. Stop on rejection, unknown charge or invalid output under the reviewed unit rules.',
            'local_semantics_still_required': ['criterion order and uniqueness', 'review flag identity/order and uniqueness',
                'strict integer representation', 'unclear interval low < high', 'nonblank explanations',
                'current-answer evidence membership/range', 'configured critical error identity and severity'],
            'finer_score_adopted': False, 'schema_changed': False, 'price_evidence_renewed': False,
            'prospective_unit_reserved': False, 'run_admission_created': False},
        'budget': deepcopy(plan['budget']['current']), 'new_provider_calls': 0,
        'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000'}
