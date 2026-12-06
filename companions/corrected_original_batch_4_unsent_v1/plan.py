"""Exactly the 67 verified-unsent original reviews; no regenerated answers."""
from copy import deepcopy
from companions.corrected_original_batch_4.plan import *
from companions.corrected_original_batch_4 import plan as origin
import json
VERSION='corrected-original-batch-4-unsent-v1'
WORK=ROOT/'work/corrected-original-batch-4-unsent-v1'
def build():
 p=deepcopy(origin.build());p.pop('plan_sha256',None)
 p.update(version=VERSION,review_slots=p['review_slots'][5:],inherited_answers=json.loads((ROOT/'work/corrected-original-batch-4/CLOSEOUT.json').read_bytes())['accepted_answers'],maximum_new_calls=67,maximum_new_candidate_calls=0,maximum_new_review_calls=67,proposed_hold_micro=14000000)
 p['coverage']={'planned_criterion_judgments':67,'new_judgments':67};p['origin_positions']=list(range(41,108));p['plan_sha256']=sha(p);return p
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Exact unsent review scope')
 return origin.review_decision(origin.build(),slot,accepted,outcomes)
