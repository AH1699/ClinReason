"""Prospective MiniMax serialization only: strict, lossless positional JSON.

No historical output is converted. This validator only accepts the newly
declared array contract; it never fills a slot or repairs a rejected grade.
"""
from copy import deepcopy
import json
from companions.output_reliability_v1 import protocol as flat
from companions.review_envelope_v1 import decode
from companions.enum_trim_v1.cleanup import clean

VERSION = 'source-evidence-positional-output-v1'
OBS = ('id','state','support','opposition','rationale','conflict_scope','conflict_incompatibility')
CRIT = ('id','state','evidence','rationale')
TOP = ('whole_answer_reviewed','observations','critical','rationale','level')


def tuple_schema(fields):
    return {'type':'array','prefixItems':deepcopy(fields),'items':False,
            'minItems':len(fields),'maxItems':len(fields)}


def schema(parent):
    p=flat.schema(parent)['properties']
    o=p['observations']['items']['properties'];c=p['critical']['items']['properties']
    return tuple_schema([p['whole_answer_reviewed'],
        {'type':'array','items':tuple_schema([o[k] for k in OBS])},
        {'type':'array','items':tuple_schema([c[k] for k in CRIT])},p['rationale'],p['level']])


def upgrade(parent):
    original=flat.upgrade(parent)
    before,tail=original['instruction'].split('RESPONSE CONTRACT (the sole output shape):',1)
    decision='FINAL DECISION ORDER:'+tail.split('FINAL DECISION ORDER:',1)[1].split('中文输出规则：',1)[0]
    # Preserve the full decision-order/grading text and parent payload verbatim.
    instruction=before+'''RESPONSE CONTRACT (the sole output shape):
Return one JSON array with exactly five positions:
[true, observations, critical, rationale, level]
observations is an array of rows, each exactly seven positions:
[id, state, support, opposition, rationale, conflict_scope, conflict_incompatibility]
critical is an array of rows, each exactly four positions:
[id, state, evidence, rationale]
All positions are mandatory, including empty evidence arrays [] and empty
non-conflict strings "". All IDs are strings from the supplied catalog. Every
declared observation and critical ID occurs exactly once; critical is [] when
none is declared. For conflicted, support and opposition are the two current
claim witnesses; both conflict explanations must be nonempty. Otherwise both
conflict explanations must be "". No objects, named keys, notes, extra positions,
fences, comments, trailing commas, omitted positions, or text after the array.
Finish reasoning before writing the array; write one final level at the end.
The row layout changes serialization only, never evidence or grading rules.

中文格式：仅输出一个五项JSON数组：[true,观察行数组,严重错误行数组,理由,最终等级]。
每个观察行严格七项：[ID,状态,支持证据ID数组,反对证据ID数组,理由,冲突范围,不相容说明]。
每个严重错误行严格四项：[ID,状态,证据ID数组,理由]。空证据也必须写[]；非冲突说明必须写""。
没有严重错误定义时第三项为[]。不得使用对象、键名、额外位置、补充说明或省略任何位置。
先完成整篇核查、证据和状态、原阶梯与必要条件，再在最后写唯一最终等级。

'''+decision
    packet={'version':VERSION,'parent':deepcopy(parent),'instruction':instruction,
            'payload':deepcopy(original['payload']),'output_schema':schema(parent)}
    packet['binding_sha256']=flat.base.sha(packet)
    return packet


def encode(value):
    flat.expand(value)  # Reject unknown/missing fields before serializing fixtures.
    return [value['whole_answer_reviewed'],[[row[k] for k in OBS] for row in value['observations']],
            [[row[k] for k in CRIT] for row in value['critical']],value['rationale'],value['level']]


def expand(value):
    require=flat.base.require
    require(type(value) is list and len(value)==5,'Exactly five positional review entries')
    require(type(value[1]) is list and type(value[2]) is list,'Positional inventories must be arrays')
    out=dict(zip(TOP,deepcopy(value)))
    for name,keys in [('observations',OBS),('critical',CRIT)]:
        require(all(type(row) is list and len(row)==len(keys) for row in out[name]),'Exact positional '+name+' row width')
        out[name]=[dict(zip(keys,row)) for row in out[name]]
    flat.expand(out)  # Identical field/reference/conflict structural constraints.
    require(encode(out)==value,'Lossless positional expansion required')
    return out


def validate(compiled,raw):
    p=compiled['compact_packet'];require=flat.base.require
    require(p==upgrade(p['parent']),'Positional protocol drift')
    value=decode(raw,flat.base.LIMIT,allow_single_json_fence=False)['value']
    obj=expand(value)
    old=flat.upgrade(p['parent'])
    # Preserve the existing enum-edge whitespace rule after lossless expansion.
    cleaned,audit=clean(json.dumps(obj,ensure_ascii=False,allow_nan=False).encode(),old['output_schema'])
    receipt=flat.inspect(old,cleaned,expected_binding=old['binding_sha256'])
    require(receipt['level']==value[4],'No numeric grade repair')
    return {**receipt,'version':VERSION+'-receipt','binding_sha256':p['binding_sha256'],
            'wire_review':value,'lossless_wire_expansion':True,'enum_cleanup':audit,
            'historical_regrade':False}
