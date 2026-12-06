"""Durable native collection. No network here; launcher supplies future-go authority."""
import base64,hashlib,time
from copy import deepcopy
from pathlib import Path
from .common import *
from .journal import Runtime as JournalRuntime
from . import policy
from companions.bank_v2_m5.admission import validate_plan as structural_plan
from companions.bank_v2_batch2_m5.prepare import review as compile_review
from companions.bank_v2_round2_m2_r1.requests import replacement
from companions.output_reliability_v1 import protocol as flat
from companions.openrouter_candidate_v2 import bridge as router
from companions.ling_candidate_v1 import bridge as ling
from benchmark.partner_beta import unified_provider_bridge_v1 as wire
from companions.cache_usage_v1.accounting import account


def validate_plan(p):
 require(p['version']=='batch2-native-plan-r1' and p['prepared_unpaid'] is True and p['offline_only'] is False,'Exact prospective native plan')
 view={**p,'version':'bank-v2-M5-offline-plan-v1','offline_only':True};required=structural_plan(view)
 require(sum(required.values())==734664672 and p['forecast_micro']==106745984,'Reviewed full envelope and forecast')
 require({s['unit'] for s in p['slots']}==set(range(1,7)),'Six pinned units')
 return required


def allocations(state):
 a=state['meta']['admission'];specs={s['id']:s for s in state['meta']['plan']['slots']};remaining=validate_plan(state['meta']['plan']);known=dict.fromkeys(PROVIDERS,0)
 for r in state['attempts'].values():
  if r['cost_micro'] is not None:
   remaining[r['provider']]-=specs[r['slot_id']]['quote_micro'];known[r['provider']]+=r['cost_micro']
 result={}
 for p in PROVIDERS:
  result[p]={'known_current_cost_micro':known[p],'outstanding_current_reserve_micro':remaining[p],'current_account_minimum_micro':remaining[p], 'initial_allocation_required_micro':remaining[p]+known[p]}
  require(result[p]['initial_allocation_required_micro']<=a['owner_observations'][p]['remaining_micro'],'Provider allocation arithmetic:'+p)
 return result


class NativeRuntime(JournalRuntime):
 _validate_plan=staticmethod(validate_plan)
 @classmethod
 def create_native(cls,path,plan,admission,bindings):
  required=validate_plan(plan)
  require(admission['native_admitted'] is True and admission['cap_micro']==CAP and admission['protected_before_release_micro']==PROTECTED and admission['historical_aggregate_micro']==RETAINED,'Future frozen cap and release chain')
  require(RETAINED+sum(required.values())==CAP and admission['bindings_sha256']==digest(bindings) and admission['plan_sha256']==digest(plan),'Exact whole-batch admission')
  require(sum(admission['historical_attributed_micro'].values())+admission['shared_buffer_micro']==RETAINED,'Exact retained historical protection')
  for p in PROVIDERS:require(admission['owner_observations'][p]['remaining_micro']>=required[p],'Incremental full account commitment only')
  runtime=cls(path);path=Path(path)
  with runtime.lease():
   with path.open('xb'):pass
   with runtime._db() as db:db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE slots(id TEXT PRIMARY KEY,v TEXT);CREATE TABLE attempts(id TEXT PRIMARY KEY,v TEXT);CREATE TABLE events(seq INTEGER PRIMARY KEY,previous TEXT,body TEXT,hash TEXT);')
   with runtime._transaction() as (_,s):
    s['meta']={'plan':plan,'plan_hash':digest(plan),'admission':admission,'bindings':bindings,'held_micro':sum(required.values()),'stop_reasons':[],'coverage_accepted':{},'coverage_reviews':[],'judge_pause_acknowledged':{},'judge_pause_reviews':[],'checkpoint_review':None,'closed':False,'pause':None,'decisions':{},'boundaries':[],'input_bound_failure':None}
    s['slots']={x['id']:{'state':'pending','reason':None,'level':None,'answer_sha256':None,'review_sha256':None} for x in plan['slots']}
  return runtime

 @classmethod
 def _dispatch_block(cls,state):
  reason=super()._dispatch_block(state)
  if reason and (reason.startswith('stop:') or reason=='closed_book'):return reason
  if state['meta'].get('free_check_failure'):return 'free_check_failed:'+state['meta']['free_check_failure']['stage']
  if reason:return reason
  if state['meta'].get('input_bound_failure'):return 'judge_input_bound_owner_decision_required'
  return None

 @classmethod
 def _candidate_binding(cls,state,spec,request):
  super()._candidate_binding(state,spec,request)
  b=state['meta']['bindings'];answer=state['slots'][spec['parent_slot']]['answer']
  expected=compile_review(spec,b['families'][spec['family_id']],answer,b['reference_prices'],b['reference_prices']['observed_at'])
  if request.get('replacement_of'):expected=replacement(expected,expected['id'])
  require(request==expected,'Exact original-flat prompt/rubric/answer/settings/template binding')

 def claim(self,slot_id,request,**kw):
  state=self.snapshot();spec=self._specs(state)[slot_id];allocations(state)
  require(request.get('quote_micro')==spec['quote_micro'],'Whole request quote binding')
  if spec['kind']=='candidate':require(digest(request)==state['meta']['bindings']['candidate_request_digests'][slot_id],'Pinned candidate bytes and identity')
  return super().claim(slot_id,request,**kw)

 def settle_known(self,*args,**kwargs):raise ValueError('Native outcomes require captured-envelope settlement')

 def settle_http(self,ident,captured,**kw):
  request=self.snapshot()['attempts'][ident]['request']
  if request['kind']=='judge':return self.settle_native_judge_http(ident,captured,**kw)
  raw=base64.b64decode(captured['raw_base64'],validate=True)
  require(captured['request_id']==ident and captured['payload_sha256']==request['payload_sha256'] and captured['raw_sha256']==hashlib.sha256(raw).hexdigest(),'Bound raw candidate capture')
  answer=None;accounting=None;cost=None
  if request['provider']=='openrouter':
   capture=(ling if request['model'].startswith('inclusionai/') else router).capture({k:v for k,v in request.items() if k!='wire_base64'},captured['status'],raw,captured['complete'])
   if captured['complete'] and capture['accounting'] is not None:accounting=capture['accounting'];cost=accounting['conservative_estimate_micro'];answer=capture['answer']
  else:
   try:
    require(captured['complete'] is True and captured['status']==200,'Complete success envelope')
    data=wire.strict_json(raw,wire.LIMIT);require(data.get('model')==request['model'],'Exact candidate model')
    accounting=account({'judge':request['provider'],'model':request['model'],'quote':request['quote']},data)
    require(accounting['state']=='consistent_conservative_estimate','Known bounded candidate charge');cost=accounting['estimate_micro']
   except (ValueError,TypeError,KeyError,ArithmeticError,UnicodeError,RecursionError):accounting=None;cost=None
   if cost is not None:
    try:
     text=wire.usage.original_wire._text(request['provider'],data);require(type(text) is str and text.strip() and len(text.encode())<=32000,'Usable final answer')
     answer={'text':text,'answer_sha256':hashlib.sha256(text.encode()).hexdigest(),'candidate_request_id':ident,'candidate_payload_sha256':request['payload_sha256'],'candidate_model':request['model'],'family':request['family'],'language':request['language']}
    except (ValueError,TypeError,KeyError,AttributeError,UnicodeError,RecursionError):answer=None
  if cost is None:
   return self.settle_wire_terminal(ident,status=captured['status'],raw=raw,complete=captured['complete'],witness=captured.get('transport_evidence'),http_capture_sha256=digest(captured),**kw)
  with self._transaction(kw.get('before_commit',lambda:None),kw.get('after_commit',lambda:None)) as (_,s):
   a=s['attempts'][ident];a.update(http_capture_sha256=digest(captured),accounting=accounting)
   outcome='accepted' if answer else 'final_missing'
   self._settle(s,ident,outcome,cost,digest(captured),answer_text=answer['text'] if answer else None)
   if answer:s['slots'][a['slot_id']]['answer']=answer
  return outcome

 def stop(self,reason):
  with self._transaction() as (_,s):s['meta']['stop_reasons']=sorted(set(s['meta']['stop_reasons']+[reason]))

 def settle_unclassified_http(self,ident,captured):
  raw=base64.b64decode(captured['raw_base64'],validate=True)
  with self._transaction() as (_,s):
   a=s['attempts'][ident]
   require(captured['request_id']==ident and captured['payload_sha256']==a['request']['payload_sha256'] and captured['raw_sha256']==hashlib.sha256(raw).hexdigest(),'Unknown capture binding')
   a['http_capture_sha256']=digest(captured)
   self._settle(s,ident,'unknown',None,digest(captured))

 def close(self):
  with self._transaction() as (_,s):
   require(not s['meta']['closed'] and not any(a['outcome'] is None for a in s['attempts'].values()),'Close once after drain')
   for row in s['slots'].values():
    if row['state'] not in policy.FINAL:row.update(state='lost',reason='undispatched_at_close:'+row['state'])
   s['meta']['closed']=True

 def input_bound_pause(self,slot_id):
  with self._transaction() as (_,s):s['meta']['input_bound_failure']={'slot_id':slot_id,'reason':'Original exact judge serialization bound exceeded; no claim/send/truncation'}

 def record_boundary(self,evidence):
  with self._transaction() as (_,s):
   require(evidence['plan_sha256']==s['meta']['plan_hash'],'Boundary plan binding')
   s['meta']['admission']['fresh_prices']=evidence['fresh_prices'];s['meta']['boundaries'].append(evidence)
   allocations(s)

 def free_check_pause(self,evidence,decision=None):
  """Keep the book open and all watermarks; a failed resume needs a new decision."""
  if decision is not None:self.validate_decision(decision)
  with self._transaction() as (_,s):
   m=s['meta'];require(not m['closed'],'Open book only')
   if decision is not None:
    key=digest(decision);m['decisions'][key]=deepcopy(decision)
    m.setdefault('decision_results',{})[key]={'resumed':False,'failure_sha256':digest(evidence)}
   m['free_check_failure']=deepcopy(evidence)
   m.setdefault('free_check_failures',[]).append(deepcopy(evidence));m['pause']=None

 def pause_record(self):
  state=self.snapshot();reason=self._dispatch_block(state)
  require(reason and not reason.startswith('stop:') and reason!='closed_book' and not any(a['outcome'] is None for a in state['attempts'].values()),'Pause only after drain, never hard-stop override')
  if state['meta']['pause']:return state['meta']['pause']
  record={'reason':reason,'plan_sha256':state['meta']['plan_hash'],'rules_sha256':state['meta']['plan']['rules_sha256'],'go_sha256':state['meta']['admission']['go_sha256'],'event_head_before':self.verify()['event_head'],'coverage':policy.coverage(state['meta']['plan']['slots'],state['slots'],state['meta']['coverage_accepted']),'judge_pauses':policy.judge_pauses(self._records(state),state['meta']['judge_pause_acknowledged']),'free_check_failure':state['meta'].get('free_check_failure'),'at':time.time()}
  with self._transaction() as (_,s):s['meta']['pause']=record
  return record

 def validate_decision(self,decision):
  s=self.snapshot();m=s['meta'];pause=m['pause']
  require(pause and not m['closed'] and not m['stop_reasons'] and not any(a['outcome'] is None for a in s['attempts'].values()),'Drained active pause only')
  require(decision.get('owner_resume') is True and decision.get('owner_evidence') and decision.get('pause_sha256')==digest(pause) and decision.get('plan_sha256')==m['plan_hash'] and decision.get('go_sha256')==m['admission']['go_sha256'],'Owner decision exact pause/run bindings')
  tick=decision.get('message_at');require(type(tick) in (float,int) and 0<=time.time()-tick<=21600,'Fresh actual decision-message time')
  require(digest(decision) not in m['decisions'] and decision.get('action') in ('resume','stop'),'Single-use explicit owner action')

 def accept_decision(self,decision,root=ROOT):
  with self._transaction() as (_,s):
   m=s['meta'];pause=m['pause'];require(pause and not m['closed'] and not m['stop_reasons'] and not any(a['outcome'] is None for a in s['attempts'].values()),'Drained active pause only')
   require(decision.get('owner_resume') is True and decision.get('owner_evidence') and decision.get('pause_sha256')==digest(pause) and decision.get('plan_sha256')==m['plan_hash'] and decision.get('go_sha256')==m['admission']['go_sha256'],'Owner decision exact pause/run bindings')
   tick=decision.get('message_at');require(type(tick) in (float,int) and 0<=time.time()-tick<=21600,'Fresh actual decision-message time')
   key=digest(decision);require(key not in m['decisions'],'Single-use decision')
   require(decision['action'] in ('resume','stop'),'Explicit decision action')
   if decision['action']=='stop':m['stop_reasons'].append('owner_stopped_at_pause')
   else:
    if m.get('free_check_failure'):
     require(m['boundaries'] and m['boundaries'][-1].get('resume_pause_sha256')==digest(pause),'Successful checks bound to this exact pause before resume')
     m['free_check_failure']=None
    require(not m['input_bound_failure'],'Input overflow needs a separately reviewed design; no automatic omission or bound increase')
    for lane,row in pause['coverage'].items():
     if row['pause_required']:m['coverage_accepted'][lane]=row['lost']
    for provider,row in pause['judge_pauses'].items():
     if row['pause_required']:m['judge_pause_acknowledged'][provider]=row['last_trigger_order']
    if all(u in policy.completed_units(m['plan']['slots'],s['slots']) for u in (1,2,3)) and not m['checkpoint_review']:
     e=decision.get('claude_evidence',{});require(e.get('path') and file_hash(local(root,e['path']))==e.get('sha256'),'Claude checkpoint review required')
     require(decision.get('source_identity_accounting_ok') is True and decision.get('verified_prompt_rubric_defect') is False and decision.get('unresolved_flags')==[],'Passed collection/validity checkpoint only')
     m['checkpoint_review']={'passed':True,'evidence':e,'decision_sha256':key}
    m['coverage_reviews'].append({'pause_sha256':digest(pause),'decision_sha256':key});m['judge_pause_reviews'].append({'pause_sha256':digest(pause),'decision_sha256':key})
   m['decisions'][key]=deepcopy(decision);m.setdefault('decision_results',{})[key]={'resumed':decision['action']=='resume'};m['pause']=None

 def report(self):
  result=super().report();s=self.snapshot();result.update(offline_only=False,known_cost_micro=sum(a['cost_micro'] or 0 for a in s['attempts'].values()),aggregate_protected_micro=RETAINED+s['meta']['held_micro'],historical_retained_micro=RETAINED,cap_micro=CAP,provider_allocations=allocations(s),checkpoint_review=s['meta']['checkpoint_review'],saved_results_regraded=False)
  return result
