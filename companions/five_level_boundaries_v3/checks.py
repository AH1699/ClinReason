"""Prospective bilingual boundary material. No numeric activation or semantic parser."""
from pathlib import Path
import hashlib,json
from companions.three_to_five_v2 import checks as predecessor
HERE=Path(__file__).resolve().parent
MATERIAL_SHA='025803c78fd80515592ef9630c674444ca8ccb4236bc645e930641dac830c5a3'
require=predecessor.require

def build():
    raw=(HERE/'material.json').read_bytes();require(hashlib.sha256(raw).hexdigest()==MATERIAL_SHA,'Boundary material changed')
    m=json.loads(raw);old=predecessor.build()['material']
    require(m['predecessor_material_sha256']==predecessor.MATERIAL_SHA,'Exact source predecessor')
    require(m['historical_regrading'] is False and m['current_catalogue_changed'] is False and m['levels_allowed']==[0,1,2,3,4],'Prospective five-level only')
    for d,p in zip(m['drafts'],old['drafts']):
        require(d['source_bindings']==p['source_bindings'] and d['added_requirement']==p['added_requirement'] and d['stance_rules']==p['stance_rules'],'Original source/task/stance preserved')
        require(not d['active'] and not d['clinical_validation'],'No activation or clinical claim')
        require(set(d['levels'])=={'en','zh-Hans'} and all(len(v)==5 for v in d['levels'].values()),'Five bilingual levels')
    require(len(m['examples'])==len({e['id'] for e in m['examples']})==len({e['text'] for e in m['examples']})==40,'Forty distinct authored probes')
    require(not {e['text'] for e in m['examples']}&{e['text'] for e in old['examples']},'No previous probe reuse')
    for e in m['examples']:
        require(e['hypothesis_not_gold'] is True and e['origin']=='fresh_authored_boundary_probe_not_model_output','No fabricated provenance')
    return {'material':m,'automatic_activation':False}

def verify_originals(root):
    build();return predecessor.verify_originals(root)
