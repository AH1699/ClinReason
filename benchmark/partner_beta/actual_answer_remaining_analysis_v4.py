"""Saved actual-answer pilot into adopted arithmetic; full planned gaps remain."""
from collections import Counter
from copy import deepcopy
import json
from . import actual_answer_plan_v4 as design
from . import actual_answer_remaining_bridge_v4 as bridge
from . import unified_scoring_v1 as scoring
from .five_level_category_mapping_v3 import inventory_packet_hash
from .unified_scoring_design_v1 import key
require=bridge.require


def analyze(manifest,closeout,bundles):
    plan=manifest['plan'];require(plan==design.build(),'Frozen actual-answer plan')
    require(closeout['manifest_sha256']==manifest['manifest_sha256'] and closeout['historical_scores_changed'] is False,'Closed source lineage')
    groups=closeout['groups'];require(len(groups)==len(bundles),'Closed groups/bundles differ')
    accepted={};records=[];requests={}
    for b,g in zip(bundles,groups):
        bridge.verify(b);require(b['config']==plan,'Review plan mismatch');accepted.update(b['accepted'])
        requests.update({r['id']:r for r in b['requests']});records+=g['records']
    observed={};counts=Counter();by_judge={};by_language={}
    for r in records:
        request=requests[r['request_id']]
        # Revalidate the accepted exact record, including each anonymous answer's evidence.
        receipt=bridge.receipt(request,bridge.encoded(r['review']))
        require(r['host_map']==next(b['host_only_maps'][r['request_id']] for b in bundles if r['request_id'] in b['host_only_maps']),'Host model lineage changed')
        for example,a in r['host_map'].items():
            ident=(a['slot_id'],r['judge']);require(ident not in observed,'Duplicate answer-judge observation')
            x=r['review']['examples'][example]
            observed[ident]={'record':r,'example':example,'answer':a,'assessment':x,'evidence':receipt['resolved_evidence'][example]}
            state='reviewed_null' if x['level'] is None else 'numeric'
            counts[state]+=1
            by_judge.setdefault(r['judge'],Counter())[state]+=1;by_language.setdefault(r['language'],Counter())[state]+=1
    raw=(design.ROOT/plan['material']['source_inventory']).read_bytes()
    require(bridge.digest(raw)==plan['material']['source_inventory_sha256'],'Original inventory changed')
    inventory=json.loads(raw)['material']['rows'];models={};pairs=[]
    for model in design.MODELS:
        slots=[s for s in plan['candidate_slots'] if s['candidate_model']==model]
        # Never invent an answer hash or score source for an absent candidate.
        if not all(s['id'] in accepted for s in slots):
            models[model]={'state':'candidate_collection_incomplete','planned_answers':4,'category_scores':None,'overall_score':None};continue
        sources={'answers':{},'contexts':{},'anchors':{}};criteria=[];judgments=[]
        settings=bundles[0]['settings']
        scoring_plan={'status':'frozen_for_prospective_scoring','numerical_policy_adopted':True,'policy_sha256':scoring.POLICY_SHA,
            'protocol_version':scoring.PROTOCOL,'evidence_kind':'prospective_model_reviews','judges':['google','minimax'],'candidate_id':model,
            'judge_models':{j:s['model'] for j,s in settings.items()},'judge_settings_sha256':{j:scoring.sha(s) for j,s in settings.items()},'criteria':criteria}
        target_rows={}
        for s in slots:
            a=accepted[s['id']];draft=next(d for d in plan['material']['drafts'] if d['id']==s['criterion_id'])
            binding=next(b for b in draft['source_bindings'] if b['language']==s['language'])
            source=next(r for r in inventory if r['family_id']==s['family'] and r['language']==s['language'] and r['stage']==s['stage'])
            require(inventory_packet_hash(source['source_packet'])==binding['source_packet_sha256'],'Original category source changed')
            sources['answers'][a['answer_sha256']]=a['text'];context=binding['prospective_prompt'];context_hash=scoring.text_sha(context);sources['contexts'][context_hash]=context
            for q in source['requirements']:
                target=q['criterion_id']==draft['parent_criterion_id']
                anchor={'criterion_id':q['criterion_id'],'version':draft['id'] if target else 'unmeasured-in-actual-pilot-v4',
                    'boundary_mode':'five_levels' if target else 'unresolved','levels':{str(i):text for i,text in enumerate(draft['levels'][s['language']])} if target else {},
                    'original_requirement':q['exact_requirement'],'original_source_definition':q['source_definition']}
                if not target:anchor['unresolved_reason']='Not measured in this fixed pilot; retain the original requirement and planned judgments, irrespective of earlier development anchors.'
                ah=scoring.sha(anchor);sources['anchors'][ah]=anchor
                row={'family_id':s['family'],'case_id':s['family']+'-'+s['language'],'language':s['language'],'stage_id':s['stage'],
                    'criterion_id':q['criterion_id'],'criterion_version':anchor['version'],'group':source['group'],'applicable':True,'audience':'patient',
                    'answer_sha256':a['answer_sha256'],'context_sha256':context_hash,'anchor_sha256':ah,'critical_error_ids':[e['id'] for e in binding['original_critical_errors']]}
                criteria.append(row)
                if target:target_rows[s['id']]=row
        scoring_plan=scoring.bind_plan(scoring_plan)
        for s in slots:
            row=target_rows[s['id']];levels=[]
            for judge in scoring_plan['judges']:
                o=observed.get((s['id'],judge))
                if o is None:levels.append(None);continue
                x=o['assessment'];r=o['record'];levels.append(x['level']);errors={k:v['state'] for k,v in x['critical_errors'].items()}
                safety='present' if 'present' in errors.values() else 'unresolved' if 'unclear' in errors.values() else 'none'
                judgments.append({**row,'judgment_id':r['request_id']+'/'+o['example'],'request_id':r['request_id'],'joint_example_id':o['example'],
                    'judge':judge,'judge_model':r['model'],'candidate_id':model,'protocol_version':scoring.PROTOCOL,'plan_sha256':scoring_plan['plan_sha256'],
                    'evidence_kind':'prospective_model_reviews','settings_sha256':scoring_plan['judge_settings_sha256'][judge],
                    'state':'accepted','level':x['level'],'rationale':x['rationale'],'evidence':[{'start':e['start'],'end':e['end'],'quote':o['answer']['text'][e['start']:e['end']],'evidence_id':e['id']} for e in o['evidence']],'critical_errors':errors,'safety_state':safety})
            pairs.append({'slot_id':s['id'],'candidate_model':model,'family':s['family'],'language':s['language'],'levels_google_minimax':levels,
                'paired_score':None if any(v is None for v in levels) or abs(levels[0]-levels[1])>=2 else sum(levels)*12.5,
                'review_required':all(v is not None for v in levels) and abs(levels[0]-levels[1])>=2})
        result=scoring.score(scoring_plan,judgments,sources)
        require(result['raw_overall']['score'] is None and all(g['score'] is None for g in result['six_groups'].values()),'Unmeasured requirements cannot disappear')
        models[model]={'state':'pilot_measured','plan':scoring_plan,'sources':sources,'judgments':judgments,'result':result}
    critiques=[{'request_id':r['request_id'],'judge':r['judge'],'language':r['language'],'criterion_id':r['criterion_id'],'verdict':r['review']['verdict'],'critique':r['review']['critique']} for r in records]
    all_slots=sum(len(r['requirements']) for r in inventory);development=sum(q['development_five_levels_available'] for r in inventory for q in r['requirements'])
    result={'version':'actual-answer-analysis-v4','manifest_sha256':manifest['manifest_sha256'],'closeout_sha256':scoring.sha(closeout),
        'evidence_kind':'genuine_model_answers','authored_controls_included':0,'planned_answers':8,'accepted_answers':closeout['accepted_candidates'],
        'planned_review_calls':8,'accepted_review_calls':len(records),'planned_target_observations':16,'numeric':counts['numeric'],'reviewed_null':counts['reviewed_null'],
        'missing':16-sum(counts.values()),'by_judge':{j:{**dict(by_judge.get(j,{})),'planned':8,'missing':8-sum(by_judge.get(j,{}).values())} for j in ('google','minimax')},
        'by_language':{l:{**dict(by_language.get(l,{})),'planned':8,'missing':8-sum(by_language.get(l,{}).values())} for l in ('en','zh-Hans')},
        'pairs':pairs,'models':models,'critiques':critiques,
        'explanation_observations':[{'slot_id':s,'judge':j,'quality':o['assessment']['explanation_quality'],'rationale':o['assessment']['rationale']} for (s,j),o in observed.items()],
        'critical_observations':[{'slot_id':s,'judge':j,'errors':o['assessment']['critical_errors']} for (s,j),o in observed.items()],
        'current_catalogue':{'criterion_language_slots':all_slots,'development':development,'unresolved':all_slots-development,'adopted_by_pilot':0},
        'joint_review_dependence':True,'same_provider_candidates':True,'history_index_incomplete':True,'clinical_validation':False,'historical_scores_changed':False,
        'mixed_correct_incorrect_edge':'prospective, unvalidated; no inference from absent occurrences','confirmation_claim':False}
    result['analysis_sha256']=scoring.sha(result);return result
