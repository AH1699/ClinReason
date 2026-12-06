"""Prospective numeric fallback only. No decoder, inference, repair or saved regrade."""
from collections import Counter,defaultdict
from fractions import Fraction
from .common import require
JUDGES=('google','minimax')
MODES=('both','google_only','minimax_only','missing')
FINAL={'accepted','lost'}
THRESHOLDS2=(6,8) # >=3.0 and exactly 4.0 (the upper boundary); no pass/fail claim.

def numeric(row):
 value=row.get('level')
 if row['state']!='accepted' or value is None:return None
 require(type(value) is int and 0<=value<=4,'An accepted score is an integer 0–4, never a string or bool')
 return value

def combine(google,minimax):
 """Finalize only after both judge paths finish; reviewed-null stays unscored."""
 levels={p:numeric(row) for p,row in zip(JUDGES,(google,minimax))}
 if google['state'] not in FINAL or minimax['state'] not in FINAL:
  return {'mode':'pending','score2':None,'score':None,'levels':levels}
 values=[v for v in levels.values() if v is not None]
 mode='both' if len(values)==2 else 'google_only' if levels['google'] is not None else 'minimax_only' if levels['minimax'] is not None else 'missing'
 score2=sum(values) if len(values)==2 else 2*values[0] if values else None
 return {'mode':mode,'score2':score2,'score':None if score2 is None else score2/2,'levels':levels,
  'at_least_3':None if score2 is None else score2>=6,'at_4':None if score2 is None else score2==8,
  'reviewed_null':{p:row['state']=='accepted' and row.get('level') is None for p,row in zip(JUDGES,(google,minimax))}}

def answers(slots,states):
 children=defaultdict(dict)
 for s in slots:
  if s['kind']=='judge':
   require(s['provider'] not in children[s['parent_slot']],'No duplicate judge lane')
   children[s['parent_slot']][s['provider']]=s['id']
 rows=[]
 for s in slots:
  if s['kind']!='candidate':continue
  ids=children[s['id']];require(set(ids)==set(JUDGES),'Both planned judge slots required')
  item=combine(*(states[ids[p]] for p in JUDGES))
  if states[s['id']]['state']=='lost':require(item['mode']=='missing','Candidate loss must mark both dependent reviews lost')
  rows.append({'answer_slot':s['id'],'family':s['family_id'],'model':s['model'],'language':s['language'],
   'category':s['category'],'unit':s['unit'],'judge_slots':ids,
   'candidate_state':states[s['id']]['state'],'candidate_answer_sha256':states[s['id']].get('answer_sha256'),
   'judges':{p:{'state':states[ids[p]]['state'],'reason':states[ids[p]].get('reason'),
       'accepted_review_sha256':states[ids[p]].get('review_sha256') if states[ids[p]]['state']=='accepted' else None} for p in JUDGES},**item})
 return rows

def mean(values):
 if not values:return {'n':0,'mean':None,'exact_mean':None}
 q=sum((Fraction(v) for v in values),Fraction())/len(values)
 return {'n':len(values),'mean':float(q),'exact_mean':str(q)}

def report(slots,states):
 rows=answers(slots,states);groups=defaultdict(list)
 for r in rows:groups[r['model']+'|'+r['language']].append(r)
 lanes={}
 for key,rs in sorted(groups.items()):
  pairs=[r for r in rs if r['mode']=='both'];diffs=[r['levels']['google']-r['levels']['minimax'] for r in pairs]
  scores=[Fraction(r['score2'],2) for r in rs if r['score2'] is not None]
  lanes[key]={'planned':len(rs),'counts_by_mode':{mode:sum(r['mode']==mode for r in rs) for mode in (*MODES,'pending')},
   'answers_either_judge_level_0':sum(any(v == 0 for v in r['levels'].values()) for r in rs),'combined':mean(scores),'distribution_half_levels':{str(Fraction(x,2)):sum(r['score2']==x for r in rs) for x in range(9)},
   'thresholds':{'scored_denominator':len(scores),'at_least_3':sum(r.get('at_least_3') is True for r in rs),'at_4':sum(r.get('at_4') is True for r in rs),'interpretation':'descriptive, not clinical pass/fail'},
   'each_judge':{p:{**mean([r['levels'][p] for r in rs if r['levels'][p] is not None]),
       'reviewed_null':sum(states[r['judge_slots'][p]]['state']=='accepted' and states[r['judge_slots'][p]].get('level') is None for r in rs),
       'terminal_missing':sum(states[r['judge_slots'][p]]['state']=='lost' for r in rs),
       'pending':sum(states[r['judge_slots'][p]]['state'] not in FINAL for r in rs)} for p in JUDGES},
   'complete_pair_agreement':{'n':len(pairs),'exact':sum(d==0 for d in diffs),'absolute_difference_histogram':{str(i):sum(abs(d)==i for d in diffs) for i in range(5)},
       'two_or_more_apart':sum(abs(d)>=2 for d in diffs),'google_minus_minimax':mean(diffs),'mean_absolute_difference':mean([abs(d) for d in diffs])},
   'complete_pair_mean_sensitivity':mean([Fraction(r['score2'],2) for r in pairs])}
 return {'combination_rule':'both numeric: arithmetic mean; one numeric: that score; neither: missing; pending distinct',
  'fallback_disclosed':True,'accepted_reviews_only':True,'no_regrading':True,'answer_inventory':rows,'model_language_lanes':lanes,
  'primary_reporting_unit':'model x language, fixed 36 planned answers; means use numeric n disclosed beside missing/pending counts',
  'historical_comparison':'Do not substitute fallback scores into old benchmark or pilot readouts; compare each-judge series and labelled complete-pair sensitivities only.'}
