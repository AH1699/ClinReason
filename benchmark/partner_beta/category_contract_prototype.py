"""Offline authored-fixture prototype, not a repairer or provider adapter.

Shows exact span-ID citations and case-fixed applicability for a prospective
contract. No live payload, admission, historical-response input or new policy.
"""
from copy import deepcopy
import json
from . import measured_category_v2 as old

VERSION='category-span-contract-authored-prototype-v1'


def packet(case_id,answer,*,origin):
    old.require(origin=='authored_fixture','Only new authored software fixtures')
    old.require(type(answer) is str and bool(answer.strip()) and len(answer.encode())<=12000,'Bounded fixture text')
    row=deepcopy(next(r for r in old.schedule() if r['case_id']==case_id and r['kind']=='review' and r['provider']=='google'))
    old.require(row['mode']=='numeric','Unresolved variants stay observation-only')
    row.update(provider='authored_fixture',judge='authored_fixture',model='authored_fixture_reviewer',
        candidate_provider='authored_fixture',candidate_model='authored_fixture')
    row['id']='prototype-'+old.sha({'case_id':case_id,'answer':answer,'version':VERSION})
    spans=[];offset=0
    for line in answer.splitlines(keepends=True):
        if line.strip():spans.append({'id':'s'+str(len(spans)+1),'start':offset,'end':offset+len(line),'quote':line})
        offset+=len(line)
    schema=deepcopy(old.output_schema(row));allowed=[x['id'] for x in spans]
    for section in ('requirements','errors','dimension_scores'):
        for item in schema['properties'][section]['properties'].values():
            item['properties']['evidence']={'type':'array','items':{'type':'string','enum':allowed}}
    eligible=old.variant(case_id)['case']['applicable_dimensions']
    for name,item in schema['properties']['dimension_scores']['properties'].items():
        item['properties']['applicable']={'type':'boolean','enum':[name in eligible]}
        if name not in eligible:item['properties']['score']={'type':'null'}
    return {'version':VERSION,'origin':origin,'simulation_only':True,'adopted':False,
        'request_binding':{'row':row,'answer':answer},'answer_sha256':old.text_sha(answer),
        'spans':spans,'schema':schema,'new_provider_calls':0,'historical_regrading':False}


def decode_fixture(bound,review):
    old.require(bound==packet(bound['request_binding']['row']['case_id'],bound['request_binding']['answer'],origin=bound['origin']),'Fixture binding changed')
    old.require(bound['simulation_only'] and not bound['adopted'],'Prototype only')
    value=deepcopy(review);ids={s['id']:s for s in bound['spans']}
    for section in ('requirements','errors','dimension_scores'):
        old.require(type(value.get(section)) is dict,'Fixture section missing')
        for item in value[section].values():
            old.require(type(item.get('evidence')) is list,'Citation list required')
            old.require(all(type(k) is str and k in ids for k in item['evidence']),'Unknown exact span ID')
            old.require(len(set(item['evidence']))==len(item['evidence']),'Duplicate span ID')
            item['evidence']=[ids[k]['quote'] for k in item['evidence']]
    # Deterministic serialization resolves exact bytes, without fuzzy matching,
    # removing contradictions or changing any numerical/clinical requirement.
    return old.decode(bound['request_binding'],json.dumps(value,ensure_ascii=False))


def example():
    case=next(r['case_id'] for r in old.schedule() if r['kind']=='review' and r['mode']=='numeric')
    p=packet(case,'First authored software observation.\n第二条自编程序观察。',origin='authored_fixture')
    return {**p,'purpose':'Inert serialization example; no clinical content or actual model review.',
        'fixes_proposed':['Exact supplied span IDs avoid retyped quotations.',
            'Singleton applicability fields preserve original case metadata.'],
        'limits':['Software fixtures only; not measured reliability or clinical validation.',
            'Closed category reviews stay rejected; this never imports or repairs them.',
            'A future live version needs a distinct frozen design, new eligible targets and sufficient reserved budget.'],
        'category_score':None,'overall_score':None}
