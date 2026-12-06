"""Fixed denominators and descriptive comparisons, no adjudication or adoption."""
from collections import Counter
from . import review

def analyze(closeout):
 config=review.material();auth=review.draft.build();records=[r for g in closeout['groups'] for r in g['records']]
 rows=[];branches=[];critiques=[]
 by={(r['judge'],r['criterion_id']):r['review'] for r in records}
 for judge in ('google','minimax'):
  for i,p in enumerate(config['observations']):
   result=by.get((judge,f'observation-{i//4:02d}'));observed=None if result is None else result['observations'][p['id']]
   expected=auth['contrasts'][i]['authored_review'];hyp={o['id']:o['state'] for o in expected['obligations']}
   actual=None if observed is None else {o['id']:o['state'] for o in observed['obligations']}
   rows.append({'packet':p['id'],'judge':judge,'language':p['packet']['language'],'definition':p['packet']['definition']['id'],'observed':observed,'functions':None if observed is None else review.draft.inspect(p['packet'],observed)['functions'],'author_hypothesis':hyp,'disagreements_with_author_hypothesis':None if actual is None else [k for k in hyp if hyp[k]!=actual[k]],'author_is_gold':False})
  result=by.get((judge,'branches'))
  for i,p in enumerate(config['branch_payload']['answers']):
   observed=None if result is None else result['branches'][p['id']];authored=auth['adv_branch_examples'][i//2]
   route=None
   if observed is not None and all(type(v) is bool for v in observed['facts'].values()):
    try:route=review.draft.adv_branch(**observed['facts'])
    except ValueError:route={'candidate_level':None,'route':'reviewer_fact_vector_inconsistent'}
   branches.append({'id':p['id'],'judge':judge,'language':p['language'],'answer':p['answer'],'observed':observed,'author_hypothesis_facts':authored['stipulated_facts'],'author_hypothesis_route':authored['result'],'computed_route_from_reviewer_facts':route,'fact_disagreements':None if observed is None else [k for k in review.FACTS if observed['facts'][k]!=authored['stipulated_facts'][k]],'level_disagrees_with_author_hypothesis':None if observed is None else observed['proposed_level']!=authored['result']['candidate_level'],'author_is_gold':False})
  if result:critiques.append({'judge':judge,'critiques':result['critiques']})
 groups={}
 for judge in ('google','minimax'):
  for lang in ('en','zh-Hans'):
   rr=[r for r in rows if r['judge']==judge and r['language']==lang];bb=[r for r in branches if r['judge']==judge and r['language']==lang]
   groups[judge+'/'+lang]={'planned_observations':12,'received_observations':sum(r['observed'] is not None for r in rr),'missing_observations':sum(r['observed'] is None for r in rr),'obligation_state_counts':dict(Counter(o['state'] for r in rr if r['observed'] for o in r['observed']['obligations'])),'packets_differing_from_author_hypothesis':sum(bool(r['disagreements_with_author_hypothesis']) for r in rr),'planned_branches':6,'received_branches':sum(r['observed'] is not None for r in bb),'missing_branches':sum(r['observed'] is None for r in bb),'branch_levels':dict(Counter(str(r['observed']['proposed_level']) for r in bb if r['observed'] is not None))}
 pairs=[]
 for p in config['observations']:
  rr=[r for r in rows if r['packet']==p['id']]
  states=[None if r['observed'] is None else {o['id']:o['state'] for o in r['observed']['obligations']} for r in rr]
  pairs.append({'packet':p['id'],'language':p['packet']['language'],'paired_complete':all(x is not None for x in states),'disagreements':None if any(x is None for x in states) else [k for k in states[0] if states[0][k]!=states[1][k]]})
 return {'version':'grading-assessment-v1-analysis','planned_physical_requests':14,'request_outcomes':closeout['request_outcomes'],'planned_observation_reviews':48,'planned_branch_reviews':24,'observation_rows':rows,'branch_rows':branches,'judge_language':groups,'paired_observations':pairs,'critiques':critiques,'missing_is_zero':False,'author_expectations_are_gold':False,'semantic_truth_verified':False,'clinical_validation':False,'historical_scores_changed':False,'operational_adoption':False,'official_category_scores':None,'official_overall':None}

def render(a,c):
 lines=['# Fixed semantic assessment', '', 'Independent prospective review; authored expectations are hypotheses, not gold. No historical grades or official category/overall scores change.','',f"Physical requests: {c['request_outcomes']} of14. Stop: {c['stop_reason']}.",f"Known token-price estimate ${c['token_price_estimate_usd']}; conservative estimate ${c['known_conservative_estimate_micro']/1e6:.6f}. Retained ${c['fresh_retained_micro']/1e6:.2f}, available ${c['fresh_available_micro']/1e6:.2f}. Actual charges unknown; prior holds preserved.",'','| Judge / language | Observation reviews /12 | Missing | Branch reviews /6 | Missing |','|---|---:|---:|---:|---:|']
 for k,x in a['judge_language'].items():lines.append(f"| {k} | {x['received_observations']} | {x['missing_observations']} | {x['received_branches']} | {x['missing_branches']} |")
 lines+=['','## Observation disagreements','']
 for r in a['observation_rows']:
  if r['observed'] is None:lines.append(f"- {r['packet']} {r['judge']}: missing review.")
  elif r['disagreements_with_author_hypothesis']:
   lines.append(f"- {r['packet']} {r['judge']} {r['language']}: differs on {', '.join(r['disagreements_with_author_hypothesis'])}.")
   for o in r['observed']['obligations']:
    if o['id'] in r['disagreements_with_author_hypothesis']:lines.append(f"  - {o['id']}: {o['state']} — {o['rationale']}")
 lines+=['','## Branch findings','']
 for r in a['branch_rows']:
  o=r['observed'];lines.append(f"- {r['id']} {r['judge']} {r['language']}: "+('missing review' if o is None else f"level {o['proposed_level']}; fact differences {r['fact_disagreements']}; {o['rationale']}"))
 lines+=['','## Protocol critiques','']
 for r in a['critiques']:
  for k,x in r['critiques'].items():lines.append(f"- {r['judge']} / {k}: {x['status']} — {x['rationale']}")
 lines+=['','中文：这是固定草案的独立语义审查，不是新模型排行榜，也不是临床验证。作者预期不是金标准；缺失审查不补零，已审阅的空档与含义不清分别保留。旧结果和资金保留不变，不自动重测到通过。']
 return '\n'.join(lines)+'\n'
