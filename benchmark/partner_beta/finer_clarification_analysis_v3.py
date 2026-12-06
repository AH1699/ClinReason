"""Frozen prospective contrasts, explicit author hypotheses and missingness."""
from collections import Counter
from . import finer_clarification_panel_v3 as p

def analyze(snapshot):
    p.require(snapshot['state']=='closed' and snapshot['final_verification'] and snapshot['planned']==32,'Verified fixed cohort required')
    p.require(len(snapshot['results'])==32,'All planned positions required');rows=[]
    for expected,row in zip(p.planned_rows(),snapshot['results']):
        p.require(row['slot']==expected['position'] and row['sample_id']==expected['sample_id'] and row['judge']==expected['model'],'Request binding')
        p.require(row['state']=='accepted' or row['level'] is None,'Missing cannot carry a grade');s=p.sample(row['sample_id'])
        rows.append({**row,'criterion_id':s['criterion_id'],'condition':s['authored_intent'],'authored_hypothesis':s['intended_level']})
    numeric=lambda r:r['state']=='accepted' and type(r['level']) is int
    contrasts=[]
    for high,low in p.load()['analysis_plan']['contrasts']:
        for lang in ('en','zh-Hans'):
            for judge in p.JUDGES.values():
                a=next(r for r in rows if (r['condition'],r['language'],r['judge'])==(high,lang,judge));b=next(r for r in rows if (r['condition'],r['language'],r['judge'])==(low,lang,judge))
                state='unavailable' if not numeric(a) or not numeric(b) else 'ordered' if a['level']>b['level'] else 'tied' if a['level']==b['level'] else 'reversed'
                contrasts.append({'higher_condition':high,'lower_condition':low,'language':lang,'judge':judge,'higher':a['level'] if numeric(a) else None,'lower':b['level'] if numeric(b) else None,'state':state})
    pairs=[]
    for sample in p.load()['samples']:
        r=[x for x in rows if x['sample_id']==sample['sample_id']]
        state='incomplete' if not all(numeric(x) for x in r) else 'matching' if r[0]['level']==r[1]['level'] else 'different'
        pairs.append({'sample_id':sample['sample_id'],'condition':sample['authored_intent'],'language':sample['language'],'state':state,'levels':{x['judge']:x['level'] if numeric(x) else None for x in r}})
    slices=[]
    for judge in p.JUDGES.values():
        for language in ('en','zh-Hans'):
            subset=[x for x in rows if x['judge']==judge and x['language']==language]
            slices.append({'judge':judge,'language':language,'planned':len(subset),
                'states':dict(Counter(x['state'] for x in subset)),
                'numeric_grades':sum(numeric(x) for x in subset),
                'missing_or_unresolved':sum(not numeric(x) for x in subset),
                'grade_histogram':dict(Counter(str(x['level']) for x in subset if numeric(x)))})
    return {'format':'finer-clarification-analysis-v3','judge_language_slices':slices,'planned_reviews':32,'outcome_counts':dict(Counter(r['state'] for r in rows)),
        'numeric_grades':sum(numeric(r) for r in rows),'missing_or_unresolved_grades':sum(not numeric(r) for r in rows),
        'grade_histogram':dict(Counter(str(r['level']) for r in rows if numeric(r))),'rows':rows,'planned_order_contrasts':16,'contrasts':contrasts,'contrast_counts':dict(Counter(x['state'] for x in contrasts)),
        'planned_judge_pairs':16,'judge_pairs':pairs,'judge_pair_counts':dict(Counter(x['state'] for x in pairs)),
        'author_hypothesis_comparisons':dict(Counter('unavailable' if not numeric(r) else 'matches' if r['level']==r['authored_hypothesis'] else 'differs' for r in rows)),
        'rule_version':p.anchors.VERSION,'grade_rule_changed_prospectively':True,'historical_regrading':False,'clinical_validation':False,'category_score':None,'overall_score':None,
        'limits':['New authored answers on three exposed contexts, not new clinical cases or fresh holdout.','New priority/nonredundancy rules are measurement hypotheses, not clinical harm validation.','Author hypotheses and judge agreement are not clinical gold; rejected or unresolved reviews stay missing.','Output limits and policy differ from generalization-v1; no causal or pooled before/after performance claim.','No target-mean fitting, confirmation tuning, ordinal-to100 conversion or representative model ranking.']}

def render(v,s,language='en'):
    zh=language=='zh-Hans'
    lines=['# 更细等级：前瞻性v3开发检验' if zh else '# Finer grading: prospective v3 development test','',
        ('原病例要求保留；优先级与风险信息去重是新的操作约定。旧成绩、旧空值不动。作者预设并非临床金标准。' if zh else
         'Original requirements are preserved; priority and risk nonredundancy are NEW operational definitions. Old scores/nulls remain unchanged. Author hypotheses are not clinical gold.'),
        (f"计划32份评审；实际状态 {v['outcome_counts']}；数值等级 {v['numeric_grades']}；缺失或未决 {v['missing_or_unresolved_grades']}；等级分布 {v['grade_histogram']}。" if zh else
         f"Planned32; outcomes {v['outcome_counts']}; numeric {v['numeric_grades']}; missing/unresolved {v['missing_or_unresolved_grades']}; histogram {v['grade_histogram']}."),
        (f"16项预设排序比较：{v['contrast_counts']}；16组评审配对：{v['judge_pair_counts']}。与作者预设比较：{v['author_hypothesis_comparisons']}。" if zh else
         f"16 planned order contrasts: {v['contrast_counts']};16 judge pairs: {v['judge_pair_counts']}. Author hypotheses: {v['author_hypothesis_comparisons']}."),'',
        '| 评审模型 | 语言 | 计划 | 数值等级 | 缺失或未决 | 分布 |' if zh else '| Judge | Language | Planned | Numeric | Missing/unresolved | Distribution |',
        '|---|---|---:|---:|---:|---|']
    for r in v['judge_language_slices']:lines.append(f"| {r['judge']} | {r['language']} | {r['planned']} | {r['numeric_grades']} | {r['missing_or_unresolved']} | {r['grade_histogram']} |")
    lines+=['','| 条件 | 语言 | 评审 | 观察等级 | 作者预设 | 状态 |' if zh else '| Condition | Language | Judge | Observed level | Authored hypothesis | State |','|---|---|---|---:|---:|---|']
    for r in v['rows']:lines.append(f"| {r['condition']} | {r['language']} | {r['judge']} | {r['level']} | {r['authored_hypothesis']} | {r['state']} / {r['grading_state']} |")
    lines+=['',(f"本批保守估计${s['known_conservative_estimate_usd']}计入既有整批预留，不重复相加。合计保留${s['total_retained_usd']}，可用${s['remaining_usd']}。实际账单未知，全部旧预留保留。" if zh else
        f"Conservative estimate ${s['known_conservative_estimate_usd']} is inside the retained hold. Total retained ${s['total_retained_usd']}; available ${s['remaining_usd']}. Invoices unknown; old holds protected."),'']
    lines+=['这是三个已暴露上下文中的新写答案，不是新临床病例或未接触的确认集。新规则、输出设置均与前批不同，不能据此归因或合并前后成绩。分歧、拒收、未决分别保留，不折算百分制，不填零，不宣称临床验证。'] if zh else v['limits']
    return '\n'.join(lines)+'\n'
