from copy import deepcopy
from companions.comparable_panel_v1.plan import ROOT, judges, wire, require, sha, digest
from companions.evidence_review_v5 import saved_panel
VERSION = 'evidence-review-pilot-v5'
WORK = ROOT / 'work/evidence-review-pilot-v5'
MATERIAL = WORK / 'SELECTION.json'
SELECTED = ('b5-a12', 'b5-a32', 'b5-a29', 'b2-a28')

def material():
    all_items = saved_panel.build()['answers']
    return {'version': VERSION, 'answers': [next(x for x in all_items if x['id'] == i) for i in SELECTED],
            'hypotheses_host_only': True, 'subset_of_12_answer_design': True}

def build():
    data = material(); candidates = []; reviews = []; answers = {}
    for item in data['answers']:
        p = item['packets']['google']['packet']['parent']
        path, original = saved_panel.parent_for(item['batch'], item['candidate_position'], 'google')
        import json
        slot = json.loads(path.read_bytes())['compiled_review']['slot']
        cap = ROOT / f"work/broader-batch-{item['batch']}/run/capture-{item['candidate_position']:02}.json"
        a = json.loads(cap.read_bytes())['capture']['evaluation']['answer']
        ident = VERSION + '/' + item['id']
        candidates.append({'id': ident, 'family': slot['family'], 'group': slot['group'],
            'language': slot['language'], 'stage': 'single', 'dependency': None,
            'provider': 'saved', 'candidate_model': a['candidate_model'], 'route': 'inherited', 'selection_id': item['id']})
        answers[ident] = {**deepcopy(a), 'slot_id': ident, 'original_slot_id': a['slot_id'],
                         'source_capture': str(cap.relative_to(ROOT)), 'source_capture_sha256': saved_panel.sha(cap)}
        for judge in ('google', 'minimax'):
            reviews.append({'id': ident + '/' + judge, 'family': slot['family'], 'group': slot['group'],
                'language': slot['language'], 'stage': 'single', 'judge': judge,
                'answer_slots': [ident], 'criterion_ids': slot['criterion_ids'], 'selection_id': item['id']})
    p = {'version': VERSION, 'candidate_slots': candidates, 'review_slots': reviews,
         'inherited_answers': answers, 'material_sha256': sha(data), 'maximum_new_calls': 8,
         'maximum_new_candidate_calls': 0, 'maximum_new_review_calls': 8,
         'proposed_hold_micro': 2000000, 'window_seconds': 3600,
         'coverage': {'planned_criterion_judgments': 8, 'new_judgments': 8},
         'historical_grades_changed': False, 'no_exact_agreement_gate': True,
         'not_full_24_review_gate': True, 'no_successor': True}
    require(len(reviews) == 8 and len(answers) == 4, 'Fixed scope')
    p['plan_sha256'] = sha(p)
    return p

def candidate_body(*args): raise ValueError('No candidate generation')
def review_decision(plan, slot, accepted, outcomes):
    require(plan == build() and slot in plan['review_slots'] and accepted == plan['inherited_answers'], 'Exact saved answers')
    prior = {s['id'] for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
    require(len({r['slot_id'] for r in outcomes}) == len(outcomes) and all(r['slot_id'] in prior for r in outcomes), 'Prior outcomes only')
    if any(r['state'] in ('delivery_uncertain', 'usage_inconsistent', 'unexpected_fees', 'complete_overload_charge_unknown') for r in outcomes): return 'stop_unit'
    return 'eligible_pending_native_guards'
