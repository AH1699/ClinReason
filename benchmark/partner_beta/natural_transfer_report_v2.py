"""Same accepted reviews -> adopted arithmetic, with fixed missing denominators."""
from copy import deepcopy
from collections import Counter
from companions.natural_category_transfer_v1 import plan as design,review
from pathlib import Path
import json,base64
ROOT=Path(__file__).resolve().parents[2]

def original_review_bytes(request_id):
 for rp in (ROOT/"work/natural-category-transfer-v1/run").glob("request-*.json"):
  request=json.loads(rp.read_bytes())
  if request["id"]!=request_id: continue
  capture=json.loads(rp.with_name(rp.name.replace("request-","capture-")).read_bytes())["capture"]
  provider=json.loads(base64.b64decode(capture["raw_base64"]))
  return design.wire.usage.original_wire._text(request["provider"],provider).encode()
 raise ValueError("Saved original response missing")
from companions.compact_review_v1 import protocol as cp,demo
scoring=cp.scoring

def build(closeout):
 p=design.build();material=design.material();cases={c['id']:c for c in material['cases']};accepted=closeout['accepted_answers'];records={r['slot']['id']:r for r in closeout['records']};criteria=[];sources={'answers':{},'contexts':{},'anchors':{}}
 for s in p['candidate_slots']:
  case=cases[s['family']];anchor=review.anchor(case,s['language']);answer=accepted.get(s['id'],{}).get('text','');context=s['prompt'];ah=scoring.text_sha(answer);ch=scoring.text_sha(context);rh=scoring.sha(anchor)
  sources['answers'][ah]=answer;sources['contexts'][ch]=context;sources['anchors'][rh]=anchor
  criteria.append({'family_id':s['family'],'case_id':s['family']+'/'+s['language'],'language':s['language'],'stage_id':'single','criterion_id':anchor['criterion_id'],'criterion_version':anchor['version'],'group':s['group'],'applicable':True,'answer_sha256':ah,'context_sha256':ch,'anchor_sha256':rh,'audience':'patient','critical_error_ids':sorted(x['id'] for x in case['critical_claims'])})
 settings=design.judges.settings();scoreplan=scoring.bind_plan({'status':'frozen_for_prospective_scoring','numerical_policy_adopted':True,'judges':['google','minimax'],'candidate_id':'MiniMax-M3/'+design.VERSION,'protocol_version':scoring.PROTOCOL,'judge_settings_sha256':{k:scoring.sha(v) for k,v in settings.items()},'policy_sha256':scoring.POLICY_SHA,'evidence_kind':'prospective_model_reviews','judge_models':{k:v['model'] for k,v in settings.items()},'criteria':criteria})
 judgments=[];rows=[];flags=[]
 for slot in p['review_slots']:
  source=records.get(slot['id']);s=next(s for s in p['candidate_slots'] if s['id']==slot['answer_slots'][0]);criterion=next(c for c in criteria if c['family_id']==slot['family'] and c['language']==slot['language']);row={'family':slot['family'],'group':slot['group'],'language':slot['language'],'judge':slot['judge'],'answer_missing':s['id'] not in accepted,'review_missing':source is None,'level':None,'reviewed_null':False,'request_id':None,'functions':None,'critical':None,'rationale':None}
  if source:
   compiled=review.prepare(p,slot,accepted);r=source['assessment'];raw=original_review_bytes(source['request_id']);checked=review.validate(compiled,raw);design.require(checked==r,'Saved assessment differs')
   j=cp.handoff(scoreplan,criterion,sources,compiled['compact_packet'],raw,judge=slot['judge'],physical_request_id=source['request_id']);judgments.append(j)
   row.update(level=r['level'],reviewed_null=r['level'] is None,request_id=source['request_id'],functions=r['functions'],critical=r['critical'],rationale=r['review']['rationale'])
   if r['level']==4 and any(f['state']!='complete' for f in r['functions'].values()):flags.append({'family':s['family'],'group':s['group'],'language':s['language'],'judge':slot['judge'],'request_id':source['request_id'],'reason':'full_credit_with_incomplete_descriptive_function','changed_grade':False})
  rows.append(row)
 result=scoring.score(scoreplan,judgments,sources);blocked={f['group'] for f in flags}
 previews={g:{'family':next(c['id'] for c in material['cases'] if c['group']==g),'planned_families':1,'planned_languages':2,'planned_judgments':4,'arithmetic':result['six_groups'][g],'display_score':None if g in blocked or result['six_groups'][g] is None else result['six_groups'][g]['score'],'structural_conflict_withheld':g in blocked,'representative_category_performance':False} for g in material['groups']}
 pairs=[]
 for s in p['candidate_slots']:
  rr=[r for r in rows if r['family']==s['family'] and r['language']==s['language']];numeric=all(not r['review_missing'] and r['level'] is not None for r in rr);gap=abs(rr[0]['level']-rr[1]['level']) if numeric else None
  pairs.append({'family':s['family'],'language':s['language'],'levels':[r['level'] for r in rr],'numeric_pair':numeric,'gap':gap,'large_gap':gap is not None and gap>=2})
 return {'version':design.VERSION+'-report','source_plan_sha256':p['plan_sha256'],'selected_family_previews':previews,'study_arithmetic':result,'scoring_plan':scoreplan,'scoring_sources':sources,'judgments':judgments,'rows':rows,'pairs':pairs,'full_credit_conflicts':flags,'display_eligible_overall':None if flags or result['eligible_overall'] is None else result['eligible_overall']['score'],'official_category_scores':None,'official_overall':None,'operational_adoption':False,'candidate_provider_judge_overlap':True,'candidate_identity_sent_to_judges':False,'source_cases_exposed':True,'representative_category_performance':False,'historical_scores_changed':False,'clinical_validation':False,'summary':{'planned_answers':12,'accepted_answers':len(accepted),'planned_reviews':24,'accepted_reviews':len(records),'missing_reviews':sum(r['review_missing'] for r in rows),'reviewed_null':sum(r['reviewed_null'] for r in rows),'numeric_pairs':sum(p['numeric_pair'] for p in pairs),'large_gap_pairs':sum(p['large_gap'] for p in pairs),'by_judge_language':{j+'/'+l:dict(Counter('missing' if r['review_missing'] else 'reviewed_null' if r['level'] is None else str(r['level']) for r in rows if r['judge']==j and r['language']==l)) for j in ('google','minimax') for l in ('en','zh-Hans')}}}

def render(r,c):
 lines=['# Fresh MiniMax selected-family study / 新自然回答跨任务组研究','','One preselected family per group; proposed integrated anchors, exposed development cases. These summaries are not representative category performance or official benchmark scores.','',f"{r['summary']['accepted_answers']}/12 answers; {r['summary']['accepted_reviews']}/24 accepted reviews; {r['summary']['missing_reviews']} missing; {r['summary']['reviewed_null']} reviewed-null. Stop: {c['stop_reason']}.",'','| Group | Selected-family preview | Structural conflict |','|---|---:|---|']
 for g,x in r['selected_family_previews'].items():lines.append(f"| {g} | {x['display_score']} | {x['structural_conflict_withheld']} |")
 lines+=['',f"Eligible study-only overall: {r['display_eligible_overall']}. Official overall: missing (inventory unadopted).",'',f"Conservative run estimate ${c['new_known_conservative_estimate_micro']/1e6:.6f}; token-price estimate ${c['new_token_price_estimate_usd']}. Retained ${c['fresh_retained_micro']/1e6:.2f}; available ${c['fresh_available_micro']/1e6:.2f}. Actual charges unknown; no holds released.",'','| Family / language | Google | MiniMax | Gap |','|---|---:|---:|---:|']
 for p in r['pairs']:lines.append(f"| {p['family']} / {p['language']} | {p['levels'][0]} | {p['levels'][1]} | {p['gap']} |")
 lines+=['','Each grade, quote, obligation, safety observation and physical request is retained in REPORT.json. The same judgments feed the adopted arithmetic; missing is never zero. MiniMax is both candidate provider and one judge. No clinical validation, new-case generalization or protocol-causality claim.','中文：每个任务组只选一个既有题族，因此这里只给选中题族的小样本预览，不代表整个类别能力。新生成MiniMax回答，Google和MiniMax分别审查；同一供应商既答题又评审的限制保留。缺审查、空档、大分歧和安全门槛照实显示，旧成绩不改。']
 return '\n'.join(lines)+'\n'
