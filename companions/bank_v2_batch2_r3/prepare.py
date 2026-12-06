"""Write-once offline preparation manifest; no quote fetch, release, seal or go."""
import ast
from pathlib import Path
from .common import *

UNCHANGED=('PLAN.json','RULES.json','UNIT_MEMBERSHIP.json','INPUTS.json','CANDIDATE_REQUESTS.json','JUDGE_TEMPLATES.json','PRICES.json','PROFILES.json','JUDGE_SETTINGS.json','BOUNDS.json','EXECUTION_BINDINGS.json','REPORTING_EXAMPLE.json','RELEASE_ROUTE.json','release-round3.json','release-measurement-1.json','release-measurement-2.json','ACCOUNT_MINIMA.json','PROVIDER_RECONCILIATION.json','RELEASE_ADAPTER.md')

def source_closure():
 queue=list((ROOT/'companions/bank_v2_batch2_r3').glob('*.py'));seen=set()
 def add(name):
  parts=name.split('.')
  for i in range(1,len(parts)+1):
   p=ROOT.joinpath(*parts[:i])
   if p.with_suffix('.py').is_file():queue.append(p.with_suffix('.py'))
   if (p/'__init__.py').is_file():queue.append(p/'__init__.py')
 while queue:
  path=queue.pop().resolve()
  if path in seen or path.name.startswith('test_') or not path.is_relative_to(ROOT):continue
  seen.add(path);package=list(path.relative_to(ROOT).with_suffix('').parts)[:-1]
  for node in ast.walk(ast.parse(path.read_text())):
   if isinstance(node,ast.Import):
    for alias in node.names:add(alias.name)
   elif isinstance(node,ast.ImportFrom):
    prefix=package[:len(package)-node.level+1] if node.level else []
    base=prefix+(node.module.split('.') if node.module else [])
    if base:add('.'.join(base))
    for alias in node.names:
     if alias.name!='*':add('.'.join(base+[alias.name]))
 return {str(p.relative_to(ROOT)):file_hash(p) for p in sorted(seen)}

def prepare():
 require(not (WORK/'EXECUTION_PREPARATION.json').exists(),'Consumed write-once preparation; preserve history')
 require(file_hash(ROOT/REVIEW)==REVIEW_SHA,'Owner-bound review')
 prior=ROOT/'work/broader-bank-v2/m5-batch2-native-r2'
 for n in UNCHANGED:require((WORK/n).read_bytes()==(prior/n).read_bytes(),'Unchanged reviewed input:'+n)
 guard=read(WORK/'HISTORY_GUARD.json')['sha256']
 for rel,h in guard.items():require(file_hash(ROOT/rel)==h,'Preserved history:'+rel)
 pins=source_closure();source_count=len(pins)
 for name in (*UNCHANGED,'ACCOUNT_MINIMA.json','PROVIDER_RECONCILIATION.json','OWNER_DECISIONS.json','OWNER_GO_REQUIREMENTS.md','RELEASE_ADAPTER.md','HISTORY_GUARD.json','APPLIED_RELEASES.json','GO_MATERIALS.md'):
  p=WORK/name;pins[str(p.relative_to(ROOT))]=file_hash(p)
 for row in read(WORK/'CANDIDATE_REQUESTS.json'):pins[row['path']]=file_hash(ROOT/row['path'])
 for row in read(WORK/'INPUTS.json')['families']:
  for key in ('source','copy'):pins[row[key]]=file_hash(ROOT/row[key])
 pins.update(read(WORK/'PROVIDER_RECONCILIATION.json')['source_pins'])
 for name in ('release-round3.json','release-measurement-1.json','release-measurement-2.json'):
  for rel,h in read(WORK/name)['proof_sources'].items():
   if rel!='work/bank-v2-pilot-capacity-transfers-v1/allocation-authority.sqlite':pins[rel]=h
 pins[REVIEW]=REVIEW_SHA
 require(file_hash(ROOT/PRIOR_ACTIVATION)==PRIOR_ACTIVATION_SHA,'Owner-pinned prior activation')
 pins[PRIOR_ACTIVATION]=PRIOR_ACTIVATION_SHA
 for row in read(WORK/'APPLIED_RELEASES.json')['receipts'].values():pins[row['path']]=row['file_sha256']
 priorprep=read(prior/'EXECUTION_PREPARATION.json');plan=read(WORK/'PLAN.json');bindings=read(WORK/'EXECUTION_BINDINGS.json')
 require(read(WORK/'ACCOUNT_MINIMA.json')['confirmed_minimum_micro']==MINIMA,'Incremental minima only')
 prep={'state':'PREPARED_NOT_AUTHORIZED','phase':PHASE,'source_pins':pins,'plan_sha256':digest(plan),'bindings_sha256':digest(bindings),'confirmed_minimum_micro':MINIMA,'protected_before_micro':PROTECTED,'release_proposed_micro':RELEASE,'retained_after_if_applied_micro':RETAINED,'target_cap_micro':CAP,'maximum_new_hold_micro':734664672,'protection_sources':priorprep['protection_sources'],'go_max_age_seconds':21600,'prior_preparation_path':str((prior/'EXECUTION_PREPARATION.json').relative_to(ROOT)),'prior_preparation_sha256':file_hash(prior/'EXECUTION_PREPARATION.json'),'native_command':'python3.11 -m companions.bank_v2_batch2_r3.launcher --go work/broader-bank-v2/m5-batch2-native-r3/OWNER_GO.json --log-path <detached-log>','closeout_command':'python3.11 -m companions.bank_v2_batch2_r3.closeout --owner-instruction <explicit-owner-instruction>','paid_calls':0,'release_applied_this_revision':False,'existing_releases_reconciled':True,'applied_release_receipt_hashes':read(WORK/'APPLIED_RELEASES.json')['release_receipt_hashes'],'prior_cap_activation_path':PRIOR_ACTIVATION,'prior_cap_activation_sha256':PRIOR_ACTIVATION_SHA,'active_cap_changed':False,'seal':False}
 save(WORK/'EXECUTION_PREPARATION.json',prep)
 return {'source_files':source_count,'preparation_pins':len(pins),'protected_history_files':len(guard),'preparation_sha256':file_hash(WORK/'EXECUTION_PREPARATION.json'),'seal':False}
if __name__=='__main__':
 import json
 print(json.dumps(prepare()))
