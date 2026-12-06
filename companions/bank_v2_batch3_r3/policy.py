"""Prospective Batch 3 amendment: answer coverage and explicit judge-loss pauses."""
from collections import Counter,defaultdict
from . import scoring
from companions.bank_v2_m5 import policy as prior
from .common import require, NAMED_EXCEPTIONS, LING, CURRENT_PART, SAFETY_ATTEMPT
from .rate_limits import OUTCOMES
PROVIDERS=prior.PROVIDERS
UNPROVEN=prior.UNPROVEN | OUTCOMES
FINAL=prior.FINAL

def coverage(slots,states,accepted_losses=None):
 accepted_losses=accepted_losses or {};groups=defaultdict(list)
 for row in scoring.answers(slots,states):groups[row['model']+'|'+row['language']].append(row)
 result={}
 for key,rows in groups.items():
  lost=sum(r['mode']=='missing' for r in rows);planned=len(rows)
  result[key]={'planned':planned,'lost':lost,'pending':sum(r['mode']=='pending' for r in rows),
   'scored':sum(r['score2'] is not None for r in rows),'counts_by_mode':dict(Counter(r['mode'] for r in rows)),
   'above_threshold':lost*10>planned,'owner_accepted_losses':accepted_losses.get(key,0),
   'pause_required':lost*10>planned and lost>accepted_losses.get(key,0)}
 return result


def judge_pauses(records,acknowledged=None):
 """Latch every crossing, even if draining later clears the window; no reset.

E7 is now a pause. A parallel all-cause guard also catches empty/null/block
streams that would otherwise silently turn the batch into one-judge work.
Acknowledgement is an owner-bound completed-order watermark, not a counter reset.
"""
 acknowledged=acknowledged or {};result={}
 for provider in ('google','minimax'):
  done=completed_reviews(records,provider);last_trigger=0;triggers=[]
  for end in range(1,len(done)+1):
   window=done[max(0,end-50):end]
   residual=sum(r['residual_failure'] for r in window)
   unavailable=sum(r['outcome']!='accepted' or r.get('accepted_level') is None for r in window)
   if residual>=7 or unavailable>=7:
    # A successful drain does not create a fresh loss incident after owner review.
    row=done[end-1]
    if row['residual_failure'] or row['outcome']!='accepted' or row.get('accepted_level') is None:
     at=row['completed_order'];last_trigger=at
     triggers.append({'completed_order':at,'residual_in_latest50':residual,'unscored_in_latest50':unavailable})
  window=done[-50:]
  result[provider]={'scope':'provider judge across all models/languages in Batch 3; no candidate-dependent unsent slots',
   'completed_slots':len(done),'window_slots':len(window),'residual_failures':sum(r['residual_failure'] for r in window),
   'unscored':sum(r['outcome']!='accepted' or r.get('accepted_level') is None for r in window),
   'last_trigger_order':last_trigger,'owner_acknowledged_order':acknowledged.get(provider,0),
   'pause_required':last_trigger>acknowledged.get(provider,0),'triggers':triggers}
 return result


def route_counters(records):
 from .rate_limits import route
 keys={'google','minimax',LING,'anthropic/claude-opus-5.5','deepseek/deepseek-v4-pro-0813','z-ai/glm-5.3-flash'}
 result={}
 for key in sorted(keys):
  rows=[r for r in records if r.get('route',r['provider'])==key and r['outcome'] in OUTCOMES]
  active=[r for r in rows if key in ('google','minimax') or r.get('collection_part',1)>=2]
  result[key]={'transient_replies':len(active),'audit_transient_replies':len(rows),'prior_transient_replies':len(rows)-len(active),'limit':10,'cooldown_seconds':300,'soft_answer_stop':key==LING}
 return result


def counters(records, previous=None):
 result=prior.counters(records,previous)
 for provider,row in result.items():
  for outcome in ('rate_limited','provider_unavailable'):
   row[outcome+'_replies']=sum(r['provider']==provider and r['outcome']==outcome for r in records)
  row['transient_replies']=row['rate_limited_replies']+row['provider_unavailable_replies']
  row['transient_reply_scope']='Per model route on OpenRouter; Google/MiniMax unchanged. Stop-1 Ling 10 retained as audit only.'
 return result


def completed_reviews(records,provider):
 # A rate-limited first/E8 attempt is not a completed review. Only its one
 # recovery result (or terminal abandonment at close) can complete that slot.
 completed=[];seen={}
 for r in records:
  if r['kind']!='judge' or r['provider']!=provider:continue
  old=seen.get(r['slot_id']);recovery=r.get('recovery',False)
  if recovery:
   require(old is not None and (old['outcome'] in OUTCOMES or NAMED_EXCEPTIONS.get(r['slot_id'])==old['id']) and not old.get('recovery'), 'Recovery must follow one qualifying judge request or exact named historical exception')
  elif r['replacement']:
   require(old is not None and old['outcome']=='format_reject' and not old['replacement'] and not old.get('recovery'),'Original single E8 rule')
  else:require(old is None,'Repeated first attempt')
  seen[r['slot_id']]=r
  if r['outcome']=='unknown':continue
  if r['outcome'] in OUTCOMES and not recovery and not r.get('recovery_abandoned'):continue
  if r['outcome']=='format_reject' and not r['replacement'] and not recovery:continue
  completed.append({**r,'residual_failure':r['outcome']=='format_reject' and (r['replacement'] or recovery)})
 return completed


def phase_slots(slots, phase='main'):
 return [s for s in slots if (s['model']==LING)==(phase=='ling')]


def completed_units(slots,states,phase='main'):
 from .rate_limits import WAITING,DEPENDENT
 by_unit=defaultdict(list)
 for s in phase_slots(slots,phase):by_unit[s['unit']].append(s['id'])
 return sorted(u for u,ids in by_unit.items() if all(states[i]['state'] in FINAL|{WAITING,DEPENDENT} for i in ids))


def stop_reasons(records,forecast_micro):
 reasons=[]
 if any(r['outcome']=='unknown' and r.get('collection_part')==CURRENT_PART for r in records):reasons.append('UNKNOWN_delivery_or_accounting')
 cs=counters(records)
 for provider in PROVIDERS:
  if cs[provider]['batch_transport_unknowns']>=3:reasons.append('three_new_transport_unknowns:'+provider)
  stream=[r for r in records if r['provider']==provider and not r.get('offline_closeout_instruction_sha256')]
  if any(all(r['transport_error'] for r in stream[i:i+3]) for i in range(max(0,len(stream)-2))):reasons.append('three_consecutive_transport_errors:'+provider)
 for route,row in route_counters(records).items():
  if route!=LING and row['transient_replies']>=10:reasons.append('ten_transient_replies:'+route)
 if sum(r['cost_micro'] or 0 for r in records)*2>forecast_micro*3:reasons.append('estimated_spend_above_1_5_forecast')
 return reasons


def content_block_pauses(records,slots,acknowledged=None):
 from .rate_limits import route
 specs={s['id']:s for s in slots};acknowledged=acknowledged or {};result={}
 for a in sorted(records,key=lambda x:x['completed_order']):
  if a['outcome']!='provider_content_block' and a['id']!=SAFETY_ATTEMPT:continue
  spec=specs[a['slot_id']];key=route(spec)
  row=result.setdefault(key,{'families':[],'attempt_ids':[],'historical_reporting_exception_ids':[], 'last_trigger_order':0,'owner_acknowledged_order':acknowledged.get(key,0),'threshold_distinct_families':3})
  row['families']=sorted(set(row['families'])|{spec['family_id']});row['attempt_ids'].append(a['id'])
  if a['id']==SAFETY_ATTEMPT:row['historical_reporting_exception_ids'].append(a['id'])
  if len(row['families'])>=3:row['last_trigger_order']=a['completed_order']
 for row in result.values():
  row['distinct_family_count']=len(row['families']);row['pause_required']=row['last_trigger_order']>row['owner_acknowledged_order']
 return result
