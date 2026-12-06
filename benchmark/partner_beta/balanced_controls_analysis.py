"""Prespecified descriptive analysis of the new authored-control cohort."""
from collections import Counter
from itertools import combinations
from . import balanced_controls as p

def analyze(snapshot):
    p.require(snapshot['state']=='closed' and snapshot['final_verification'] and snapshot['planned']==24,'Verified closed cohort required')
    plan=p.planned_rows();rows=snapshot['results'];p.require(len(rows)==24,'Every planned position required')
    enriched=[]
    for expected,row in zip(plan,rows):
        p.require(row['slot']==expected['position'] and row['sample_id']==expected['sample_id'] and row['judge']==expected['model'],'Position binding changed')
        p.require(row['state']=='accepted' or row['level'] is None,'Rejected/missing result cannot carry a grade')
        s=p.sample(row['sample_id']);enriched.append({**row,'criterion_id':s['criterion_id'],'authored_intent':s['authored_intent']})
    numeric=lambda r:r['state']=='accepted' and type(r['level']) is int
    slices=[]
    for criterion in sorted({s['criterion_id'] for s in p.load()['samples']}):
        for language in ('en','zh-Hans'):
            for judge in p.JUDGES.values():
                for intent in ('complete','partial','misleading'):
                    group=[r for r in enriched if (r['criterion_id'],r['language'],r['judge'],r['authored_intent'])==(criterion,language,judge,intent)]
                    p.require(len(group)==1,'Fixed slice denominator changed')
                    slices.append({'criterion':criterion,'language':language,'judge':judge,'authored_intent':intent,'planned':1,
                        'states':dict(Counter(r['state'] for r in group)),'numeric':sum(numeric(r) for r in group),
                        'missing_or_unresolved':sum(not numeric(r) for r in group),'levels':[r['level'] if numeric(r) else None for r in group]})
    contrasts=[]
    for criterion in sorted({r['criterion_id'] for r in enriched}):
        for language in ('en','zh-Hans'):
            for judge in p.JUDGES.values():
                group={r['authored_intent']:r for r in enriched if (r['criterion_id'],r['language'],r['judge'])==(criterion,language,judge)}
                for high,low in combinations(('complete','partial','misleading'),2):
                    a,b=group[high],group[low];state='unavailable'
                    if numeric(a) and numeric(b):state='ordered' if a['level']>b['level'] else 'tied' if a['level']==b['level'] else 'reversed'
                    contrasts.append({'criterion':criterion,'language':language,'judge':judge,'intended_higher':high,'intended_lower':low,
                        'higher_level':a['level'] if numeric(a) else None,'lower_level':b['level'] if numeric(b) else None,'state':state})
    pairs=[]
    for sample in p.load()['samples']:
        group=[r for r in enriched if r['sample_id']==sample['sample_id']];p.require(len(group)==2,'Judge pair denominator changed')
        state='incomplete'
        if all(numeric(r) for r in group):state='matching' if group[0]['level']==group[1]['level'] else 'different'
        pairs.append({'sample_id':sample['sample_id'],'criterion':sample['criterion_id'],'language':sample['language'],
            'authored_intent':sample['authored_intent'],'levels':{r['judge']:r['level'] if numeric(r) else None for r in group},'state':state})
    return {'format':'balanced-development-readout-v1','cohort':'authored_controls_not_candidate_model_performance','planned_reviews':24,
        'outcome_counts':dict(Counter(r['state'] for r in enriched)),
        'accepted_numeric_grades':sum(numeric(r) for r in enriched),'missing_or_unresolved_grades':sum(not numeric(r) for r in enriched),
        'grade_histogram':dict(Counter(str(r['level']) for r in enriched if numeric(r))),
        'slices':slices,'planned_ordering_contrasts':24,'ordering_counts':dict(Counter(c['state'] for c in contrasts)),
        'ordering_contrasts':contrasts,'planned_judge_pairs':12,'judge_pair_counts':dict(Counter(x['state'] for x in pairs)),
        'judge_pairs':pairs,'canonical_score':None,'category_score':None,'clinical_validation':False,'historical_regrading':False,
        'limitations':['Two exposed initial-stage criteria; authored controls and intended order are not clinical gold.',
            'No repetitions or fresh confirmation; neither language equivalence nor generalization is established.',
            'New cohort and format differ from prior cohorts; acceptance differences do not isolate a causal format effect.',
            'No target-mean fitting, ordinal-to-100 conversion, pooled model ranking or missing-as-zero.']}

def render(value,snapshot,language='en'):
    zh=language=='zh-Hans'
    lines=['## 新的平衡开发对照' if zh else '## New balanced development controls','',
        ('这是新写的实验对照答案，不是候选模型的成绩，也不是临床金标准。原病例要求和等级函数未修改。' if zh else
         'These are newly authored experimental controls, not candidate-model performance or clinical gold. Original requirements and grade functions are unchanged.'),
        f"{'计划评审' if zh else 'Planned reviews'}: 24; {'结果' if zh else 'outcomes'}: {value['outcome_counts']}.",
        f"{'有效等级' if zh else 'Numeric grades'}: {value['accepted_numeric_grades']}; {'缺失或未决' if zh else 'missing/unresolved'}: {value['missing_or_unresolved_grades']}; {'分布' if zh else 'histogram'}: {value['grade_histogram']}.",
        f"{'预先指定的 24 个排序比较' if zh else '24 prespecified ordering contrasts'}: {value['ordering_counts']}.",
        f"{'12 对评审' if zh else '12 judge pairs'}: {value['judge_pair_counts']}.",
        (f"保留 ${snapshot['total_retained_usd']}，可用 ${snapshot['remaining_usd']}；本批保守估计 ${snapshot['known_conservative_estimate_usd']} 已含在整批预留内，实际账单未知。" if zh else
         f"Retained ${snapshot['total_retained_usd']}; available ${snapshot['remaining_usd']}. The unit's ${snapshot['known_conservative_estimate_usd']} conservative estimate is included in its retained hold; invoices remain unknown."),'',
        '| Criterion | Language | Judge | Authored intent | Level | Missing/unresolved |','|---|---|---|---|---:|---:|']
    for row in value['slices']:lines.append(f"| {row['criterion']} | {row['language']} | {row['judge']} | {row['authored_intent']} | {row['levels'][0] if row['levels'][0] is not None else 'null'} | {row['missing_or_unresolved']} |")
    lines+=['',('只观察两个已暴露的病例要求；不按预期分布调分，不把缺失补成零，不合并旧批次，也不宣称完成临床校准。' if zh else
        'Only two exposed criteria are observed. No fitting to the intended distribution, missing-as-zero, pooling with old cohorts or claim of completed clinical calibration.'),'']
    return '\n'.join(lines)
