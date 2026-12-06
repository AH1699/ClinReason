"""Fresh naturalistic probes, frozen v2 rubric; no automatic grading/activation."""
from pathlib import Path
import hashlib,json
from companions.three_to_five_v2 import checks as predecessor
HERE=Path(__file__).resolve().parent
MATERIAL_SHA='f530249759de0b3f38e09682b76486ac20d80899f689836fe528ce473f8dacda'
require=predecessor.require

def build():
    raw=(HERE/'material.json').read_bytes();require(hashlib.sha256(raw).hexdigest()==MATERIAL_SHA,'Naturalistic material changed')
    m=json.loads(raw);p=predecessor.build()['material']
    require(m['drafts']==p['drafts'] and m['rubric_changed'] is False,'Frozen rubric/source/task unchanged')
    require(m['predecessor_material_sha256']==predecessor.MATERIAL_SHA,'Exact predecessor')
    require(m['historical_regrading'] is False and m['current_catalogue_changed'] is False,'Prospective only')
    require(len(m['examples'])==len({e['id'] for e in m['examples']})==len({e['text'] for e in m['examples']})==40,'Fixed fresh targets')
    require(not ({e['text'] for e in m['examples']} & {e['text'] for e in p['examples']}),'No old example reuse')
    for e in m['examples']:
        require(e['hypothesis_not_gold'] is True and e['origin']=='fresh_authored_naturalistic_not_model_output','No fabricated model provenance')
    return {'material':m,'automatic_activation':False}

def verify_originals(root):
    build();return predecessor.verify_originals(root)
