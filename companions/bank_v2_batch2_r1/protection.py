"""Read-only provider decomposition of the exact current aggregate protection."""
from collections import Counter
from pathlib import Path
import sqlite3,json
from .common import ROOT,BASE,WORK,read,file_hash,require,PROVIDERS,PROTECTED,RELEASE,CAP
from companions.bank_v2_m5 import release_registry as registry

def reconcile(root=ROOT):
 root=Path(root);sources={};components=[];shared=0
 def pin(rel):
  p=root/rel;sources[rel]=file_hash(p);return p
 # These four historical units deliberately retain rounded full reservations,
 # including sent margins. Their common rounding buffer has no provider tag.
 for folder in ('batch1-recovery-v1','batch1-backfill-v1','batch1-backfill-reviews-v1','batch1-backfill-tail-v1'):
  d=read(pin(f'work/{folder}/DESIGN.json'));requests=read(pin(f'work/{folder}/REQUESTS.json'));amount=Counter()
  for r in requests:amount[r['provider']]+=r['quote_micro']
  require(sum(amount.values())==d['full_quote_micro'],'Original serialized request reserve reconciliation')
  buffer=d['hold_micro']-sum(amount.values());require(buffer>=0,'Nonnegative historical rounding buffer');shared+=buffer
  components.append({'name':folder,'attributed_micro':dict(amount),'unallocated_rounding_buffer_micro':buffer,'total_micro':d['hold_micro'],'basis':'Historical full unit holds retained, not settled charges'})
 require(sum(c['total_micro'] for c in components)==35990000,'Exact fresh-epoch carry; older separate epochs not re-admitted')
 def legacy(rel,name,deduct=None):
  path=pin(rel);registry._closed(path)
  with registry._ro(path) as db:
   slots=[dict(r) for r in db.execute('select * from slots')];attempts=[dict(r) for r in db.execute('select * from attempts')];held=db.execute('select held from meta').fetchone()[0]
  amounts=Counter()
  for s in slots:amounts[s['provider']]+=s['quote']*(2 if s['kind']=='judge' else 1)
  for a in attempts:
   if a['cost'] is not None:amounts[a['provider']]-=a['quote']-a['cost']
  require(sum(amounts.values())==held,'Closed legacy book hold decomposition')
  for provider,value in (deduct or {}).items():amounts[provider]-=value
  require(all(n>=0 for n in amounts.values()),'No negative carried provider reserve')
  components.append({'name':name,'attributed_micro':dict(amounts),'unallocated_rounding_buffer_micro':0,'total_micro':sum(amounts.values()),'book_held_micro':held,'previous_transfer_or_release_deducted_micro':deduct or {}})
 legacy('work/bank-v2-pilot-m2-r1/run/authority.sqlite','round1_original')
 transfer=read(pin('work/bank-v2-pilot-m3-c2/AUTHORITY_PROPOSAL.json'))['capacity_transfer']['by_provider_micro']
 legacy('work/bank-v2-pilot-m3-c1/run/authority.sqlite','round1_C1_after_transfer',transfer)
 legacy('work/bank-v2-pilot-m3-c2/run/authority.sqlite','round1_C2')
 require(sum(c['total_micro'] for c in components)==194429547,'Exact closed round1 chain')
 # This earlier positional/flat re-measure ceiling remains fully protected.
 b=read(pin('work/bank-v2-pilot-round2-m2-r1/BUDGET.json'));require(b['remeasure']['maximum_hold_micro']==4160544,'Earlier re-measure protection')
 components.append({'name':'round2_contract_remeasure_full_ceiling','attributed_micro':{'minimax':4160544},'unallocated_rounding_buffer_micro':0,'total_micro':4160544})
 oldrelease=read(pin('work/bank-v2-pilot-round3-m2/RELEASE_RECEIPT.json'))
 proposal=read(pin('work/bank-v2-pilot-round3-m1/HOLD_RELEASE_PROPOSAL.json'));removed=Counter()
 for r in proposal['reservations']:removed[r['provider']]+=r['amount_micro']
 require(sum(removed.values())==oldrelease['amount_micro']==39244548,'Already-applied round2 release, counted only once')
 legacy('work/bank-v2-pilot-round2-m2-r1/execution/pilot/authority.sqlite','round2_pilot_after_applied_release',removed)
 require(sum(c['total_micro'] for c in components)==204652653,'Exact round3 predecessor')
 legacy('work/bank-v2-pilot-round3-m2/execution/pilot/authority.sqlite','round3_closed_before_proposed_release')
 require(sum(c['total_micro'] for c in components)==275643124,'Exact pre-measurement aggregate')
 for i in (1,2):
  prefix=f'work/broader-bank-v2/m5-engineering/revision-{i}/execution/remeasure'
  r=read(pin(prefix+'/READOUT.json'));v=read(pin(prefix+'/VERIFICATION.json'));require(r['closed'] and v['hold_conservation'] and r['full_measurement_ceiling_retained_pending_separate_release'],'Full measurement protection retained')
  components.append({'name':f'keyed_measurement_{i}_full_ceiling','attributed_micro':{'minimax':4160544},'unallocated_rounding_buffer_micro':0,'total_micro':4160544})
 require(sum(c['total_micro'] for c in components)==PROTECTED,'Authoritative revision2 aggregate')
 before=Counter()
 for c in components:before.update(c['attributed_micro'])
 route=read(pin('work/broader-bank-v2/m5-proposal/HOLD_RELEASE_PROPOSAL.json'));release=Counter({'minimax':3120408})
 for r in route['reservations']:release[r['provider']]+=r['amount_micro']
 require(sum(release.values())==RELEASE,'Chosen never-sent-only release route')
 after={p:before[p]-release[p] for p in PROVIDERS};require(sum(after.values())+shared==PROTECTED-RELEASE,'Retained exact aggregate with untagged buffer')
 holds=read(pin('work/broader-bank-v2/m5-batch2-freeze-v1/BUDGET.json'))['incremental_provider_hold_minimum_micro']
 minima={p:holds[p]+after[p]+shared for p in PROVIDERS}
 return {'components':components,'source_pins':sources,'protected_before_micro':PROTECTED,'attributable_before_micro':dict(before),'unallocated_historical_rounding_buffer_micro':shared,'proposed_releases_by_provider_micro':dict(release),'proposed_release_total_micro':RELEASE,'attributable_retained_after_micro':after,'aggregate_retained_after_micro':PROTECTED-RELEASE,'incremental_hold_micro':holds,'confirmed_minimum_micro':minima,'aggregate_target_cap_micro':CAP,'account_minima_sum_micro':sum(minima.values()),'shared_buffer_policy':'Historical cent rounding was never assigned by provider. Require the entire unallocated buffer in each account headroom test conservatively, but reserve it ONCE in aggregate. This adds no aggregate hold, release or inferred invoice.','historical_epoch_exclusions':'Earlier separate 994320000 micro and $81.253258 liabilities remain protected in their separate epochs; neither released nor added again to this $300 epoch.','applied':False}

if __name__=='__main__':
 r=reconcile();print(json.dumps({k:v for k,v in r.items() if k not in ('components','source_pins')},indent=2))
