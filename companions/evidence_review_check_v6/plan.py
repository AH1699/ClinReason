from copy import deepcopy
from companions.comparable_panel_v1.plan import ROOT, judges, wire, require, sha, digest
from companions.evidence_review_v5 import saved_panel
VERSION = 'evidence-review-check-v6'
WORK = ROOT / 'work/evidence-review-check-v6'
MATERIAL = WORK / 'SELECTION.json'
SELECTED = tuple(x['id'] for x in saved_panel.build()['answers'])

def material():
    import json
    return json.loads((ROOT/'work/broader-next-v1/SAVED_DIAGNOSTIC_SELECTION_V6.json').read_bytes())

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
         'inherited_answers': answers, 'material_sha256': sha(data), 'maximum_new_calls': 24,
         'maximum_new_candidate_calls': 0, 'maximum_new_review_calls': 24,
         'proposed_hold_micro': 5000000, 'window_seconds': 14400,
         'coverage': {'planned_criterion_judgments': 24, 'new_judgments': 24},
         'historical_grades_changed': False, 'no_exact_agreement_gate': True,
         'not_full_24_review_gate': False, 'no_successor': True}
    require(len(reviews) == 24 and len(answers) == 12, 'Fixed scope')
    p['plan_sha256'] = sha(p)
    return p

def candidate_body(*args): raise ValueError('No candidate generation')
def review_decision(plan, slot, accepted, outcomes):
    require(plan == build() and slot in plan['review_slots'] and accepted == plan['inherited_answers'], 'Exact saved answers')
    prior = {s['id'] for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
    require(len({r['slot_id'] for r in outcomes}) == len(outcomes) and all(r['slot_id'] in prior for r in outcomes), 'Prior outcomes only')
    if any(r['state'] in ('delivery_uncertain', 'usage_inconsistent', 'unexpected_fees', 'complete_overload_charge_unknown') for r in outcomes): return 'stop_unit'
    return 'eligible_pending_native_guards'
