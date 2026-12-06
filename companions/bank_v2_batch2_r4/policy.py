"""Prospective Batch 2 amendment: answer coverage and explicit judge-loss pauses."""
from collections import Counter,defaultdict
from . import scoring
from companions.bank_v2_m5 import policy as prior
from .common import require
PROVIDERS=prior.PROVIDERS
UNPROVEN=prior.UNPROVEN
FINAL=prior.FINAL
counters=prior.counters
completed_reviews=prior.completed_reviews
completed_units=prior.completed_units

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

def stop_reasons(records,forecast_micro):
 # Retain the exact original transport, other UNKNOWN and 1.5x forecast rules.
 return [r for r in prior.stop_reasons(records,forecast_micro) if not r.startswith('five_residual_failures_latest_50_completed_slots:')]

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
  result[provider]={'scope':'provider judge across all models/languages in Batch 2; no candidate-dependent unsent slots',
   'completed_slots':len(done),'window_slots':len(window),'residual_failures':sum(r['residual_failure'] for r in window),
   'unscored':sum(r['outcome']!='accepted' or r.get('accepted_level') is None for r in window),
   'last_trigger_order':last_trigger,'owner_acknowledged_order':acknowledged.get(provider,0),
   'pause_required':last_trigger>acknowledged.get(provider,0),'triggers':triggers}
 return result
