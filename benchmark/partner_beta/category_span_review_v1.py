"""Prospective serialization contract; never repairs a closed category review.

Exact span IDs and case-fixed applicability, with unchanged Alpha scoring.
No network, ledger, historical-response import or automatic score adoption.
"""
from copy import deepcopy
import json
from . import measured_category_v2 as old
from .adapter import strict_json
VERSION = 'category-span-review-v1'


def packet(row, answer):
    old.require(row == old.schedule()[row['slot']] and row['kind'] == 'review', 'Original case binding required')
    old.require(row['mode'] == 'numeric', 'Unresolved variants remain observation-only')
    old.require(type(answer) is str and bool(answer.strip()) and len(answer.encode()) <= 12000, 'Bounded saved answer required')
    original_id = row['id']; row = deepcopy(row)
    row['id'] = old.sha({'contract': VERSION, 'source_task': original_id, 'answer': old.text_sha(answer)})
    spans = []; offset = 0
    for line in answer.splitlines(keepends=True):
        if line.strip():
            spans.append({'id': f's{len(spans)+1}', 'start': offset, 'end': offset+len(line), 'quote': line})
        offset += len(line)
    schema = deepcopy(old.output_schema(row))
    schema['properties']['answer_sha256'] = {'type': 'string', 'enum': [old.text_sha(answer)]}
    for section in ('requirements', 'errors', 'dimension_scores'):
        for item in schema['properties'][section]['properties'].values():
            item['properties']['evidence'] = {'type': 'array', 'items': {'type': 'string', 'enum': [s['id'] for s in spans]}}
    eligible = old.variant(row['case_id'])['case']['applicable_dimensions']
    for name, item in schema['properties']['dimension_scores']['properties'].items():
        item['properties']['applicable'] = {'type': 'boolean', 'enum': [name in eligible]}
        if name not in eligible: item['properties']['score'] = {'type': 'null'}
    return {'version': VERSION, 'original_row': old.schedule()[row['slot']], 'request_binding': {'row': row, 'answer': answer},
            'spans': spans, 'schema': schema, 'historical_regrading': False}


def decode(bound, raw):
    old.require(bound == packet(bound['original_row'], bound['request_binding']['answer']), 'Changed answer/case/span binding')
    value = strict_json(raw, 2097152); ids = {s['id']: s for s in bound['spans']}
    for section in ('requirements', 'errors', 'dimension_scores'):
        old.require(type(value.get(section)) is dict, 'Required review section')
        for item in value[section].values():
            old.require(type(item) is dict and type(item.get('evidence')) is list, 'Citation array required')
            citations = item['evidence']
            old.require(all(type(k) is str and k in ids for k in citations), 'Unknown span ID')
            old.require(len(set(citations)) == len(citations), 'Duplicate span ID')
            item['evidence'] = [ids[k]['quote'] for k in citations]
    return old.decode(bound['request_binding'], json.dumps(value, ensure_ascii=False))


def body(bound):
    old.require(bound == packet(bound['original_row'], bound['request_binding']['answer']), 'Changed packet')
    b = old.body(bound['original_row'], bound['request_binding']['answer'])
    provider = bound['original_row']['provider']
    content = json.loads(b['input'] if provider == 'google' else b['messages'][1]['content'])
    content.update(task_id=bound['request_binding']['row']['id'], output_contract=bound['schema'], target_spans=bound['spans'])
    # Replace only the serialization instruction. Original judge rubric remains intact.
    prior = 'Cite only exact substrings of target_answer, not case or reference text.'
    replacement = ('Cite evidence using only supplied target_spans IDs; do not retype quotations or cite case/reference text. '
                   'Dimension applicability is fixed by the case and singleton schema; preserve it exactly.')
    if provider == 'google':
        b['system_instruction'] = b['system_instruction'].replace(prior, replacement)
        b['input'] = old.encoded(content); b['response_format']['schema'] = bound['schema']
    else:
        b['messages'][0]['content'] = b['messages'][0]['content'].replace(prior, replacement)
        b['messages'][1]['content'] = old.encoded(content)
    return b
