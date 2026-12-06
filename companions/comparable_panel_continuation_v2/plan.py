from companions.comparable_panel_v1.plan import *
from companions.comparable_panel_v1 import plan as parent
WORK=ROOT/'work/comparable-panel-v1/continuation'
def build():
 p=parent.build();p['review_slots']=p['review_slots'][1:];p.update(maximum_new_calls=75,maximum_new_review_calls=67,proposed_hold_micro=20000000,coverage={'planned_criterion_judgments':120,'new_judgments':67},continuation='verified75never-dispatched; originalfirstrequest excluded asunknown')
 p.pop('plan_sha256');p['plan_sha256']=sha(p);return p

def candidate_body(plan,slot,accepted):
 require(plan==build() and slot in plan['candidate_slots'] and slot['id'] not in accepted,'Exact new candidate')
 s=slot['settings'];return {'model':s['model'],'messages':[{'role':'system','content':slot['system_instruction']},{'role':'user','content':slot['prompt']}],'temperature':s['temperature'],'max_completion_tokens':s['max_completion_tokens'],'thinking':deepcopy(s['thinking']),'reasoning_split':s['reasoning_split']}

def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Exact planned review')
 prior={s['id'] for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
 require(len({r['slot_id'] for r in outcomes})==len(outcomes) and all(r['slot_id'] in prior for r in outcomes),'Only prior outcomes')
 if any(r['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for r in outcomes):return 'stop_unit'
 if slot['judge']=='minimax' and sum(r['judge']=='minimax' and r['state']=='complete_overload_charge_unknown' for r in outcomes)>=2:return 'skip_provider_unavailable_no_refill'
 if any(i not in accepted for i in slot['answer_slots']):return 'skip_missing_dependency_no_refill'
 for ident in slot['answer_slots']:
  a=accepted[ident];s=next(x for x in plan['candidate_slots'] if x['id']==ident)
  require(a['state']=='accepted' and a['slot_id']==ident and a['answer_sha256']==digest(a['text'].encode()) and all(a[k]==s[k] for k in ('family','language','stage','candidate_model')),'Exact lineage')
 return 'eligible_pending_native_guards'
