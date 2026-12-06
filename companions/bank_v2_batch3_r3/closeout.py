"""Explicit owner-instructed dead-run closeout only; no sender, checks or claims."""
import base64,hashlib,json,time
from pathlib import Path
from .common import *
from .native import NativeRuntime
from .launcher import verify_saved
from companions.bank_v2_m5.release_registry import SharedLease


def closeout(run,instruction_path,root=ROOT,package=WORK):
 run=Path(run);root=Path(root);package=Path(package)
 require(instruction_path is not None and Path(instruction_path).is_file(),'Explicit owner closeout instruction required')
 instruction=read(instruction_path)
 require(instruction.get('owner_closeout') is True and instruction.get('action')=='closeout_only' and type(instruction.get('owner_evidence')) is str and instruction['owner_evidence'].strip(),'Owner instruction for offline closeout only')
 require(type(instruction.get('message_at')) in (float,int) and 0<instruction['message_at']<=time.time(),'Actual owner instruction time')
 require(run.resolve()==local(root,instruction['run_path']) and (run/'book.sqlite').is_file(),'Existing bound run only')
 runtime=NativeRuntime(run/'book.sqlite')
 # Both locks are nonblocking. A live executor (including a paused one) refuses.
 # Nothing is consumed/written until both leases have been acquired.
 with SharedLease(root),runtime.lease():
  state=runtime.snapshot();runtime.verify()
  require(state['meta']['plan']==read(package/'PLAN.json'),'Exact unchanged Batch 3 plan')
  require(instruction.get('plan_sha256')==state['meta']['plan_hash'] and instruction.get('go_sha256')==state['meta']['admission']['go_sha256'],'Closeout instruction binds plan and consumed go')
  consumed=run/'CLOSEOUT_OWNER.json'
  if consumed.exists():require(read(consumed)==instruction,'One closeout instruction, no substitution')
  else:
   require(instruction.get('book_sha256')==file_hash(run/'book.sqlite'),'Owner instruction binds dead-run book bytes')
   save(consumed,instruction)
  unresolved=[];captures={}
  for ident,a in state['attempts'].items():
   if a['outcome'] is not None:continue
   unresolved.append(ident);directory=run/'attempts'/ident;request_path=directory/'REQUEST.json'
   if not request_path.exists():
    runtime.store.publish(request_path,a['request'])
    save(directory/'REQUEST_RECONSTRUCTED.json',{'from':'durable dispatch intent','owner_instruction_sha256':digest(instruction),'no_send':True})
   require(read(request_path)==a['request'],'Saved request exact durable intent')
   cap_path=directory/'HTTP_CAPTURE.json'
   if cap_path.exists():
    cap=read(cap_path);raw=base64.b64decode(cap['raw_base64'],validate=True)
    require(cap['request_id']==ident and cap['payload_sha256']==a['request']['payload_sha256'] and cap['raw_sha256']==hashlib.sha256(raw).hexdigest(),'Unsettled capture belongs to durable intent')
    captures[ident]=runtime.store.put(cap)
  if not state['meta']['closed']:
   with runtime._transaction() as (_,s):
    for ident in unresolved:
     a=s['attempts'][ident];require(a['outcome'] is None,'No re-settlement')
     if ident in captures:a.update(http_capture_sha256=captures[ident]['$cas_v1'],http_capture_blob=captures[ident])
     a['offline_closeout_instruction_sha256']=digest(instruction)
     runtime._settle(s,ident,'unknown',None,digest({'unreconciled_intent':ident,'owner_closeout':digest(instruction)}),transport_error=True)
    s['meta']['stop_reasons']=sorted(set(s['meta']['stop_reasons']+['owner_instructed_offline_closeout']))
   runtime.close()
  verification={**verify_saved(runtime,run),'offline_closeout_only':True,'network_calls':0,'claims':0,'owner_instruction_sha256':digest(instruction)}
  report=runtime.report()
  for name,value in (('VERIFICATION.json',verification),('READOUT.json',report)):
   path=run/name
   if path.exists():require(read(path)==value,'Existing closeout output must match; never overwrite')
   else:save(path,value)
  return report


def main():
 import argparse
 p=argparse.ArgumentParser(description='Offline closeout only, never resume/send; explicit owner instruction required')
 p.add_argument('--run',type=Path,default=WORK/'execution/batch3-r3');p.add_argument('--owner-instruction',type=Path,required=True)
 args=p.parse_args();print(json.dumps(closeout(args.run,args.owner_instruction)))
if __name__=='__main__':main()
