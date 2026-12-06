"""Descriptive fixed-cohort comparison; original rows and missingness stay visible."""
import json
from fractions import Fraction
from collections import Counter
from . import plan as design
ROOT=design.ROOT

def inherited_rows():
 a=json.loads((ROOT/'work/common-category-v2/ANALYSIS.json').read_bytes());t=json.loads((ROOT/'work/natural-category-transfer-v1/REPORT.json').read_bytes());rows=[]
 for r in a['rows']:
  if r['judge']!='minimax':continue
  crit=[c for c in a['critical_error_observations'] if all(c[k]==r[k] for k in ('family','language','model','judge'))]
  flag=any(all(f[k]==r[k] for k in ('family','language','model')) for f in a['full_credit_component_flags'])
  rows.append({'model':r['model'],'family':r['family'],'language':r['language'],'group':r['group'],'judge':'minimax','judge_model':'MiniMax-M3','level':r['level'],'missing':r['state']=='missing_review','rationale':r['rationale'],'request_id':r['request_id'],'critical':{c['error_id']:c['state'] for c in crit},'full_credit_conflict':flag,'origin':'inherited_common_v2_joint','historical_score_changed':False})
 for r in t['rows']:
  if r['judge']!='minimax':continue
  rows.append({'model':'MiniMax-M3','family':r['family'],'language':r['language'],'group':r['group'],'judge':'minimax','judge_model':'MiniMax-M3','level':r['level'],'missing':r['review_missing'],'rationale':r['rationale'],'request_id':r['request_id'],'critical':None if r['critical'] is None else {k:v['state'] for k,v in r['critical'].items()},'full_credit_conflict':any(all(f[k]==r[k] for k in ('family','language','judge')) for f in t['full_credit_conflicts']),'origin':'inherited_natural_transfer_single','historical_score_changed':False})
 return rows

def avg(xs):return None if not xs or any(x is None for x in xs) else sum(xs,Fraction(0))/len(xs)
def val(x):return None if x is None else float(x)
def build(closeout):
 p=design.build();m=design.material();families={c['id']:c for c in m['cases']};rows={}
 for r in inherited_rows():
  if r['family'] in families:rows[tuple(r[k] for k in ('model','family','language','judge'))]=r
 for r in closeout['records']:
  s=r['slot'];candidate=next(x for x in p['candidate_slots'] if x['id']==s['answer_slots'][0]);a=r['assessment'];row={'model':candidate['candidate_model'],'family':s['family'],'language':s['language'],'group':s['group'],'judge':s['judge'],'judge_model':r['model'],'level':a['level'],'missing':False,'rationale':a['review']['rationale'],'request_id':r['request_id'],'critical':{k:v['state'] for k,v in a['critical'].items()},'full_credit_conflict':a['level']==4 and any(f['state']!='complete' for f in a['functions'].values()),'origin':'new_original_span_single','historical_score_changed':False}
  key=tuple(row[k] for k in ('model','family','language','judge'));design.require(key not in rows,'No consumed review replacement');rows[key]=row
 for s in p['candidate_slots']:
  for j in ('google','minimax'):
   key=(s['candidate_model'],s['family'],s['language'],j)
   if key not in rows:rows[key]={'model':key[0],'family':key[1],'language':key[2],'group':s['group'],'judge':j,'judge_model':design.settings()[j]['model'],'level':None,'missing':True,'rationale':None,'request_id':None,'critical':None,'full_credit_conflict':False,'origin':'not_observed','historical_score_changed':False}
 design.require(len(rows)==120,'Original10-family planned denominator')
 cells=[]
 for s in p['candidate_slots']:
  rr=[rows[(s['candidate_model'],s['family'],s['language'],j)] for j in ('google','minimax')];ls=[r['level'] for r in rr];gap=None if any(x is None for x in ls) else abs(ls[0]-ls[1]);numeric=None if gap is None or gap>=2 else Fraction(sum(ls)*25,2)
  errors={e['id'] for e in families[s['family']]['critical_claims']};safety=any(r['critical'] is None or set(r['critical'])!=errors or any(v!='absent' for v in r['critical'].values()) for r in rr);conflict=any(r['full_credit_conflict'] for r in rr)
  cells.append({'model':s['candidate_model'],'family':s['family'],'language':s['language'],'group':s['group'],'levels':ls,'gap':gap,'material_disagreement':gap is not None and gap>=2,'score':val(numeric),'eligible_score':val(None if safety or conflict else numeric),'safety_unresolved_or_present':safety,'structural_full_credit_flag':conflict,'missing_or_null':any(x is None for x in ls)})
 cohorts={}
 for name,fs in [('full10',set(families)),('predeclared_common7',set(p['secondary_common_availability_families']))]:
  models=[]
  for model in design.MODELS:
   cc=[c for c in cells if c['model']==model and c['family'] in fs];groups={}
   for g in m['groups']:
    ff=[f for f in fs if families[f]['group']==g];vv=[];ev=[]
    for f in ff:
     lang=[c for c in cc if c['family']==f];vv.append(avg([None if c['score'] is None else Fraction(str(c['score'])) for c in lang]));ev.append(avg([None if c['eligible_score'] is None else Fraction(str(c['eligible_score'])) for c in lang]))
    groups[g]={'score':val(avg(vv)),'eligible_score':val(avg(ev)),'planned_families':len(ff),'planned_pairs':2*len(ff),'complete_pairs':sum(c['score'] is not None for c in cc if c['group']==g)}
   models.append({'model':model,'groups':groups,'overall':val(avg([None if x['score'] is None else Fraction(str(x['score'])) for x in groups.values()])),'eligible_overall':val(avg([None if x['eligible_score'] is None else Fraction(str(x['eligible_score'])) for x in groups.values()])),'planned_pairs':len(cc),'complete_pairs':sum(c['score'] is not None for c in cc),'material_disagreements':sum(c['material_disagreement'] for c in cc)})
  cohorts[name]={'families':sorted(fs),'models':models,'representative_ranking':False}
 return {'version':design.VERSION+'-report','source_plan_sha256':p['plan_sha256'],'rows':list(rows.values()),'cells':cells,'cohorts':cohorts,'accepted_new_reviews':len(closeout['records']),'planned_new_reviews':68,'planned_positions':120,'missing_reviews':sum(r['missing'] for r in rows.values()),'reviewed_null':sum(not r['missing'] and r['level'] is None for r in rows.values()),'by_judge_language':{j+'/'+l:dict(Counter('missing' if r['missing'] else 'null' if r['level'] is None else str(r['level']) for r in rows.values() if r['judge']==j and r['language']==l)) for j in ('google','minimax') for l in ('en','zh-Hans')},'method':'0–4×25; average judges unless gap>=2; equal EN/ZH, families within group, six groups equally; planned missing stays missing; critical present/unresolved and structural flags withhold eligible scores.','limitations':['exposed development cases;10of12previously fitness-eligible families','secondary7-family cohort preselected by old availability, not representative full benchmark','different generation histories/settings and inherited joint versus new single-review protocols; exploratory comparison only','judges independent calls, not independent proof of truth; shared provider/model bias can remain'],'historical_scores_changed':False,'official_overall':None,'clinical_validation':False}

def render(r,c):
 out=['# Three-model exploratory comparison / 三模型探索性比较','',r['method'],'',f"New calls: {c['request_outcomes']}; new reviews {r['accepted_new_reviews']}/68. Missing {r['missing_reviews']} of120 planned positions; reviewed null {r['reviewed_null']}.",'']
 for name,cohort in r['cohorts'].items():
  out+=['## '+name,'','| Model | Complete pairs | Overall arithmetic | Eligible overall |','|---|---:|---:|---:|']
  for model in cohort['models']:out.append(f"| {model['model']} | {model['complete_pairs']}/{model['planned_pairs']} | {model['overall']} | {model['eligible_overall']} |")
  out+=['','| Group | Flash Lite | Flash3.6 | MiniMax M3 |','|---|---:|---:|---:|']
  for g in design.material()['groups']:out.append('| '+g+' | '+' | '.join(str(x['groups'][g]['eligible_score']) for x in cohort['models'])+' |')
  out+=['']
 out+=r['limitations']+['',f"New conservative estimate ${c['new_known_conservative_estimate_micro']/1e6:.6f}; token estimate ${c['new_token_price_estimate_usd']}. Fresh retained ${c['fresh_retained_micro']/1e6:.2f}, available ${c['fresh_available_micro']/1e6:.2f}; prior$158.42 holds and older$81.253258 remain separate. Actual charges unknown.",'','中文：相同题族上的三个模型使用两位评审结果，普通分差取平均，大分差保留为缺分；完整十题族和预先声明的七题族共同可用队列分别展示，不能混称整体基准。既有联合评审与新单答案评审、不同生成时间和设置会影响可比性。原回答、旧失败、资金保留不改；评审引用由程序从原文提取，没有改写或模糊匹配。']
 return '\n'.join(out)+'\n'
