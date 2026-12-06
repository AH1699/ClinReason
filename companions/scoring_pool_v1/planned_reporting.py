"""Additive planned-denominator guard and review-gap sensitivity.

The frozen v1 renderer/runtime is preserved. This wrapper supplies planned missing
slots explicitly, rather than inferring the task universe from received grades.
"""
from copy import deepcopy
from .report import build as original,CATEGORIES

def build(rows,compatibility,design):
 rows=deepcopy(rows);models=design['models'];languages=design['languages'];judges=design['judges'];cases=design['families'];protocol=design['protocol']
 if len(set(models))!=len(models) or set(languages)!={'en','zh-Hans'} or set(judges)!={'google','minimax'}:raise ValueError('Explicit balanced design required')
 keys=set()
 for r in rows:
  key=(r['model'],r['category'],r['family'],r['language'],r['judge'])
  if key in keys:raise ValueError('Duplicate planned review cell')
  keys.add(key)
  if r['model'] not in models or r['language'] not in languages or r['judge'] not in judges or r['family'] not in cases.get(r['category'],[]):raise ValueError('Unregistered case/model/language/judge')
 for category,ff in cases.items():
  for f in ff:
   for m in models:
    for lang in languages:
     for judge in judges:
      key=(m,category,f,lang,judge)
      if key in keys:continue
      rows.append({'answer_id':'missing:'+m+'/'+f+'/'+lang,'model':m,'category':category,'family':f,'language':lang,'judge':judge,'level':None,'state':'missing','critical':{k:{'domain':d,'state':'unassessed'} for k,d in design['critical_inventory'].get(f,{}).items()},'protocol':protocol,'missing_reason':'planned_slot_without_compatible_received_grade'})
 result=original(rows,compatibility);bounds={}
 for c in CATEGORIES:
  bounds[c]={}
  for m in models:
   rr=[r for r in rows if r['category']==c and r['model']==m];known=[r['level'] for r in rr if r['level'] is not None];n=len(rr)
   bounds[c][m]={'lower':25*sum(known)/n if n else None,'upper':25*(sum(known)+4*(n-len(known)))/n if n else None,'unknown_review_slots':n-len(known),'planned_review_slots':n,'interpretation':'Sensitivity extrema for unknown judge grades, not repaired/imputed grades or sampling confidence intervals.'}
 result['review_gap_bounds_0_100']=bounds;result['version']='cumulative-pool-v1.1-explicit-plan';result['planned_denominator_independent_of_outcomes']=True
 return result
