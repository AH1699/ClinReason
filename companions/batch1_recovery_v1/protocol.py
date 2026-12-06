"""Prospective serialization fix; no repair of previously purchased reviews."""
from copy import deepcopy
import json
from companions.output_reliability_v1 import protocol as old
from companions.enum_trim_v1.cleanup import clean

VERSION = 'batch1-explicit-json-output-v1'
require = old.base.require
sha = old.base.sha


def upgrade(parent):
    packet = old.upgrade(parent)
    packet.pop('binding_sha256')
    packet['version'] = VERSION
    props = packet['output_schema']['properties']
    for name in ('support', 'opposition'):
        props['observations']['items']['properties'][name]['maxItems'] = 8
    props['critical']['items']['properties']['evidence']['maxItems'] = 8
    for key, mapping in [('observations', 'obligation_map'), ('critical', 'critical_map')]:
        props[key]['minItems'] = props[key]['maxItems'] = len(parent['host'][mapping])
    # A serialization template has placeholders, never suggested evidence or grades.
    template = {
        'whole_answer_reviewed': True,
        'observations': [dict(id=k, state='<supported|absent|opposed|unclear|conflicted>',
            support=[], opposition=[], rationale='<your finding>',
            conflict_scope='', conflict_incompatibility='')
            for k in parent['host']['obligation_map']],
        'critical': [dict(id=k, state='<present|absent|unclear>', evidence=[],
            rationale='<your finding>') for k in parent['host']['critical_map']],
        'rationale': '<your final justification>', 'level': '<integer 0..4 or null>',
    }
    packet['instruction'] += '''

SERIALIZATION CHECK BEFORE EMITTING: construct the entire final object once.
Use the exact key layout below; replace every placeholder with your findings.
Every JSON key occurs only once within its own object. Revise a value in your
reasoning before emitting it; never append a second rationale, evidence, id or
state key. Critical rows have ONLY id,state,evidence,rationale: observation
conflict fields do not belong in critical rows. Include top-level rationale
and level even when every critical predicate is absent. Each support,
opposition or evidence array has at most EIGHT catalog IDs: select the relevant
witnesses, not every sentence. Do not use this limit to omit an obligation.
Finish all observations, apply the supplied positive_prerequisites and ladder,
then write a level consistent with those exact observations and your rationale.
The host will reject contradictions; it will not infer a corrected grade.
The template is a key layout, not suggested judgments or evidence. Return JSON
only, without placeholders, duplicated keys, commentary or trailing quotes.
中文：每个对象内每个键仅出现一次；每个证据数组至多八个ID。critical行仅有
id、state、evidence、rationale四个键。顶层rationale和level不可遗漏。先确定
所有判断并核对原有必要条件，再一次性输出最终JSON；不输出修改过程或试探分数。
EXACT KEY LAYOUT (replace placeholders):
''' + json.dumps(template, ensure_ascii=False, separators=(',', ':'))
    packet['binding_sha256'] = sha(packet)
    return packet


def validate(compiled, raw):
    packet = compiled['compact_packet']
    require(packet == upgrade(packet['parent']), 'Recovery contract drift')
    cleaned, audit = clean(raw, packet['output_schema'])
    # The unchanged strict parser, evidence checks and grading rules are decisive.
    original = old.upgrade(packet['parent'])
    receipt = old.inspect(original, cleaned, expected_binding=original['binding_sha256'])
    return {**receipt, 'version': VERSION + '-receipt',
            'binding_sha256': packet['binding_sha256'],
            'original_contract_binding_sha256': original['binding_sha256'],
            'enum_cleanup': audit, 'cleaned_reply_utf8': cleaned.decode(),
            'supplemental_assessment': True, 'historical_regrade': False}
