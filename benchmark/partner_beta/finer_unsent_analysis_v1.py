"""New evidence union; never mutates a parent closeout or scores missing as zero."""
from copy import deepcopy
from collections import Counter
from . import finer_clarification_analysis_v3 as frozen
from . import finer_clarification_panel_v3 as panel


def analyze(parent,continuation):
    require=panel.require
    require(parent['unit']=='finer-clarification-v3' and continuation['unit']=='finer-unsent-v1','Exact units required')
    require(all(s['state']=='closed' and s['final_verification'] and s['result_equality'] and s['source_identity_preserved'] for s in (parent,continuation)),'Only verified closed units')
    require(parent['planned']==32 and continuation['planned']==11,'Planned denominator changed')
    require(len(parent['results'])==32 and len(continuation['results'])==11,'Incomplete records')
    rows=deepcopy(parent['results']);selected=list(range(21,32))
    require(rows[20]['state']=='unknown' and rows[20]['level'] is None,'Original timeout protected')
    for position,new in enumerate(continuation['results']):
        slot=selected[position];old=rows[slot]
        require(new['slot']==position and new['original_slot']==slot and old['state']=='unsent' and old['level'] is None,'Only never-dispatched parent slots')
        require(all(new[k]==old[k] for k in ('sample_id','judge','language','original_slot')),'Original target identity changed')
        require(new['state'] in ('accepted','rejected','unknown','unsent','not_dispatched'),'Terminal state required')
        require(new['state']=='accepted' or new['level'] is None,'Missing-as-zero prohibited')
        rows[slot]={**deepcopy(new),'slot':slot}
    require(rows[:21]==parent['results'][:21],'Consumed/uncertain parent changed')
    union={'state':'closed','final_verification':True,'planned':32,'results':rows}
    return {'version':'finer-unsent-union-v1','parent_unit':parent['unit'],'continuation_unit':continuation['unit'],
        'original_planned':32,'new_planned':11,'new_counts':deepcopy(continuation['counts']),
        'unchanged_parent_positions':list(range(21)),'original_timeout_slot':20,'original_timeout_stays_unknown':True,
        'analysis':frozen.analyze(union),'union_results':rows,'parent_closeout_modified':False,'historical_regrading':False,
        'new_material_or_rules':False,'overall_score':None,'category_score':None,'clinical_validation':False}
