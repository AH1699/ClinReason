"""Unsealed 24-input preparation and offline state harness; no paid sender.

A future separate go, source freeze, fresh prices/credit and atomic admission are
required. This module cannot dispatch network traffic or change a live ledger.
"""
from collections import Counter,deque
from copy import deepcopy
from pathlib import Path
import base64,hashlib,json
from . import keyed_contract as contract
from benchmark.partner_beta import unified_provider_bridge_v1 as wire

ROOT=Path(__file__).resolve().parents[2]
DEST=ROOT/'work/broader-bank-v2/m5-engineering/remeasure-preparation'
ROUND1='work/bank-v2-pilot-m3-c2/m3-handoff/M3_COMBINED_READOUT.json'
ROUND3='work/bank-v2-pilot-round3-m2/m3-handoff/ROUND3_READOUT.json'
ALLOWED_OLD_FAILURES=frozenset({'duplicate_field','observation_fields','critical_fields'})
FAILURE_TAXONOMY={
 'duplicate_field':'Duplicate JSON object key, including repeated observation/critical key.',
 'observation_fields':'Wrong observation variant field inventory.',
 'critical_fields':'Wrong critical value field inventory.',
 'json_envelope':'Syntax, framing, nonfinite JSON, size or top-level JSON encoding failure.',
 'top_fields':'Top-level keyed field inventory/type.',
 'observation_ids':'Missing/extra/malformed keyed observation IDs.',
 'critical_ids':'Missing/extra/malformed keyed critical IDs.',
 'state':'Unknown or nonexact observation state.',
 'critical_state':'Unknown or nonexact critical state.',
 'conflict_variant':'Invalid scope/incompatibility conflict object.',
 'evidence':'Malformed, duplicate or out-of-catalog evidence.',
 'rationale':'Absent, empty or oversized required rationale.',
 'whole_answer':'Whole-answer flag is not true.',
 'level_type':'Level not a permitted integer/null.',
 'semantic_or_prerequisite':'Preserved semantic, stance, critical or prerequisite validation failed.',
 'binding':'HOST failure: prospective packet/source mismatch; unresolved stop, never E8.',
 'roundtrip':'HOST failure: nonlossless mapping; unresolved stop, never E8.',
 'level_repair':'HOST failure: altered numeric decision; unresolved stop, never E8.',
 'unclassified':'HOST/unclassified failure: unresolved stop, never E8.'}
OWNER_FAILURE_OPTIONS=[
 'Commission a separately reviewed contract/engineering change and bounded new measurement with its own go.',
 'Explicitly amend to Google-only judging, with comparability/reporting changes, fresh bounds and a new freeze/go.',
 'Explicitly review an E7/format-missingness policy amendment, retaining first-reject history and no regrading; no automatic original/positional fallback.',
 'Stop or defer Batch 2.']


def encoded(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(value):return hashlib.sha256(encoded(value)).hexdigest()
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def require(condition, message):
 if not condition:raise ValueError(message)

def _selected_sources(root):
 reports={1:read(root/ROUND1),3:read(root/ROUND3)};challenge=[];controls=[]
 for round_no,report in reports.items():
  slots={s['id']:s for s in report['slot_inventory']}
  eligible=[]
  for d in report['attempt_details']:
   if d['kind']!='judge' or d['provider']!='minimax' or d['replacement_of']:continue
   complete=d.get('complete_http_response',d.get('complete_http'))
   if not (complete and d['http_status']==200 and d['cost_micro'] is not None):continue
   slot=slots[d['slot']];binding=report['attempt_bindings'][d['request_id']]
   row={'round':round_no,'source_request_id':d['request_id'],'source_slot':d['slot'],
        'language':slot['language'],'lane':slot['lane'],'family':slot['family'],
        'binding':binding,'source_request_hash':binding['request_sha256']}
   eligible.append((d,row,slot))
  failed=[{**r,'stratum':'round'+str(round_no)+'_first_reject'} for d,r,s in eligible if d['format_reject']]
  require(len(failed)==(13 if round_no==1 else 4),'Exact reviewed challenge count required')
  challenge.extend(failed)
  if round_no==1:
   for d,r,s in eligible:
    if not d['format_reject'] and d.get('state',d.get('outcome'))=='accepted':
     require(s['selected_request_id']==d['request_id'],'Controls are accepted first outcomes, not replacement grades')
     require(s['level'] is None or type(s['level']) is int,'Saved accepted control level')
     controls.append({**r,'stratum':'accepted_control','historical_accepted_level':s['level']})
 blocked={r['source_request_id'] for r in challenge}
 controls=[r for r in controls if r['source_request_id'] not in blocked]
 queues={lang:sorted((r for r in controls if r['language']==lang),key=lambda r:r['source_request_hash'])
         for lang in ('en','zh-Hans')}
 require(all(len(rows)>=4 for rows in queues.values()),'Both language control strata must be available')
 first=min(controls,key=lambda r:r['source_request_hash'])['language'];lang=first;chosen=[]
 for _ in range(7):
  require(queues[lang],'Unavailable requested control stratum; stop preparation')
  chosen.append(queues[lang].pop(0));lang='zh-Hans' if lang=='en' else 'en'
 challenge.sort(key=lambda r:(r['round'],r['source_request_hash']))
 selected=challenge+chosen
 require(len(selected)==len({r['source_request_id'] for r in selected})==24,'24 distinct source requests')
 require(set(r['language'] for r in selected)=={'en','zh-Hans'} and set(r['lane'] for r in selected)=={'candidate','anchor'},'Both languages and candidate/anchor development lanes required')
 return selected,reports,first


def compile_from_saved(source):
 require(source['provider']=='minimax' and source['kind']=='judge','MiniMax saved review only')
 old=source['compiled_review'];parent=old['compact_packet']['parent']
 require(old['compact_packet']['version']=='source-evidence-flat-output-v1','Original flat source only')
 packet=contract.upgrade(parent);setting=deepcopy(old['settings']);body=wire._body(packet,setting)
 require({k:v for k,v in body.items() if k!='messages'}=={k:v for k,v in source['body'].items() if k!='messages'},'Only serialization instruction may change provider body settings')
 require(len(body['messages'])==len(source['body']['messages'])==2,'Original two-message route')
 before=json.loads(source['body']['messages'][1]['content']);after=json.loads(body['messages'][1]['content'])
 require(set(before)==set(after)=={'benchmark','output_contract'},'Exact provider user-payload wrapper')
 require(after['benchmark']==before['benchmark'] and after['benchmark']==packet['payload'],'Context/answer/rubric payload must remain unchanged')
 require(after['output_contract']==packet['output_schema'],'Only user-message serialization schema changes')
 compiled={**deepcopy(old),'compact_packet':packet,'body':body}
 compiled['identity_sha256']=sha({'binding':packet['binding_sha256'],'body':body})
 raw=wire.encoded(body);payload=hashlib.sha256(raw).hexdigest()
 # Existing bounds are a planning reference, not a new final quote or admission.
 bound=source['quote']['input_scenario_tokens']
 require(len(raw)+4096<=bound,'New serialization exceeds saved bound; no truncation or automatic raise')
 return {'id':sha({'scope':'bank-v2-m5-format-remeasure-unsealed','source':source['id'],'packet':packet['binding_sha256'],'payload':payload}),
  'kind':'judge','provider':'minimax','model':source['model'],'language':source['language'],
  'endpoint':source['endpoint'],'body':body,'compiled_review':compiled,
  'payload_sha256':payload,'request_bytes_base64':base64.b64encode(raw).decode(),
  'historical_quote_reference_micro':source['quote_micro'],'historical_input_bound':bound,
  'price_observation_current':False,'admitted':False,'sendable':False,'source_request_id':source['id']}


def prepare(root=ROOT,dest=DEST):
 root,dest=Path(root),Path(dest)
 require(not (dest/'MANIFEST.json').exists(),'Prepared manifest exists; do not overwrite')
 require(not list(dest.glob('requests/*.json')),'Partial preparation exists; inspect rather than overwrite')
 selected,reports,first=_selected_sources(root);requests=[];rows=[];proofs={}
 for index,row in enumerate(selected):
  binding=row['binding'];source_path=root/binding['request_path']
  require(digest(source_path)==binding['request_sha256'],'Source request hash drift')
  require(digest(root/binding['capture_path'])==binding['capture_sha256'],'Source capture hash drift')
  source=read(source_path);new=compile_from_saved(source);parent=source['compiled_review']['compact_packet']['parent'];h=parent['host']
  require(source['id']==row['source_request_id'],'Source identity mismatch')
  require(new['compiled_review']['compact_packet']['parent']==parent,'Original parent must be byte-value identical')
  requests.append(new)
  rows.append({**row,'index':index+1,'prepared_request_id':new['id'],'prepared_request_path':f'requests/{index+1:02d}.json',
    'parent_sha256':sha(parent),'answer_sha256':hashlib.sha256(h['answer'].encode()).hexdigest(),
    'rubric_sha256':sha({k:h[k] for k in ('definition','anchor','critical_definitions')}),
    'context_sha256':hashlib.sha256(h['context'].encode()).hexdigest(),'settings_sha256':sha(source['compiled_review']['settings']),
    'new_payload_sha256':new['payload_sha256']})
  for kind in ('request','capture'):proofs[binding[kind+'_path']]=binding[kind+'_sha256']
 require(len({r['parent_sha256'] for r in rows})==24,'24 distinct saved review inputs')
 historic_reserve=sum(r['historical_quote_reference_micro']*2 for r in requests)
 require(historic_reserve==4160544,'Reviewed 48-attempt planning reference must match')
 manifest={'version':'bank-v2-m5-keyed-remeasure-preparation-v1','state':'UNSEALED_PREPARED_NOT_RUN',
  'entries':rows,'planned_first_attempts':24,'maximum_replacements':24,'maximum_physical_attempts':48,
  'contract':contract.VERSION,'contract_source_sha256':digest(Path(__file__).with_name('keyed_contract.py')),
  'harness_source_sha256':digest(__file__),'source_pins':proofs,
  'report_sources':{p:digest(root/p) for p in (ROUND1,ROUND3)},
  'selection_rule':'All 13 round-1 and four round-3 complete known-charge first rejects. Then seven accepted round-1 first-attempt controls, alternating EN/ZH starting with the language of the globally lowest request-file SHA256; each language queue is ascending request-file SHA256. Challenges precede controls, ordered by round then request-file SHA256. No level-based selection.',
  'control_start_language':first,'strata':dict(Counter(r['stratum'] for r in rows)),
  'by_language':dict(Counter(r['language'] for r in rows)),
  'by_lane':dict(Counter(r['lane'] for r in rows)),
  'by_language_lane':{lang:{lane:sum(r['language']==lang and r['lane']==lane for r in rows) for lane in ('candidate','anchor')} for lang in ('en','zh-Hans')},
  'planning_reserve_reference_micro':historic_reserve,'not_a_fresh_or_final_quote':True,
  'gate':{'required_first_attempts':24,'maximum_first_rejects':1,'maximum_residual_failures':0,
          'maximum_UNKNOWN_or_terminal_events':0,'new_failure_type_allowed':False},
  'failure_taxonomy':FAILURE_TAXONOMY,'previously_observed_failure_types':sorted(ALLOWED_OLD_FAILURES),
  'model_format_error_codes':sorted(contract.MODEL_FORMAT_CODES),
  'host_failure_policy':'Precheck the host/source binding before decode. Only an explicit model-caused ContractError code can reject format. Any host code or other exception leaves the attempt unresolved, stops and never unlocks E8.',
  'E7':'Five residual format failures among latest 50 completed slots, or shorter initial window.',
  'E8':'One identical-wire replacement only after a complete known-charge model-caused ContractError in model_format_error_codes; no host-failure/terminal/UNKNOWN resend.',
  'control_agreement':'Exact accepted-level agreement on seven hash-selected controls, descriptively only; missing/null explicit, no threshold or historical score substitution.',
  'owner_failure_options':OWNER_FAILURE_OPTIONS,'automatic_fallback':False,
  'future_requirements':['Claude check','separate bounded single-use owner go','prepared durable execution wrapper with source/inventory bindings and single-writer lease','fresh public MiniMax prices','owner MiniMax balance confirmation','atomic accounting and no-resend protections'],
  'paid_calls':0,'candidate_pretests':0,'regrading':False,'release_applied':False,'cap_changed':False,'seal_created':False,'sendable':False}
 dest.mkdir(parents=True,exist_ok=True);(dest/'requests').mkdir(exist_ok=True)
 for r,row in zip(requests,rows):
  with (dest/row['prepared_request_path']).open('x') as f:json.dump(r,f,ensure_ascii=False,sort_keys=True,indent=2);f.write('\n')
 manifest['prepared_request_file_hashes']={row['prepared_request_path']:digest(dest/row['prepared_request_path']) for row in rows}
 with (dest/'MANIFEST.json').open('x') as f:json.dump(manifest,f,ensure_ascii=False,sort_keys=True,indent=2);f.write('\n')
 return manifest


class OfflineRemeasure:
 """Deterministic state harness over synthetic outcome fixtures only.

 Issuance consumes identity before completion; an interrupted/inflight request is
 never issued again. This is not a durable paid-run authority or network runner.
 """
 def __init__(self, requests, control_levels=None, *, simulation_only):
  require(simulation_only is True,'Only offline simulation exists; paid route disabled')
  require(len(requests)==24 and len({r['id'] for r in requests})==24,'24 unique planned inputs')
  self.requests=deepcopy(requests);self.controls=deepcopy(control_levels or {})
  require(set(self.controls)<=set(r['id'] for r in requests),'Controls must be planned')
  self.index=0;self.pending=None;self.replacement=None;self.events=[];self.completed=[]
  self.stop_reason=None;self.issued=set();self.first_rejects=0;self.residuals=deque(maxlen=50)
  self.new_failure_types=set();self.replacement_count=0;self.selected={}
 def next_request(self):
  if self.stop_reason or self.index==24 and self.replacement is None:return None
  require(self.pending is None,'In-flight intent cannot be resent or overlapped')
  if self.replacement is not None:
   req=self.replacement;self.replacement=None
  else:req=deepcopy(self.requests[self.index]);self.index+=1
  require(req['id'] not in self.issued,'No identity resend');self.issued.add(req['id']);self.pending=req
  return deepcopy(req)
 def _host_failure(self, request_id, exc, raw_reply=None):
  """Keep the original pending identity and full reserve; never settle or retry."""
  self.stop_reason='unresolved host review failure'
  event={'request_id':request_id,'state':'host_failure_unresolved',
    'failure_type':exc.code if isinstance(exc,contract.ContractError) else 'unclassified',
    'exception_type':type(exc).__name__,'retained_full_reserve':True,'resend':False}
  if raw_reply is not None:event['raw_reply_sha256']=hashlib.sha256(raw_reply).hexdigest()
  self.events.append(event)
 def complete(self, request_id, outcome):
  require(self.pending is not None and self.pending['id']==request_id,'Exact outstanding identity')
  require(self.stop_reason is None,'Stopped measurement cannot settle or resend an unresolved attempt')
  state=outcome.get('state');cost=outcome.get('cost_micro');complete=outcome.get('complete')
  require(outcome.get('simulation_only') is True,'Synthetic fixture marker required')
  require(state in {'accepted','format_reject','unknown','transport_unknown','provider_content_block','other_rejected'},'Declared outcome')
  if state=='format_reject' and complete is True and type(cost) is int and cost>=0:
   code=outcome.get('failure_type','unclassified')
   if code not in contract.MODEL_FORMAT_CODES:
    exc=contract.ContractError(code,'Host/unclassified failures cannot unlock E8')
    self._host_failure(request_id,exc);raise exc
  req=self.pending;self.pending=None
  # Unknown / coded terminal outcomes keep the entire original reserve, forever.
  terminal=state in {'unknown','transport_unknown','provider_content_block'}
  if terminal or complete is not True or type(cost) is not int or cost<0:
   self.stop_reason=state if terminal else 'UNKNOWN delivery or accounting'
   self.events.append({'request_id':request_id,'state':self.stop_reason,'retained_full_reserve':True,'resend':False})
   return
  original=req.get('replacement_of',req['id']);replacement='replacement_of' in req
  event={'request_id':request_id,'original_id':original,'state':state,'replacement':replacement,'cost_micro':cost}
  if state=='format_reject':
   code=outcome.get('failure_type','unclassified');code=code if code in FAILURE_TAXONOMY else 'unclassified'
   event['failure_type']=code
   if code not in ALLOWED_OLD_FAILURES:self.new_failure_types.add(code)
   if not replacement:
    self.first_rejects+=1
    again=deepcopy(req);again['replacement_of']=original
    again['id']=sha({'scope':'m5-one-E8-identical-wire','parent':original,'payload_sha256':req['payload_sha256']})
    require(again['request_bytes_base64']==req['request_bytes_base64'] and again['body']==req['body'],'E8 wire unchanged')
    self.replacement=again;self.replacement_count+=1
   else:self.completed.append(original);self.residuals.append(True)
  elif state=='accepted':
   level=outcome.get('level');require(level is None or type(level) is int and 0<=level<=4,'Accepted level must come from strict validation')
   self.selected[original]=level;self.completed.append(original);self.residuals.append(False)
  else:
   self.completed.append(original);self.residuals.append(False);self.stop_reason='nonformat rejection'
  self.events.append(event)
  if sum(self.residuals)>=5:self.stop_reason='E7 five residual format failures'
 def complete_review(self, request_id, raw_reply, *, complete, cost_micro, http_status=200):
  """Finalize a synthetic raw review through the actual strict keyed decoder.

  This accepts extracted synthetic text and accounted-fixture cost, not a live
  HTTP response. Unknown accounting/completion is terminal before text grading.
  """
  require(self.pending is not None and self.pending['id']==request_id,'Exact outstanding identity')
  require(self.stop_reason is None,'Stopped measurement cannot settle or resend an unresolved attempt')
  require(type(raw_reply) is bytes,'Raw review bytes required')
  if complete is not True or type(cost_micro) is not int or cost_micro<0:
   return self.complete(request_id,{'state':'unknown','complete':complete,'cost_micro':cost_micro,'simulation_only':True})
  if http_status!=200:
   return self.complete(request_id,{'state':'other_rejected','complete':complete,'cost_micro':cost_micro,'simulation_only':True})
  try:
   # This stays outside the model-error handler: a precheck failure is a host
   # fault even if a malformed host object happens to raise a model-named code.
   contract.check_binding(self.pending['compiled_review'])
   try:
    receipt=contract.validate(self.pending['compiled_review'],raw_reply)
   except contract.ContractError as exc:
    if exc.code not in contract.MODEL_FORMAT_CODES:raise
    return self.complete(request_id,{'state':'format_reject','failure_type':exc.code,'complete':True,'cost_micro':cost_micro,'simulation_only':True})
   level=receipt['level']
   require(level is None or type(level) is int and 0<=level<=4,'Decoder returned an invalid receipt level')
   receipt_hash=sha(receipt)
  except Exception as exc:
   self._host_failure(request_id,exc,raw_reply);raise
  self.complete(request_id,{'state':'accepted','level':level,'complete':True,'cost_micro':cost_micro,'simulation_only':True})
  self.events[-1]['review_sha256']=receipt_hash
  self.events[-1]['decoder']=contract.VERSION
 def report(self):
  first_completed=sum(not x.get('replacement',False) and x.get('state') in {'accepted','format_reject','other_rejected'} for x in self.events)
  missing=24-len(self.selected);terminal=sum(x.get('retained_full_reserve',False) for x in self.events)
  complete=self.pending is None and self.replacement is None and self.index==24 and len(self.completed)==24
  passed=complete and self.first_rejects<=1 and missing==0 and not terminal and not self.new_failure_types and self.stop_reason is None
  controls=[{'id':i,'historical_level':v,'new_level':self.selected.get(i),'accepted':i in self.selected,
             'equal':i in self.selected and self.selected[i]==v} for i,v in self.controls.items()]
  return {'planned_first':24,'completed_first':first_completed,'first_rejects':self.first_rejects,
    'replacements':self.replacement_count,'residual_failures':sum(self.residuals),'accepted_slots':len(self.selected),
    'missing_slots':missing,'terminal_events':terminal,'new_failure_types':sorted(self.new_failure_types),
    'collection_complete':complete,'gate_pass':passed,'stop_reason':self.stop_reason,
    'control_agreement':{'planned':len(controls),'accepted':sum(x['accepted'] for x in controls),
       'equal':sum(x['equal'] for x in controls),'missing':sum(not x['accepted'] for x in controls),
       'numeric':sum(x['accepted'] and x['new_level'] is not None for x in controls),
       'numeric_exact_equal':sum(x['accepted'] and x['new_level'] is not None and x['new_level']==x['historical_level'] for x in controls),
       'reviewed_null':sum(x['accepted'] and x['new_level'] is None for x in controls),'rows':controls,'descriptive_only':True},
    'owner_failure_options':OWNER_FAILURE_OPTIONS,'automatic_fallback':False,'simulation_only':True,'paid_calls':0}


def launch_paid(*args,**kwargs):
 raise RuntimeError('Paid re-measure disabled at this unpaid engineering checkpoint; separate review, freeze, admission and owner go required')

if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument('--prepare-offline',action='store_true')
 parser.add_argument('--dest',type=Path,default=DEST,help='New write-once preparation directory; never overwrite an earlier preparation')
 args=parser.parse_args()
 if not args.prepare_offline:parser.error('Only --prepare-offline is available; no paid launch')
 result=prepare(dest=args.dest);print(json.dumps({k:result[k] for k in ('state','strata','by_language','by_lane','planning_reserve_reference_micro','paid_calls')}))
