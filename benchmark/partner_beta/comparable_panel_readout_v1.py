"""Read only verified closed study artifacts; never import a writer or read a ledger."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'work/comparable-panel-v1/continuation'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(directory=WORK):
 from companions.comparable_panel_continuation_v2 import report
 from benchmark.partner_beta import comparable_panel_presentation as display
 w=Path(directory)
 if not (w/'VERIFICATION.json').exists():raise ValueError('Verified closed comparison report is not available yet; no completion inferred.')
 v=json.loads((w/'VERIFICATION.json').read_bytes())
 if not all(v.get(k) is True for k in ('closed_replay_equal','report_equal','source_pins_equal','prior_rows_and_audit_prefix_equal')):raise ValueError('Closed verification did not pass')
 for name,key in [('REPORT.json','report_sha256'),('CLOSEOUT.json','closeout_sha256')]:
  if digest(w/name)!=v[key]:raise ValueError('Saved report or closeout hash changed')
 r=json.loads((w/'REPORT.json').read_bytes());c=json.loads((w/'CLOSEOUT.json').read_bytes())
 if r!=report.build(c):raise ValueError('Report reconstruction differs')
 presentation=display.build(r)
 return {'report':r,'presentation':presentation,'closeout_summary':{k:x for k,x in c.items() if k not in ('accepted_answers','records','retained_exposure')},'verification':v,'text':display.render(r,c,presentation),'new_provider_calls':0,'ledger_accessed':False}
