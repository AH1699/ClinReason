"""Descriptive planned-denominator analysis; author hypotheses are not gold."""
from collections import Counter
from pathlib import Path
import hashlib,json
from . import five_level_boundary_bridge_v3 as bridge


def category_readiness(bundle):
    """Read the pinned catalogue; authored probe reviews never fill its slots."""
    path=Path(__file__).resolve().parents[2]/bundle['config']['source_inventory']
    raw=path.read_bytes()
    bridge.require(hashlib.sha256(raw).hexdigest()==bundle['config']['source_inventory_sha256'],'Pinned catalogue changed')
    material=json.loads(raw)['material'];groups={};slots=[]
    for row in material['rows']:
        for criterion in row['requirements']:
            state='development' if criterion['development_five_levels_available'] else 'unresolved'
            slots.append(state);groups.setdefault(row['group'],Counter())[state]+=1
    return {'planned_slots':len(slots),'development_slots':slots.count('development'),
            'unresolved_slots':slots.count('unresolved'),'by_group':{k:dict(v) for k,v in groups.items()},
            'operational_slots_promoted':0,'four_communication_variants':'observation_only',
            'reason':'Authored unadopted criterion probes are not eligible model/category observations'}


def pair_state(a,b):
    if 'missing_review' in (a['state'],b['state']):return 'missing_review'
    if a['level'] is None or b['level'] is None:
        return 'both_null' if a['level'] is None and b['level'] is None else 'numeric_null_difference'
    return 'numeric_agreement' if a['level']==b['level'] else 'numeric_difference'


def summarize(bundle,captures):
    replay=bridge.replay(bundle,captures)
    records={r['request_id']:r for r in replay['records']};rows=[];slices=[]
    for request in bundle['requests']:
        record=records.get(request['id']);local=[]
        for key,example in bundle['host_only_maps'][request['id']].items():
            value=record['review']['examples'][key] if record else None
            level=value['level'] if value else None
            state='missing_review' if value is None else 'reviewed_null' if level is None else 'reviewed_numeric'
            selected=bridge.evidence.resolve(request['packet']['payload']['evidence_catalogue'],
                bridge.evidence.digest(request['packet']['payload']['evidence_catalogue']),
                request['packet']['payload']['examples'],key,value['evidence_ids']) if value else []
            row={'example_id':example['id'],'criterion_id':request['criterion_id'],'language':request['language'],
                 'judge':request['judge'],'model':request['model'],'state':state,'level':level,
                 'rationale':value['rationale'] if value else None,'selected_evidence':selected,
                 'text':example['text'],'origin':example['origin'],'author_hypothesis':example['expected_draft_level'],
                 'hypothesis_comparison':'missing' if value is None else 'matches' if level==example['expected_draft_level'] else 'differs'}
            local.append(row);rows.append(row)
        slices.append({'criterion_id':request['criterion_id'],'language':request['language'],'judge':request['judge'],
                       'planned':10,'counts':dict(Counter(r['state'] for r in local)),
                       'critique':record['review']['critique'] if record else None,'verdict':record['review']['verdict'] if record else None})
    def get(i,lang,variant,judge):return next(r for r in rows if r['example_id']==f'{i}/{lang}/{variant}' and r['judge']==judge)
    comparisons=[]
    for contrast in bundle['config']['planned_contrasts']:
        i=contrast['criterion_index'];lower=contrast['lower'];upper=contrast['upper']
        for lang in ('en','zh-Hans'):
            for judge in ('google','minimax'):
                a,c=get(i,lang,lower,judge),get(i,lang,upper,judge);state=pair_state(a,c)
                result=state if state in ('missing_review','both_null','numeric_null_difference') else ('equal' if a['level']==c['level'] else 'ordered' if a['level']<c['level'] else 'reversed')
                comparisons.append({**contrast,'language':lang,'judge':judge,'kind':str(i)+':'+lower+'__'+upper,'levels':[a['level'],c['level']],'result':result})
    judges=[];languages=[]
    for e in bundle['config']['examples']:
        pair=[r for r in rows if r['example_id']==e['id']]
        judges.append({'example_id':e['id'],'state':pair_state(*pair),'levels':[r['level'] for r in pair],
                       'gap_at_least_two':all(r['level'] is not None for r in pair) and abs(pair[0]['level']-pair[1]['level'])>=2})
        if e['language']=='en':
            i,_,variant=e['id'].split('/')
            for judge in ('google','minimax'):
                a,c=get(int(i),'en',variant,judge),get(int(i),'zh-Hans',variant,judge)
                languages.append({'example_en':e['id'],'judge':judge,'levels_en_zh':[a['level'],c['level']],'state':pair_state(a,c)})
    return {'planned_observations':80,'rows':rows,'slices':slices,'observation_counts':dict(Counter(r['state'] for r in rows)),
            'hypothesis_counts':dict(Counter(r['hypothesis_comparison'] for r in rows)),
            'comparisons':comparisons,'comparison_counts':{kind:dict(Counter(c['result'] for c in comparisons if c['kind']==kind)) for kind in sorted({c['kind'] for c in comparisons})},
            'judge_pairs':judges,'judge_pair_counts':dict(Counter(p['state'] for p in judges)),
            'language_pairs':languages,'language_pair_counts':dict(Counter(p['state'] for p in languages)),
            'category_readiness':category_readiness(bundle),
            'category_score':None,'overall_score':None,'rubric_activated':False,'clinical_validation':False,
            'candidate_model_performance':False,'automatic_semantic_evidence_validation':False}
