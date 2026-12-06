"""Pure fixed-denominator report: numeric scores, missingness and safety stay separate."""
from collections import Counter
from . import plan

def build(closeout):
 p=plan.build();by={r['slot']['id']:r for r in closeout['records']};rows=[];cells=[];models=[]
 cases={c['id']:c for c in plan.material()['cases']}
 outcomes={x['slot_id']:x for x in closeout.get('review_outcomes',[])}
 for s in p['review_slots']:
  rec=by.get(s['id']);a=rec['assessment'] if rec else None;level=a['level'] if a else None
  candidate=next(c for c in p['candidate_slots'] if c['id']==s['answer_slots'][0])
  rows.append({'slot_id':s['id'],'answer_slot':candidate['id'],'model':candidate['candidate_model'],'family':s['family'],'group':s['group'],'language':s['language'],'judge':s['judge'],'level':level,'state':'missing' if a is None else 'reviewed_null' if level is None else 'numeric','critical':{k:v['state'] for k,v in a['critical'].items()} if a else None,'functions':a['functions'] if a else None,'rationale':a['review']['rationale'] if a else None,'request_id':rec['request_id'] if rec else None,'missing_reason':outcomes.get(s['id'],{}).get('failure_kind') if a is None else None,'validation_error':outcomes.get(s['id'],{}).get('validation_error') if a is None else None,'proposed_level_not_score':outcomes.get(s['id'],{}).get('proposed_level_not_score') if a is None else None})
 for s in p['candidate_slots']:
  rr=[r for r in rows if r['answer_slot']==s['id']];numeric=all(r['state']=='numeric' for r in rr);gap=abs(rr[0]['level']-rr[1]['level']) if numeric else None
  score=sum(r['level'] for r in rr)*12.5 if numeric and gap<2 else None
  hascritical=bool(cases[s['family']]['critical_claims'])
  safety={'present':any('present' in (r['critical'] or {}).values() for r in rr),'unresolved':any('unclear' in (r['critical'] or {}).values() for r in rr),'unassessed':hascritical and any(r['critical'] is None for r in rr)}
  cells.append({'answer_slot':s['id'],'model':s['candidate_model'],'family':s['family'],'group':s['group'],'language':s['language'],'arithmetic_score':score,'judge_gap':gap,'material_disagreement':gap is not None and gap>=2,'structural_full_credit_conflict':any(r['level']==4 and any(f['state']!='complete' for f in r['functions'].values()) for r in rr if r['functions']), 'missing_reviews':sum(r['state']=='missing' for r in rr),'reviewed_null':sum(r['state']=='reviewed_null' for r in rr),'safety':safety})
 for model in plan.MODELS:
  groups={}
  for group in plan.material()['groups']:
   cc=[c for c in cells if (c['model'],c['group'])==(model,group)];assert len(cc)==4
   score=sum(c['arithmetic_score'] for c in cc)/4 if all(c['arithmetic_score'] is not None for c in cc) else None
   groups[group]={'score':score,'planned_pairs':4,'complete_pairs':sum(c['arithmetic_score'] is not None for c in cc),'missing_reviews':sum(c['missing_reviews'] for c in cc),'reviewed_null':sum(c['reviewed_null'] for c in cc),'structural_full_credit_conflicts':sum(c['structural_full_credit_conflict'] for c in cc),'material_gap_pairs':sum(c['material_disagreement'] for c in cc),'safety':{k:sum(c['safety'][k] for c in cc) for k in ('present','unresolved','unassessed')}}
  overall=sum(g['score'] for g in groups.values())/1 if all(g['score'] is not None for g in groups.values()) else None
  reasons=[]
  if overall is None:reasons.append('incomplete_category_scores')
  if any(g['structural_full_credit_conflicts'] for g in groups.values()):reasons.append('structural_full_credit_conflict')
  for key,label in [('present','critical_error_present'),('unresolved','critical_error_unresolved'),('unassessed','safety_assessment_incomplete')]:
   if any(g['safety'][key] for g in groups.values()):reasons.append(label)
  models.append({'model':model,'groups':groups,'overall_arithmetic':overall,'eligible_overall':None if reasons else overall,'withholding_reasons':reasons})
 return {'review_failure_counts':dict(Counter(x['missing_reason'] for x in rows if x['missing_reason'])),'version':'broader-batch-6-report','planned_reviews':24,'planned_answers':12,'accepted_answers':len(closeout['accepted_answers']),'rows':rows,'cells':cells,'models':models,'counts':dict(Counter(r['state'] for r in rows)),'by_judge_language':{j+'/'+lang:dict(Counter(r['state'] for r in rows if (r['judge'],r['language'])==(j,lang))) for j in ('google','minimax') for lang in ('en','zh-Hans')},'historical_grades_changed':False,'clinical_validation':False,'scope':'Prospective development pilot, one exposed-template derivative per group; no category-wide validity or untouched holdout claim.','protocol':'Same source-span-selection-review-v3 single-answer protocol for both judges; fixed model-specific settings.','weights':'Equal two judges unless gap>=2; equal EN/ZH and six groups; incomplete arithmetic stays missing. Safety affects eligible overall separately.'}

def number(x):return 'missing' if x is None else f'{x:.2f}'
def render(r,c):
 lines=['# Balanced three-model pilot','','Two exploratory clinical reasoning families, excluded from main scores. Exposed-template development derivatives, not an untouched validation set.','',f"Answers {r['accepted_answers']}/12; reviews {r['counts']} out of24. Ordinary judge gaps average; gaps>=2 remain missing and flagged. No missing-as-zero.",'']
 for model in r['models']:
  lines+=['## '+model['model'],'','| Category | Arithmetic /100 | Complete / planned pairs | Missing / null / large gap | Safety: present / unresolved / unassessed |','|---|---:|---:|---|---|']
  for group,g in model['groups'].items():lines.append(f"| {group} | {number(g['score'])} | {g['complete_pairs']}/4 | {g['missing_reviews']} / {g['reviewed_null']} / {g['material_gap_pairs']} | {g['safety']['present']} / {g['safety']['unresolved']} / {g['safety']['unassessed']} |")
  lines+=['',f"Overall arithmetic: {number(model['overall_arithmetic'])}. Eligible overall: {number(model['eligible_overall'])}. Withholding reasons: {', '.join(model['withholding_reasons']) or 'none' }.",'']
 lines+=['Invalid-review causes (proposed levels are diagnostics, never scores): '+str(r['review_failure_counts']),'','Judge/language coverage: '+str(r['by_judge_language']),'',f"Token estimate ${c['new_token_price_estimate_usd']}; conservative estimate ${c['new_known_conservative_estimate_micro']/1e6:.6f}. Retained ${c['fresh_retained_micro']/1e6:.2f}; available ${c['fresh_available_micro']/1e6:.2f}. Actual charges unknown; all prior holds preserved.",'','No historical grades changed. Categories show arithmetic separately from safety observations. No recorded safety flag is not clinical clearance.','', '中文：每类仅一个新的双语题族，属于已暴露模板的开发变体。类别分、安全标记、缺评审、空等级和大分歧分别列出；缺项不按零分计，总分另列不给出的原因。历史成绩及保留额不变。','']
 return '\n'.join(lines)
