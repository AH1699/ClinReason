from copy import deepcopy
from . import plan as design
from . import protocol as compact
from companions.category_boundary_v1.bridge import native_shape
wire = design.wire

def prepare(plan, slot, accepted):
    design.require(design.review_decision(plan, slot, accepted, []) == 'eligible_pending_native_guards', 'Exact saved review')
    item = next(x for x in design.material()['items'] if x['id'] == slot['selection_id'])
    h=design.wire.strict_json(design.wire.encoded(item['parent_host']),design.wire.LIMIT)
    parent=compact.base.prepare(h['definition'],h['context'],h['answer'],h['language'],h['anchor'],h['critical_definitions'],{'judge':slot['judge'],'model':design.judges.settings()[slot['judge']]['model'],'settings_sha256':design.sha(design.judges.settings()[slot['judge']]),'purpose':'distinct prospective numeric-contradiction/fidelity comparison of saved answer; historical grade unchanged'})
    packet = compact.upgrade(parent)
    setting = design.judges.settings()[slot['judge']]
    body = wire._body({k: packet[k] for k in ('instruction', 'payload', 'output_schema')}, setting)
    if slot['judge'] == 'google': body['response_format']['schema'] = native_shape(packet['output_schema'])
    a = accepted[slot['answer_slots'][0]]
    return {'slot': deepcopy(slot), 'compact_packet': packet, 'settings': setting, 'body': body,
            'identity_sha256': design.sha({'binding': packet['binding_sha256'], 'body': body}),
            'host_map': {slot['answer_slots'][0]: {'answer_sha256': a['answer_sha256'], 'candidate_request_id': a['candidate_request_id']}}}

def validate(compiled, text):
    p = compiled['compact_packet']
    from companions.enum_trim_v1.cleanup import clean
    cleaned, audit = clean(text,p['output_schema'])
    receipt=compact.inspect(p,cleaned,expected_binding=p['binding_sha256'])
    return {**receipt,'enum_cleanup':audit,'cleaned_reply_utf8':cleaned.decode()}

def provider_body(compiled): return deepcopy(compiled['body'])
def fixture(compiled, level=4):
    p = compiled['compact_packet']['parent']; e = p['payload']['evidence'][0]['id']
    value = {'whole_answer_reviewed': True,
            'observations': [{'id': o['id'], 'state': 'supported', 'conflict': None,
               'support': [{'id': e}], 'opposition': [], 'rationale': 'Disposable software fixture only.'} for o in p['payload']['obligations']],
            'level': level, 'rationale': 'Disposable software fixture; no semantic claim.',
            'critical': [{'id': k['id'], 'state': 'absent', 'evidence': [], 'rationale': 'Disposable fixture only.'} for k in p['payload']['critical_errors']]}

    names=p['host']['anchor'].get('machine_forbidden_literals',[])
    if any(name in p['host']['answer'] for name in names):
        value['level']=0
        for k in value['critical']:k.update(state='present',evidence=[{'id':e}])
    return compact.flatten(value)
