"""Exactly the 33 never-dispatched reviews after unit 6's protected cap error."""
from copy import deepcopy
from companions.comparable_panel_v1.plan import ROOT, judges, wire, require, sha, digest
from companions.large_batch1_preparation_v1 import plan as preparation

BASE = ROOT / 'work/large-batch1-v1'
WORK = ROOT / 'work/large-batch1-unit6-unsent-v1'
ORIGIN = BASE / 'unit-06'
VERSION = 'large-batch1-unit-06-unsent-v1'
PREP = ROOT / 'work/large-batch1-price-renewal-v1'
PRICE = PREP/'PRICE_EVIDENCE.json'
GOOGLE_RELEASE = WORK/'GOOGLE_ACCOUNT_RELEASE.json'
POSITIONS = tuple(p for p in range(47,84) if p not in (68,69,70,71))
HOLD = 6070000
read = preparation.read

def bank(): return read(ROOT / 'work/broader-bank-v1/BANK.json')
def family(ident): return next(f for f in bank()['families'] if f['id'] == ident)
def profiles(): return read(PREP / 'PROFILES.json')
def verify_profiles():
    from companions.large_batch1_v6.plan import verify_renewal
    verify_renewal()
    master = read(BASE / 'MASTER_PLAN.json')
    for path, expected in master['source_pins'].items():
        require(preparation.digest(ROOT / path) == expected, 'Prepared source changed: ' + path)
    require(read(BASE / 'OWNER_SCOPE.json')['available_cap_micro'] == 300000000, 'Exact owner cap')
    require(master['budget']['aggregate_hold_micro'] + 40290000 + HOLD == 269110000 <= 300000000, 'Whole milestone and recovery funded')

def require_google_release():
    require(GOOGLE_RELEASE.exists(), 'Google project spending cap restoration must be confirmed before readiness')
    r=read(GOOGLE_RELEASE)
    require(r['owner_confirmed_restoration'] is True and r['provider']=='google', 'Explicit account restoration required')
    require(r['source_message'] and r['confirmed_at']>read(ORIGIN/'GOOGLE_SPEND_CAP_BLOCKER.json')['at'], 'Restoration must follow actual cap failure')
    require(r['overall_clinreason_cap_micro']==300000000 and r['unknown46_retry_authorized'] is False, 'Budget and protected UNKNOWN unchanged')
    return r

def original_plan(): return read(ORIGIN / 'run/MANIFEST.json')['plan']

def build():
    original = original_plan()
    saved = read(ORIGIN / 'CLOSEOUT.json')
    proof = read(WORK / 'SOURCE_REQUESTS.json')
    selected = [deepcopy(original['review_slots'][pos - 28]) for pos in POSITIONS]
    require([r['slot_id'] for r in proof['requests']] == [s['id'] for s in selected], 'Exact selected original slots')
    p = {'version': VERSION, 'unit': VERSION, 'candidate_slots': [], 'review_slots': selected,
         'inherited_answers': deepcopy(saved['accepted_answers']),
         'maximum_new_candidate_calls': 0, 'maximum_new_review_calls': 33, 'maximum_new_calls': 33,
         'window_seconds': 14400, 'proposed_hold_micro': HOLD,
         'coverage': {'planned_criterion_judgments': 33, 'new_judgments': 33},
         'bank_sha256': sha(bank()), 'not_scored_benchmark': False, 'counted_once_in_large_batch': 1,
         'origin_unit': original['unit'], 'origin_positions': list(POSITIONS),
         'source_requests_sha256': preparation.digest(WORK / 'SOURCE_REQUESTS.json'),
         'source_proof_sha256': preparation.digest(WORK / 'SOURCE_PROOF.json'),
         'unknown46_preserved': True, 'no_candidate_regeneration': True}
    require(len(p['inherited_answers']) == 24 and len(selected) == 33, 'Exact original answer coverage')
    p['plan_sha256'] = sha(p)
    return p

def candidate_request(*args): raise ValueError('Recovery forbids candidate generation')

def review_decision(plan, slot, accepted, outcomes):
    require(plan == build() and slot in plan['review_slots'], 'Exact proven-unsent review')
    if any(x['state'] in ('delivery_uncertain', 'usage_inconsistent', 'unexpected_fees') for x in outcomes):
        return 'stop_unit'
    return 'eligible_pending_native_guards' if all(x in accepted for x in slot['answer_slots']) else 'skip_missing_dependency_no_refill'
