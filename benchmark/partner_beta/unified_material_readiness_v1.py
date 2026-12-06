"""Exact anchor inventory and real-answer serialization rehearsal; no grading."""
from collections import Counter
from pathlib import Path
import hashlib,json
from . import unified_scoring_v1 as s,unified_collector_v1 as collector
from .unified_scoring_design_v1 import require
ROOT=Path(__file__).resolve().parents[2]
SOURCES={
 'config/finer_anchor_criteria_v1.json':'2a643c677fa06e70f768d18dadc7f27e259e9b0df0b79145bfc361d85d3f33d5',
 'data/proposals/category_anchors_v1.json':'88da5c38b484147d41bc83b09c8e3e3b19403944782e9a72fd29e8fbc32ab10d',
 'data/proposals/mixed_finer_v1.json':'9ddaaf4df1603b166c320d54c306b0d37d11feac10157153653c2020152cc90f',
 'data/projections/broader_development_panel_v1.json':'dae406961d9b06865e2ab37e352fc8cdf5e63b95599393888734dabfe7f289d9'}


def read(path):
    raw=(ROOT/path).read_bytes();require(hashlib.sha256(raw).hexdigest()==SOURCES[path],'Preserved material source changed');return json.loads(raw)


def inventory():
    finer=read('config/finer_anchor_criteria_v1.json');category=read('data/proposals/category_anchors_v1.json')
    modes=Counter(r['anchorability'] for r in finer['criteria'].values())
    rows=[{'criterion_id':k,'source_mode':r['anchorability'],'five_descriptions_present':isinstance(r.get('anchors'),list) and len(r['anchors'])==5,
        'live_admission':False,'unresolved':r['anchorability']=='unresolved'} for k,r in finer['criteria'].items()]
    return {'format':'unified-anchor-readiness-v1','source_sha256':SOURCES,'finer_inventory_entries':len(rows),
        'finer_source_modes':dict(modes),'finer_rows':rows,
        'category_inventory_entries':len(category['criteria']),
        'category_source_modes':dict(Counter(r['boundary_mode'] for r in category['criteria'])),
        'category_adopted_entries':sum(r['adopted'] for r in category['criteria']),
        'fully_ready_six_group_measurement':False,'clinical_validation':False,'new_anchor_adoptions':0,
        'interpretation':'20 entries are not20 five-level scales:5 proposed five-level scales and15 unresolved. The11 separate category entries include only1 five-band proposal, plus4 binary,5 coarse and1 gate-only; none adopted. Numerical aggregation approval does not resolve these anchors.',
        'next_material_work':['Retain15 unresolved fine entries and four unresolved category variants as observation-only.',
            'Use exact existing five-band definitions as development candidates, with their specific clinical/semantic limitations.',
            'Define compatible knowledge/adversarial criteria and complete communication coverage before claiming six measured groups.',
            'Do not resend the four exposed saved-answer reviews used solely for the offline serialization rehearsal.']}


def rehearsal():
    mixed=read('data/proposals/mixed_finer_v1.json');broader=read('data/projections/broader_development_panel_v1.json')
    origin={r['sample_id']:r for r in broader['samples']};by_model={}
    for row in mixed['samples']:
        if row['origin']!='saved_model_answer':continue
        old=origin[row['provenance']['sample_id']]
        require(old['original_capture_verified'] and row['answer']==old['answer'] and row['definition']['context']==old['context'] and
            row['provenance']['candidate_model']==old['candidate_model'],'Saved answer/context/model lineage changed')
        by_model.setdefault(old['candidate_model'],[]).append((row,old))
    results=[]
    for model,rows in by_model.items():
        plan={'status':'frozen_for_prospective_scoring','numerical_policy_adopted':True,'candidate_id':model,
            'protocol_version':s.PROTOCOL,'policy_sha256':s.POLICY_SHA,'evidence_kind':'prospective_model_reviews',
            'judges':['google','minimax'],'judge_models':{'google':'gemini-3.8-flash','minimax':'MiniMax-M3'},
            'judge_settings_sha256':{j:s.sha({'offline_packet_rehearsal_only':True,'judge':j}) for j in ('google','minimax')},
            'criteria':[],'execution_permitted':False,'critical_error_definitions_sha256':s.sha({})}
        sources={'answers':{},'contexts':{},'anchors':{},'critical_errors':{}};lineage=[]
        for row,old in rows:
            d=row['definition'];answer=row['answer']['text'];context=json.dumps(d['context'],ensure_ascii=False,sort_keys=True)
            require(s.text_sha(answer)==row['answer']['sha256'],'Saved answer text hash changed')
            anchor={'criterion_id':row['criterion_id'],'version':d['version'],'boundary_mode':'five_levels',
                'levels':{str(i):v for i,v in enumerate(d['ordinal_anchors'])},'original_anchor':d['original_anchor'],
                'rehearsal_only':True,'source_definition_sha256':row['definition_sha256']}
            require(len(anchor['levels'])==5 and s.sha(d)==row['definition_sha256'],'Preserved anchor bytes changed')
            cid=row['criterion_id'];family,stage,_=cid.split('/')
            criterion={'family_id':family,'case_id':family+'-'+row['language'],'language':row['language'],'stage_id':stage,
                'criterion_id':cid,'criterion_version':d['version'],'group':'triage','applicable':True,'audience':'patient',
                'answer_sha256':s.text_sha(answer),'context_sha256':s.text_sha(context),'anchor_sha256':s.sha(anchor),'critical_error_ids':[]}
            sources['answers'][criterion['answer_sha256']]=answer;sources['contexts'][criterion['context_sha256']]=context;sources['anchors'][criterion['anchor_sha256']]=anchor
            plan['criteria'].append(criterion)
            lineage.append({'sample_id':row['sample_id'],'candidate_model':model,'language':row['language'],
                'original_payload_sha256':old['candidate_payload_sha256'],'original_candidate_settings':old['candidate_settings'],
                'original_source_record':old['source_record'],'answer_sha256':criterion['answer_sha256'],
                'original_definition_version':d['version'],'live_reuse_eligible':False,'reason':'Previously exposed/consumed development material; serialized offline only, not enrolled for a new request.'})
        plan=s.bind_plan(plan);packets=collector.packets(plan,sources);projection=collector.project(plan,sources,[])
        require(projection['numeric_criterion_observations']==0 and projection['result']['raw_overall']['score'] is None,'No synthetic grade on real answers')
        results.append({'candidate_model':model,'saved_answers':len(rows),'lineage':lineage,'plan_sha256':plan['plan_sha256'],
            'packet_identities':[{'id':p['id'],'payload_sha256':p['payload_sha256']} for p in packets],
            'would_be_review_requests':len(packets),'actual_requests':0,'accepted_reviews':0,'numeric_grades':0,
            'live_admission':False,'safety_inventory_complete':False,'old_anchor_semantics_are_not_automatically_v5':True,
            'projection':projection})
    return {'format':'real-saved-answer-collector-rehearsal-v1','source_sha256':SOURCES,'saved_answers':sum(r['saved_answers'] for r in results),
        'compiled_packets':sum(r['would_be_review_requests'] for r in results),'provider_requests':0,'new_grades':0,
        'historical_scores_changed':False,'all_live_admission_excluded':True,'models':results}


def build():return {'anchor_inventory':inventory(),'real_saved_answer_rehearsal':rehearsal()}
