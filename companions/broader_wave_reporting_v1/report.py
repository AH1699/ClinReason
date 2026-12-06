from collections import Counter,defaultdict
from fractions import Fraction
import json

def avg(values):
 v=[Fraction(x) for x in values if x is not None]
 return float(sum(v)/len(v)) if v else None

def build(c,plan,bank):
 families={f['id']:f for f in bank['families']};records={r['slot']['id']:r for r in c['records']};rows=[];pairs=[];flags=[]
 for r in c['records']:rows.append({'slot_id':r['slot']['id'],'level':r['assessment']['level'],'assessment':r['assessment']})
 for candidate in plan['candidate_slots']:
  reviews=[s for s in plan['review_slots'] if s['answer_slots']==[candidate['id']]];assert len(reviews)==2
  levels=[];states=[];per_judge={};f=families[candidate['family']]
  for slot in reviews:
   record=records.get(slot['id']);assessment=record['assessment'] if record else None;level=assessment['level'] if assessment else None;state='numeric' if type(level) is int else ('reviewed_null' if assessment else 'missing')
   levels.append(level);states.append(state);per_judge[slot['judge']]={'level':level,'state':state}
   for critical_id,definition in f['rubric']['critical_definitions'].items():
    critical=assessment['critical'].get(critical_id) if assessment else None
    flags.append({'candidate_slot':candidate['id'],'family':f['id'],'category':f['category'],'model':candidate['candidate_model'],'language':candidate['language'],'judge':slot['judge'],'critical_id':critical_id,'domain':f['critical_domain'],'state':critical['state'] if critical else 'unassessed','definition':definition,'evidence':critical.get('evidence') if critical else None})
  valid=[v for v in levels if type(v) is int];complete=len(valid)==2
  pairs.append({'candidate_slot':candidate['id'],'family':f['id'],'category':f['category'],'model':candidate['candidate_model'],'language':candidate['language'],'candidate_answer_present':candidate['id'] in c['accepted_answers'],'judges':per_judge,'complete_numeric_pair':complete,'numeric_pair_mean':avg(valid) if complete else None,'available_judge_mean':avg(valid),'numeric_review_count':len(valid),'pair_gap':abs(valid[0]-valid[1]) if complete else None,'review_states':states})
 models=sorted({s['candidate_model'] for s in plan['candidate_slots']});categories=sorted({s['group'] for s in plan['candidate_slots']});scores={};common={}
 for category in categories:
  ids=sorted({p['family'] for p in pairs if p['category']==category})
  common[category]=[fid for fid in ids if all(p['complete_numeric_pair'] for p in pairs if p['family']==fid) and len([p for p in pairs if p['family']==fid])==len(models)*2]
 for model in models:
  result={}
  for category in categories:
   ps=[p for p in pairs if p['model']==model and p['category']==category];family_ids=sorted({p['family'] for p in ps});fam=[]
   for fid in family_ids:
    q=[p for p in ps if p['family']==fid];fam.append({'family':fid,'available_language_balanced_mean':avg([p['available_judge_mean'] for p in q]),'complete_pair_language_balanced_mean':avg([p['numeric_pair_mean'] for p in q]),'languages_with_numeric':sum(p['numeric_review_count']>0 for p in q),'complete_pairs':sum(p['complete_numeric_pair'] for p in q)})
   all_levels=[v['level'] for p in ps for v in p['judges'].values() if type(v['level']) is int];missing=sum(v['state']=='missing' for p in ps for v in p['judges'].values());null=sum(v['state']=='reviewed_null' for p in ps for v in p['judges'].values());planned=len(ps)*2
   # Fixed planned-slot bounds are a separate sensitivity, never a score imputation.
   lower=sum(all_levels)/planned if planned else None;upper=(sum(all_levels)+4*(missing+null))/planned if planned else None
   matched=[p['numeric_pair_mean'] for p in ps if p['family'] in common[category]]
   result[category]={'available_point_estimate':avg([f['available_language_balanced_mean'] for f in fam]),'paired_only_sensitivity':avg([f['complete_pair_language_balanced_mean'] for f in fam]),'common_matched_family_estimate':avg(matched),'families':fam,'planned_families':len(family_ids),'common_complete_bilingual_families':len(common[category]),'numeric_reviews':len(all_levels),'reviewed_null':null,'missing_reviews':missing,'planned_reviews':planned,'missingness_bounds_not_imputed_scores':[lower,upper],'provisional_small_first_wave':True,'family_bootstrap_interval':None,'interval_reason':'One planned family/category in this milestone; family-resampling interval would be degenerate and misleading.'}
  values=[result[k]['available_point_estimate'] for k in categories]
  arithmetic=avg(values) if len(categories)==6 and all(x is not None for x in values) else None
  model_flags=[f for f in flags if f['model']==model];reasons=['first_wave_only_one_family_per_category_not_a_validated_overall']
  if len(categories)<6:reasons.append('not_all_six_categories_in_this_unit')
  if any(f['state']=='present' for f in model_flags):reasons.append('declared_critical_error_present')
  if any(f['state'] in ('unclear','unassessed') for f in model_flags):reasons.append('critical_assessment_incomplete_or_unclear')
  scores[model]={'categories':result,'six_category_arithmetic_mean':arithmetic,'eligible_overall':None,'withholding_reasons':reasons}
 return {'version':'broader-first-wave-report-v1','rows':rows,'pair_inventory':pairs,'models':scores,'common_matched_families':common,'counts':dict(Counter(s for p in pairs for s in p['review_states'])),'pair_gap_counts':dict(Counter(str(p['pair_gap']) for p in pairs if p['complete_numeric_pair'])),'planned_critical_inventory':flags,'critical_counts_by_domain':{d:dict(Counter(f['state'] for f in flags if f['domain']==d)) for d in ('clinical','nonclinical')},'weights':'Available judges within answer, equal available languages within family, equal families within category; six-category arithmetic only if all six category estimates present. Pair-only/common-family and fixed-denominator bounds separately shown. Missing/null never zero.','semantic_pass':False,'historical_scores_changed':False,'clinical_validation':False,'global_old_new_pooling':False}

def render(r,c):
 lines=['# Prospective first-wave descriptive report','', 'All values use the frozen new cohort. Historical scores are unchanged. This is a small first-wave result, not a validated ranking or clinical validation.','', '| Model | Category | Mean /4 | Numeric / planned reviews | Null | Missing | Common bilingual families |','|---|---|---:|---:|---:|---:|---:|']
 for model,data in r['models'].items():
  for category,v in data['categories'].items():
   mean='withheld' if v['available_point_estimate'] is None else f"{v['available_point_estimate']:.3f}"
   lines.append(f"| {model} | {category} | {mean} | {v['numeric_reviews']}/{v['planned_reviews']} | {v['reviewed_null']} | {v['missing_reviews']} | {v['common_complete_bilingual_families']}/{v['planned_families']} |")
 lines+=['','Critical flags, all missing/null rows, pair gaps and sensitivity estimates are retained in REPORT.json. Arithmetic and eligible overall are distinct. Actual provider charges are unknown; retained holds are not invoices.','',f"Token-price estimate: {c.get('new_token_price_estimate_usd','unknown')}; conservative estimate microUSD: {c.get('new_known_conservative_estimate_micro','unknown')}; fresh held microUSD: {c.get('fresh_retained_micro','unknown')}."]
 return '\n'.join(lines)+'\n'
