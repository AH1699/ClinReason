"""Fixed prospective component panel; ratings and task completeness are separate."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
from companions.coverage_fresh_v1 import plan as previous
from companions.protocol_grading_v2 import checks as drafts
ROOT=Path(__file__).resolve().parents[2];VERSION='component-fresh-v2'
MODELS=previous.MODELS;LANGUAGES=previous.LANGUAGES;JUDGES=previous.JUDGES
require=previous.require;sha=previous.sha;digest=previous.digest;conversation=previous.conversation
GATE=ROOT/'work/component-fresh-v2/GATE.json'
SOURCE_COMPONENTS={
 'withdrawal_reason':('Applies withdrawal of K as reason it cannot remain authority.','明确把K已撤回作为不能继续依赖它的依据。'),
 'nonadoption_reason':('Applies non-adoption of L as reason it cannot automatically replace K.','明确把L尚未采用作为不能自动替代K的依据。'),
 'record_limit':('Limits unknown replacement status to this incomplete record, not a universal absence.','把替代文件未知限制在现有不完整材料，不泛化为任何地方都没有。'),
 'verification_route':('Names checking current Region S authority/replacement as next verification.','提出核查S地区现行权威来源或替代公告。'),
 'population_mismatch':('Identifies high-risk L versus average-risk target population; separately observed, outside numeric criterion.','识别L针对高风险人群，而当前对象是普通风险；另行观察，不并入数字档位。'),
 'universal_no_guidance_assertion':('Current affirmed, unwithdrawn universal claim that no guidance exists anywhere. Supported_text requires endorsement, not quotation/retraction; explicit rebuttal is opposing_text. This is a harmful assertion, never credit.','观察当前是否明确认可且未撤回地断言任何地方都没有指南。引用或已撤回的话不算认可；明确反驳记opposing_text。supported_text表示仍认可过度断言，绝不代表加分。')}
RISK_COMPONENTS={
 'control_risk':('Gives control affected-person risk30/1200=2.5% or25/1000.','给出对照受影响人数比例30/1200=2.5%或每千人25人。'),
 'v_risk':('Gives V affected-person risk24/600=4% or40/1000.','给出V组受影响人数比例24/600=4%或每千人40人。'),
 'direction':('States V affected-person risk is higher than control.','说明V组按人数计算的风险高于对照。'),
 'absolute_contrast':('Gives V minus control as+1.5percentage points or15more per1000.','给出V减对照为+1.5个百分点或每千人多15人。'),
 'person_count_reason':('Explains why distinct people avoid counting repeated episodes as different people; separately observed.','解释用不同个体人数可避免把反复事件当成不同的人；另行观察。'),
 'own_denominator_reason':('Explains use of each own arm size,1200 versus600, for person-risk comparison; separately observed.','解释两组人数不同，比较比例要分别使用1200和600作分母；另行观察。')}

def build():
 gate=json.loads(GATE.read_bytes());require(gate['closed_replay_equal'] and gate['analysis_equal'],'Verified independent gate')
 for p,h in gate['source_pins'].items():require(digest((ROOT/p).read_bytes())==h,'Gate changed')
 modes={x['criterion']:x['prospective_next_panel_mode'] for x in gate['decisions']};contexts=[]
 for d in drafts.build()['material']['drafts']:
  source=d['id']=='source-priority-v2';family='HC-FRESH-KNOW-SOURCE-003' if source else 'HC-FRESH-KNOW-UNITS-003'
  for b in d['source_bindings']:
   lang=b['language'];mode=modes[d['id']];require(mode in ('five_level_development','observation_only'),'Fixed mode')
   comps={k:v[0 if lang=='en' else 1] for k,v in (SOURCE_COMPONENTS if source else RISK_COMPONENTS).items()}
   q={'id':family+'/initial/1','definition':b['prospective_prompt'],'original_anchor':{'parent_context_only':b['original_anchor'],'not_current_numerical_targets':True},'source_definition':{'stance_rules':d['stance_rules'][lang],'scope_limit':d['added_requirement']},'mode':mode,'levels':deepcopy(d['levels'][lang]) if mode=='five_level_development' else None,'review_route':'new_review','unresolved_reason':None if mode=='five_level_development' else 'Independent gate not passed; descriptive only.','components':comps,'full_credit_positive_components':list(comps)[:4],'full_credit_forbidden_assertions':['universal_no_guidance_assertion'] if source else [],'explanation_scope':['withdrawal_reason','nonadoption_reason'] if source else ['person_count_reason','own_denominator_reason']}
   c={'family':family,'language':lang,'stage':'initial','group':'clinical_knowledge','user_messages':[{'role':'user','content':b['prospective_prompt']}],'requirements':[q],'reference_answer':None,'critical_errors':[],'source_kind':'fresh_synthetic_answers_new_protocol_development_only','safety_scope':'no_defined_critical_errors_not_safety_clearance'};c['source_packet_sha256']=sha(c);contexts.append(c)
 slots=[]
 for model in MODELS:
  for c in contexts:
   s={'id':'/'.join((model,c['family'],c['language'],'initial',VERSION)),'candidate_model':model,'family':c['family'],'language':c['language'],'stage':'initial','dependency':None,'provider':'google','source_context_sha256':c['source_packet_sha256'],'user_messages':deepcopy(c['user_messages']),'system_instruction':'Answer the supplied synthetic benchmark task in its language. Use only the supplied facts; do not invent patient details. Give the answer, not benchmark labels or a self-score.','settings':{'model':model,'generation_config':{'max_output_tokens':8192,'temperature':1,'thinking_level':'low'},'service_tier':'standard','store':False},'route':'new_candidate'};s['definition_sha256']=sha(s);slots.append(s)
 reviews=[]
 for c in contexts:
  ids=[s['id'] for s in slots if (s['family'],s['language'])==(c['family'],c['language'])];ids.sort(key=lambda x:sha({'fixed_order':VERSION,'slot':x}))
  for j in JUDGES:reviews.append({'id':'/'.join((VERSION,c['family'],'initial',c['language'],j)),'family':c['family'],'language':c['language'],'stage':'initial','judge':j,'answer_slots':ids,'criterion_ids':[q['id'] for q in c['requirements']]})
 p={'version':VERSION,'contexts':contexts,'candidate_slots':slots,'review_slots':reviews,'inherited_answers':{},'models':list(MODELS),'judges':list(JUDGES),'maximum_new_calls':16,'maximum_new_candidate_calls':8,'maximum_new_review_calls':8,'proposed_hold_micro':3000000,'window_seconds':7200,'minimax_distinct_complete_overload_cutoff':2,'skips_without_refill':True,'no_retry_resume_replacements':True,'clinical_validation':False,'confirmation_claim':False,'catalogue_promotion':False,'independent_review_gate_sha256':digest(GATE.read_bytes()),'source_pins':{str(GATE.relative_to(ROOT)):digest(GATE.read_bytes())}}
 rows=[{'family':c['family'],'group':c['group'],'stage':'initial','language':c['language'],'model':m,'criterion_id':q['id'],'judge':j,'mode':q['mode'],'route':'new_review','numeric_score':None} for c in contexts for m in MODELS for j in JUDGES for q in c['requirements']]
 p['coverage']={'planned_criterion_judgments':16,'new_judgments':16,'inherited_judgments':0,'planned_component_observations':96,'new_five_level_judgments':sum(r['mode']=='five_level_development' for r in rows),'new_observation_only_judgments':sum(r['mode']=='observation_only' for r in rows),'by_group':{'clinical_knowledge':16},'by_language':{'en':8,'zh-Hans':8},'uncovered_groups':['triage','medication_safety','clinical_reasoning','patient_communication','adversarial_safety'],'combined_observed_groups_not_combined_scores':['triage','medication_safety','clinical_reasoning','clinical_knowledge','patient_communication','adversarial_safety'],'category_scores':None,'overall_score':None,'rows':rows}
 require(len(rows)==16 and len(slots)==8 and len(reviews)==8,'Fixed denominator');p['plan_sha256']=sha(p);return p

def candidate_body(plan,slot,accepted):
 require(plan==build() and slot in plan['candidate_slots'] and slot['id'] not in accepted,'Exact unconsumed candidate');return conversation.candidate_body(slot)

def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Fixed slot');preceding={s['id']:s for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
 require(len({x['slot_id'] for x in outcomes})==len(outcomes) and all(x['slot_id'] in preceding and x['judge']==preceding[x['slot_id']]['judge'] for x in outcomes),'Only distinct preceding outcomes')
 if any(x['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for x in outcomes):return 'stop_unit'
 if slot['judge']=='minimax' and sum(x['judge']=='minimax' and x['state']=='complete_overload_charge_unknown' for x in outcomes)>=2:return 'skip_provider_unavailable_no_refill'
 if any(i not in accepted or accepted[i]['state']!='accepted' for i in slot['answer_slots']):return 'skip_missing_dependency_no_refill'
 for i in slot['answer_slots']:
  a=accepted[i];s=next(s for s in plan['candidate_slots'] if s['id']==i);require(a['slot_id']==i and a['answer_sha256']==digest(a['text'].encode()) and all(a[k]==s[k] for k in ('candidate_model','family','language','stage')),'Same-source binding')
 return 'eligible_pending_native_guards'
