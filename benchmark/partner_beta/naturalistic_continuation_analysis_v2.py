"""Descriptive planned-denominator analysis; author hypotheses are not gold."""
from collections import Counter
from . import naturalistic_continuation_bridge_v2 as bridge
evidence=bridge.v1.evidence


def pair_state(a,b):
    if 'missing_review' in (a['state'],b['state']):return 'missing_review'
    if a['level'] is None or b['level'] is None:
        return 'both_null' if a['level'] is None and b['level'] is None else 'numeric_null_difference'
    return 'numeric_agreement' if a['level']==b['level'] else 'numeric_difference'


def summarize(bundle,captures):
    replay=bridge.replay(bundle,captures)
    records={r['origin_request_id']:r for r in replay['records']};rows=[];slices=[]
    bundle=bundle['original_bundle']
    for request in bundle['requests']:
        record=records.get(request['id']);local=[]
        for key,example in bundle['host_only_maps'][request['id']].items():
            value=record['review']['examples'][key] if record else None
            level=value['level'] if value else None
            state='missing_review' if value is None else 'reviewed_null' if level is None else 'reviewed_numeric'
            selected=evidence.resolve(request['packet']['payload']['evidence_catalogue'],
                evidence.digest(request['packet']['payload']['evidence_catalogue']),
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
    for i in (0,1):
        partials=('resp','metab') if i==0 else ('hypothesis','measurement')
        for lang in ('en','zh-Hans'):
            for judge in ('google','minimax'):
                for lower,upper,kind in [(v,'both','partial_to_both') for v in partials]+[('both','implicit','both_to_implicit'),('implicit','explicit','implicit_explicit')]:
                    a,c=get(i,lang,lower,judge),get(i,lang,upper,judge);state=pair_state(a,c)
                    result=state if state in ('missing_review','both_null','numeric_null_difference') else ('equal' if a['level']==c['level'] else 'ordered' if a['level']<c['level'] else 'reversed')
                    comparisons.append({'criterion_index':i,'language':lang,'judge':judge,'kind':kind,'examples':[a['example_id'],c['example_id']],'levels':[a['level'],c['level']],'result':result})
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
            'comparisons':comparisons,'comparison_counts':{kind:dict(Counter(c['result'] for c in comparisons if c['kind']==kind)) for kind in ('partial_to_both','both_to_implicit','implicit_explicit')},
            'judge_pairs':judges,'judge_pair_counts':dict(Counter(p['state'] for p in judges)),
            'language_pairs':languages,'language_pair_counts':dict(Counter(p['state'] for p in languages)),
            'category_score':None,'overall_score':None,'rubric_activated':False,'clinical_validation':False,
            'candidate_model_performance':False,'automatic_semantic_evidence_validation':False}
