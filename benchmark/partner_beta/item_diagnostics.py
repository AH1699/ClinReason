"""Descriptive saved-item diagnostics; never calibrates or changes scores."""
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
from statistics import mean,pstdev

ROOT=Path(__file__).resolve().parents[2]
SOURCE='data/audit/s95_case_category_report.json'
SOURCE_SHA='19790fcedf26e1305d8db7c9f5a92a50bf8b75b3cb192792460505c3390e992a'


def analyze(source):
    groups=defaultdict(list);identities=set()
    for cell in source['cells']:
        record=cell['canonical'];identity=(record['cell_id'],record['judge'])
        if identity in identities:raise ValueError('Duplicate first-score cell; repeats must be analyzed separately')
        identities.add(identity)
        groups[record['family_id'],record['language'],record['judge'],record['split']].append(cell)
    items=[]
    for key,cells in sorted(groups.items()):
        categories={cell['category'] for cell in cells}
        if len(categories)!=1:raise ValueError('Mixed categories within family')
        points=[];criteria=defaultdict(Counter);versions=set();candidates=[];missing=[]
        stages=defaultdict(Counter);stage_only=Counter()
        for cell in cells:
            record=cell['canonical'];candidates.append(record['candidate_model'])
            if set(record['stage_status'])!={'initial','update'}:raise ValueError('Unexpected stage denominator')
            for stage,status in record['stage_status'].items():
                if status not in ('accepted','rejected','excluded'):raise ValueError('Unknown saved stage status')
                stages[stage][status]+=1
                if status=='accepted' and cell['availability']!='usable_point':stage_only[stage]+=1
            if cell['availability']!='usable_point':
                missing.append({'candidate_model':record['candidate_model'],'reasons':cell['missing_reasons']});continue
            score=record['score'];point=score['point_score'];versions.add(score['score_version'])
            if type(point) not in (int,float) or not 0<=point<=100:raise ValueError('Invalid usable point')
            points.append(point)
            seen=set()
            for stage,index,state in record['vector']['criteria']:
                if (stage,index) in seen or state not in ('met','partial','missed'):raise ValueError('Duplicate/unknown criterion observation')
                seen.add((stage,index));criteria[stage,index][state]+=1
        if len(versions)>1:raise ValueError('Mixed scoring versions within item')
        rows=[]
        for (stage,index),counts in sorted(criteria.items()):
            observed=sum(counts.values())
            rows.append({'stage':stage,'criterion':index,'planned_cells':len(cells),'observed':observed,
                'missing':len(cells)-observed,'counts':dict(counts),
                'coverage_basis':'complete_conversation_cells_only_not_all_accepted_stages',
                'uniform_observed_status':next(iter(counts)) if len(counts)==1 else None})
        items.append({'family_id':key[0],'category':next(iter(categories)),
            'language':key[1],'judge':key[2],'historical_split':key[3],
            'candidate_models':sorted(candidates),'planned':len(cells),'usable':len(points),'missing':len(missing),
            'mean_of_observed':mean(points) if points else None,'population_sd_of_observed':pstdev(points) if points else None,
            'perfect_observed':sum(v==100 for v in points),'perfect_share_of_observed':sum(v==100 for v in points)/len(points) if points else None,
            'all_observed_perfect':bool(points) and all(v==100 for v in points),'criteria':rows,'missing_cells':missing,
            'stage_coverage':{stage:{'planned':len(cells),'status_counts':dict(counts),
                'accepted_without_full_score':stage_only[stage]} for stage,counts in sorted(stages.items())},
            'scoring_version':next(iter(versions)) if versions else source['source']['scoring_version']})
    stage_totals=Counter();stage_only_total=0
    for item in items:
        for stage in item['stage_coverage'].values():
            stage_totals.update(stage['status_counts']);stage_only_total+=stage['accepted_without_full_score']
    category_groups=defaultdict(list)
    for item in items:category_groups[item['category'],item['language'],item['judge']].append(item)
    category_coverage=[]
    for (category,language,judge),members in sorted(category_groups.items()):
        counts=Counter();accepted_only=0
        for item in members:
            for stage in item['stage_coverage'].values():
                counts.update(stage['status_counts']);accepted_only+=stage['accepted_without_full_score']
        category_coverage.append({'category':category,'language':language,'judge':judge,
            'planned_conversations':sum(i['planned'] for i in members),
            'complete_conversations':sum(i['usable'] for i in members),
            'missing_conversation_scores':sum(i['missing'] for i in members),
            'planned_stage_judgments':sum(counts.values()),'stage_status_counts':dict(counts),
            'accepted_stages_without_full_score':accepted_only,'new_category_score':None})
    return {'version':'descriptive-item-diagnostics','source_protocol':source['source'],
        'planned':len(source['cells']),'usable':sum(i['usable'] for i in items),'missing':sum(i['missing'] for i in items),
        'stage_coverage':{'planned':2*len(source['cells']),'status_counts':dict(stage_totals),
                          'accepted_without_full_score':stage_only_total},
        'category_coverage':category_coverage,
        'items':items,'judge_and_language_pooled':False,'first_scores_only':True,'repeats_included':False,
        'settings':'Source frozen design; candidate settings may differ. Item spread is descriptive, not matched-model ranking.',
        'scope':'Exposed saved data only; historical confirmation label is not an untouched holdout.',
        'missing_is_zero':False,'scores_changed':False,'anchor_defects_inferred':False,'ranking':None,
        'minimum_detectable_difference':None,'new_paid_calls':0,
        'limitations':['Uniform or perfect observations are review flags, not proof of a defective anchor.',
            'Missing full-score cells are not reconstructed from partial stages. Stage coverage is reported separately.',
            'Criterion counts describe complete conversations only; accepted partial-stage labels require their own source trace.',
            'Small-sample spread does not establish reliability or minimum detectable differences.',
            'No target distribution, subset selection, new repeats or paid study is adopted.']}


def build():
    raw=(ROOT/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError('Saved diagnostic source changed')
    value=analyze(json.loads(raw));value.update(source=SOURCE,source_sha256=SOURCE_SHA)
    if (value['planned'],value['usable'],value['missing'])!=(320,293,27):raise ValueError('Saved coverage changed')
    return value
