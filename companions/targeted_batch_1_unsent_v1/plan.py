"""Exactly the 33 verified-unsent original reviews; no regenerated answers."""
from copy import deepcopy
from companions.targeted_coverage_batch_1.plan import *
from companions.targeted_coverage_batch_1 import plan as origin
import json
VERSION='targeted-batch-1-unsent-v1'
WORK=ROOT/'work/targeted-batch-1-unsent-v1'
def build():
 p=deepcopy(origin.build());p.pop('plan_sha256',None)
 p.update(version=VERSION,review_slots=p['review_slots'][3:],inherited_answers=json.loads((ROOT/'work/targeted-coverage-batch-1/CLOSEOUT.json').read_bytes())['accepted_answers'],maximum_new_calls=33,maximum_new_candidate_calls=0,maximum_new_review_calls=33,proposed_hold_micro=7000000)
 p['coverage']={'planned_criterion_judgments':33,'new_judgments':33};p['origin_positions']=list(range(21,54));p['plan_sha256']=sha(p);return p
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'],'Exact unsent review scope')
 return origin.review_decision(origin.build(),slot,accepted,outcomes)
