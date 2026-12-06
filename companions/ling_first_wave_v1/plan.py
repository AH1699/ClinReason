from copy import deepcopy
from companions.comparable_panel_v1.plan import ROOT,judges,wire,require,sha,digest
from companions.ling_candidate_v1 import plan as source,bridge as router
VERSION='ling-first-wave-v1';WORK=ROOT/'work/ling-first-wave-v1'
def bank():return source.read(ROOT/'work/broader-bank-v1/BANK.json')
def profiles():return [source.profile()]
def profile(model):
 p=source.profile();require(model==p['model'],'Only Ling');return p
def verify_profiles():source.verify_sources()
def family(ident):
 if False:
  m=source.read(ROOT/'work/broader-smoke-policy-v1/MATERIAL.json');return {'id':ident,'category':'pipeline_smoke','critical_domain':'nonclinical','prompts':m['prompts'],'rubrics':m['rubrics'],'rubric':m['rubrics']['en']}
 return next(f for f in bank()['families'] if f['id']==ident)
def reporting_bank():return {'families':[family('broader-policy-connectivity-smoke')]}
def build():
 p=deepcopy(source.read(ROOT/'work/ling-roster-v1/FIRST_WAVE_CATCHUP_PLAN.json'))
 p.update(version=VERSION,inherited_answers={},maximum_new_candidate_calls=12,maximum_new_review_calls=24,proposed_hold_micro=4910000,window_seconds=14400,coverage={'planned_criterion_judgments':24,'new_judgments':24},bank_sha256=sha(bank()),not_scored_benchmark=False)
 p.pop('plan_sha256',None);p['plan_sha256']=sha(p);return p
def candidate_request(plan,slot,evidence,now):
 require(plan==build() and slot in plan['candidate_slots'],'Fixed Ling source task')
 r=router.compile_request(slot['profile'],{k:slot[k] for k in ('id','family','language')},slot['system_instruction'],slot['prompt'],now)
 return {**r,'slot_id':slot['id'],'family':slot['family'],'language':slot['language'],'stage':'single','openrouter_request':r}
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Fixed review')
 if any(x['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for x in outcomes):return 'stop_unit'
 return 'eligible_pending_native_guards' if all(x in accepted for x in slot['answer_slots']) else 'skip_missing_dependency_no_refill'
