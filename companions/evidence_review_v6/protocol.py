"""Prospective instruction/schema fix, retaining the frozen v4 scoring semantics.

The host verifies structure and provenance, never semantic truth. This module
has no provider, ledger, retry, grade-repair or historical write operation.
"""
from copy import deepcopy
import json
import re
from companions.semantic_check_v1 import protocol as base

VERSION = 'source-evidence-entailment-v6'
EXTRA = '''Evidence-entailment check before credit: identify what the obligation
actually asks the answer to do, including the actor/recipient, time, polarity,
scope and certainty where relevant. The selected answer passages must express
that meaning; correct nearby content is not a substitute. An existing test
result is not a future test plan. A script supplied to a patient is not a request
that the patient explain their own understanding. A medication schedule is not
a record of doses actually taken. Generic uncertainty does not establish a
specific missing justification or requested verification step. A source that
rejects the required inference is opposition, not support. Do not infer that
one contributing cause excludes another, or that one conditional branch was
adopted unconditionally. Check every declared atomic requirement within an ALL
function; one supported part does not complete the rest. Implicit meaning and
mathematically equivalent expressions count when the context establishes the
same function, without mandatory phrases. Explain the entailment briefly in
the existing rationale; if the answer does not express it, mark absent rather
than guessing a helpful intention. Distinguish absence, explicit opposition,
and unresolved co-endorsement; partly correct content is not automatically a
contradiction. This instruction does not add new scored obligations or harmful
predicates beyond the supplied rubric. Do not penalize unrelated omissions.

JSON final check: whole_answer_reviewed is spelled exactly as shown. Observation
objects have exactly id,state,support,opposition,rationale,conflict. Critical
objects have exactly id,state,evidence,rationale: no conflict, function or
state_note key, even with null values. References are objects {"id":"a.s0"},
not bare strings. Use actual catalog IDs without zero padding or invented IDs.
No duplicate keys, repeated observations or extra critical IDs in observations.
For a conflict, first references support and second references opposition.
Do not swap them. Non-conflicted observations use conflict:null. A supported
observation needs support; an absent observation has neither support nor opposition.
Do not use the schema as an answer or normalize an invalid response after sending.
'''
ZH_EXTRA = '''中文评阅要点：先辨清这条要求中的人、时间、肯否方向、适用范围和确定程度，
再判断原回答是否真正表达了它。已经检查过，不等于计划复查；替患者写好问句，不等于
请患者用自己的话复述；用药计划，不等于实际服药记录。不能把相邻的正确内容借来补足
缺项，也不能将反对该判断的原文作为支持证据。一个原因有所贡献，不等于排除了其他
原因。逐项检查必要内容，但不按关键词、句数或观察项数量给分。上下文确实表达了同一
功能的隐含说法及等价算式可以认可。部分正确不自动构成自相矛盾。理由应说明原文为何
支持该要求；没有表达就记为缺失，不替回答补全意图。只按预先声明的评分范围判断。
'''


def tightened_schema(packet):
    """Provider constraints mirror existing host checks; no extra score gates."""
    # JSON-tree reconstruction intentionally breaks shared dictionary identity.
    # deepcopy would preserve aliases in the v4 schema factory.
    s = json.loads(json.dumps(base.schema()))
    p = s['properties']
    p['whole_answer_reviewed']['enum'] = [True]
    p['level']['enum'] = [0, 1, 2, 3, 4, None]
    o = p['observations']['items']['properties']
    o['id']['enum'] = list(packet['host']['obligation_map'])
    o['state']['enum'] = sorted(base.STATES)
    k = p['critical']['items']['properties']
    k['state']['enum'] = ['present', 'absent', 'unclear']
    ids = list(packet['host']['critical_map'])
    if ids:
        k['id']['enum'] = ids
    catalog_ids = [x['id'] for x in packet['host']['catalog']['entries']]
    for refs in (o['support'], o['opposition'],
                 o['conflict']['properties']['first'],
                 o['conflict']['properties']['second'], k['evidence']):
        refs['items']['properties']['id']['enum'] = list(catalog_ids)
    return s


def upgrade(parent):
    base.check(parent)
    packet = {'version': VERSION, 'parent': deepcopy(parent),
              'instruction': parent['instruction'] + '\n' + EXTRA + '\n' + ZH_EXTRA,
              'payload': deepcopy(parent['payload']),
              'output_schema': tightened_schema(parent)}
    packet['binding_sha256'] = base.sha(packet)
    return packet


def inspect(packet, raw, *, expected_binding):
    base.require(packet == upgrade(packet['parent']), 'Prospective protocol drift')
    base.require(packet['binding_sha256'] == expected_binding, 'Expected v6 binding')
    p = packet['parent']
    receipt = base.inspect(p, raw, expected_binding=p['binding_sha256'])
    reasons = [receipt['review']['rationale']]
    reasons += [o['rationale'] for o in receipt['review']['observations']]
    reasons += [c['rationale'] for c in receipt['review']['critical']]
    for o in receipt['review']['observations']:
        if o['conflict'] is not None:
            reasons += [o['conflict']['same_scope'], o['conflict']['incompatibility']]
    for reason in reasons:
        remaining, count = re.subn(r'\ba\.s\d+\b', '', reason)
        base.require(not count or any(ch.isalnum() for ch in remaining),
                     'Explanation required; evidence IDs alone are not a rationale')
    return {**receipt, 'version': VERSION + '-receipt',
            'binding_sha256': expected_binding,
            'parent_binding_sha256': p['binding_sha256'],
            'semantic_truth_verified': False, 'historical_regrade': False}
