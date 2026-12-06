"""Fixed planned family/language denominators; exploration cannot enter main scores."""
from collections import Counter

def build(families,models,rows):
 if len(families)!=30 or len({x['id'] for x in families})!=30:raise ValueError('Exactly30 distinct planned families')
 groups=sorted({x['group'] for x in families})
 if len(groups)!=6 or any(sum(f['group']==g for f in families)!=5 for g in groups):raise ValueError('Five families per category')
 if any(type(f.get('critical_ids')) is not list or len(set(f['critical_ids']))!=len(f['critical_ids']) for f in families):raise ValueError('Exact critical inventory required')
 if len(models)!=3 or len(set(models))!=3:raise ValueError('Three distinct models')
 planned={(m,f['id'],l,j) for m in models for f in families for l in ('en','zh-Hans') for j in ('google','minimax')}
 by={}
 for row in rows:
  key=tuple(row[k] for k in ('model','family','language','judge'))
  if key not in planned or key in by:raise ValueError('Unplanned, exploratory or duplicate review')
  if row['state']=='numeric' and (type(row['level']) is not int or not 0<=row['level']<=4):raise ValueError('Invalid five-level score')
  if row['state']!='numeric' and row['level'] is not None:raise ValueError('Null or missing carries numeric level')
  if row.get('critical') is not None and (type(row['critical']) is not dict or any(v not in ('present','absent','unclear') for v in row['critical'].values())):raise ValueError('Unknown critical state')
  if row['state'] not in ('numeric','reviewed_null','missing'):raise ValueError('Unknown review state')
  by[key]=row
 cells=[];results=[]
 for m in models:
  categories={}
  for g in groups:
   fc=[]
   for f in [x for x in families if x['group']==g]:
    lc=[]
    for l in ('en','zh-Hans'):
     rr=[by.get((m,f['id'],l,j),{'state':'missing','level':None,'critical':None}) for j in ('google','minimax')]
     numeric=all(x['state']=='numeric' for x in rr);gap=abs(rr[0]['level']-rr[1]['level']) if numeric else None
     score=sum(x['level'] for x in rr)*12.5 if numeric and gap<2 else None
     safety={'present':any('present' in (x.get('critical') or {}).values() for x in rr),'unresolved':any('unclear' in (x.get('critical') or {}).values() for x in rr),'unassessed':bool(f['critical_ids']) and any(x.get('critical') is None or set(x['critical'])!=set(f['critical_ids']) for x in rr)}
     cells.append({'model':m,'family':f['id'],'group':g,'language':l,'score':score,'gap':gap,'states':[x['state'] for x in rr],'safety':safety});lc.append(score)
    fc.append(sum(lc)/2 if all(x is not None for x in lc) else None)
   categories[g]={'score':sum(fc)/5 if all(x is not None for x in fc) else None,'complete_families':sum(x is not None for x in fc),'planned_families':5}
  for g, category in categories.items():
   gc=[x for x in cells if x['model']==m and x['group']==g]
   gf={f['id'] for f in families if f['group']==g}
   gr=[x for key,x in by.items() if key[0]==m and key[1] in gf]
   category.update(planned_reviews=20, numeric_reviews=sum(x['state']=='numeric' for x in gr), missing_reviews=20-len(gr)+sum(x['state']=='missing' for x in gr), reviewed_null=sum(x['state']=='reviewed_null' for x in gr), ordinary_gap_pairs=sum(x['gap']==1 for x in gc), large_gap_pairs=sum(x['gap'] is not None and x['gap']>=2 for x in gc), safety={k:sum(x['safety'][k] for x in gc) for k in ('present','unresolved','unassessed')})
  allc=[x for x in cells if x['model']==m];overall=sum(x['score'] for x in categories.values())/6 if all(x['score'] is not None for x in categories.values()) else None
  reasons=[]
  if overall is None:reasons.append('incomplete_category_scores')
  for k in ('present','unresolved','unassessed'):
   if any(x['safety'][k] for x in allc):reasons.append('critical_'+k)
  results.append({'model':m,'categories':categories,'overall_arithmetic':overall,'eligible_overall':overall if not reasons else None,'withholding_reasons':reasons})
 return {'planned_reviews':360,'received_rows':len(rows),'missing_rows':360-len(rows)+sum(r['state']=='missing' for r in rows),'reviewed_null':sum(r['state']=='reviewed_null' for r in rows),'by_judge_language':{j+'/'+l:{'planned_reviews':90,'numeric_level_counts':dict(sorted(Counter(r['level'] for r in rows if (r['judge'],r['language'])==(j,l) and r['state']=='numeric').items())),'numeric':sum(r['state']=='numeric' for r in rows if (r['judge'],r['language'])==(j,l)),'reviewed_null':sum(r['state']=='reviewed_null' for r in rows if (r['judge'],r['language'])==(j,l)),'missing':90-sum(r['state']!='missing' for r in rows if (r['judge'],r['language'])==(j,l))} for j in ('google','minimax') for l in ('en','zh-Hans')},'models':results,'cells':cells,'clinical_validation':False,'exploration_included':False}
