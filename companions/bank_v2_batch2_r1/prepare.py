"""Write-once unpaid preparation. Uses saved public prices, no network."""
from copy import deepcopy
from .common import *
from . import releases,protection,policy,scoring
from companions.bank_v2_m5 import release_registry as registry

def prepare():
 require(not (WORK/'PLAN.json').exists(),'Consumed write-once preparation')
 require(file_hash(ROOT/REVIEW)==REVIEW_SHA,'Owner-pinned Claude review')
 guard=read(WORK/'HISTORY_GUARD.json')['sha256'];require(all(file_hash(ROOT/p)==h for p,h in guard.items()),'Preserved history drift')
 # Preserve exact candidate wires, templates, unit membership, inputs and bounds.
 for name in ('INPUTS.json','UNIT_MEMBERSHIP.json','CANDIDATE_REQUESTS.json','JUDGE_TEMPLATES.json','PRICES.json','PROFILES.json','JUDGE_SETTINGS.json','BOUNDS.json'):
  with (WORK/name).open('xb') as out:out.write((BASE/name).read_bytes())
 rules=deepcopy(read(BASE/'RULES.json'));rules['version']='batch2-flat-fallback-owner-decisions-r1';rules['judge_pause'].update(E7_residual_at=7,additional_proposed_all_cause_unscored_at=7);rules['judge_pause']['basis']='Owner decision 29 November, before Batch 2; saved pilot rates, Claude review.';rules['any_judge_zero_count']=True
 save(WORK/'RULES.json',rules)
 plan=deepcopy(read(BASE/'PLAN.json'));plan.update(version='batch2-native-plan-r1',offline_only=False,prepared_unpaid=True,rules_sha256=file_hash(WORK/'RULES.json'),unit_membership_sha256=file_hash(WORK/'UNIT_MEMBERSHIP.json'),reviewed_base_plan_sha256=file_hash(BASE/'PLAN.json'))
 save(WORK/'PLAN.json',plan)
 prior=registry.inspect_registry(ROOT);prior_ids=sorted(prior['claim_amounts'])
 r3=deepcopy(read(ROOT/'work/broader-bank-v2/m5-proposal/HOLD_RELEASE_PROPOSAL.json'))
 r3.update(retained_outside_protection_micro=r3['retained_outside_protection_micro']+2*4160544,current_uncommitted_micro=300000000-PROTECTED,protected_after_if_applied_micro=PROTECTED-68305098,uncommitted_after_if_applied_micro=300000000-PROTECTED+68305098)
 # Bind the two later retained ceilings in the outside-protection context.
 for i in (1,2):
  for n in ('READOUT.json','VERIFICATION.json'):
   rel=f'work/broader-bank-v2/m5-engineering/revision-{i}/execution/remeasure/{n}';r3['proof_sources'][rel]=file_hash(ROOT/rel)
 # Only accounting-chain context changes; units/claim/legacy adapter remain exact.
 save(WORK/'release-round3.json',r3);registry.proof(ROOT,WORK/'release-round3.json',admission=True)
 prior_ids.append(r3['claim_id']);before=PROTECTED-r3['amount_micro'];route=[{'proposal':'release-round3.json','adapter':'existing_registry','claim_id':r3['claim_id'],'amount_micro':r3['amount_micro']}]
 for revision in (1,2):
  prefix=f'work/broader-bank-v2/m5-engineering/revision-{revision}/execution/remeasure'
  p={'adapter':'measurement-json-journal-unsent-E8-v1','state':'PROPOSED_UNAPPLIED','disposition':'release','actual_release_micro':0,'donor_book_path':prefix+'/book.sqlite','donor_closed_book_sha256':file_hash(ROOT/prefix/'book.sqlite'),'registry_path':registry.REGISTRY,'required_prior_claim_ids':sorted(prior_ids),'proof_sources':{prefix+'/'+n:file_hash(ROOT/prefix/n) for n in ('book.sqlite','READOUT.json','VERIFICATION.json')}}
  x=releases.journal_proof(ROOT,p);require(len(x['units'])==(19 if revision==1 else 17),'Exactly reviewed never-sent E8s')
  desc={'donor_closed_book_sha256':p['donor_closed_book_sha256'],'disposition':'release','amount_micro':x['amount_micro'],'reservation_keys':sorted(r['reservation_key_sha256'] for r in x['units']),'purpose':'Only never-sent measurement E8; preserve every sent-call reserve margin'}
  p.update(reservations=x['units'],reservation_count=len(x['units']),amount_micro=x['amount_micro'],retained_full_measurement_protection_micro=x['retained_full_measurement_protection_micro'],claim_descriptor=desc,claim_id='batch2-unsent-E8-'+digest(desc),budget_micro={'cap':300000000,'protected_before':before,'protected_after':before-x['amount_micro'],'uncommitted_before':300000000-before,'uncommitted_after':300000000-before+x['amount_micro']})
  name=f'release-measurement-{revision}.json';save(WORK/name,p);releases.proof(ROOT,WORK/name);route.append({'proposal':name,'adapter':'json_journal','claim_id':p['claim_id'],'amount_micro':p['amount_micro']});prior_ids.append(p['claim_id']);before-=p['amount_micro']
 require(before==RETAINED and sum(x['amount_micro'] for x in route)==RELEASE,'Owner route exact')
 save(WORK/'RELEASE_ROUTE.json',{'route':route,'expected_final_claim_ids':sorted(prior_ids),'amount_micro':RELEASE,'protected_before_micro':PROTECTED,'protected_after_if_applied_micro':before,'target_cap_micro':CAP,'currently_applied':False,'registry_before_sha256':file_hash(ROOT/registry.REGISTRY)})
 reconciled=protection.reconcile();save(WORK/'PROVIDER_RECONCILIATION.json',reconciled)
 states={s['id']:{'state':'pending','level':None,'reason':None} for s in plan['slots']}
 save(WORK/'REPORTING_EXAMPLE.json',{'synthetic_pending_only':True,'paid_calls':0,'report':scoring.report(plan['slots'],states)})
 save(WORK/'OWNER_DECISIONS.json',{'date':'2026-11-29','evidence':'Owner message in current ClinReason conversation','review_path':REVIEW,'review_sha256':REVIEW_SHA,'release_route':'Never-sent only, 211 round3 +36 measurement E8 units; no sent margins','release_micro':RELEASE,'target_aggregate_cap_micro':CAP,'judge_pauses':'7 failures in latest50 for both guards/both judges; latching and acknowledgement unchanged','current_active_cap_micro':300000000,'paid_go':False,'applied':False})
 return {'route_units':247,'proposed_release_micro':RELEASE,'target_cap_micro':CAP,'minima_micro':reconciled['confirmed_minimum_micro']}
if __name__=='__main__':
 import json
 print(json.dumps(prepare()))
