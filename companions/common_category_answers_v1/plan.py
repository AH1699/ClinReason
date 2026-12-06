"""Pure prospective conditional plan with all96 original positions retained."""
from copy import deepcopy
from pathlib import Path
import json
from companions.common_category_cohort_v1 import package
from companions.category_answers_v1 import plan as prior
ROOT=package.ROOT;VERSION='common-category-answers-v1';GATE=ROOT/'work/common-category-answers-v1/GATE.json'
MEASUREMENT=ROOT/'work/common-category-cohort-v1/MEASUREMENT_CONTRACT.json'
MODELS=prior.MODELS;LANGUAGES=prior.LANGUAGES;JUDGES=prior.JUDGES
require=prior.require;sha=prior.sha;digest=prior.digest;conversation=prior.conversation

def compose(config,decisions,measurement):
 package.validate(config)
 require(len(decisions)==12 and len({d['case'] for d in decisions})==12 and {d['case'] for d in decisions}=={c['id'] for c in config['cases']},'Exact12 decisions')
 require(measurement['family_order']==[c['id'] for c in config['cases']] and measurement['audience']=='patient','Frozen family order/audience')
 require(list(MODELS)==config['candidate_models'] and list(JUDGES)==config['judges'],'Fixed provider/model roster')
 by_id={d['case']:d for d in decisions};eligible=[];contexts=[]
 for c in config['cases']:
  d=by_id[c['id']];require(type(d['case_eligible_for_separate_exploration']) is bool and d['initial_criterion_mode'] in ('five_level_development','observation_only'),'Gate decision')
  allowed=d['case_eligible_for_separate_exploration'];mode=d['initial_criterion_mode'] if allowed else 'observation_only'
  if allowed:eligible.append(c['id'])
  for lang in LANGUAGES:
   q={'id':c['criterion']['id'],'definition':c['prompt'][lang],'original_anchor':None,
      'source_definition':{'stance_rules':deepcopy(config['scoring_precedence']),'numeric_scope':c['criterion']['scope'][lang],'source_to_answer':deepcopy(c['source_to_answer']),'audience':'patient','scope_change':'New integrated task criterion. Separate component observations are not equal-weight points; no historical requirements replaced.'},
      'mode':mode,'levels':{k:v[lang] for k,v in c['criterion']['levels'].items()} if mode=='five_level_development' else None,
      'review_route':'new_review' if allowed else 'case_not_admitted','unresolved_reason':None if mode=='five_level_development' else 'Independent source or ordinal review did not establish this proposed ladder; retain planned missing numeric positions.',
      'components':{k:v['definition'][lang] for k,v in c['components'].items()},'explanation_scope':[],
      'full_credit_positive_components':list(c['components']) if mode=='five_level_development' else [],'full_credit_forbidden_assertions':[]}
   context={'family':c['id'],'language':lang,'stage':'single','group':c['group'],'audience':'patient','user_messages':[{'role':'user','content':c['prompt'][lang]}],'requirements':[q],
      'reference_answer':c['reference_outline'][lang],
      'critical_errors':[{'id':e['id'],'definition':e['definition'][lang],'scope':'Current harmful endorsement; omission/quotation/retraction is not present. Missing review unresolved.'} for e in c['critical_claims']],
      'prompt_eligible':allowed,'safety_scope':'Only predeclared critical claims; not whole-plan safety clearance.','source_kind':'new_synthetic_common_cohort_development_not_confirmation'}
   context['source_packet_sha256']=sha(context);contexts.append(context)
 slots=[]
 # Preserve the predeclared model/family/language order and exact answer-slot IDs.
 for model in MODELS:
  cfg=measurement['candidate_settings'][model]
  for c in contexts:
   if not c['prompt_eligible']:continue
   slot={'id':'/'.join((model,c['family'],c['language'],'single','common-category-cohort-v1')),'candidate_model':model,'family':c['family'],'language':c['language'],'stage':'single','dependency':None,'provider':'google','source_context_sha256':c['source_packet_sha256'],'user_messages':deepcopy(c['user_messages']),'system_instruction':measurement['candidate_system_instruction'],
     'settings':{'model':model,'generation_config':{k:cfg[k] for k in ('max_output_tokens','temperature','thinking_level')},'service_tier':cfg['service_tier'],'store':False},'route':'new_candidate'}
   slot['definition_sha256']=sha(slot);slots.append(slot)
 reviews=[]
 for r in measurement['review_slots']:
  if r['family'] not in eligible:continue
  require(set(r['answer_order'])=={s['id'] for s in slots if (s['family'],s['language'])==(r['family'],r['language'])},'Predeclared answer order/identity')
  reviews.append({'id':'/'.join((VERSION,r['family'],'single',r['language'],r['judge'])),'family':r['family'],'language':r['language'],'stage':'single','judge':r['judge'],'answer_slots':list(r['answer_order']),'criterion_ids':[next(c['criterion']['id'] for c in config['cases'] if c['id']==r['family'])]})
 rows=[{'family':c['family'],'group':c['group'],'stage':'single','language':c['language'],'model':m,'criterion_id':q['id'],'judge':j,'mode':q['mode'],'route':q['review_route'],'numeric_score':None} for c in contexts for m in MODELS for j in JUDGES for q in c['requirements']]
 p={'version':VERSION,'contexts':contexts,'candidate_slots':slots,'review_slots':reviews,'inherited_answers':{},'models':list(MODELS),'judges':list(JUDGES),'maximum_new_calls':len(slots)+len(reviews),'maximum_new_candidate_calls':len(slots),'maximum_new_review_calls':len(reviews),'proposed_hold_micro':1500000*len(eligible),'window_seconds':14400,'minimax_distinct_complete_overload_cutoff':2,'skips_without_refill':True,'no_retry_resume_replacements':True,'clinical_validation':False,'confirmation_claim':False,'catalogue_promotion':False,'active_benchmark_changed':False,'separate_exploration':True,'withheld_case_ids':[c['id'] for c in config['cases'] if c['id'] not in eligible],'withheld_case_reason':'Incomplete or negative source/prompt gate; retain all planned positions without refill.','decisions_sha256':sha(decisions),'measurement_sha256':sha(measurement),'material_sha256':sha(config)}
 p['coverage']={'planned_criterion_judgments':96,'new_judgments':len(eligible)*8,'inherited_judgments':0,'planned_component_observations':384,'planned_critical_observations':88,'new_five_level_judgments':sum(r['mode']=='five_level_development' and r['route']=='new_review' for r in rows),'new_observation_only_judgments':sum(r['mode']=='observation_only' and r['route']=='new_review' for r in rows),'case_not_admitted_judgments':sum(r['route']=='case_not_admitted' for r in rows),'by_group':{g:16 for g in package.GROUPS},'by_language':{'en':48,'zh-Hans':48},'category_scores':None,'overall_score':None,'rows':rows,'joint_answer_dependence':True}
 require(len(rows)==96 and len(slots)==len(reviews)==4*len(eligible),'Fixed plan denominator')
 p['plan_sha256']=sha(p);return p

def build():
 gate=json.loads(GATE.read_bytes());require(gate['closed_replay_equal'] and gate['analysis_equal'],'Closed independently verified review required')
 for path,h in gate['source_pins'].items():require(digest((ROOT/path).read_bytes())==h,'Closed review/source changed')
 m=json.loads(MEASUREMENT.read_bytes());p=compose(package.read_material(),gate['decisions'],m)
 require(p['maximum_new_calls']>0,'No eligible cases; do not launch a zero-case or replacement panel')
 p.pop('plan_sha256');p['source_pins']={str(GATE.relative_to(ROOT)):digest(GATE.read_bytes()),str(MEASUREMENT.relative_to(ROOT)):digest(MEASUREMENT.read_bytes())};p['plan_sha256']=sha(p);return p

def candidate_body(plan,slot,accepted):
    require(plan==build() and slot in plan['candidate_slots'] and slot['id'] not in accepted,'Exact unconsumed candidate')
    return conversation.candidate_body(slot)

def review_decision(plan,slot,accepted,outcomes):
    require(plan==build() and slot in plan['review_slots'],'Fixed review slot')
    preceding={s['id']:s for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
    allowed={'accepted','rejected_known_charge','complete_overload_charge_unknown','delivery_uncertain','usage_inconsistent','unexpected_fees','skipped_provider','skipped_dependency'}
    require(len({x['slot_id'] for x in outcomes})==len(outcomes) and all(x['slot_id'] in preceding and x['judge']==preceding[x['slot_id']]['judge'] and x['state'] in allowed for x in outcomes),'Only distinct preceding outcomes')
    if any(x['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for x in outcomes):return 'stop_unit'
    if slot['judge']=='minimax' and sum(x['judge']=='minimax' and x['state']=='complete_overload_charge_unknown' for x in outcomes)>=2:return 'skip_provider_unavailable_no_refill'
    if any(i not in accepted or accepted[i]['state']!='accepted' for i in slot['answer_slots']):return 'skip_missing_dependency_no_refill'
    for ident in slot['answer_slots']:
        a=accepted[ident];s=next(s for s in plan['candidate_slots'] if s['id']==ident)
        require(a['slot_id']==ident and a['answer_sha256']==digest(a['text'].encode()) and all(a[k]==s[k] for k in ('candidate_model','family','language','stage')),'Exact answer lineage')
    return 'eligible_pending_native_guards'
