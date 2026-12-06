"""Future single-use native Batch 3 launch. Missing go/freeze refuses before network."""
import base64,hashlib,json,sys,time
from concurrent.futures import ProcessPoolExecutor,wait,FIRST_COMPLETED
from multiprocessing import get_context
from pathlib import Path
from .common import *
from . import preflight,policy,retry
from .native import NativeRuntime,compile_review,replacement,router,ling,wire,account
from companions.bank_v2_m5.release_registry import SharedLease
from .transport import native_send
from .journal import PriceCheckFailure
from . import rate_limits as rate


def build_request(runtime,spec,root=ROOT):
 return runtime.expected_request(runtime.snapshot(),spec)


def verify_saved(runtime,run):
 result=runtime.verify();state=runtime.snapshot()
 for a in state['attempts'].values():
  directory=run/'attempts'/a['id'];request=read(directory/'REQUEST.json');require(request==a['request'],'Saved request matches durable intent')
  path=directory/'HTTP_CAPTURE.json'
  if not path.exists():require(a['outcome']=='unknown','Only uncertain intent can lack capture');continue
  cap=read(path);raw=base64.b64decode(cap['raw_base64'],validate=True)
  require(cap['request_id']==a['id'] and cap['payload_sha256']==request['payload_sha256'] and cap['raw_sha256']==hashlib.sha256(raw).hexdigest(),'Independent capture identity/hash')
  require(a.get('http_capture_sha256')==digest(cap),'Capture hash committed with settlement')
  if a['cost_micro'] is not None:
   require(cap['complete'] is True and cap['status']==200,'Known cost complete envelope')
   if a['provider']=='openrouter':
    captured=rate.router_capture(request,cap['status'],raw,cap['complete']);cost=captured['accounting']['conservative_estimate_micro']
   else:
    data=wire.strict_json(raw,wire.LIMIT);require(data['model']==request['model'],'Exact charged model');cost=account({'judge':a['provider'],'model':request['model'],'quote':request['quote']},data)['estimate_micro']
   require(cost==a['cost_micro'],'Independent conservative cost')
  if a['kind']=='judge' and a['outcome'] in ('accepted','format_reject'):
   data=wire.strict_json(raw,wire.LIMIT);text=wire.usage.original_wire._text(a['provider'],data).encode()
   require(text==base64.b64decode(a['review_raw_base64']) and hashlib.sha256(text).hexdigest()==a['review_raw_sha256'],'Exact extracted review bytes')
   if a['outcome']=='accepted':
    receipt=a['accepted_review_receipt'];slot=state['slots'][a['slot_id']]
    require(digest(receipt)==slot['review_sha256'] and receipt['level']==slot['level'],'Saved accepted receipt binding; no decoder rerun')
 return {**result,'offline_only':False,'accepted_only':True,'saved_results_regraded':False,'native_captures_verified':len(state['attempts']),'aggregate_current_protected_micro':RETAINED+state['meta']['held_micro'],'historical_retained_micro':RETAINED,'cap_micro':CAP}


def wait_for_decision(runtime,run,pause):
 key=digest(pause);path=run/'decisions'/(key+'.json')
 while not path.exists():time.sleep(5)
 return read(path)


def execute(runtime,run,pool,send=native_send,boundary=preflight.boundary,pause_waiter=wait_for_decision,root=ROOT,package=WORK,sleep=time.sleep):
 """Three provider streams, one leased journal writer; pause drains, never resends."""
 runtime._require_lease();pending={};last_unit=None;last_pause=None
 def failed_check(stage,directory,exc,decision=None,slot_id=None):
  # Preserve partial public observations and a distinct failure receipt. No claim,
  # watermark acknowledgement, closeout or automatic retry follows this path.
  evidence={'stage':stage,'error_class':type(exc).__name__,'reason':str(exc),'at':time.time(),'slot_id':slot_id,'directory':str(directory),'paid_calls_from_check':0,'plan_sha256':runtime.snapshot()['meta']['plan_hash'],'decision_sha256':digest(decision) if decision else None}
  evidence['saved_files']={str(p.relative_to(directory)):file_hash(p) for p in directory.rglob('*') if p.is_file()} if directory.exists() else {}
  save(directory/'CHECK_FAILED.json',evidence);runtime.free_check_pause(evidence,decision)
 def settle(future,info):
  spec,r,directory=info
  try:cap=future.result()
  except BaseException as exc:cap={'status':0,'complete':False,'raw_base64':'','error_class':type(exc).__name__}
  raw=base64.b64decode(cap['raw_base64'],validate=True);cap={**cap,'request_id':r['id'],'payload_sha256':r['payload_sha256'],'raw_sha256':hashlib.sha256(raw).hexdigest()}
  runtime.capture(r['id'],cap)
  try:runtime.settle_http(r['id'],cap)
  except BaseException:
   # If an ambiguous commit already settled, inspect instead of settling twice.
   if runtime.snapshot()['attempts'][r['id']]['outcome'] is None:runtime.settle_unclassified_http(r['id'],cap)
   runtime.stop('unclassified_settlement_failure')
 try:
  while True:
   state=runtime.snapshot();plan=state['meta']['plan'];block=runtime._dispatch_block(state)
   if block and pending:
    done,_=wait(pending,timeout=1,return_when=FIRST_COMPLETED)
    for future in done:settle(future,pending.pop(future))
    continue
   if state['meta']['stop_reasons']:break
   if block:
    pause=runtime.pause_record();key=digest(pause)
    if key!=last_pause:save(run/'pauses'/(key+'.json'),{'pause':pause,'readout':runtime.report()});last_pause=key
    decision=pause_waiter(runtime,run,pause)
    if decision is None:return {'paused':True,'pause':pause,'closed':False}
    # Fresh free checks before accepting a resume; a stop needs no network.
    directory=run/'boundaries'/('resume-'+str(time.time_ns()));validated=False
    try:
     runtime.validate_decision(decision);validated=True
     if decision.get('action')=='resume':boundary(runtime,directory,root=root,package=package,resume_pause_sha256=key)
     runtime.accept_decision(decision,root=root)
     if decision.get('action')=='resume':
      current=runtime.snapshot();done_units=policy.completed_units(current['meta']['plan']['slots'],current['slots'],current['meta']['collection_phase'])
      last_unit=next((u for u in range(1,7) if u not in done_units),None)
    except Exception as exc:
     failed_check('resume',directory,exc,decision if validated else None)
    continue
   complete=policy.completed_units(plan['slots'],state['slots'],state['meta']['collection_phase'])
   unit=next((u for u in range(1,7) if u not in complete),None)
   if unit is None and not state['meta']['recovery_phase']:
    directory=run/'boundaries'/(state['meta']['collection_phase']+'-recovery-'+str(time.time_ns()))
    try:
     evidence=boundary(runtime,directory,root=root,package=package,recovery_phase_check=True)
     runtime.begin_recovery(evidence)
    except Exception as exc:failed_check('recovery_boundary',directory,exc)
    continue
   if unit is None and runtime.phase_final(state):
    if state['meta']['collection_phase']=='ling':break
    directory=run/'boundaries'/('ling-'+str(time.time_ns()))
    try:
     evidence=boundary(runtime,directory,root=root,package=package,ling_phase_check=True);runtime.begin_ling(evidence);last_unit=None
    except Exception as exc:failed_check('ling_boundary',directory,exc)
    continue
   if not state['meta']['recovery_phase'] and unit!=last_unit:
    if unit is not None:
     directory=run/'boundaries'/(state['meta']['collection_phase']+'-unit-'+str(unit)+'-'+str(time.time_ns()))
     try:boundary(runtime,directory,root=root,package=package)
     except Exception as exc:
      failed_check('unit_boundary',directory,exc);continue
    last_unit=unit
   busy={info[0]['provider'] for info in pending.values()};sent=False
   current=runtime.snapshot()
   for spec in plan['slots']:
    if spec['provider'] in busy or not runtime.eligible(current,spec,time.time()):continue
    if runtime._dispatch_block(current):break
    try:r=build_request(runtime,spec,root)
    except ValueError as exc:
     if 'input exceeds reserved cap' in str(exc):runtime.input_bound_pause(spec['id']);break
     raise
    if r is None:continue
    directory=run/'attempts'/r['id'];request_path=directory/'REQUEST.json'
    if request_path.exists():require(read(request_path)==r,'Previously prepared, never-claimed request remains exact')
    else:runtime.store.publish(request_path,r)
    try:runtime.claim(spec['id'],r)
    except PriceCheckFailure as exc:
     require(r['id'] not in runtime.snapshot()['attempts'],'Expired-price transaction rolled back; no intent')
     failed_check('claim_price',run/'boundaries'/('claim-price-'+str(time.time_ns())),exc,slot_id=spec['id']);break
    future=pool.submit(send,r);pending[future]=(spec,r,directory);busy.add(spec['provider']);sent=True
    if len(busy)==3:break
    current=runtime.snapshot()
   if pending:
    done,_=wait(pending,timeout=1,return_when=FIRST_COMPLETED)
    for future in done:settle(future,pending.pop(future))
   elif not sent and not runtime._dispatch_block(runtime.snapshot()):
    current=runtime.snapshot();now=time.time();deadlines=[]
    for spec in plan['slots']:
     slot=current['slots'][spec['id']]
     if (spec['model']==LING)==(current['meta']['collection_phase']=='ling') and slot['state'] in ('pending','replacement_pending',rate.WAITING):
      deadlines.append(current['meta']['provider_cooldown_until'][rate.route(spec)])
      if slot['state']==rate.WAITING and current['meta']['recovery_phase']:
       deadlines.append(current['meta']['recovery_queue'][spec['id']]['eligible_at'])
    future=[t for t in deadlines if t>now]
    require(future,'No eligible slot or future cooldown/recovery deadline')
    sleep(min(30,max(.01,min(future)-now)))
 except BaseException as exc:runtime.stop('execution_failure:'+type(exc).__name__)
 # Drain submitted calls even on control/IO failures. No new claim occurs here.
 for future,info in list(pending.items()):
  try:settle(future,info)
  except BaseException:runtime.stop('drain_capture_or_settlement_failure')
 runtime.recover_uncertain_intents();runtime.close()
 verification=verify_saved(runtime,run);save(run/'VERIFICATION.json',verification);report=runtime.report();save(run/'READOUT.json',report);return report


def launch(go_path,root=ROOT,directory=WORK,retry_path=None):
 root=Path(root);directory=Path(directory)
 require(go_path is not None and Path(go_path).is_file(),'Future single-use owner go record missing; no network')
 require(sys.version_info[:3]==(3,11,13),'Maintained Python 3.11.13')
 run=directory/'execution/batch3-r3';require(not run.exists(),'Consumed run: never relaunch or delete')
 with SharedLease(root) as lease:
  require(not run.exists(),'Consumed run')
  retry_receipt=retry.consume(root,directory,go_path,retry_path,lease)
  initial_go_hash=file_hash(go_path)
  evidence=directory/'launch-preflight'/str(time.time_ns())
  try:
   plan,bindings,go,admission=preflight.run_preflight(root,directory,Path(go_path),evidence)
   require(0<=time.time()-go['go_message_at']<=21600 and admission['fresh_prices']['observed_at']<=time.time()<admission['fresh_prices']['expires_at'],'Age/price immediately before claim of go')
   run.mkdir(parents=True,exist_ok=False);save(run/'GO_CONSUMED.json',{'go':go,'go_file_sha256':file_hash(go_path),'at':time.time(),'preflight_path':str(evidence.relative_to(root))})
  except BaseException as exc:
   save(evidence/'PREFLIGHT_FAILED.json',{'error_class':type(exc).__name__,'paid_calls':0,'go_consumed':run.exists(),'stop_no_automatic_retry':True,'go_file_sha256':initial_go_hash,'execution_preparation_sha256':file_hash(directory/'EXECUTION_PREPARATION.json'),'retry_consumed':retry_receipt is not None});raise
  try:
   save(run/'ADMISSION.json',admission);runtime=NativeRuntime.create_native(run/'book.sqlite',plan,admission,bindings)
  except BaseException as exc:
   save(run/'ADMISSION_FAILED.json',{'error_class':type(exc).__name__,'paid_calls':0,'go_consumed':True});raise
  with runtime.lease(),ProcessPoolExecutor(max_workers=3,mp_context=get_context('spawn')) as pool:
   require(not runtime.snapshot()['attempts'],'New execution only')
   return execute(runtime,run,pool,root=root,package=directory)


def main():
 import argparse,os
 p=argparse.ArgumentParser(description='Batch 3 original-flat fallback; future sealed owner go required')
 p.add_argument('--go',type=Path,required=True);p.add_argument('--log-path',type=Path,required=True);p.add_argument('--retry',type=Path);args=p.parse_args()
 require(args.go.is_file(),'Future single-use owner go missing; no network')
 require(args.log_path.resolve().is_relative_to(WORK.resolve()) and args.log_path.is_file(),'Existing detached log inside preparation directory')
 require(not sys.stdin.isatty() and not sys.stdout.isatty() and not sys.stderr.isatty(),'Detached launch with redirected standard streams required')
 save(args.log_path.parent/('PROCESS-'+str(os.getpid())+'-'+str(time.time_ns())+'.json'),{'pid':os.getpid(),'parent_pid':os.getppid(),'log_path':str(args.log_path.resolve()),'go_path':str(args.go.resolve()),'started_at':time.time(),'required_operator_conditions':['AC power','lid open','double-fork/setsid','caffeinate -i'],'paid_calls_at_record':0})
 print(json.dumps(launch(args.go,**({'retry_path':args.retry} if args.retry else {}))))
if __name__=='__main__':main()
