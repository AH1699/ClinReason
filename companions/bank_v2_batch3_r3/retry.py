"""One owner-authorized retry of free admission, never of a consumed run/call."""
import time
from pathlib import Path
from .common import *
from companions.bank_v2_m5 import release_registry as registry

def consume(root,directory,go_path,retry_path,lease):
 root=Path(root).resolve();directory=Path(directory);go_path=Path(go_path)
 require(lease.active and lease.root==root and lease.paths==sorted(str(local(root,p)) for p in registry.LOCKS),'Existing shared lease required for retry decision')
 require(not (directory/'execution/batch3-r3').exists(),'Never retry once a run directory exists')
 used=directory/'LAUNCH_RETRY_CONSUMED.json'
 require(not used.exists(),'The one free-preflight retry is consumed; no new attempt')
 failures=sorted((directory/'launch-preflight').glob('*/PREFLIGHT_FAILED.json'))
 if not failures:
  require(retry_path is None,'Retry requires a prior free failure');return None
 require(len(failures)==1 and retry_path is not None and Path(retry_path).is_file(),'Exactly one failed preflight and explicit owner retry record required')
 failure_path=failures[0];failure=read(failure_path)
 require(failure.get('go_consumed') is False and failure.get('paid_calls')==0,'Only a zero-send, unconsumed-go failure may be retried')
 r=read(retry_path);go_hash=file_hash(go_path);prep_hash=file_hash(directory/'EXECUTION_PREPARATION.json')
 require(r.get('owner_authorized') is True and r.get('action')=='retry_free_preflight_once' and type(r.get('owner_evidence')) is str and r['owner_evidence'].strip(),'Explicit owner retry evidence')
 require(local(root,r['failure_receipt_path'])==failure_path.resolve() and r.get('failure_receipt_sha256')==file_hash(failure_path),'Exact failed receipt path/hash')
 require(r.get('execution_preparation_sha256')==failure.get('execution_preparation_sha256')==prep_hash and r.get('go_file_sha256')==failure.get('go_file_sha256')==go_hash,'Same prepared source and unconsumed go; no refreshed timestamp')
 at=r.get('message_at');require(type(at) in (int,float) and 0<=time.time()-at<=21600,'Actual owner retry-message time within six hours')
 receipt={'owner_retry_record_path':str(Path(retry_path).resolve().relative_to(root)),'owner_retry_record_sha256':file_hash(retry_path),'failure_receipt_path':str(failure_path.resolve().relative_to(root)),'failure_receipt_sha256':file_hash(failure_path),'execution_preparation_sha256':prep_hash,'go_file_sha256':go_hash,'consumed_at':time.time(),'paid_calls':0,'go_consumed':False,'meaning':'One additional launch attempt, consumed before its free checks, even if those checks or process fail. No resend, run reuse or further retry.'}
 registry._write_once(used,receipt);return receipt
