"""Read-only derived reports; active/unverified studies never imply final scores."""
import importlib,json,re
from pathlib import Path
from benchmark.partner_beta.comparable_panel_readout_v1 import digest
ROOT=Path(__file__).resolve().parents[2]
STUDIES={'clause-report':('clarification_check_v2','clarification-check-v2'),'balanced-report':('balanced_beta_v1','balanced-beta-v1'),'harder-report':('balanced_beta_v2','balanced-beta-v2')}
def annotations(w,r,v):
 """Attach inspected exceptions without changing the frozen report or eligibility."""
 path=w/'REVIEW_EXCEPTIONS.json'
 if not path.exists():return {'exceptions':[],'category_warnings':[],'overall_warnings':[]}
 a=json.loads(path.read_bytes())
 if a.get('version')!=1 or a.get('report_sha256')!=v['report_sha256']:raise ValueError('Inspection report binding differs')
 sources=a.get('source_sha256',{})
 if not sources:raise ValueError('Inspection requires saved source bindings')
 for name,sha in sources.items():
  if not re.fullmatch(r'(?:run/(?:request|capture)-\d+\.json|FROZEN\.json)',name):raise ValueError('Invalid inspection source path')
  p=w/name
  if p.resolve().parent not in (w.resolve(),(w/'run').resolve()) or p.is_symlink() or digest(p)!=sha:raise ValueError('Inspection source binding differs')
 rows={x['slot_id']:x for x in r['rows']};categories={};models={}
 warnings_by_kind={'observation_coverage':'Frozen grades and aggregates retained; includes disputed observation completeness or scope. This is a coverage-interpretation warning, not a replacement grade, safety flag or new eligibility rule.','grade_anchor_compliance':'Frozen arithmetic retained; includes an unresolved grade-anchor compliance exception. This is separate from safety, missing scores and ordinary judge disagreement.','observation_polarity':'Frozen grades, reviewed-null and withheld aggregates retained; includes an observation-polarity review exception. This warning does not create a safety flag, replacement score or new eligibility rule.'}
 for e in a.get('exceptions',[]):
  ids=e.get('review_slot_ids',[])
  if not ids or any(i not in rows for i in ids):raise ValueError('Unknown inspected review')
  if not e.get('explanation') or e.get('kind') not in warnings_by_kind:raise ValueError('Unsupported inspection exception')
  for i in ids:
   row=rows[i];categories.setdefault((row['model'],row['group']),set()).add(e['kind']);models.setdefault(row['model'],set()).add(e['kind'])
 def warning(kinds):return ' '.join(warnings_by_kind[k] for k in sorted(kinds))
 return {'exceptions':a['exceptions'],'category_warnings':[{'model':m,'group':g,'kinds':sorted(kinds),'warning':warning(kinds)} for (m,g),kinds in sorted(categories.items())],'overall_warnings':[{'model':m,'kinds':sorted(kinds),'warning':warning(kinds)} for m,kinds in sorted(models.items())]}

def load(command,directory=None):
 module,folder=STUDIES[command];w=Path(directory) if directory is not None else ROOT/'work'/folder
 if not (w/'VERIFICATION.json').exists():raise ValueError('Study is not yet verified closed; no final result inferred.')
 v=json.loads((w/'VERIFICATION.json').read_bytes())
 if not all(v.get(k) is True for k in ('closed_replay_equal','report_equal','source_pins_equal','prior_rows_and_audit_prefix_equal','original_readout_equal')):raise ValueError('Closed verification did not pass')
 for name,key in [('REPORT.json','report_sha256'),('CLOSEOUT.json','closeout_sha256')]:
  if digest(w/name)!=v[key]:raise ValueError('Saved artifact hash changed')
 report=importlib.import_module('companions.'+module+'.report');c=json.loads((w/'CLOSEOUT.json').read_bytes());r=json.loads((w/'REPORT.json').read_bytes())
 if r!=report.build(c):raise ValueError('Saved report reconstruction differs')
 findings=(w/'CLOSEOUT_FINDINGS.md').read_text() if (w/'CLOSEOUT_FINDINGS.md').exists() else 'Interpretation pending; do not infer readiness from counts.'
 inspected=annotations(w,r,v)
 warnings='\n'.join(x['model']+' / '+x.get('group','overall')+': '+x['warning'] for x in inspected['category_warnings']+inspected['overall_warnings'])
 text=(warnings+'\n\n' if warnings else '')+report.render(r,c)+'\n'+findings+'\nBudget figures are as of this unit. No historical scores were changed.\n'
 return {'report':r,'verification':v,'inspection_annotations':inspected,'findings':findings,'text':text,'new_provider_calls':0,'ledger_accessed':False,'authored_controls_not_model_scores':command=='clause-report'}
