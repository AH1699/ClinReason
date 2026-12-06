"""Flat prospective wire contract with lossless, strictly validated expansion.

This is a new response contract, not a repair of an old invalid reply. The
original source-bound rubric, numeric level and evidence are never changed.
"""
from copy import deepcopy
import json
from companions.boundary_acceptance_v1 import protocol as previous
from companions.review_envelope_v1 import decode

base = previous.base
VERSION = 'source-evidence-flat-output-v1'


def schema(parent):
    string = {'type': 'string'}
    refs = {'type': 'array', 'items': {'type': 'string', 'enum': [e['id'] for e in parent['host']['catalog']['entries']]}}
    return base.obj({
        'whole_answer_reviewed': {'type': 'boolean', 'enum': [True]},
        'observations': {'type': 'array', 'items': base.obj({
            'id': {'type': 'string', 'enum': list(parent['host']['obligation_map'])},
            'state': {'type': 'string', 'enum': sorted(base.STATES)},
            'support': deepcopy(refs), 'opposition': deepcopy(refs),
            'rationale': string,
            'conflict_scope': string, 'conflict_incompatibility': string,
        })},
        'critical': {'type': 'array', 'items': base.obj({
            'id': {'type': 'string', **({'enum': list(parent['host']['critical_map'])} if parent['host']['critical_map'] else {})},
            'state': {'type': 'string', 'enum': ['present', 'absent', 'unclear']},
            'evidence': deepcopy(refs), 'rationale': string,
        })},
        'rationale': string,
        'level': {'type': ['integer', 'null'], 'enum': [0, 1, 2, 3, 4, None]},
    })


def instruction(parent):
    # Remove only superseded serialization instructions; preserve grading text.
    text = previous.upgrade(parent)['instruction']
    start = text.index('JSON final check:')
    end = text.index('Contract precedence:', start)
    text = text[:start] + text[end:]
    text = text.replace(' For every observation include conflict:null unless conflicted. For conflicted include first and second lists of source-ID references, same_scope and incompatibility explanations.', '')
    text = text.replace('For a conflict, first references support and second references opposition.', '')
    text += '''

RESPONSE CONTRACT (the sole output shape): Return one complete JSON object,
with whole_answer_reviewed, observations, critical, rationale, and finally level.
Every observation has exactly id,state,support,opposition,rationale,
conflict_scope,conflict_incompatibility. Every critical row has exactly
id,state,evidence,rationale. References are plain catalog-ID strings, e.g.
["a.s0"], NOT objects. Do not output a nested conflict object or repeat its
source lists. For conflicted, support and opposition ARE the first and second
claim witnesses; give nonempty conflict_scope and conflict_incompatibility.
Otherwise those two fields must be empty strings. Each field appears once.
Every declared observation and critical ID appears once, including absent rows.
If no critical predicate is declared, critical is []. No comments, fences,
trailing commas, extra fields, draft grades or self-corrections after the JSON.

FINAL DECISION ORDER: (1) audit all current task-relevant claims in the entire
answer, not just the opening or final summary; distinguish explicit correction
of an earlier claim from continued endorsement; (2) finish evidence, states and
critical findings; (3) check the chosen level's positive_prerequisites against
those exact states, with ALL functions complete only if every atom is supported;
(4) apply the existing declared defeat/factuality conditions and ladder; (5)
write the single final level at the end. Do not write numeric score proposals
in prose. If your reasoning changes your decision, resolve it before output.
The rationale should justify the FINAL decision using evidence, not narrate
alternate grades. You remain responsible for the level; the host will reject
inconsistent prerequisites and will never lower, correct or infer your grade.
Generic uncertainty must not substitute for the particular uncertainty or
inference limitation requested. Check established-history claims even when
surrounded by correct advice; apply factuality only where the anchor declares it.
Use concise rationales, normally 1–2 sentences each, retaining the full evidence
and necessary conflict explanation. Do not shorten by omitting obligations.

中文输出规则：仅一个完整JSON对象；证据直接用字符串ID数组，例如["a.s0"]。
不输出嵌套conflict对象，不重复证据列表。冲突时support与opposition分别承载两项
当前主张，conflict_scope与conflict_incompatibility给出说明；非冲突时这两个字段
均为空字符串。所有键、观察ID、严重错误ID各出现一次。先核查整篇事实和证据，完成
状态与严重错误，再按原阶梯及必要条件确定唯一最终level，并放在末尾。理由解释最终
结论，不写试探分数或输出后的改分说明。一般不确定性不能替代题目要求的特定限制；
已确认病史断言须与情境核对，仅在原锚点声明时适用真实性上限。
'''
    return text


def upgrade(parent):
    base.check(parent)
    packet = {'version': VERSION, 'parent': deepcopy(parent),
              'instruction': instruction(parent), 'payload': deepcopy(parent['payload']),
              'output_schema': schema(parent)}
    packet['binding_sha256'] = base.sha(packet)
    return packet


def expand(value):
    base.require(type(value) is dict and set(value) == {'whole_answer_reviewed', 'observations', 'critical', 'rationale', 'level'}, 'Exact flat review shape')
    base.require(type(value['observations']) is list and type(value['critical']) is list, 'Review inventories must be arrays')
    result = deepcopy(value)

    def references(rows):
        base.require(type(rows) is list and all(type(x) is str for x in rows), 'Flat source IDs must be strings')
        return [{'id': x} for x in rows]

    for row in result['observations']:
        base.require(type(row) is dict and set(row) == {'id', 'state', 'support', 'opposition', 'rationale', 'conflict_scope', 'conflict_incompatibility'}, 'Exact flat observation fields')
        scope = row.pop('conflict_scope'); meaning = row.pop('conflict_incompatibility')
        base.require(type(scope) is str and type(meaning) is str, 'Flat conflict explanations must be strings')
        row['support'] = references(row['support']); row['opposition'] = references(row['opposition'])
        if row['state'] == 'conflicted':
            base.require(bool(scope.strip()) and bool(meaning.strip()), 'Both explicit conflict explanations required')
            row['conflict'] = {'first': deepcopy(row['support']), 'second': deepcopy(row['opposition']), 'same_scope': scope, 'incompatibility': meaning}
        else:
            base.require(scope == '' and meaning == '', 'Nonconflict explanations must be empty')
            row['conflict'] = None
    for row in result['critical']:
        base.require(type(row) is dict and set(row) == {'id', 'state', 'evidence', 'rationale'}, 'Exact flat critical fields')
        row['evidence'] = references(row['evidence'])
    return result


def flatten(value):
    """Inverse encoding for software fixtures and information-preservation tests."""
    result = deepcopy(value)
    for row in result['observations']:
        witness = row.pop('conflict')
        if witness is not None:
            base.require(witness['first'] == row['support'] and witness['second'] == row['opposition'], 'Flat witnesses use the full two stance lists')
        row['conflict_scope'] = witness['same_scope'] if witness else ''
        row['conflict_incompatibility'] = witness['incompatibility'] if witness else ''
        for key in ('support', 'opposition'): row[key] = [e['id'] for e in row[key]]
    for row in result['critical']: row['evidence'] = [e['id'] for e in row['evidence']]
    return result


def inspect(packet, raw, *, expected_binding):
    base.require(packet == upgrade(packet['parent']), 'Flat protocol drift')
    base.require(packet['binding_sha256'] == expected_binding, 'Expected flat binding')
    value = decode(raw, base.LIMIT, allow_single_json_fence=False)['value']
    expanded = expand(value)
    base.require(flatten(expanded) == value, 'Flat response information must round-trip exactly')
    parent = previous.upgrade(packet['parent'])
    receipt = previous.inspect(parent, json.dumps(expanded, ensure_ascii=False, allow_nan=False).encode(), expected_binding=parent['binding_sha256'])
    base.require(receipt['level'] == value['level'], 'No numeric grade repair')
    return {**receipt, 'version': VERSION + '-receipt', 'binding_sha256': expected_binding,
            'parent_binding_sha256': packet['parent']['binding_sha256'],
            'wire_review': value, 'lossless_wire_expansion': True, 'historical_regrade': False}
