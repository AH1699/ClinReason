"""Exactly49 verified-unsent original reviews; no regenerated answers."""
from copy import deepcopy
from companions.corrected_original_batch_5_unsent_v1.plan import *
from companions.corrected_original_batch_5_unsent_v1 import plan as origin
import json
VERSION='corrected-original-batch-5-reviews-v1'
WORK=ROOT/'work/corrected-original-batch-5-reviews-v1'
def build():
 p=deepcopy(origin.build());p.pop('plan_sha256',None)
 p.update(version=VERSION,review_slots=p['review_slots'][23:],inherited_answers=json.loads((ROOT/'work/corrected-original-batch-5-unsent-v1/CLOSEOUT.json').read_bytes())['accepted_answers'],maximum_new_calls=49,maximum_new_candidate_calls=0,maximum_new_review_calls=49,proposed_hold_micro=10000000)
 p['coverage']={'planned_criterion_judgments':49,'new_judgments':49};p['origin_positions']=list(range(59,108));p['plan_sha256']=sha(p);return p
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Exact unsent review scope')
 return origin.review_decision(origin.build(),slot,accepted,outcomes)
