"""Eight genuine answers, two anonymous answers per review packet; no dispatch."""
from copy import deepcopy
from pathlib import Path
import hashlib,json
from companions.actual_answer_pilot_v4 import checks as lab
from . import unified_natural_plan_v1 as original
from .unified_scoring_v1 import sha
require=lab.require;ROOT=original.ROOT
MODELS=('gemini-3.1-flash-lite','gemini-3.6-flash')
VERSION='actual-answer-pilot-v4'


def build():
    material=lab.build()['material'];slots=[];review_slots=[]
    system=json.loads((ROOT/original.TEMPLATE).read_bytes())['system_instruction']
    for model in MODELS:
        for d in material['drafts']:
            for binding in d['source_bindings']:
                family=d['parent_criterion_id'].split('/')[0];lang=binding['language']
                slot={'id':'/'.join((model,family,lang,'initial',VERSION)),'candidate_model':model,'family':family,'language':lang,'stage':'initial',
                      'dependency':None,'user_messages':[{'role':'user','content':binding['prospective_prompt']}],'system_instruction':system,
                      'settings':{'model':model,'generation_config':{'max_output_tokens':8192,'temperature':1,'thinking_level':'low'},'service_tier':'standard','store':False},
                      'provider':'google','source_context_sha256':binding['source_packet_sha256'],'criterion_id':d['id'],'task_version':VERSION}
                slot['definition_sha256']=sha(slot);slots.append(slot)
    for d in material['drafts']:
        for binding in d['source_bindings']:
            lang=binding['language'];answer_slots=[s['id'] for s in slots if s['criterion_id']==d['id'] and s['language']==lang]
            # Model identity order is fixed before outputs, never sorted by grades/text.
            answer_slots.sort(key=lambda k:sha({'blind_order':VERSION,'slot':k}))
            for judge in ('google','minimax'):
                review_slots.append({'id':d['id']+'/'+lang+'/'+judge,'judge':judge,'criterion_id':d['id'],'language':lang,'answer_slots':answer_slots})
    return {'version':VERSION,'material':material,'candidate_slots':slots,'review_slots':review_slots,'maximum_candidate_calls':8,'maximum_review_calls':8,'maximum_total_calls':16,
            'planned_target_observations':16,'planned_safety_observations':16,'planned_critique_observations':56,'evidence_kind':'genuine_model_answers',
            'author_repair_or_selection':False,'category_adoption':False,'joint_review_dependence':True,'candidate_providers':['google'],'judge_providers':['google','minimax']}


def candidate_body(slot,predecessor=None):
    require(predecessor is None and slot in build()['candidate_slots'],'Exact frozen new candidate slot')
    return original.candidate_body(slot,None)
