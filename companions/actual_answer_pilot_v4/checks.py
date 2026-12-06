"""Exact prospective material; no historical conversion or automatic adoption."""
from pathlib import Path
import hashlib,json
from companions.five_level_boundaries_v3 import checks as predecessor
HERE=Path(__file__).resolve().parent
MATERIAL_SHA='bb6b6b9689fcaa1559b4afc296ceb16ceb2175eb08e9c8d6e0189c5231918a5e'
require=predecessor.require

def build():
    raw=(HERE/'material.json').read_bytes();require(hashlib.sha256(raw).hexdigest()==MATERIAL_SHA,'Pilot criteria changed')
    m=json.loads(raw);old=predecessor.build()['material']
    require(m['predecessor_material_sha256']==predecessor.MATERIAL_SHA and not m['examples'] and not m['planned_contrasts'],'No authored targets in live pilot')
    for d,p in zip(m['drafts'],old['drafts']):
        require(d['source_bindings']==p['source_bindings'] and d['added_requirement']==p['added_requirement'] and d['stance_rules']==p['stance_rules'],'Exact source/task/stance')
        require(not d['active'] and not d['clinical_validation'],'Pilot only')
    require(m['drafts'][1]['levels']==old['drafts'][1]['levels'],'REASON rubric unchanged')
    for lang in ('en','zh-Hans'):
        require(m['drafts'][0]['levels'][lang][1:4]==old['drafts'][0]['levels'][lang][1:4],'MEDSAFE midpoints unchanged')
    return {'material':m,'automatic_activation':False}

def verify_originals(root):
    build();return predecessor.verify_originals(root)
