"""New Gemini-primary wire contract, never a historical judgment repair."""
from copy import deepcopy
import json
from scripts import evidence_refs_s64 as legacy, evidence_refs_s65 as compact
from . import adapter

VERSION = 'gemini-primary-catalog-ids-v2'
MODEL = 'gemini-3.8-flash'
score = legacy.score


def catalog(packet):
    value = legacy.catalog(packet)
    for index, span in enumerate(value['spans'], 1):
        span['legacy_id'], span['id'] = span['id'], f'r{index}'
    value['version'] = VERSION
    return value


def schema(packet):
    value = deepcopy(compact.schema(packet))
    value['properties']['evidence_version'] = {'type': 'string', 'enum': [VERSION]}
    current = 1 if packet['scoring_stage'] == 'initial' else 2
    spans = catalog(packet)['spans']
    for field in ('criterion_assessments', 'dimension_observations'):
        if field not in value['properties']:
            continue
        ids = [s['id'] for s in spans if field == 'dimension_observations' or s['assistant_turn'] == current]
        value['properties'][field]['items']['properties']['response_evidence_ref'] = {
            'type': ['object', 'null'], 'additionalProperties': False,
            'properties': {k: {'type': 'string', 'enum': ids} for k in ('first', 'last')},
            'required': ['first', 'last']}
    return value


def payload(root, packet):
    value = compact.payload(root, packet)
    wire = json.loads(value['input'])
    spans = catalog(packet)
    wire['evidence_version'] = VERSION
    for i in range(1, len(wire['transcript']), 2):
        wire['transcript'][i] = {'role': 'assistant', 'chunks': [
            [s['id'], s['text']] for s in spans['spans'] if s['assistant_turn'] == (i+1)//2]}
    value['input'] = json.dumps(wire, ensure_ascii=False, separators=(',', ':'))
    value['system_instruction'] = value['system_instruction'].replace(
        'S65 compact evidence contract.', 'Gemini-primary v2 catalog evidence contract.')
    value['system_instruction'] += '\nCatalog IDs such as r1 are local to this exact packet. Select only IDs enumerated in the output schema; never invent an ID. The clinical criteria and scoring rules are unchanged.\n'
    value['response_format']['schema'] = schema(packet)
    return value


def resolve(value, packet):
    if not isinstance(value, dict) or set(value) != set(schema(packet)['required']):
        raise score.JudgmentFailure('format', 'New-version judgment fields invalid')
    if value['evidence_version'] != VERSION or value['packet_sha256'] != legacy.sha256_json(packet):
        raise score.JudgmentFailure('binding', 'New-version packet identity invalid')
    lookup = {s['id']: s['legacy_id'] for s in catalog(packet)['spans']}
    mapped = deepcopy(value)
    mapped.pop('evidence_version')
    for field in ('criterion_assessments', 'dimension_observations'):
        if field not in mapped:
            continue
        if not isinstance(mapped[field], list):
            raise score.JudgmentFailure('format', 'Invalid evidence row list')
        for row in mapped[field]:
            if not isinstance(row, dict) or 'response_evidence_ref' not in row:
                raise score.JudgmentFailure('format', 'Missing catalog reference')
            ref = row['response_evidence_ref']
            if ref is not None:
                if (not isinstance(ref, dict) or set(ref) != {'first', 'last'}
                        or any(not isinstance(x, str) or x not in lookup for x in ref.values())):
                    raise score.JudgmentFailure('format', 'Unknown catalog reference')
                row['response_evidence_ref'] = {k: lookup[x] for k, x in ref.items()}
    # The original lossless spans, range/turn tests, S36 criteria and safety checks.
    return legacy.resolve(mapped, packet)


def decode(raw, packet):
    if not isinstance(raw, dict) or raw.get('model') != MODEL:
        raise score.JudgmentFailure('identity', 'Exact pinned Gemini identity required')
    if raw.get('status') != 'completed':
        raise score.JudgmentFailure('completion', 'Gemini did not complete')
    try:
        text = ''.join(c['text'] for s in raw.get('steps', []) if s.get('type') == 'model_output'
                       for c in s.get('content', []) if c.get('type') == 'text')
        value = adapter.strict_json(text.encode(), 2097152)
    except (ValueError, KeyError, TypeError, AttributeError):
        raise score.JudgmentFailure('format', 'Malformed new-version judgment JSON') from None
    return resolve(value, packet)


def fixture(packet):
    """Mechanical validation fixture, not a clinical or model judgment."""
    from . import runner
    value = runner.fixture_judgment(packet)
    old_ids = {s['legacy_id']: s['id'] for s in catalog(packet)['spans']}
    compact_ids = {s['id']: old_ids[s['legacy_id']] for s in compact.catalog(packet)['spans']}
    value['evidence_version'] = VERSION
    for field in ('criterion_assessments', 'dimension_observations'):
        for row in value.get(field, []):
            ref = row['response_evidence_ref']
            if ref is not None:
                row['response_evidence_ref'] = {k: compact_ids[x] for k, x in ref.items()}
    return value
