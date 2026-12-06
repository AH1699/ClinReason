"""Prospective evidence grading material; no automatic adoption."""
from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MATERIAL_SHA='950d26fdb4148a0262d23bf4419a229dae7d83e0da362e35cf3c4ccf20ce5b4b'
from benchmark.partner_beta.unified_scoring_design_v1 import require
def build():
 raw=(HERE/'material.json').read_bytes();require(hashlib.sha256(raw).hexdigest()==MATERIAL_SHA,'Material changed')
 m=json.loads(raw);require(not m['historical_regrading'] and not m['current_catalogue_changed'],'Prospective only')
 require(len(m['drafts'])==2 and len(m['examples'])==40 and len({e['text'] for e in m['examples']})==40,'Exact distinct probes')
 for d in m['drafts']:
  require(not d['active'] and all(len(v)==5 for v in d['levels'].values()),'Five unadopted levels')
 for e in m['examples']:require(e['hypothesis_not_gold'] and e['origin']=='fresh_authored_boundary_probe_not_model_output','Honest provenance')
 verify_originals(ROOT)
 return {'material':m,'automatic_activation':False}
def verify_originals(root):
 m=json.loads((HERE/'material.json').read_bytes())
 require(hashlib.sha256((Path(root)/'config/unified_evidence_tasks_v1.json').read_bytes()).hexdigest()==m['source_config_sha256'],'Parent changed')
 return True
