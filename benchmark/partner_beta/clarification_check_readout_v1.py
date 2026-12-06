"""Closed authored-control evidence only, without transport or ledger access."""
import json
from pathlib import Path
from benchmark.partner_beta.comparable_panel_readout_v1 import digest

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'work/clarification-check-v1'

def load(directory=WORK):
    from companions.clarification_check_v1 import report
    w=Path(directory)
    if not (w/'VERIFICATION.json').exists():
        raise ValueError('Clarification check is not yet verified closed; no result inferred.')
    v=json.loads((w/'VERIFICATION.json').read_bytes())
    if not all(v.get(k) is True for k in ('closed_replay_equal','report_equal','source_pins_equal','prior_rows_and_audit_prefix_equal')):
        raise ValueError('Closed verification did not pass')
    for name,key in [('REPORT.json','report_sha256'),('CLOSEOUT.json','closeout_sha256')]:
        if digest(w/name)!=v[key]:raise ValueError('Saved artifact hash changed')
    r=json.loads((w/'REPORT.json').read_bytes());c=json.loads((w/'CLOSEOUT.json').read_bytes())
    if r!=report.build(c):raise ValueError('Saved control report reconstruction differs')
    blocker=json.loads((w/'MATERIAL_BLOCKER.json').read_bytes()) if (w/'MATERIAL_BLOCKER.json').exists() else None
    text=report.render(r,c)
    text+='\nThese are authored boundary controls, not category or overall model scores. Budget figures are as of this closed unit; they are not fresh spending authority.\n'
    if blocker:text+='\nBroader launch withheld: the saved material blocker must be resolved prospectively. No exact-agreement requirement.\n'
    return {'report':r,'verification':v,'material_blocker':blocker,'text':text,'category_scores':None,'overall_score':None,'new_provider_calls':0,'ledger_accessed':False}
