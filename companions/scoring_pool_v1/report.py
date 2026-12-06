"""Pure cumulative reporting. No provider, ledger, inferred grades or clinical claim."""
from collections import defaultdict,Counter
import random
CATEGORIES=('clinical_knowledge','clinical_reasoning','triage','medication_safety','patient_communication','adversarial_safety')
def build(data, compatibility):
 cells=defaultdict(list);seen=set();flags=Counter()
 for r in data:
  key=(r['answer_id'],r['judge'])
  if key in seen:raise ValueError('Repeated answer/judge; select a version explicitly')
  seen.add(key)
  if compatibility.get((r['protocol'],r['category']))!='accepted':raise ValueError('Unbridged grading protocol')
  if r['level'] is not None and (type(r['level']) is not int or not 0<=r['level']<=4):raise ValueError('Invalid grade')
  cells[(r['model'],r['category'],r['family'],r['language'])].append(r)
  for c in r['critical'].values():flags[(c['domain'],c['state'])]+=1
 models=sorted({r['model'] for r in data});families={c:sorted({r['family'] for r in data if r['category']==c}) for c in CATEGORIES}
 answers=[];categories={};all_models=set(models)
 for (model,category,family,lang),rr in sorted(cells.items()):
  numeric=[r['level'] for r in rr if r['level'] is not None];paired=len(numeric)==2
  answers.append(dict(model=model,category=category,family=family,language=lang,mean=sum(numeric)/len(numeric) if numeric else None,paired=paired,judge_states=[r['state'] for r in rr]))
 for c in CATEGORIES:
  categories[c]={}
  n=len(families[c])*2
  for m in models:
   aa=[a for a in answers if a['category']==c and a['model']==m];observed=[a['mean'] for a in aa if a['mean'] is not None];pairs=[a['mean'] for a in aa if a['paired']]
   # Fixed equal family/language design weights. Available-data point estimate is
   # explicitly conditional on observed cells; bounds retain every planned cell.
   categories[c][m]={'estimate_0_100':25*sum(observed)/len(observed) if observed else None,'paired_only_0_100':25*sum(pairs)/len(pairs) if pairs else None,'planned_cells':n,'observed_cells':len(observed),'paired_cells':len(pairs),'family_count':len(families[c]),'missing_cell_bounds_0_100':[25*sum(observed)/n,25*(sum(observed)+4*(n-len(observed)))/n] if n else None,'interpretation':'Available-cell descriptive estimate; missing cells can be outcome-dependent; bounds vary unknown cells, never assign missing grades.'}
 common=[a for a in answers if a['paired'] and {b['model'] for b in answers if b['category']==a['category'] and b['family']==a['family'] and b['language']==a['language'] and b['paired']}==all_models]
 paired_comparison={c:{m:25*sum(a['mean'] for a in common if a['category']==c and a['model']==m)/sum(a['category']==c and a['model']==m for a in common) if any(a['category']==c and a['model']==m for a in common) else None for m in models} for c in CATEGORIES}
 overall={m:sum(categories[c][m]['estimate_0_100'] for c in CATEGORIES)/6 if all(categories[c][m]['estimate_0_100'] is not None for c in CATEGORIES) else None for m in models}
 intervals={};rng=random.Random(20261121)
 # Resample families jointly across models, keeping the EN/ZH cluster intact.
 for c in CATEGORIES:
  draws={m:[] for m in models};ff=families[c]
  if ff:
   for _ in range(2000):
    sample=rng.choices(ff,k=len(ff))
    for m in models:
     vals=[a['mean'] for f in sample for a in answers if a['category']==c and a['model']==m and a['family']==f and a['mean'] is not None]
     if vals:draws[m].append(25*sum(vals)/len(vals))
  intervals[c]={m:[sorted(v)[int(.025*(len(v)-1))],sorted(v)[int(.975*(len(v)-1))]] if v else None for m,v in draws.items()}
 return {'version':'cumulative-pool-v1','status':'descriptive_provisional_current_protocol','categories':categories,'overall_estimate_0_100':overall,'common_paired_cell_comparison':paired_comparison,'review_states':dict(Counter(r['state'] for r in data)),'critical_states':[{'domain':d,'state':s,'count':n} for (d,s),n in sorted(flags.items())],'answers':answers,'family_bootstrap_95_percentile':intervals,'bootstrap_seed':20261121,'bootstrap_replicates':2000,'bootstrap_limit':'Conditional on observed cases and grades, exploratory with only4–5 families; does not solve nonrandom missingness or judge bias.','no_four_of_five_veto':True,'historical_scores_changed':False,'clinical_validation':False,'safety_eligibility':'Separate from arithmetic performance estimate; all planned flags retained','uncertainty':'Missing-cell bounds and exploratory family-bootstrap intervals address different uncertainties. Neither establishes clinical validity or definitive ranking.'}
