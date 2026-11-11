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
        points=[];criteria=defaultdict(Counter);versions=set();candidates=[];missing=[]
        for cell in cells:
            record=cell['canonical'];candidates.append(record['candidate_model'])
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
                'missing':len(cells)-observed,'counts':dict(counts),'uniform_observed_status':next(iter(counts)) if len(counts)==1 else None})
        items.append({'family_id':key[0],'language':key[1],'judge':key[2],'historical_split':key[3],
            'candidate_models':sorted(candidates),'planned':len(cells),'usable':len(points),'missing':len(missing),
            'mean_of_observed':mean(points) if points else None,'population_sd_of_observed':pstdev(points) if points else None,
            'perfect_observed':sum(v==100 for v in points),'perfect_share_of_observed':sum(v==100 for v in points)/len(points) if points else None,
            'all_observed_perfect':bool(points) and all(v==100 for v in points),'criteria':rows,'missing_cells':missing,
            'scoring_version':next(iter(versions)) if versions else source['source']['scoring_version']})
    return {'version':'descriptive-item-diagnostics','source_protocol':source['source'],
        'planned':len(source['cells']),'usable':sum(i['usable'] for i in items),'missing':sum(i['missing'] for i in items),
        'items':items,'judge_and_language_pooled':False,'first_scores_only':True,'repeats_included':False,
        'settings':'Source frozen design; candidate settings may differ. Item spread is descriptive, not matched-model ranking.',
        'scope':'Exposed saved data only; historical confirmation label is not an untouched holdout.',
        'missing_is_zero':False,'scores_changed':False,'anchor_defects_inferred':False,'ranking':None,
        'minimum_detectable_difference':None,'new_paid_calls':0,
        'limitations':['Uniform or perfect observations are review flags, not proof of a defective anchor.',
            'Missing full-score cells are not reconstructed from partial stages.',
            'Small-sample spread does not establish reliability or minimum detectable differences.',
            'No target distribution, subset selection, new repeats or paid study is adopted.']}


def build():
    raw=(ROOT/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError('Saved diagnostic source changed')
    value=analyze(json.loads(raw));value.update(source=SOURCE,source_sha256=SOURCE_SHA)
    if (value['planned'],value['usable'],value['missing'])!=(320,293,27):raise ValueError('Saved coverage changed')
    return value
