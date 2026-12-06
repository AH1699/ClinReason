from companions.targeted_coverage_batch_1.collection import *
from companions.targeted_coverage_batch_1 import collection as origin, plan as original_plan
from . import plan as recovery_plan
def request(plan,template,accepted,prices,now):
 require(plan==recovery_plan.build() and template['kind']=='judge' and template['slot_id'] in {s['id'] for s in plan['review_slots']},'Only exact never-dispatched reviews')
 return origin.request(original_plan.build(),template,accepted,prices,now)
