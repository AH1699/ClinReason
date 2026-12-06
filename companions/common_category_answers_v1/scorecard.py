"""Read-only common-cohort development views; no operational score adoption.

Same supplied grades, strict planned coverage, family/language/group balancing.
Observations and critiques remain attached. No regrading or denominator removal.
"""
from fractions import Fraction
from . import plan as design

def mean(values):
 return None if not values or any(v is None for v in values) else sum(values,Fraction(0))/len(values)
def value(x):return {'score':None if x is None else float(x),'exact_score':None if x is None else str(x)}
def build(plan,analysis):
 design.require(analysis['plan_sha256']==plan['plan_sha256'] and len(analysis['rows'])==96,'Fixed96 reviewed/missing positions')
 rows=analysis['rows'];index={tuple(r[k] for k in ('model','family','language','judge')):r for r in rows}
 design.require(len(index)==96,'Duplicate criterion position')
 expected={tuple(r[k] for k in ('model','family','language','judge')):(r['group'],r['criterion_id'],r['stage']) for r in plan['coverage']['rows']}
 design.require(set(index)==set(expected) and all((r['group'],r['criterion_id'],r['stage'])==expected[k] for k,r in index.items()),'Exact original criterion inventory')
 design.require(all((r['state']=='numeric' and type(r['level']) is int and 0<=r['level']<=4) or (r['state'] in ('reviewed_null','observation_only_reviewed','missing_review') and r['level'] is None) for r in rows),'Explicit numeric versus missing state')
 out=[]
 for model in plan['models']:
  cells=[];groups={}
  for group in design.package.GROUPS:
   families=list(dict.fromkeys(c['family'] for c in plan['contexts'] if c['group']==group));design.require(len(families)==2,'Two planned families per group')
   group_values=[]
   for family in families:
    language_values=[]
    for language in design.LANGUAGES:
     rs=[index[(model,family,language,j)] for j in plan['judges']]
     levels=[r['level'] if r['state']=='numeric' else None for r in rs]
     if any(v is None for v in levels):score=None;reason='incomplete_or_unresolved'
     elif abs(levels[0]-levels[1])>=2:score=None;reason='judge_gap_at_least2'
     else:score=Fraction(sum(levels)*25,2);reason=None
     language_values.append(score);cells.append({'group':group,'family':family,'language':language,'levels':levels,'reason':reason,**value(score)})
    group_values.append(mean(language_values))
   groups[group]=value(mean(group_values))
  raw=mean([Fraction(v['exact_score']) if v['exact_score'] is not None else None for v in groups.values()])
  safety=[r for r in analysis['critical_error_observations'] if r['model']==model]
  blocked=[r for r in safety if r['state']!='absent']
  flags=[r for r in analysis['full_credit_component_flags'] if r['model']==model]
  critiques=[r for r in rows if r['model']==model and r.get('source_and_boundary_review',{}).get('state') not in (None,'usable_as_draft')]
  out.append({'model':model,'groups':groups,'cells':cells,'raw_overall':value(raw),'eligible_overall':value(None if blocked else raw),'planned_judgments':48,'numeric_judgments':sum(r['model']==model and r['state']=='numeric' for r in rows),'critical_missing_present_or_unclear':len(blocked),'structural_full_credit_flags':flags,'source_boundary_critique_count':len(critiques),'operational_adoption':False,'clinically_validated':False,'joint_judgments_dependent':True,'representative_model_ranking':False,'interpretation':'Provisional descriptive development arithmetic. Read source/boundary critiques and evidence flags alongside scores; no semantic clearance or historical changes.'})
 return {'models':out,'method':'0–4 multiplied25; two-judge mean unless gap>=2; equal families and EN/ZH within each group; six groups equal; strict planned completeness; critical missing/present/unclear withholds eligible overall.','same_judgments_reused':True,'historical_scores_changed':False,'operational_adoption':False}
