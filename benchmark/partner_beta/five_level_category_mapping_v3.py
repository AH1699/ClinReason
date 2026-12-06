"""Source-bound development mapping only; cannot promote or score a criterion."""
import hashlib,json
from .five_level_boundary_analysis_v3 import category_readiness
from .five_level_boundary_bridge_v3 import require,lab
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]


def inventory_packet_hash(packet):
    # Frozen inventory protocol uses default JSON separators, unlike scoring.sha.
    # Preserve its named byte representation instead of normalizing old hashes.
    return hashlib.sha256(json.dumps(packet,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def map_slots(config,inventory):
    require(config==lab.build()['material'],'Exact draft material')
    parents={d['parent_criterion_id']:d for d in config['drafts']};mapped=[]
    for row in inventory['material']['rows']:
        for q in row['requirements']:
            if q['criterion_id'] not in parents:continue
            d=parents[q['criterion_id']];binding=next(x for x in d['source_bindings'] if x['language']==row['language'])
            packet=row['source_packet'];index=int(d['parent_criterion_id'].split('/')[-1])-1
            require(inventory_packet_hash(packet)==row['source_packet_sha256']==binding['source_packet_sha256'],'Original inventory hash representation differs')
            require(packet['criterion_anchors'][index]==binding['original_anchor'] and packet['transcript'][0]['content']==binding['original_prompt'] and packet['turn_labels'][0]['critical_errors']==binding['original_critical_errors'],'Exact source/task/safety content required')
            mapped.append({'group':row['group'],'family_id':row['family_id'],'stage':row['stage'],'language':row['language'],'parent_criterion_id':q['criterion_id'],'draft_id':d['id'],'currently_development':q['development_five_levels_available'],'proposed_only':True,'numeric_operational_score':None,'source_packet_sha256':binding['source_packet_sha256']})
    require(len(mapped)==4 and not any(x['currently_development'] for x in mapped),'Exact four unresolved parent-language slots')
    return mapped


def build(bundle):
    raw=(ROOT/bundle['config']['source_inventory']).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==bundle['config']['source_inventory_sha256'],'Pinned inventory changed')
    mapped=map_slots(bundle['config'],json.loads(raw))
    current=category_readiness(bundle)
    return {'version':'five-level-boundary-category-mapping-v3','current_catalogue':current,'prospective_slots':mapped,
            'hypothetical_unresolved_if_all_four_later_adopted':current['unresolved_slots']-len(mapped),
            'new_slots_adopted':0,'candidate_model_performance':False,'scoring_policy_unchanged':True,
            'four_communication_variants':'observation_only','hash_protocol':'Frozen inventory JSON ensure_ascii=False, sort_keys=True, default separators, no newline'}
