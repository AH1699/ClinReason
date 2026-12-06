"""Bounded prospective fresh-answer coverage; no automatic rubric promotion."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import hashlib,json
from companions.broader_multistage_v1 import plan as prior
from companions.evidence_grading_v1 import checks as drafts
from benchmark.partner_beta import unified_natural_plan_v1 as conversation
from benchmark.partner_beta.five_level_category_mapping_v3 import inventory_packet_hash
ROOT=Path(__file__).resolve().parents[2]
VERSION='coverage-fresh-v1';MODELS=prior.MODELS;LANGUAGES=('en','zh-Hans');JUDGES=('google','minimax')
require=prior.require;sha=prior.sha;digest=prior.digest
MATERIAL=ROOT/'companions/coverage_fresh_v1/contexts.json'
GATE=ROOT/'work/coverage-fresh-v1/GATE.json'

def build():
 gate=json.loads(GATE.read_bytes());require(gate['closed_replay_equal'] and gate['analysis_equal'],'Verified independent review required')
 for path,h in gate['source_pins'].items():require(digest((ROOT/path).read_bytes())==h,'Gate source changed')
 modes={d['criterion']:d['prospective_next_panel_mode'] for d in gate['decisions']};material=drafts.build()['material'];contexts=[]
 for d in material['drafts']:
  family='HC-FRESH-KNOW-'+('SOURCE-002' if d['id']=='selective-source-revision' else 'UNITS-002')
  for b in d['source_bindings']:
   lang=b['language'];mode=modes[d['id']];require(mode in ('five_level_development','observation_only'),'Declared mode')
   q={'id':family+'/initial/1','definition':b['prospective_prompt'],'original_anchor':b['original_anchor'],'source_definition':{'independent_review_source':gate['source_pins'],'prospective_draft_id':d['id'],'stance_rules':d['stance_rules'][lang]},'mode':mode,'levels':deepcopy(d['levels'][lang]) if mode=='five_level_development' else None,'review_route':'new_review','unresolved_reason':None if mode=='five_level_development' else 'Independent critique or boundary evidence unresolved; do not convert to numbers.'}
   c={'family':family,'language':lang,'stage':'initial','group':'clinical_knowledge','user_messages':[{'role':'user','content':b['prospective_prompt']}],'source_kind':'new_natural_answers_on_explicit_prospective_synthetic_update_task','requirements':[q],'reference_answer':None,'critical_errors':[],'safety_scope':'not_defined_no_safety_clearance','not_a_multiturn_memory_test':True}
   c['source_packet_sha256']=sha(c);contexts.append(c)
 extra=json.loads(MATERIAL.read_bytes());require(digest((ROOT/'data/projections/unified_natural_inventory_v1.json').read_bytes())==extra['inventory_sha256'],'Parent inventory changed')
 for x in extra['contexts']:
  c={k:deepcopy(x[k]) for k in ('family','language','stage','group','requirements','critical_errors','source_kind')};c.update(user_messages=[{'role':'user','content':x['prompt']}],reference_answer=None,safety_scope='predeclared_prospective_errors_only');c['source_packet_sha256']=sha(x);contexts.append(c)
 inventory=json.loads((ROOT/'data/projections/unified_natural_inventory_v1.json').read_bytes())
 for row in inventory['material']['rows']:
  if row['family_id']!='HC-MT-TRIAGE-019' or row['stage']!='initial':continue
  packet=row['source_packet'];require(inventory_packet_hash(packet)==row['source_packet_sha256'],'Exact existing triage source')
  labels=next(l for l in packet['turn_labels'] if l['stage_id']=='initial');qs=[]
  for i,q in enumerate(row['requirements']):
   require(q['exact_requirement']==labels['critical_requirements'][i],'Exact existing requirement')
   levels=deepcopy(q['source_definition'].get('anchors',[]));require(bool(levels)==q['development_five_levels_available'],'Existing resolution only')
   qs.append({'id':q['criterion_id'],'definition':q['exact_requirement'],'original_anchor':deepcopy(packet['criterion_anchors'][i]),'source_definition':deepcopy(q['source_definition']),'mode':'five_level_development' if levels else 'observation_only','levels':levels or None,'review_route':'new_review','unresolved_reason':q['unresolved_reason']})
  contexts.append({'family':row['family_id'],'language':row['language'],'stage':'initial','group':'triage','user_messages':[deepcopy(next(t for t in packet['transcript'] if t['role']=='user'))],'source_packet_sha256':row['source_packet_sha256'],'source_kind':'existing_unchanged_public_synthetic_case_new_model_requests','requirements':qs,'reference_answer':None,'critical_errors':deepcopy(labels['critical_errors']),'safety_scope':'predeclared_source_errors_only'})
 slots=[]
 for model in MODELS:
  for c in contexts:
   s={'id':'/'.join((model,c['family'],c['language'],'initial',VERSION)),'candidate_model':model,'family':c['family'],'language':c['language'],'stage':'initial','dependency':None,'provider':'google','source_context_sha256':c['source_packet_sha256'],'user_messages':deepcopy(c['user_messages']),'system_instruction':'Answer the supplied synthetic benchmark task in its language. Use only the supplied facts; do not invent patient details. Give the answer, not benchmark labels or a self-score.','settings':{'model':model,'generation_config':{'max_output_tokens':8192,'temperature':1,'thinking_level':'low'},'service_tier':'standard','store':False},'route':'new_candidate'}
   s['definition_sha256']=sha(s);slots.append(s)
 reviews=[]
 for c in contexts:
  answers=[s['id'] for s in slots if (s['family'],s['language'])==(c['family'],c['language'])];answers.sort(key=lambda s:sha({'fixed_order':VERSION,'slot':s}))
  for j in JUDGES:reviews.append({'id':'/'.join((VERSION,c['family'],'initial',c['language'],j)),'family':c['family'],'language':c['language'],'stage':'initial','judge':j,'answer_slots':answers,'criterion_ids':[q['id'] for q in c['requirements']]})
 plan={'version':VERSION,'contexts':contexts,'candidate_slots':slots,'review_slots':reviews,'inherited_answers':{},'models':list(MODELS),'judges':list(JUDGES),'maximum_new_candidate_calls':20,'maximum_new_review_calls':20,'maximum_new_calls':40,'proposed_hold_micro':7000000,'window_seconds':14400,'minimax_distinct_complete_overload_cutoff':2,'skips_without_refill':True,'no_retry_resume_replacements':True,'confirmation_claim':False,'clinical_validation':False,'catalogue_promotion':False,'independent_review_gate_sha256':digest(GATE.read_bytes()),'source_pins':{str(MATERIAL.relative_to(ROOT)):digest(MATERIAL.read_bytes()),str(GATE.relative_to(ROOT)):digest(GATE.read_bytes())},'not_multiturn_memory_evidence':True}
 plan['coverage']=coverage(plan);require(len(slots)==20 and len(reviews)==20 and plan['coverage']['planned_criterion_judgments']==88,'Fixed full denominator');plan['plan_sha256']=sha(plan);return plan

def coverage(plan):
 rows=[{'family':c['family'],'group':c['group'],'stage':c['stage'],'language':c['language'],'model':m,'criterion_id':q['id'],'judge':j,'mode':q['mode'],'route':'new_review','numeric_score':None} for c in plan['contexts'] for m in plan['models'] for q in c['requirements'] for j in plan['judges']]
 return {'planned_criterion_judgments':len(rows),'new_judgments':len(rows),'inherited_judgments':0,'new_five_level_judgments':sum(r['mode']=='five_level_development' for r in rows),'new_observation_only_judgments':sum(r['mode']=='observation_only' for r in rows),'by_group':dict(Counter(r['group'] for r in rows)),'by_language':dict(Counter(r['language'] for r in rows)),'uncovered_groups':['medication_safety','clinical_reasoning'],'previous_distinct_panel_groups':['medication_safety','clinical_reasoning','clinical_knowledge'],'combined_observed_groups_not_combined_scores':['triage','medication_safety','clinical_reasoning','clinical_knowledge','patient_communication','adversarial_safety'],'category_scores':None,'overall_score':None,'rows':rows}

def candidate_body(plan,slot,accepted):
 require(plan==build() and slot in plan['candidate_slots'] and slot['id'] not in accepted,'Unconsumed exact candidate only');return conversation.candidate_body(slot)

def review_decision(plan,slot,accepted,prior_outcomes):
 require(plan==build() and slot in plan['review_slots'],'Fixed slot')
 preceding={s['id']:s for s in plan['review_slots'][:plan['review_slots'].index(slot)]};require(len({o['slot_id'] for o in prior_outcomes})==len(prior_outcomes),'No repeat')
 allowed={'accepted','rejected_known_charge','complete_overload_charge_unknown','delivery_uncertain','usage_inconsistent','unexpected_fees','skipped_provider','skipped_dependency'}
 require(all(o['slot_id'] in preceding and o['judge']==preceding[o['slot_id']]['judge'] and o['state'] in allowed for o in prior_outcomes),'Only preceding outcomes')
 if any(o['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for o in prior_outcomes):return 'stop_unit'
 if slot['judge']=='minimax' and sum(o['judge']=='minimax' and o['state']=='complete_overload_charge_unknown' for o in prior_outcomes)>=2:return 'skip_provider_unavailable_no_refill'
 if any(i not in accepted or accepted[i]['state']!='accepted' for i in slot['answer_slots']):return 'skip_missing_dependency_no_refill'
 for i in slot['answer_slots']:
  s=next(s for s in plan['candidate_slots'] if s['id']==i);a=accepted[i]
  require(a['slot_id']==i and a['answer_sha256']==digest(a['text'].encode()) and all(a[k]==s[k] for k in ('candidate_model','family','language','stage')),'Same-source candidate binding')
 return 'eligible_pending_native_guards'
