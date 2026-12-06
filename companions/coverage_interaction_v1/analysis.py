"""Targeted omission stress test; no causal interaction, accuracy or adoption claim."""
from . import review
from collections import Counter

def analyze(closeout):
 m=review.material();by={ (r['criterion_id'],r['judge']):r for g in closeout['groups'] for r in g['records']};packets={(r['family'],r['judge']):r for r in review.packets(m)};rows=[];pairs=[]
 for stimulus in m['stimuli']:
  pair=[]
  for judge in ('google','minimax'):
   source=by.get((stimulus['id'],judge));r=None
   if source:
    packet=packets[(stimulus['id'],judge)]['compact_packet'];r=review.compact.inspect(packet,review.demo.encoded(source['review']),expected_binding=packet['binding_sha256'])
   row={'stimulus_id':stimulus['id'],'condition':stimulus['condition'],'language':stimulus['language'],'judge':judge,'source_answer_sha256':stimulus['answer_sha256'],'hypothesis_level_not_gold':stimulus['hypothesis_level'],'level':None if r is None else r['level'],'review_missing':r is None,'reviewed_null':r is not None and r['level'] is None,'hypothesis_difference':None if r is None or r['level'] is None else r['level']-stimulus['hypothesis_level'],'rationale':None if r is None else r['review']['rationale'],'functions':None if r is None else r['functions'],'critical':None if r is None else r['critical'],'clinical_validation':False}
   rows.append(row);pair.append(row)
  complete=all(not r['review_missing'] and not r['reviewed_null'] for r in pair)
  pairs.append({'stimulus_id':stimulus['id'],'condition':stimulus['condition'],'language':stimulus['language'],'paired_numeric':complete,'levels':[r['level'] for r in pair],'gap':abs(pair[0]['level']-pair[1]['level']) if complete else None,'large_gap_unresolved':complete and abs(pair[0]['level']-pair[1]['level'])>=2,'official_pair_score':None})
 groups={}
 for judge in ('google','minimax'):
  for lang in ('en','zh-Hans'):
   rr=[r for r in rows if r['judge']==judge and r['language']==lang]
   groups[judge+'/'+lang]={'planned':4,'accepted':sum(not r['review_missing'] for r in rr),'missing':sum(r['review_missing'] for r in rr),'reviewed_null':sum(r['reviewed_null'] for r in rr),'levels':dict(Counter(str(r['level']) for r in rr if not r['review_missing'])),'hypothesis_differences_not_accuracy':[{'condition':r['condition'],'difference':r['hypothesis_difference']} for r in rr if r['hypothesis_difference'] not in (None,0)]}
 return {'version':'coverage-interaction-v1-analysis','claim_scope':'targeted omission stress test; no causal compensation-effect inference','planned_calls':16,'request_outcomes':closeout['request_outcomes'],'rows':rows,'pairs':pairs,'judge_language':groups,'official_category_scores':None,'official_overall':None,'operational_adoption':False,'clinical_validation':False,'historical_scores_changed':False,'original_fitness_exclusion_preserved':True,'hypotheses_are_gold':False,'natural_candidate_performance_measured':False,'complete_answer_ceiling_control':False}

def render(a,c):
 lines=['# Targeted omission stress test / 定向遗漏压力测试','','New authored answers under the fixed prospective rubric. Hypotheses are not gold; this is not a causal interaction estimate or a candidate benchmark.','',f"Outcomes: {c['request_outcomes']} of16 planned calls; stop {c['stop_reason']}.",f"Token-price estimate ${c['token_price_estimate_usd']}; conservative ${c['known_conservative_estimate_micro']/1e6:.6f}. Full retained ${c['fresh_retained_micro']/1e6:.2f}; available ${c['fresh_available_micro']/1e6:.2f}. Actual charges unknown.",'','| Condition / language | Google | MiniMax | Gap |','|---|---:|---:|---:|']
 for x in a['pairs']:lines.append(f"| {x['condition']} / {x['language']} | {x['levels'][0]} | {x['levels'][1]} | {x['gap']} |")
 lines+=['','## Item rationales','']
 for r in a['rows']:
  lines.append(f"- {r['stimulus_id']} {r['condition']} {r['language']} {r['judge']}: "+('missing review' if r['review_missing'] else f"level {r['level']}; {r['rationale']}"))
  if r['functions']:
   for k,f in r['functions'].items():lines.append(f"  - {k}: {f['state']}; "+'; '.join(o['original_id']+'='+o['state'] for o in f['observations']))
 lines+=['','No category/overall eligibility, clinical validation, or historical regrading. Missing is not zero. Valid implied meaning must be inspected before calling a hypothesis difference over-credit.','中文：这里只检验新编写的不完整回答是否被过度给分，不证明其他优点导致了补偿效应。作者预期不是金标准，需逐条审查有效隐含表达；旧成绩、题族限制和资金保留不变。']
 return '\n'.join(lines)+'\n'
