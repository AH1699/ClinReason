"""Source-bound inspection of real saved answers, never a conversion or regrade."""
from pathlib import Path
from collections import Counter
import hashlib,json
from . import new_category_reporting_v1 as saved,new_category_pilot_v1 as material

ROOT=Path(__file__).resolve().parents[2]
ANCHORS='config/finer_anchor_criteria_v1.json'
ANCHORS_SHA='2a643c677fa06e70f768d18dadc7f27e259e9b0df0b79145bfc361d85d3f33d5'

def build():
    v=saved.build();records=v['records'];rows=[]
    raw=(ROOT/ANCHORS).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ANCHORS_SHA:raise ValueError('Source anchor inventory changed')
    anchors=json.loads(raw)['criteria']
    for r in records:
        slot=r['row']
        if slot['kind']!='candidate':continue
        data=r['result']['data'];answer=data['answer']
        if hashlib.sha256(answer.encode()).hexdigest()!=data['answer_sha256']:raise ValueError('Saved answer identity changed')
        reviews=[x for x in records if x['row']['parent_slot']==slot['slot']]
        body=material.body(slot)
        if material.sha(body)!=r['payload_sha256']:raise ValueError('Candidate source/settings mismatch')
        if any(material.sha(material.body(x['row'],answer))!=x['payload_sha256'] for x in reviews):raise ValueError('Review protocol/settings mismatch')
        settings={k:body[k] for k in ('model','temperature','max_tokens','max_completion_tokens','thinking','reasoning_split','service_tier','generation_config') if k in body}
        rows.append({'candidate_request_id':slot['id'],'case_id':slot['case_id'],'language':slot['language'],
            'candidate_model':slot['model'],'answer_sha256':data['answer_sha256'],'candidate_settings':settings,
            'source_projection_sha256':saved.SOURCE_SHA,'source_material_sha256':material.SOURCE_SHA,
            'reviews':[{'id':x['row']['id'],'model':x['row']['model'],'state':x['state'],
                'payload_sha256':x['payload_sha256'],'raw_sha256':x['raw_sha256']} for x in reviews],
            'compatible_as_saved_answer_source':True,'compatible_as_unified_numeric_judgments':False,
            'reason':'Alpha dimension grades and requirement states are not criterion-specific anchored 0–4 judgments; no matching finer anchors for this family.',
            'new_score':None})
    counts=Counter(k.split('/')[0] for k in anchors)
    proposal_path='data/proposals/category_anchors_v1.json'
    proposal_raw=(ROOT/proposal_path).read_bytes()
    if hashlib.sha256(proposal_raw).hexdigest()!='88da5c38b484147d41bc83b09c8e3e3b19403944782e9a72fd29e8fbc32ab10d':raise ValueError('Existing category anchor proposal changed')
    proposal=json.loads(proposal_raw)
    states=Counter(x['state'] for x in records if x['row']['kind']=='review')
    return {'format':'unified-saved-compatibility-audit-v1','status':'offline_read_only_no_regrading',
            'saved_answers_checked':len(rows),'planned_reviews':sum(states.values()),'accepted_reviews':states['accepted'],'rejected_reviews':states['rejected'],
            'numeric_unified_compatible_reviews':0,'candidate_answers':rows,
            'anchor_inventory':{'path':ANCHORS,'sha256':hashlib.sha256((ROOT/ANCHORS).read_bytes()).hexdigest(),
                'criteria':len(anchors),'family_counts':dict(counts),'covered_task_groups':['medication_safety','clinical_reasoning','triage'],
                'anchorability_counts':dict(Counter(r['anchorability'] for r in anchors.values())),
                'five_level_descriptions_present':sum(isinstance(r.get('anchors'),list) and len(r['anchors'])==5 for r in anchors.values()),
                'all_entries_are_scoring_ready':False,
                'groups_without_anchors_in_this_inventory':['patient_communication','clinical_knowledge','adversarial_safety'],
                'clinical_validation':False},
            'preserved_category_anchor_proposal':{'path':proposal_path,'sha256':hashlib.sha256(proposal_raw).hexdigest(),
                'status':proposal['status'],'selected_families':proposal['selected_families'],
                'criteria':len(proposal['criteria']),'boundary_modes':dict(Counter(r['boundary_mode'] for r in proposal['criteria'])),
                'adopted_criteria':sum(r['adopted'] for r in proposal['criteria']),
                'interpretation':'Eleven review-only anchors already exist, including communication; most are binary/coarse/gate-only. Reuse this source work, but do not invent five levels, silently map coarse observations, or activate professional scoring.'},
            'next_use':'Source-bound answers may be considered for a distinct future protocol after compatible anchors and duplicate screening; this audit authorizes no request.',
            'historical_scores_changed':False,'new_provider_calls':0,'overall_score':None}
