from copy import deepcopy
import json
from companions.comparable_panel_v1.plan import ROOT, judges, wire, require, sha, digest
VERSION='six-category-completion-v1'
WORK=ROOT/'work/six-category-completion-v1'
def material():return json.loads((WORK/'MATERIAL.json').read_bytes())
def build():
 d=json.loads((WORK/'SAVED_INPUTS.json').read_bytes());d.pop('source_sha256')
 d.update(version=VERSION,material_sha256=sha(material()),maximum_new_calls=96,maximum_new_candidate_calls=0,maximum_new_review_calls=96,proposed_hold_micro=20000000,window_seconds=14400,coverage={'planned_criterion_judgments':96,'new_judgments':96})
 require(len(d['candidate_slots'])==48 and len(d['review_slots'])==96,'Fixed saved scope');d['plan_sha256']=sha(d);return d
def review_decision(plan,slot,accepted,outcomes):
 require(plan==build() and slot in plan['review_slots'] and accepted==plan['inherited_answers'],'Exact saved answers')
 return 'stop_unit' if any(r['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for r in outcomes) else 'eligible_pending_native_guards'
