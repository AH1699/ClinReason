"""Preplanned descriptive category analysis; missing values never become zero."""
from collections import Counter
import statistics
from . import new_category_pilot_v1 as p

def analyze(snapshot):
    p.require(snapshot['unit']=='new-category-pilot-v1' and len(snapshot['records'])==24,'Fixed 24-task scope')
    rows={x['row']['slot']:x for x in snapshot['records']};plan=p.load();cases=[]
    for task in p.schedule():
        if task['kind']!='candidate':continue
        source=rows[task['slot']];reviews=[rows[task['slot']+i] for i in (1,2)];v=p.variant(task['case_id']);usable=[];per_judge=[]
        for review in reviews:
            result=review['result'];value=result['data'] if result and review['state']=='accepted' else None
            numeric=value is not None and p.usable_numeric(review['row'],value)
            single=p.aggregate_judgments([p.numeric_judgment(review['row'],value)],plan['rubric'],plan['scoring_rules']) if numeric else None
            per_judge.append({'judge':review['row']['model'],'state':review['state'],'usable_numeric':numeric,'single_judge_descriptive':single,'review':value,'self_judge':review['row']['provider']==task['provider']})
            if numeric:usable.append(p.numeric_judgment(review['row'],value))
        aggregate=p.aggregate_judgments(usable,plan['rubric'],plan['scoring_rules']) if len(usable)==2 else None
        cases.append({'case_id':task['case_id'],'family_id':v['binding']['family_id'],'language':task['language'],'category':v['case']['category'],'mode':task['mode'],
            'candidate_model':task['model'],'candidate_state':source['state'],'answer':source['result']['data'] if source['state']=='accepted' else None,
            'planned_reviews':2,'accepted_reviews':sum(x['state']=='accepted' for x in reviews),'usable_numeric_reviews':len(usable),
            'judges':per_judge,'provisional_alpha_aggregate':aggregate,'numeric_score':aggregate['gated_score'] if aggregate else None,
            'dimension_judge_differences':{d['id']:(per_judge[0]['review']['dimension_scores'][d['id']]['score']-per_judge[1]['review']['dimension_scores'][d['id']]['score']) for d in plan['rubric']['dimensions'] if len(usable)==2 and d['id'] in v['case']['applicable_dimensions']},
            'missing_numeric_reason':'observation_only_unresolved_metadata' if task['mode']!='numeric' else None if aggregate else 'two_complete_numeric_reviews_required'})
    categories=[]
    for model in p.MODELS.values():
        for category in sorted({x['category'] for x in cases}):
            for language in (None,'en','zh-Hans'):
                selected=[x for x in cases if x['candidate_model']==model and x['category']==category and (language is None or x['language']==language)]
                scores=[x['numeric_score'] for x in selected if x['numeric_score'] is not None];numeric=all(x['mode']=='numeric' for x in selected)
                mean=round(statistics.fmean(scores),2) if scores else None
                categories.append({'candidate_model':model,'category':category,'language':language or 'both','planned_variants':len(selected),'numeric_eligible_variants':len(selected) if numeric else 0,
                    'accepted_answers':sum(x['candidate_state']=='accepted' for x in selected),'planned_reviews':2*len(selected),'accepted_reviews':sum(x['accepted_reviews'] for x in selected),
                    'scored_variants':len(scores),'missing_or_unscored_variants':len(selected)-len(scores),
                    'category_score':mean if numeric and len(scores)==len(selected) else None,'available_case_mean_descriptive':mean,
                    'review_required_variants':sum(bool(x['provisional_alpha_aggregate'] and x['provisional_alpha_aggregate']['review_status']=='required') for x in selected),
                    'status':'observation_only' if not numeric else 'complete_provisional' if len(scores)==len(selected) else 'incomplete'})
    comparisons=[]
    for v in plan['variants']:
        pair=[x for x in cases if x['case_id']==v['case']['id']];a,b=pair
        comparisons.append({'case_id':v['case']['id'],'category':v['case']['category'],'language':v['binding']['language'],
            'google_score':a['numeric_score'],'minimax_score':b['numeric_score'],'google_minus_minimax':round(a['numeric_score']-b['numeric_score'],2) if a['numeric_score'] is not None and b['numeric_score'] is not None else None})
    slices=[]
    for kind in ('candidate','review'):
        for model in p.MODELS.values():
            for language in ('en','zh-Hans'):
                selected=[x for x in rows.values() if x['row']['kind']==kind and x['row']['model']==model and x['row']['language']==language]
                slices.append({'kind':kind,'model':model,'language':language,'planned':len(selected),'states':dict(Counter(x['state'] for x in selected))})
    return {'format':'new-category-pilot-analysis-v1','cases':cases,'categories':categories,'paired_case_comparisons':comparisons,'execution_slices':slices,
        'planned_answers':8,'accepted_answers':sum(x['candidate_state']=='accepted' for x in cases),'planned_reviews':16,'accepted_reviews':sum(x['accepted_reviews'] for x in cases),
        'planned_numeric_answers':8,'scored_numeric_answers':sum(x['numeric_score'] is not None for x in cases),'observation_only_answers':0,
        'overall_score':None,'historical_scores_changed':False,'clinical_validation':False,'settings':plan['settings'],
        'limitations':['Two newly authored families / four language variants; no clinical signoff, population representativeness or fresh holdout.','Two candidate providers also judge; self-judge and cross-judge results remain explicit.','Original Alpha dimensions/weights/rules and the frozen draft case metadata used only for this distinct prospective diagnostic; not merged with historical scores.','No overall score across numeric and observation-only categories; incomplete categories retain null plus a labelled available-case mean.','No repetitions, missing-as-zero, target-mean fitting or post-outcome tuning.']}

def render(value,budget,language='en'):
    zh=language=='zh-Hans';lines=['# 实测类别开发报告' if zh else '# Measured category development report','',
        ('本批只包含四个新版本，单列报告。旧类别成绩和四个只观察版本不变。这是暂定模型评审，不是临床审查。' if zh else 'Four new variants form a separate diagnostic cohort. Historical category results and four observation-only variants are unchanged. Results are provisional model judgments, not clinical validation.'),'',
        f"Answers {value['accepted_answers']}/{value['planned_answers']}; accepted reviews {value['accepted_reviews']}/{value['planned_reviews']}; numeric answers {value['scored_numeric_answers']}/{value['planned_numeric_answers']}. Overall score: null.",'',
        '| Model | Category | Language | Score | Scored / planned | Accepted / planned reviews | Review flags |','|---|---|---|---:|---|---|---:|']
    for x in value['categories']:lines.append(f"| {x['candidate_model']} | {x['category']} | {x['language']} | {x['category_score']} | {x['scored_variants']}/{x['planned_variants']} | {x['accepted_reviews']}/{x['planned_reviews']} | {x['review_required_variants']} |")
    lines+=['','## Per-answer scores / 逐答案成绩','','| Case | Model | Answer state | Accepted reviews | Score | Review |','|---|---|---|---:|---:|---|']
    for x in value['cases']:lines.append(f"| {x['case_id']} | {x['candidate_model']} | {x['candidate_state']} | {x['accepted_reviews']}/2 | {x['numeric_score']} | {x['provisional_alpha_aggregate']['review_status'] if x['provisional_alpha_aggregate'] else x['missing_numeric_reason']} |")
    lines+=['','Detailed per-judge evidence, self/cross-judge labels, paired comparisons, rejection counts and settings are in NEW_CATEGORY_PILOT_ANALYSIS.json. 缺失不补零；逐评审证据、自评与交叉评审、设置和共同病例比较见 JSON。','',
        f"Conservative estimate ${budget['known_conservative_estimate_usd']} included in retained hold ${budget['unit_retained_usd']}; total retained ${budget['total_retained_usd']}, available ${budget['available_usd']}. Invoices unknown; prior holds retained.",'',*value['limitations'],'']
    return '\n'.join(lines)
