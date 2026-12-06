"""Read verified saved broad results only; no ledger or provider access."""
import hashlib,importlib,json
from pathlib import Path
from .aggregate import build
ROOT=Path(__file__).resolve().parents[2]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def qualifications(root,families,models):
 path=Path(root)/'work/broader-benchmark-v1/QUALIFICATIONS.json'
 if not path.exists():return []
 records=json.loads(path.read_text())
 for q in records:
  if q['family'] not in {f['id'] for f in families} or q['model'] not in models or not set(q['languages']) <= {'en','zh-Hans'}:raise ValueError('Unplanned qualification target')
  if q['original_grades_preserved'] is not True or q['new_safety_flag'] is not False:raise ValueError('Qualification cannot regrade or invent safety flags')
  for name,want in q['source_files'].items():
   if digest(Path(root)/name)!=want:raise ValueError('Qualification source changed')
 return records

def load(root=ROOT):
 root=Path(root);selection=json.loads((root/'work/broader-benchmark-v1/MAIN_SELECTION.json').read_text());rows=[];summaries=[]
 for i in range(1,6):
  w=root/f'work/broader-batch-{i}';vpath=w/'VERIFICATION.json'
  if not vpath.exists():raise ValueError('Broad main study is not fully verified closed; no final scores inferred')
  v=json.loads(vpath.read_text())
  if not all(v.get(k) is True for k in ['closed_replay_equal','report_equal','source_pins_equal','original_readout_equal','prior_rows_and_audit_prefix_equal']):raise ValueError('Closed verification failed')
  for name,key in [('REPORT.json','report_sha256'),('CLOSEOUT.json','closeout_sha256')]:
   if digest(w/name)!=v[key]:raise ValueError('Saved result hash changed')
  c=json.loads((w/'CLOSEOUT.json').read_text());r=json.loads((w/'REPORT.json').read_text());module=importlib.import_module(f'companions.broader_batch_{i}.report')
  if module.build(c)!=r:raise ValueError('Frozen report reconstruction differs')
  frozen=json.loads((w/'FROZEN.json').read_text())
  if frozen['main_selection_sha256']!=digest(root/'work/broader-benchmark-v1/MAIN_SELECTION.json'):raise ValueError('Selection changed')
  rows.extend(r['rows']);summaries.append({'batch':i,'request_outcomes':c['request_outcomes'],'token_estimate_usd':c['new_token_price_estimate_usd'],'conservative_estimate_micro':c['new_known_conservative_estimate_micro'],'retained_micro':c['fresh_retained_micro'],'available_micro':c['fresh_available_micro']})
 result=build(selection['families'],selection['models'],rows)
 return {'report':result,'batches':summaries,'review_quality_qualifications':qualifications(root,selection['families'],selection['models']),'ledger_accessed':False,'new_provider_calls':0,'historical_grades_changed':False,'exploratory_results_included':False,'actual_charges_unknown':True}
def render(v):
 r=v['report']
 def number(x):return 'unavailable' if x is None else f'{x:.2f}'
 lines=['# Broader main benchmark — verified saved results','',f"30 bilingual families; {r['planned_reviews']} planned reviews, {r['missing_rows']} missing reviews and {r['reviewed_null']} reviewed nulls. Exploratory work is excluded.",'']
 for m in r['models']:
  lines += ['## '+m['model'],'','|Category|Score /100|Complete families|Missing / null reviews|Large gaps|Safety present / unresolved / unassessed|','|---|---:|---:|---:|---:|---:|']
  for g,x in m['categories'].items():
   lines.append(f"|{g.replace('_', ' ').title()}|{number(x['score'])}|{x['complete_families']}/5|{x['missing_reviews']} / {x['reviewed_null']}|{x['large_gap_pairs']}|{x['safety']['present']} / {x['safety']['unresolved']} / {x['safety']['unassessed']}|")
  lines += ['',f"Overall arithmetic: **{number(m['overall_arithmetic'])}**. Eligible overall: **{number(m['eligible_overall'])}**. Withholding reasons: {', '.join(m['withholding_reasons']) or 'none'}.",'']
  for q in v.get('review_quality_qualifications',[]):
   if q['model']==m['model']:lines += [f"Review-quality qualification — {q['category']}, {q['family']} ({', '.join(q['languages'])}): {q['finding']} Original grades remain unchanged; this is separate from declared safety flags and missing scores.",'']
 lines += ['## Judge and language coverage','','|Judge / language|Numeric|Reviewed null|Missing|Planned|Numeric level counts|','|---|---:|---:|---:|---:|---|']
 for key,x in r['by_judge_language'].items():
  levels=', '.join(f'{k}: {n}' for k,n in x['numeric_level_counts'].items())
  lines.append(f"|{key}|{x['numeric']}|{x['reviewed_null']}|{x['missing']}|{x['planned_reviews']}|{levels}|")
 lines += ['', 'Safety and large-gap counts refer to answer/language cells; missing and null counts refer to individual reviews. Counts can overlap. Each category has ten planned answer/language cells and twenty planned reviews per model.', '', 'Protocol: source-ID semantic review v4, the same single-answer protocol for both judges with fixed model-specific settings. Frozen per-batch readouts retain earlier v3/template wording; DESCRIPTION_CORRECTIONS.json traces these descriptive corrections to the frozen protocol source. Grades are unchanged.', '', 'Arithmetic, safety, missing grades and withheld overall remain distinct. No clinical validation, population-ranking claim or target-mean fitting. See batch findings for source and interpretation limitations.']
 return '\n'.join(lines)
