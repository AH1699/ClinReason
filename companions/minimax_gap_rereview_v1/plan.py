"""Three explicitly requested, distinct single-answer MiniMax reviews; no generation."""
from companions.comparable_panel_v1.plan import *
from companions.comparable_panel_v1 import plan as parent

WORK = ROOT / 'work/minimax-gap-rereview-v1'


def build():
    selection = json.loads((WORK / 'SELECTION.json').read_bytes())
    original = parent.build()
    candidates = []
    reviews = []
    answers = {}
    require(len(selection) == 3, 'Exactly three selected pairs')
    for row in selection:
        candidate = next(deepcopy(s) for s in original['candidate_slots'] if s['id'] == row['answer_slot'])
        require(candidate['route'] == 'inherited' and candidate['language'] == 'en', 'Saved selected English answer only')
        answer = original['inherited_answers'][candidate['id']]
        require(answer['answer_sha256'] == digest(answer['text'].encode()), 'Original answer bytes')
        candidates.append(candidate)
        answers[candidate['id']] = deepcopy(answer)
        slot = deepcopy(row['source_review_slot'])
        require(slot['judge'] == 'google' and slot['answer_slots'] == [candidate['id']], 'Exact Argon single-answer source')
        slot['judge'] = 'minimax'
        slot['id'] = 'minimax-gap-rereview-v1/' + candidate['candidate_model'] + '/' + candidate['family'] + '/en/minimax'
        reviews.append(slot)
    plan = {'version': VERSION, 'material_sha256': digest(MATERIAL.read_bytes()),
            'candidate_slots': candidates, 'review_slots': reviews, 'inherited_answers': answers,
            'maximum_new_calls': 3, 'maximum_new_candidate_calls': 0, 'maximum_new_review_calls': 3,
            'proposed_hold_micro': 500000, 'window_seconds': 3600,
            'coverage': {'planned_criterion_judgments': 3, 'new_judgments': 3},
            'operational_adoption': False, 'source_cases_exposed': True,
            'missing_no_refill': True, 'first_slot_compatibility_stop_on_failure': True,
            'selection_sha256': digest((WORK / 'SELECTION.json').read_bytes()),
            'purpose': 'Requested single-answer protocol sensitivity; preserve historical grades and aggregates'}
    plan['plan_sha256'] = sha(plan)
    return plan


def candidate_body(*args):
    raise ValueError('Answer generation is forbidden in this three-review unit')


def review_decision(plan, slot, accepted, outcomes):
    require(plan == build() and slot in plan['review_slots'], 'Exact planned review')
    prior = {s['id'] for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
    require(len({r['slot_id'] for r in outcomes}) == len(outcomes) and all(r['slot_id'] in prior for r in outcomes), 'Only prior outcomes')
    if any(r['state'] in ('delivery_uncertain', 'usage_inconsistent', 'unexpected_fees', 'complete_overload_charge_unknown') for r in outcomes):
        return 'stop_unit'
    require(set(accepted) == set(plan['inherited_answers']), 'No generation or additional answer')
    require(accepted == plan['inherited_answers'], 'Saved answers unchanged')
    return 'eligible_pending_native_guards'
