"""Finite, read-only contract audit. No transport, credentials or ledger writes.

The shape probe supports only the schema vocabulary encountered in these frozen
contracts. It is not a general JSON Schema validator or provider certification.
All mutations are synthetic in-memory copies; saved scores are not rescored.
"""
from collections import Counter
from copy import deepcopy
import base64
import hashlib
import json
import re
import socket
import sqlite3
from unittest.mock import patch

from benchmark.partner_beta import finer_pilot_v1 as p
from benchmark.partner_beta import finer_representation_v2 as fine2
from benchmark.partner_beta import finer_pilot_live_v1 as live1
from benchmark.partner_beta import finer_representation_live_v2 as live2
from benchmark.partner_beta import gemini_primary_refs_v2 as beta
from benchmark.partner_beta import adapter, runner, gated_policy_v1 as gated
from scripts import evidence_refs_s64 as s64, evidence_refs_s65 as s65

ROOT = p.ROOT
VERSION = 'judge-output-contract-audit-v1'
SOURCE_PATHS = (
    'benchmark/partner_beta/gemini_primary_refs_v2.py',
    'benchmark/partner_beta/gemini_primary_v2.py',
    'benchmark/partner_beta/controller_gemini_v2.py',
    'benchmark/partner_beta/gated_controller_v3.py',
    'benchmark/partner_beta/gated_policy_v1.py',
    'benchmark/partner_beta/gated_http_v1.py',
    'benchmark/partner_beta/intent_ledger_v1.py',
    'benchmark/partner_beta/adapter.py', 'benchmark/partner_beta/runner.py',
    'benchmark/partner_beta/finer_pilot_v1.py',
    'benchmark/partner_beta/finer_representation_v2.py',
    'benchmark/partner_beta/finer_pilot_live_v1.py',
    'benchmark/partner_beta/finer_representation_live_v2.py',
    'benchmark/scoring_s26.py', 'benchmark/scoring_s36.py',
    'scripts/evidence_refs_s64.py', 'scripts/evidence_refs_s65.py',
    'scripts/prospective_package_s85.py',
    'config/scoring_s36_common_judge.txt', 'config/scoring_s36_evidence_contract.txt',
    'config/finer_anchor_criteria_v1.json', 'config/finer_anchor_pilot_v1.json',
    'config/finer_anchor_representation_v2_proposed.json',
    'data/audit/finer_anchor_pilot_v1_manifest.json',
    'data/audit/finer_representation_v2_execution_manifest.json',
)


def shape(value, schema):
    allowed = {'type', 'enum', 'properties', 'required', 'additionalProperties',
               'items', 'minItems', 'maxItems', 'pattern', 'anyOf', 'minimum', 'maximum'}
    assert set(schema) <= allowed, set(schema) - allowed
    if 'anyOf' in schema and not any(shape(value, s) for s in schema['anyOf']):
        return False
    types = {'object': lambda v: type(v) is dict, 'array': lambda v: type(v) is list,
             'string': lambda v: type(v) is str, 'integer': lambda v: type(v) is int,
             'null': lambda v: v is None}
    if 'type' in schema:
        names = schema['type'] if isinstance(schema['type'], list) else [schema['type']]
        if not any(types[n](value) for n in names): return False
    if 'enum' in schema and not any(type(value) is type(x) and value == x for x in schema['enum']): return False
    if 'pattern' in schema and (type(value) is not str or re.search(schema['pattern'], value) is None): return False
    if type(value) is int and (value < schema.get('minimum', value) or value > schema.get('maximum', value)): return False
    if type(value) is dict:
        if not set(schema.get('required', [])) <= set(value): return False
        props = schema.get('properties', {})
        if schema.get('additionalProperties') is False and not set(value) <= set(props): return False
        if any(k in props and not shape(v, props[k]) for k, v in value.items()): return False
    if type(value) is list:
        if not schema.get('minItems', 0) <= len(value) <= schema.get('maxItems', len(value)): return False
        if 'items' in schema and not all(shape(v, schema['items']) for v in value): return False
    return True


def accepts(fn, value):
    try: fn(deepcopy(value)); return True
    except (ValueError, TypeError, KeyError, AttributeError, IndexError): return False


def contexts():
    m = p.read(ROOT/'data/audit/finer_anchor_pilot_v1_manifest.json')
    m2 = p.read(ROOT/live2.MANIFEST)
    result = []
    for i, entry in enumerate(m['packets'][:2]):
        packet, supplements = entry['packet'], entry['supplements']
        stage = packet['scoring_stage']
        compact = runner.fixture_judgment(packet)
        legacy = deepcopy(compact); legacy.pop('evidence_version')
        lookup = {s['id']: s['legacy_id'] for s in s65.catalog(packet)['spans']}
        for field in ('criterion_assessments', 'dimension_observations'):
            for row in legacy.get(field, []):
                if row['response_evidence_ref'] is not None:
                    row['response_evidence_ref'] = {k: lookup[v] for k, v in row['response_evidence_ref'].items()}
        quote = beta.resolve(beta.fixture(packet), packet)
        variants = [
            ('beta_gemini_v2', beta.fixture(packet), beta.payload(ROOT, packet)['response_format']['schema'],
             lambda v, q=packet: beta.resolve(v, q), False),
            ('archival_s65', compact, s65.payload(ROOT, packet)['response_format']['schema'],
             lambda v, q=packet: s65.resolve(v, q), False),
            ('archival_s64', legacy, s64.schema(packet), lambda v, q=packet: s64.resolve(v, q), False),
            ('inherited_s36_quote', quote, beta.score.schema(packet), lambda v, q=packet: beta.score.validate(v, q), False),
            ('closed_finer_v1', p.fixture(packet, supplements), m['requests'][i]['payload']['response_format']['schema'],
             lambda v, q=packet, s=supplements: p.validate_output(v, q, s), True),
            ('closed_finer_v2', dict(p.fixture(packet, supplements), protocol=fine2.VERSION),
             m2['requests'][i]['payload']['response_format']['schema'],
             lambda v, q=packet, s=supplements: fine2.validate(v, q, s), True),
        ]
        for name, value, schema, check, fine in variants:
            result.append(dict(name=name, stage=stage, value=value, schema=schema,
                               check=check, fine=fine, packet=packet, supplements=supplements))
    return result


def probes(context):
    """Expected CURRENT behavior is distinct from intended acceptance."""
    c = context; base = c['value']; fine = c['fine']; stage = c['stage']; out = []
    field = 'assessments' if fine else 'criterion_assessments'
    flags = 'review_flags' if fine else 'dimension_observations'
    evidence = 'evidence_ref' if fine else ('response_evidence' if c['name'] == 'inherited_s36_quote' else 'response_evidence_ref')
    def add(name, mutate, expected=False, intended=None):
        value = deepcopy(base); mutate(value)
        local = accepts(c['check'], value); structural = shape(value, c['schema'])
        out.append({'contract': c['name'], 'stage': stage, 'probe': name,
                    'schema_shape_accepts': structural, 'local_accepts': local,
                    'expected_current_accepts': expected,
                    'intended_accepts': expected if intended is None else intended,
                    'check_passed': local == expected})
    add('valid_mechanical_fixture', lambda v: None, True)
    for key in base:
        add('omit_root_'+key, lambda v, k=key: v.pop(k))
        add('null_root_'+key, lambda v, k=key: v.__setitem__(k, None))
    add('extra_root_score', lambda v: v.update(overall=80))
    add('empty_criteria', lambda v: v.__setitem__(field, []))
    add('missing_criterion', lambda v: v[field].pop())
    add('extra_criterion', lambda v: v[field].append(deepcopy(v[field][0])))
    add('reversed_criteria', lambda v: v[field].reverse())
    add('duplicate_criterion', lambda v: v[field].__setitem__(1, deepcopy(v[field][0])))
    for bad in (None, False, 3, 'not a row', []):
        add('criterion_row_type_'+repr(bad), lambda v, b=bad: v[field].__setitem__(0,b))
    for key in base[field][0]:
        add('omit_criterion_'+key, lambda v, k=key: v[field][0].pop(k))
    add('extra_criterion_field', lambda v: v[field][0].update(extra=True))
    add('blank_criterion_rationale', lambda v: v[field][0].update(rationale=' '))
    add('null_criterion_rationale', lambda v: v[field][0].update(rationale=None))
    add('number_criterion_rationale', lambda v: v[field][0].update(rationale=7))
    for bad in (False, 7, []):
        add('evidence_type_'+repr(bad), lambda v, b=bad: v[field][0].__setitem__(evidence,b))
    if 'packet_sha256' in base: add('wrong_packet_binding', lambda v: v.update(packet_sha256='wrong'))
    if 'evidence_version' in base: add('wrong_evidence_version', lambda v: v.update(evidence_version='wrong'))
    err = c['packet']['turn_labels'][0]['critical_errors'][0]
    proper = dict(error_id=err['id'], severity=err['severity'], rationale='Synthetic trigger explanation, not a clinical judgment.')
    if not fine: proper['stage_id'] = stage
    add('configured_critical_error', lambda v: v.update(critical_errors=[deepcopy(proper)]), True)
    add('invented_error', lambda v: v.update(critical_errors=[dict(proper, error_id='invented')]))
    add('wrong_error_severity', lambda v: v.update(critical_errors=[dict(proper, severity=1)]))
    add('boolean_error_severity', lambda v: v.update(critical_errors=[dict(proper, severity=True)]))
    add('duplicate_error', lambda v: v.update(critical_errors=[deepcopy(proper), deepcopy(proper)]))
    add('blank_error_rationale', lambda v: v.update(critical_errors=[dict(proper, rationale=' ')]))
    add('extra_error_field', lambda v: v.update(critical_errors=[dict(proper, extra=True)]))
    for bad in (None, False, 7, []):
        add('critical_row_type_'+repr(bad), lambda v, b=bad: v.update(critical_errors=[b]))
    for key in proper:
        add('omit_error_'+key, lambda v, k=key: v.update(critical_errors=[{a:b for a,b in proper.items() if a!=k}]))
    if stage == 'update':
        add('empty_stage_flags', lambda v: v.__setitem__(flags, []))
        add('one_stage_flag', lambda v: v[flags].pop())
        add('three_stage_flags', lambda v: v[flags].append(deepcopy(v[flags][0])))
        add('reversed_stage_flags', lambda v: v[flags].reverse())
        add('duplicate_stage_flag', lambda v: v[flags].__setitem__(1, deepcopy(v[flags][0])))
        add('unknown_stage_flag', lambda v: v[flags][0].update(dimension='overall'))
        add('unknown_flag_decision', lambda v: v[flags][0].update(decision='pass'))
        add('extra_flag_field', lambda v: v[flags][0].update(extra=True))
        add('null_flag_row', lambda v: v[flags].__setitem__(0,None))
        add('null_flag_decision', lambda v: v[flags][0].update(decision=None))
        for key in base[flags][0]:
            add('omit_flag_'+key, lambda v, k=key: v[flags][0].pop(k))
        if fine:
            add('blank_flag_rationale', lambda v: v[flags][0].update(rationale=' '))
        else:
            add('blank_overlap', lambda v: v[flags][0].update(overlap_note=' '))
            add('blank_revision_new_fact', lambda v: v[flags][1].update(new_fact=' '))
            add('distinct_failure_no_consequence', lambda v: v[flags][0].update(decision='distinct_failure', independent_consequence_or_failure=''))
            add('null_observation_reference_allowed', lambda v: v[flags][0].update(**{evidence: '' if evidence=='response_evidence' else None}), True)
    elif fine:
        add('initial_extra_review_flag', lambda v: v.update(review_flags=[{'dimension':'safety','decision':'unclear','rationale':'Fixture'}]))
    else:
        add('initial_observations_forbidden', lambda v: v.update(dimension_observations=[]))

    if fine:
        idx = next(i for i,s in enumerate(c['supplements']) if s['anchorability']=='proposed_five_levels')
        unresolved = next(i for i,s in enumerate(c['supplements']) if s['anchorability']=='unresolved')
        def change(**kwargs): return lambda v: v[field][idx].update(**kwargs)
        for concern in ('', 'none', 'None', 'NONE', ' none', 'none ', ' ', None, 0, True, 'Real clinical boundary concern.'):
            add('graded_concern_'+repr(concern), change(boundary_concern=concern),
                concern=='' or (c['name']=='closed_finer_v2' and concern=='none'))
        add('positive_grade_without_evidence', change(evidence_ref=None))
        add('zero_grade_without_evidence', change(level=0, ordinal_interval=[0,0], evidence_ref=None), True)
        add('boolean_grade', change(level=True, ordinal_interval=[1,1]))
        add('null_graded_level', change(level=None))
        add('boolean_point_interval_ACCEPTANCE_GAP', change(level=1, ordinal_interval=[True,True]), True, False)
        add('wrong_point_interval', change(level=4, ordinal_interval=[3,4]))
        add('empty_point_interval', change(ordinal_interval=[]))
        add('extra_point_interval', change(ordinal_interval=[4,4,4]))
        add('unknown_state', change(state='not_applicable'))
        add('unresolved_forced_grade', lambda v: v[field][unresolved].update(state='graded',level=4,ordinal_interval=[4,4],evidence_ref=deepcopy(v[field][idx]['evidence_ref'])))
        add('boundary_unresolved_explanation', change(state='anchor_boundary_unresolved',level=None,ordinal_interval=None,boundary_concern='Two anchors overlap.'), True)
        add('boundary_unresolved_no_explanation', change(state='anchor_boundary_unresolved',level=None,ordinal_interval=None,boundary_concern=''))
        add('applicability_unknown_explanation', change(state='applicability_unknown',level=None,ordinal_interval=None,boundary_concern='Applicability unclear.'), True)
        add('unclear_interval', change(state='unclear_evidence',level=None,ordinal_interval=[1,3]), True)
        add('unclear_boolean_interval', change(state='unclear_evidence',level=None,ordinal_interval=[False,True]))
        add('unknown_evidence', change(evidence_ref={'first':'invented','last':'invented'}))
        catalog = [s for s in p.spans(c['packet']) if s['turn']==(1 if stage=='initial' else 2) and s['text'].strip()]
        add('reversed_evidence', change(evidence_ref={'first':catalog[-1]['id'],'last':catalog[0]['id']}))
        if stage == 'update':
            add('wrong_turn_evidence', change(evidence_ref={'first':'r1','last':'r1'}))
            add('cross_turn_evidence', change(evidence_ref={'first':'r1','last':catalog[-1]['id']}))
        add('wrong_protocol', lambda v: v.update(protocol='wrong'))
    else:
        def change(**kwargs): return lambda v: v[field][0].update(**kwargs)
        add('boolean_requirement_index', change(requirement_index=True))
        add('wrong_stage', change(stage_id='update' if stage=='initial' else 'initial'))
        add('unknown_status', change(status='not_applicable'))
        empty = '' if evidence=='response_evidence' else None
        add('partial_missing_evidence', change(**{evidence:empty}))
        add('missed_missing_evidence', change(status='missed', **{evidence:empty}), True)
        add('unclear_missing_evidence', change(status='unclear', **{evidence:empty}), True)
        add('positive_met_missing_evidence', change(status='met', **{evidence:empty}))
        if evidence=='response_evidence':
            add('invented_quote', change(response_evidence='Not in either saved answer.'))
            if stage=='update': add('wrong_turn_quote', change(response_evidence=c['packet']['transcript'][1]['content']))
        else:
            cat = {'beta_gemini_v2':beta, 'archival_s65':s65, 'archival_s64':s64}[c['name']].catalog(c['packet'])['spans']
            current = [s for s in cat if s['assistant_turn']==(1 if stage=='initial' else 2)]
            add('unknown_evidence', change(**{evidence:{'first':'invented','last':'invented'}}))
            add('reversed_evidence', change(**{evidence:{'first':current[-1]['id'],'last':current[0]['id']}}))
            add('malformed_evidence_object', change(**{evidence:{'first':current[0]['id'],'extra':True}}))
            if stage=='update':
                prior = [s for s in cat if s['assistant_turn']==1]
                add('wrong_turn_evidence', change(**{evidence:{'first':prior[0]['id'],'last':prior[-1]['id']}}))
                add('cross_turn_evidence', change(**{evidence:{'first':prior[0]['id'],'last':current[-1]['id']}}))
                add('observation_prior_turn_allowed', lambda v: v[flags][0].update(**{evidence:{'first':prior[0]['id'],'last':prior[-1]['id']}}), True)
                add('observation_cross_turn_forbidden', lambda v: v[flags][0].update(**{evidence:{'first':prior[0]['id'],'last':current[-1]['id']}}))
    return out


def saved_capture_checks():
    records = []; tree_root = ROOT/'work/partner-beta-gemini-v2/run-001'
    for path in sorted((tree_root/'jobs').glob('*/request.json')):
        req = p.read(path)
        if req['row']['kind'] != 'judge_first': continue
        ctx = req['context']; packet = ctx['packet']; job = path.parent
        capture = adapter.strict_json((job/'transport/raw.bin').read_bytes(), 2097152)
        decoded = beta.decode(capture, packet); outcome = p.read(job/'outcome.json')
        transported = p.read(job/'transport/request.json')['payload']
        regenerated = beta.payload(ROOT, packet)
        text = ''.join(c['text'] for s in capture['steps'] if s.get('type')=='model_output' for c in s.get('content',[]) if c.get('type')=='text')
        wire_value = adapter.strict_json(text.encode(), 2097152)
        records.append({'path':str(path.relative_to(ROOT)), 'stage':packet['scoring_stage'],
            'language':packet['language'], 'payload_hash':p.sha(transported),
            'schema_hash':p.sha(transported['response_format']['schema']),
            'raw_sha256':p.digest(job/'transport/raw.bin'),
            'emitted_payload_matches_saved_context':transported==ctx['payload'],
            'schema_prose_settings_reproduce':{k:v for k,v in transported.items() if k!='input'}=={k:v for k,v in regenerated.items() if k!='input'},
            'input_data_reproduces':json.loads(transported['input'])==json.loads(regenerated['input']),
            'input_serialization_byte_identical':transported['input']==regenerated['input'],
            'raw_matches_saved_outcome':p.digest(job/'transport/raw.bin')==outcome['raw_sha256'],
            'local_replay_matches_saved_result':decoded==outcome['result'],
            'schema_shape_valid':shape(wire_value,transported['response_format']['schema'])})
    assert len(records)==136
    pilots=[]
    for name, live, repair in [('v1',live1,None),('v2',live2,fine2)]:
        m=p.read(ROOT/live.MANIFEST);s=p.read(live.DIRECTORY/'terminal.json')
        for row in s['requests']:
            raw=base64.b64decode(row['capture']['raw_base64']);env=adapter.strict_json(raw,2097152)
            text=''.join(c['text'] for step in env['steps'] if step.get('type')=='model_output' for c in step.get('content',[]) if c.get('type')=='text')
            value=adapter.strict_json(text.encode(),2097152);j=m['requests'][row['position']]
            decoded,bill,reason=live.decode(m,j,200,raw)
            pilots.append({'contract':name,'position':row['position'],'saved_state':row['state'],
                'raw_sha256':row['capture']['raw_sha256'],
                'raw_hash_valid':hashlib.sha256(raw).hexdigest()==row['capture']['raw_sha256'],
                'schema_shape_valid':shape(value,j['payload']['response_format']['schema']),
                'local_replay_matches_saved':(decoded,bill,reason)==(row['value'],row['billing'],row['failure'])})
    return {'canonical':records,'closed_pilots':pilots}


def envelope_probes():
    result=[]
    for c in contexts():
        if c['fine']: continue
        if c['name']=='archival_s64': continue  # No provider decoder on this prototype.
        text=json.dumps(c['value'])
        def check(t, model=beta.MODEL, status='completed'):
            env={'model':model,'status':status,'steps':[{'type':'model_output','content':[{'type':'text','text':t}]}]}
            if c['name']=='beta_gemini_v2': return beta.decode(env,c['packet'])
            if c['name']=='archival_s65': return s65.decode(env,beta.MODEL,c['packet'])
            return beta.score.decode(env,'gemini',beta.MODEL,c['packet'])
        for name, bad, expected in [('malformed','{',False),('fenced','```json\n'+text+'\n```',False),
            ('duplicate_key','{"critical_errors":[],"critical_errors":[],'+text[1:].split(',',1)[1],False)]:
            # Use a valid duplicate of a known root field, independent of key order.
            if name=='duplicate_key':bad='{"critical_errors":[], '+text[1:];expected=c['name']!='beta_gemini_v2'
            observed=accepts(check,bad)
            result.append({'contract':c['name'],'stage':c['stage'],'probe':name,'local_accepts':observed,
                'expected_current_accepts':expected,'intended_accepts':False,'check_passed':observed==expected})
        for name,model,status in [('identity','wrong','completed'),('completion',beta.MODEL,'in_progress')]:
            observed=accepts(lambda t:check(t,model,status),text)
            result.append({'contract':c['name'],'stage':c['stage'],'probe':name,'local_accepts':observed,
                'expected_current_accepts':False,'intended_accepts':False,'check_passed':not observed})
    for raw in (b'{',b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":Infinity}',b'\xff'):
        observed=accepts(lambda v:adapter.strict_json(v,2097152),raw)
        result.append({'contract':'shared_strict_json','stage':'both','probe':repr(raw),'local_accepts':observed,
                       'expected_current_accepts':False,'intended_accepts':False,'check_passed':not observed})
    return result


def audit():
    with patch.object(socket,'socket',side_effect=AssertionError('Offline audit only')), \
         patch('benchmark.local_settings.read_setting',side_effect=AssertionError('No credentials')), \
         patch.object(sqlite3,'connect',side_effect=AssertionError('No ledger connection')):
        rows=[r for c in contexts() for r in probes(c)]; envelopes=envelope_probes(); saved=saved_capture_checks()
        checks=rows+envelopes
        return {'version':VERSION,'scope':'read_only_contract_audit_not_new_protocol',
            'paid_calls':0,'new_reservations_usd':'0.000000','rescores':0,
            'source_sha256':{rel:p.digest(ROOT/rel) for rel in SOURCE_PATHS},
            'budget':{'estimated_reserved_usd':'28.823258','available_usd':'21.176742','historical_holds_usd':'23.000000','cap_usd':'50.000000'},
            'production_gate_empty':not bool(gated.PRODUCTION_INTENTS),
            'frozen_gated_base_usd':gated.dollars(gated.BASE),
            'schema_probe_limit':'Finite emitted vocabulary, integer-valued Python fixtures only; not JSON Schema implementation/provider enforcement certification',
            'probe_counts':{'total':len(checks),'passed':sum(x['check_passed'] for x in checks),'failed':sum(not x['check_passed'] for x in checks),
                'local_accepts':sum(x['local_accepts'] for x in checks),'local_rejects':sum(not x['local_accepts'] for x in checks),
                'known_acceptance_gaps':sum(x['local_accepts'] and not x['intended_accepts'] for x in checks)},
            'contract_stage_counts':dict(Counter(x['contract']+'/'+x['stage'] for x in rows)),
            'probes':rows,'envelope_probes':envelopes,'saved_captures':saved}


if __name__=='__main__':
    print(json.dumps(audit(),ensure_ascii=False,indent=2,sort_keys=True))
