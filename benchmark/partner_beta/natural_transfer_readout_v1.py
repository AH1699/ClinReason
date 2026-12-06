"""Read only verified closed study artifacts; never import a writer or read a ledger."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'work/natural-category-transfer-v1'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(directory=WORK):
 from benchmark.partner_beta import natural_transfer_report_v2 as report
 w=Path(directory)
 if not (w/'VERIFICATION.json').exists():raise ValueError('Verified closed transfer report is not available yet; no completion inferred.')
 v=json.loads((w/'VERIFICATION.json').read_bytes())
 if not all(v.get(k) is True for k in ('closed_replay_equal','report_equal','source_pins_equal','prior_rows_and_audit_prefix_equal')):raise ValueError('Closed verification did not pass')
 for name,key in [('REPORT.json','report_sha256'),('CLOSEOUT.json','closeout_sha256')]:
  if digest(w/name)!=v[key]:raise ValueError('Saved report or closeout hash changed')
 r=json.loads((w/'REPORT.json').read_bytes());c=json.loads((w/'CLOSEOUT.json').read_bytes())
 if r!=report.build(c):raise ValueError('Report reconstruction differs')
 return {'report':r,'closeout_summary':{k:x for k,x in c.items() if k not in ('accepted_answers','records','retained_exposure')},'verification':v,'text':report.render(r,c),'new_provider_calls':0,'ledger_accessed':False}
