"""After the future seal: real-file offline checks, no go/network/claim/release."""
import json,time
from pathlib import Path
from .common import *
from . import preflight
from companions.bank_v2_m5.release_registry import SharedLease,_write_once

def check(root=ROOT,directory=WORK):
 root=Path(root);directory=Path(directory)
 # Read-only checks under the established lease; only the new receipt is written.
 with SharedLease(root):
  prep,plan,bindings=preflight.verify_preparation(root,directory)
  result=preflight.check_frozen_bindings(prep,plan,bindings,root,directory)
  receipt={**result,'checked_at':time.time()};path=directory/'OFFLINE_SEAL_CHECK.json'
  require(not path.exists(),'Write-once offline check receipt; preserve previous result')
  _write_once(path,receipt)
  return receipt

def main():print(json.dumps(check()))
if __name__=='__main__':main()
