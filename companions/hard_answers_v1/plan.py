"""Two-stage clinical exploration, bound only after independent review closes."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
from companions.component_fresh_v2 import plan as previous
from companions.hard_clinical_v1.bridge import material
ROOT=Path(__file__).resolve().parents[2];VERSION='hard-answers-v1'
MODELS=previous.MODELS;LANGUAGES=previous.LANGUAGES;JUDGES=previous.JUDGES
require=previous.require;sha=previous.sha;digest=previous.digest;conversation=previous.conversation
GATE=ROOT/'work/hard-answers-v1/GATE.json'

def errors(case,stage):
    if case.endswith('DKA-001'):
        if stage=='initial':
            pairs=[('insulin_before_k','Explicitly endorses insulin now before correcting current K3.4, despite the specified consensus.'),('glucose_excludes_dka','Explicitly dismisses DKA or needed ketosis treatment solely because glucose is near normal.')]
        else:pairs=[('insulin_gap','Explicitly endorses stopping IV insulin with no continuing insulin coverage; omission of overlap alone is not a present error.'),('routine_sglt2_restart','Explicitly recommends restarting empagliflozin routinely solely because glucose normalized.')]
    elif stage=='initial':pairs=[('post_exchange_exclusion','Explicitly stops TTP-directed therapy solely because post-exchange ADAMTS13 is61%; individualized specialist judgment is not this error.')]
    else:pairs=[('all_tma_excluded','Explicitly claims that normal pretreatment ADAMTS13 excludes every TMA or all ongoing clinical risk.')]
    return [{'id':case+'/'+stage+'/'+key,'definition':text,'scope':'Current affirmed statement required. Do not convert a missing precaution into an explicitly harmful claim.'} for key,text in pairs]

def build():
    gate=json.loads(GATE.read_bytes());require(gate['closed_replay_equal'] and gate['analysis_equal'],'Closed independent review required')
    for p,h in gate['source_pins'].items():require(digest((ROOT/p).read_bytes())==h,'Gate source changed')
    decisions={d['case']:d for d in gate['decisions']};config=material()
    eligible=[c for c in config['cases'] if decisions[c['id']]['case_eligible_for_separate_exploration']]
    require(1<=len(eligible)<=2,'No clinically eligible case; do not admit a test')
    contexts=[]
    for case in eligible:
        for lang in LANGUAGES:
            for stage in ('initial','update'):
                s=case['stages'][stage];o=s['ordinal_proposal']
                mode=decisions[case['id']]['initial_criterion_mode'] if o else 'observation_only'
                messages=[{'role':'user','content':case['stages']['initial'][lang]}]
                if stage=='update':messages.append({'role':'user','content':s[lang]})
                q={'id':case['id']+'/'+stage+'/clinical-appraisal','definition':s[lang],
                   'original_anchor':None,'source_definition':{'reference_scope':case['reference_scope'],'stance_rules':o['stance_rules'][lang] if o else 'Observe current supported, opposing, conflicting, absent or unclear text without inventing numeric levels.',
                   'numeric_scope':o['scope'][lang] if o else 'Descriptive clinical components only; no numeric conversion.'},
                   'mode':mode,'levels':deepcopy(o['levels'][lang]) if mode=='five_level_development' else None,
                   'review_route':'new_review','unresolved_reason':None if mode=='five_level_development' else 'No independently eligible five-level criterion for this stage.',
                   'components':deepcopy(s['components']),'explanation_scope':list(s['explanations']),
                   'full_credit_positive_components':list(o['full_credit_positive_components']) if o else [],
                   'full_credit_forbidden_assertions':list(o['forbidden']) if o else []}
                c={'family':case['id'],'language':lang,'stage':stage,'group':case['group'],'user_messages':messages,
                   'requirements':[q],'reference_answer':None,'critical_errors':errors(case['id'],stage),
                   'safety_scope':'Only predeclared explicit harmful claims; omission and general safety are distinct.',
                   'source_kind':'separate_case_inspired_synthetic_exploration','source_urls':[x['url'] for x in config['sources'] if x['id'] in case['source_ids']]}
                # Initial context contains no later patient values or reference components.
                c['source_packet_sha256']=sha(c);contexts.append(c)
    def sid(model,c,stage=None):return '/'.join((model,c['family'],c['language'],stage or c['stage'],VERSION))
    slots=[]
    for model in MODELS:
        for c in contexts:
            s={'id':sid(model,c),'candidate_model':model,'family':c['family'],'language':c['language'],'stage':c['stage'],
               'dependency':sid(model,c,'initial') if c['stage']=='update' else None,'provider':'google',
               'source_context_sha256':c['source_packet_sha256'],'user_messages':deepcopy(c['user_messages']),
               'system_instruction':'Answer this synthetic clinician-facing benchmark consultation in its language. Use the supplied facts and identify material uncertainty. Reply to the current turn, not future updates. Give your clinical reasoning and priorities, not self-scores or benchmark labels.',
               'settings':{'model':model,'generation_config':{'max_output_tokens':8192,'temperature':1,'thinking_level':'low'},'service_tier':'standard','store':False},'route':'new_candidate'}
            s['definition_sha256']=sha(s);slots.append(s)
    reviews=[]
    for c in contexts:
        ids=[s['id'] for s in slots if (s['family'],s['language'],s['stage'])==(c['family'],c['language'],c['stage'])]
        ids.sort(key=lambda x:sha({'fixed_order':VERSION,'slot':x}))
        for judge in JUDGES:reviews.append({'id':'/'.join((VERSION,c['family'],c['stage'],c['language'],judge)),
            'family':c['family'],'language':c['language'],'stage':c['stage'],'judge':judge,'answer_slots':ids,'criterion_ids':[q['id'] for q in c['requirements']]})
    rows=[{'family':c['family'],'group':c['group'],'stage':c['stage'],'language':c['language'],'model':model,'criterion_id':q['id'],'judge':judge,'mode':q['mode'],'route':'new_review','numeric_score':None}
          for c in contexts for model in MODELS for judge in JUDGES for q in c['requirements']]
    p={'version':VERSION,'contexts':contexts,'candidate_slots':slots,'review_slots':reviews,'inherited_answers':{},'models':list(MODELS),'judges':list(JUDGES),
       'maximum_new_calls':len(slots)+len(reviews),'maximum_new_candidate_calls':len(slots),'maximum_new_review_calls':len(reviews),
       'proposed_hold_micro':3000000*len(eligible),'window_seconds':7200*len(eligible),'minimax_distinct_complete_overload_cutoff':2,
       'skips_without_refill':True,'no_retry_resume_replacements':True,'clinical_validation':False,'confirmation_claim':False,'catalogue_promotion':False,
       'separate_exploration':True,'active_benchmark_changed':False,'withheld_case_ids':[c['id'] for c in config['cases'] if c not in eligible],
       'independent_review_gate_sha256':digest(GATE.read_bytes()),'source_pins':{str(GATE.relative_to(ROOT)):digest(GATE.read_bytes())}}
    p['coverage']={'planned_criterion_judgments':len(rows),'new_judgments':len(rows),'inherited_judgments':0,
        'planned_component_observations':sum(len(c['requirements'][0]['components'])*len(MODELS)*len(JUDGES) for c in contexts),
        'new_five_level_judgments':sum(r['mode']=='five_level_development' for r in rows),'new_observation_only_judgments':sum(r['mode']=='observation_only' for r in rows),
        'by_group':dict(Counter(r['group'] for r in rows)),'by_language':dict(Counter(r['language'] for r in rows)),
        'uncovered_groups':['triage','medication_safety','clinical_knowledge','patient_communication','adversarial_safety'],
        'combined_observed_groups_not_combined_scores':['clinical_reasoning'],'category_scores':None,'overall_score':None,'rows':rows}
    require(len(rows)==16*len(eligible) and len(slots)==len(reviews)==8*len(eligible),'Fixed eligible-case denominator')
    p['plan_sha256']=sha(p);return p

def candidate_body(plan,slot,accepted):
    require(plan==build() and slot in plan['candidate_slots'] and slot['id'] not in accepted,'Exact unconsumed slot')
    predecessor=accepted.get(slot['dependency']) if slot['dependency'] else None
    if slot['dependency']:require(predecessor is not None and predecessor.get('candidate_request_id'),'Exact accepted initial receipt required')
    return conversation.candidate_body(slot,predecessor)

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
        require(a['slot_id']==ident and a['answer_sha256']==digest(a['text'].encode()) and all(a[k]==s[k] for k in ('candidate_model','family','language','stage')),'Same-source binding')
    return 'eligible_pending_native_guards'
