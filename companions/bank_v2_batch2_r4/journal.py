"""Revision-1 journal behavior: approved seven-in-fifty judge pauses.

No native sender, credential access, paid CLI, go, seal or allowance mutation.
Future paid integration must bind this policy to the separately approved freeze.
"""
import base64,hashlib,time
from copy import deepcopy
from .common import require,digest,canonical
from . import policy,scoring
from companions.bank_v2_m5_r2.runtime import OfflineRuntime as FrozenAtomicRuntime
from companions.output_reliability_v1 import protocol as flat
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from companions.cache_usage_v1.accounting import account
from companions.bank_v2_m5_r2.runtime import valid_hash


def free_preflight(checks,price,go,now,consume):
 """Order contract for future launcher; every free callback before consumption."""
 require(go.get('owner_go') is True and go.get('reviewed_seal') and go.get('phase')=='batch2_flat_fallback','Separate reviewed seal and Batch 2 go required')
 for check in checks:check()
 tick=now();require(type(go.get('go_message_at')) in (int,float) and 0<=tick-go['go_message_at']<=21600,'Go must be within six hours')
 require(price['observed_at']<=tick<price['expires_at'],'Fresh prices before consumption')
 return consume()


class PriceCheckFailure(ValueError):
 """No intent committed: owner pause, never an execution-failure closeout."""


class Runtime(FrozenAtomicRuntime):
 @staticmethod
 def _records(state):
  rows=FrozenAtomicRuntime._records(state)
  return [{**r,'accepted_level':state['slots'][r['slot_id']]['level'] if r['kind']=='judge' and r['outcome']=='accepted' else None} for r in rows]

 @classmethod
 def _refresh(cls,state):
  reasons=policy.stop_reasons(cls._records(state),state['meta']['plan']['forecast_micro'])
  state['meta']['stop_reasons']=sorted(set(state['meta']['stop_reasons']+reasons))

 @classmethod
 def _dispatch_block(cls,state):
  meta=state['meta'];slots=meta['plan']['slots']
  if meta['closed']:return 'closed_book'
  if meta['stop_reasons']:return 'stop:'+meta['stop_reasons'][0]
  if any(r['pause_required'] for r in policy.coverage(slots,state['slots'],meta['coverage_accepted']).values()):return 'owner_answer_coverage_decision_required'
  if any(r['pause_required'] for r in policy.judge_pauses(cls._records(state),meta.get('judge_pause_acknowledged')).values()):return 'owner_systematic_judge_failure_decision_required'
  if all(u in policy.completed_units(slots,state['slots']) for u in (1,2,3)) and not meta['checkpoint_review']:return 'three_unit_collection_validity_review_required'
  return None

 def claim(self,slot_id,request,before_commit=lambda:None,after_commit=lambda:None):
  def check():
   a=self.snapshot()['meta']['admission'];p=a['fresh_prices'];now=time.time()
   if not p['observed_at']<=now<p['expires_at']:raise PriceCheckFailure('Price expired before dispatch intent')
  check()
  def before():check();before_commit()
  return super().claim(slot_id,request,before_commit=before,after_commit=after_commit)

 def settle_review(self,ident,compiled,raw,*,cost_micro,capture_sha256,http_capture_sha256=None,accounting=None,before_commit=lambda:None,after_commit=lambda:None):
  require(type(raw) is bytes and hashlib.sha256(raw).hexdigest()==capture_sha256,'Exact extracted bytes hash')
  require(http_capture_sha256 is None or valid_hash(http_capture_sha256),'HTTP capture hash required')
  require(bool(raw.strip()),'Empty final requires evidence-bound envelope settlement; no E8')
  with self._transaction(before_commit,after_commit) as (_,state):
   a=state['attempts'][ident];request=a['request'];spec=self._specs(state)[a['slot_id']]
   require(a['kind']=='judge' and request['contract_version']==flat.VERSION,'Both judges use original flat contract only')
   packet=compiled['compact_packet'];host=packet['parent']['host']
   require(request['compiled_review_sha256']==digest(compiled) and packet==flat.upgrade(packet['parent']),'Host/source binding before decoder')
   require(hashlib.sha256(host['answer'].encode()).hexdigest()==request['candidate_answer_sha256'],'Accepted candidate answer binding')
   require(host['language']==spec['language'] and host['scope']['judge']==spec['provider'] and host['scope']['model']==request['model'],'Judge scope')
   require(canonical(compiled['body'])==base64.b64decode(request['wire_base64'],validate=True),'Exact original flat wire')
   a.update(review_raw_sha256=capture_sha256,review_raw_base64=base64.b64encode(raw).decode())
   if http_capture_sha256 is not None:a.update(http_capture_sha256=http_capture_sha256,accounting=deepcopy(accounting),accepted_review_receipt=None)
   # Preserve the original flat validator/error handling; no keyed or positional
   # adapter, text changes, missing-field default, string coercion or score repair.
   try:receipt=flat.inspect(packet,raw,expected_binding=packet['binding_sha256'])
   except ValueError:
    self._settle(state,ident,'format_reject',cost_micro,capture_sha256);return None
   self._settle(state,ident,'accepted',cost_micro,capture_sha256,level=receipt['level'],review_sha256=digest(receipt))
   if http_capture_sha256 is not None:a['accepted_review_receipt']=receipt
   return receipt

 def settle_native_judge_http(self,ident,captured,before_commit=lambda:None,after_commit=lambda:None):
  """Evidence-bound empty/missing-final policy; never a caller-asserted outcome."""
  request=self.snapshot()['attempts'][ident]['request'];require(request['kind']=='judge','Judge envelope only')
  raw=base64.b64decode(captured['raw_base64'],validate=True)
  require(captured['request_id']==ident and captured['payload_sha256']==request['payload_sha256'] and captured['raw_sha256']==hashlib.sha256(raw).hexdigest(),'HTTP capture belongs to claimed request')
  status,complete=captured['status'],captured['complete'];witness=captured.get('transport_evidence')
  try:
   require(complete is True and status==200 and len(raw)<=wire.LIMIT,'Complete success envelope')
   data=wire.strict_json(raw,wire.LIMIT);require(type(data) is dict and data.get('model')==request['model'],'Model identity')
   accounting=account({'judge':request['provider'],'model':request['model'],'quote':request['quote']},data)
   require(accounting['state']=='consistent_conservative_estimate','Known bounded charge')
  except (ValueError,TypeError,KeyError,ArithmeticError,UnicodeError,RecursionError):
   return self.settle_wire_terminal(ident,status=status,raw=raw,complete=complete,witness=witness,http_capture_sha256=digest(captured),before_commit=before_commit,after_commit=after_commit)
  cost=accounting['estimate_micro']
  try:
   text=wire.usage.original_wire._text(request['provider'],data)
   require(type(text) is str and bool(text.strip()),'Missing final text')
  except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,RecursionError):
   with self._transaction(before_commit,after_commit) as (_,state):
    state['attempts'][ident].update(http_capture_sha256=digest(captured),accounting=accounting)
    self._settle(state,ident,'final_missing',cost,digest(captured))
   return 'final_missing'
  self.settle_review(ident,request['compiled_review'],text.encode(),cost_micro=cost,capture_sha256=hashlib.sha256(text.encode()).hexdigest(),http_capture_sha256=digest(captured),accounting=accounting,before_commit=before_commit,after_commit=after_commit)
  return self.snapshot()['attempts'][ident]['outcome']

 def review_coverage(self,*,owner_evidence,expected_coverage_hash):
  with self._transaction() as (_,state):
   require(owner_evidence and not state['meta']['stop_reasons'] and not any(a['outcome'] is None for a in state['attempts'].values()),'Owner review after drain; cannot override stop')
   report=policy.coverage(state['meta']['plan']['slots'],state['slots'],state['meta']['coverage_accepted'])
   require(digest(report)==expected_coverage_hash and any(r['pause_required'] for r in report.values()),'Exact coverage pause snapshot')
   state['meta']['coverage_accepted']={k:r['lost'] for k,r in report.items()}
   state['meta']['coverage_reviews'].append({'owner_evidence':owner_evidence,'coverage_hash':expected_coverage_hash})

 def review_judge_pause(self,*,owner_evidence,expected_snapshot_hash):
  with self._transaction() as (_,state):
   require(owner_evidence and not state['meta']['stop_reasons'] and not any(a['outcome'] is None for a in state['attempts'].values()),'Owner review after drain; cannot override stop')
   report=policy.judge_pauses(self._records(state),state['meta'].get('judge_pause_acknowledged'))
   require(digest(report)==expected_snapshot_hash and any(r['pause_required'] for r in report.values()),'Exact systematic-judge pause snapshot')
   state['meta']['judge_pause_acknowledged']={p:r['last_trigger_order'] for p,r in report.items()}
   state['meta'].setdefault('judge_pause_reviews',[]).append({'owner_evidence':owner_evidence,'snapshot_hash':expected_snapshot_hash})

 def report(self):
  s=self.snapshot();meta=s['meta'];records=self._records(s)
  result=scoring.report(meta['plan']['slots'],s['slots'])
  def evidence(slot_id):
   return [{'attempt_id':a['id'],'request_sha256':digest(a['request']),
     'payload_sha256':a['request']['payload_sha256'],'outcome':a['outcome'],
     'replacement':a['replacement'],'capture_sha256':a['capture_sha256'],
     'http_capture_sha256':a.get('http_capture_sha256'),'review_raw_sha256':a.get('review_raw_sha256')}
     for a in s['attempts'].values() if a['slot_id']==slot_id]
  for row in result['answer_inventory']:
   row['candidate_attempts']=evidence(row['answer_slot'])
   for p,slot_id in row['judge_slots'].items():row['judges'][p]['attempts']=evidence(slot_id)
  return {**result,'coverage':policy.coverage(meta['plan']['slots'],s['slots'],meta['coverage_accepted']),
   'judge_pauses':policy.judge_pauses(records,meta.get('judge_pause_acknowledged')),'counters':policy.counters(records,meta['plan']['lifetime_counters_before']),
   'dispatch_block':self._dispatch_block(s),'stop_reasons':meta['stop_reasons'],'held_micro':meta['held_micro'],'closed':meta['closed'],'offline_only':True}

def main():raise SystemExit('Unsealed Batch 2 preparation only. No paid launcher, seal or cap activation exists.')
if __name__=='__main__':main()
