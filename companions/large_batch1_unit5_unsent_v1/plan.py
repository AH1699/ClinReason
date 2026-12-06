"""Original Unit5 proven-unsent slots, excluding protected UNKNOWN0 reviews."""
from copy import deepcopy
import os
assert os.environ.get('CLINREASON_BATCH1_UNIT') == '5'
from companions.large_batch1_v4 import plan as original
from companions.comparable_panel_v1.plan import ROOT, judges, wire, require, sha, digest
from companions.large_batch1_preparation_v1 import plan as preparation

BASE = ROOT / 'work/large-batch1-v1'
WORK = ROOT / 'work/large-batch1-unit5-unsent-v1'
ORIGIN = BASE / 'unit-05'
VERSION = 'large-batch1-unit-05-unsent-v1'
PREP = original.PREP
POSITIONS = tuple(p for p in range(1, 84) if p not in (6, 7, 20, 21, 28, 29, 40, 41, 42, 43, 68, 69, 70, 71))
HOLD = 12340000
read = preparation.read
bank, family, profiles, profile, adapter = original.bank, original.family, original.profiles, original.profile, original.adapter


def original_plan():
    p = read(ORIGIN / 'run/MANIFEST.json')['plan']
    require(p == original.build(), 'Original frozen Unit5 plan changed')
    return p


def verify_profiles():
    original.verify_profiles()
    require(250700000 + HOLD == 263040000 <= 300000000, 'Whole milestone funded')
    proof = read(WORK / 'SOURCE_PROOF.json')
    require(preparation.digest(WORK / 'SOURCE_REQUESTS.json') == proof['source_requests_sha256'], 'Frozen known request source changed')
    for path, expected in proof['source_sha256'].items():
        require(preparation.digest(ROOT / path) == expected, 'Origin source changed')


def build():
    old = original_plan()
    saved = read(ORIGIN / 'CLOSEOUT.json')
    p = {'version': VERSION, 'unit': VERSION,
         'candidate_slots': [deepcopy(old['candidate_slots'][pos]) for pos in POSITIONS if pos < 28],
         'review_slots': [deepcopy(old['review_slots'][pos - 28]) for pos in POSITIONS if pos >= 28],
         'inherited_answers': deepcopy(saved['accepted_answers']),
         'maximum_new_candidate_calls': 23, 'maximum_new_review_calls': 46, 'maximum_new_calls': 69,
         'window_seconds': 14400, 'proposed_hold_micro': HOLD,
         'coverage': {'planned_criterion_judgments': 46, 'new_judgments': 46},
         'bank_sha256': sha(bank()), 'not_scored_benchmark': False, 'counted_once_in_large_batch': 1,
         'origin_unit': old['unit'], 'origin_positions': list(POSITIONS),
         'source_requests_sha256': preparation.digest(WORK / 'SOURCE_REQUESTS.json'),
         'source_proof_sha256': preparation.digest(WORK / 'SOURCE_PROOF.json'),
         'unknown0_preserved': True, 'excluded_missing_answer_review_positions': [28, 29], 'provider_deferred_candidate_positions':[6,7,20,21], 'provider_deferred_review_positions':[40,41,42,43,68,69,70,71]}
    require(len(p['inherited_answers']) == 0 and len(p['candidate_slots']) == 23 and len(p['review_slots']) == 46, 'Exact scope')
    p['plan_sha256'] = sha(p)
    return p


def review_decision(plan, slot, accepted, outcomes):
    require(plan == build() and slot in plan['review_slots'], 'Exact proven-unsent review')
    if any(x['state'] in ('delivery_uncertain', 'usage_inconsistent', 'unexpected_fees') for x in outcomes):
        return 'stop_unit'
    return 'eligible_pending_native_guards' if all(x in accepted for x in slot['answer_slots']) else 'skip_missing_dependency_no_refill'
