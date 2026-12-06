"""One explicitly selected fixed unit of the authorized remaining batch."""
from copy import deepcopy
import os
from companions.comparable_panel_v1.plan import ROOT, judges, wire, require, sha, digest
from companions.large_batch1_preparation_v1 import plan as preparation
from companions.openrouter_candidate_v1 import native_candidate
from companions.openrouter_candidate_v2 import bridge as router
from companions.ling_candidate_v1 import bridge as ling

INDEX = int(os.environ.get('CLINREASON_BATCH1_UNIT', '5'))
require(5 <= INDEX <= 15, 'One of unadmitted original units5–15 required')
BASE = ROOT/'work/large-batch1-v1'
WORK = BASE/f'unit-{INDEX:02d}'
VERSION = f'large-batch1-unit-{INDEX:02d}-v1'
PREP = ROOT/'work/large-batch1-preparation-v1'
read = preparation.read
DEFERRED_MODELS = ('deepseek/deepseek-v4-pro-0813',)
AVAILABILITY = ROOT/'work/large-batch1-runtime-v4/PROVIDER_DEFERRAL.json'


def bank(): return read(ROOT/'work/broader-bank-v1/BANK.json')
def family(ident): return next(f for f in bank()['families'] if f['id'] == ident)
def profiles(): return read(PREP/'PROFILES.json')
def profile(model): return next(p for p in profiles() if p['model'] == model)
def adapter(model): return ling if model == 'inclusionai/ling-3.1-flash' else router


def verify_profiles():
    master = read(BASE/'MASTER_PLAN.json')
    for path, expected in master['source_pins'].items():
        require(preparation.digest(ROOT/path) == expected, 'Prepared source changed: '+path)
    require(read(BASE/'OWNER_SCOPE.json')['available_cap_micro'] == 300000000, 'Exact owner cap')
    require(master['budget']['aggregate_hold_micro'] + 27950000 == 250700000 <= 300000000, 'Funded aggregate scope')
    policy = read(AVAILABILITY)
    require(policy['model'] == DEFERRED_MODELS[0] and policy['no_paid_deepseek_probe'] and policy['no_final_resolution_claim'], 'Exact temporary deferral policy')
    for path, expected in policy['evidence_sha256'].items():
        require(preparation.digest(ROOT/path) == expected, 'Provider failure evidence changed')


def build():
    master = read(BASE/'MASTER_PLAN.json')
    p = deepcopy(master['units'][INDEX-1])
    require(p['unit'] == VERSION and len(p['candidate_slots']) == 28 and len(p['review_slots']) == 56, 'Fixed unit scope')
    consumed = {tuple(key) for key in master['completed_task_keys']}
    for slot in p['candidate_slots']:
        require(preparation.task_key(slot) not in consumed, 'Completed task cannot be regenerated')
    p.update(version=VERSION, inherited_answers={}, maximum_new_candidate_calls=28, maximum_new_review_calls=56,
             proposed_hold_micro=14850000, coverage={'planned_criterion_judgments':56,'new_judgments':56},
             bank_sha256=sha(bank()), not_scored_benchmark=False, counted_once_in_large_batch=1)
    p['deferred_candidate_models'] = list(DEFERRED_MODELS)
    p['provider_deferral_sha256'] = preparation.digest(AVAILABILITY)
    p['plan_sha256'] = sha(p)
    return p


def candidate_request(plan, slot, evidence, now):
    require(plan == build() and slot in plan['candidate_slots'], 'Exact prepared task')
    short = {k:slot[k] for k in ('id','family','language')}
    if slot['provider'] == 'openrouter':
        r = adapter(slot['candidate_model']).compile_request(slot['profile'], short, slot['system_instruction'], slot['prompt'], now)
        return {**r, 'slot_id':slot['id'], 'family':slot['family'], 'language':slot['language'], 'stage':'single', 'openrouter_request':r}
    return native_candidate.compile_request(slot['profile'], short, slot['system_instruction'], slot['prompt'], evidence, now)


def review_decision(plan, slot, accepted, outcomes):
    require(plan == build() and slot in plan['review_slots'], 'Exact prepared review')
    if any(x['state'] in ('delivery_uncertain','usage_inconsistent','unexpected_fees') for x in outcomes): return 'stop_unit'
    return 'eligible_pending_native_guards' if all(x in accepted for x in slot['answer_slots']) else 'skip_missing_dependency_no_refill'
