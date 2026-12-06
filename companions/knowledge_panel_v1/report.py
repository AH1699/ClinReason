"""Saved-only batch description. New cohort; no historical pooling or imputation."""
from collections import Counter
from . import plan
import json

def build(closeout):
 p=plan.build();records={r['slot']['id']:r for r in closeout['records']};outcomes={r['slot_id']:r for r in closeout['review_outcomes']}
 cases={c['id']:c for c in plan.material()['cases']};rows=[]
 for s in p['review_slots']:
  r=records.get(s['id']);a=r['assessment'] if r else None
  level=a['level'] if a else None
  state='numeric' if type(level) is int else 'reviewed_null' if a else 'missing'
  c=cases[s['family']]
  critical={e['id']:{'domain':('clinical' if e.get('reporting_domain')=='clinical_action' or (e.get('reporting_domain') is None and c['group'] in ('clinical_reasoning','triage','medication_safety')) else 'nonclinical'),'predicate_domain':e.get('reporting_domain','clinical_action' if c['group']=='clinical_reasoning' else 'unspecified'),'state':a['critical'][e['id']]['state'] if a else 'unassessed'} for e in c['critical_claims']}
  candidate=next(x for x in p['candidate_slots'] if x['id']==s['answer_slots'][0])
  rows.append({'slot_id':s['id'],'candidate_slot':candidate['id'],'family':s['family'],'category':s['group'],'language':s['language'],'model':candidate['candidate_model'],'judge':s['judge'],'state':state,'level':level,'missing_reason':None if a else outcomes.get(s['id'],{}).get('state','not_dispatched'),'validation_error':outcomes.get(s['id'],{}).get('validation_error'),'critical':critical,'assessment':a})
 pairs=[]
 for s in p['candidate_slots']:
  rr=[r for r in rows if r['candidate_slot']==s['id']];levels=[r['level'] for r in rr]
  mean=sum(levels)/2 if all(type(x) is int for x in levels) else None
  pairs.append({'slot_id':s['id'],'family':s['family'],'category':s['group'],'language':s['language'],'model':s['candidate_model'],'levels':levels,'mean_0_4':mean,'score_0_100':25*mean if mean is not None else None,'large_gap':abs(levels[0]-levels[1])>=2 if mean is not None else None})
 critical=Counter((x['domain'],x['state']) for r in rows for x in r['critical'].values())
 matched=[f for f in cases if all(r['mean_0_4'] is not None for r in pairs if r['family']==f)]
 return {'cohort':'knowledge-panel-v1','historical_pooling':False,'planned_answers':30,'planned_reviews':60,'counts':dict(Counter(r['state'] for r in rows)),'rows':rows,'pairs':pairs,'qualifying_common_bilingual_families':matched,'matched_by_category':dict(Counter(cases[f]['group'] for f in matched)), 'category_scores':{'clinical_knowledge':{model:sum(p['score_0_100'] for p in pairs if p['family'] in matched and p['model']==model)/(2*len(matched)) if len(matched)>=4 else None for model in plan.MODELS}},'category_missing_reason':'This fresh knowledge-only panel requires at least four complete common bilingual families; the final inspected composite retains the other five category scores unchanged.','overall_arithmetic':None,'overall_missing_reason':'Six-category comparable coverage not established.','eligible_overall':None,'critical_domain_states':{d:{s:critical[d,s] for s in ('absent','present','unclear','unassessed')} for d in ('clinical','nonclinical')},'critical_withholding':any(n for (d,s),n in critical.items() if s!='absent'),'large_gap_pairs':sum(r['large_gap'] is True for r in pairs),'no_missing_as_zero':True,'historical_grades_changed':False,'clinical_validation':False}
def render(report,closeout):
 return '# Targeted coverage batch: descriptive results\n\n'+json.dumps({k:v for k,v in report.items() if k not in ('rows','pairs')},indent=2)+'\n'
