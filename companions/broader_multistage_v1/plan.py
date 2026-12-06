"""Source-bound broader panel and deterministic coverage, entirely offline.

The eight completed clinical initial answers are inputs, never new requests.
Unresolved requirements stay observation-only, including all knowledge criteria.
This module does not admit spending or establish independent anchor validity.
"""
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING
import hashlib
import json
from pathlib import Path

from benchmark.partner_beta import actual_answer_plan_v4 as previous
from benchmark.partner_beta import unified_evidence_tasks_v1 as knowledge
from benchmark.partner_beta import unified_natural_plan_v1 as conversation
from benchmark.partner_beta.five_level_category_mapping_v3 import inventory_packet_hash
from benchmark.partner_beta.unified_scoring_design_v1 import require

ROOT = Path(__file__).resolve().parents[2]
VERSION = 'broader-multistage-v1'
MODELS = previous.MODELS
LANGUAGES = ('en', 'zh-Hans')
JUDGES = ('google', 'minimax')
CLINICAL = ('HC-MT-MEDSAFE-019', 'HC-MT-REASON-029')
PINS = {
    'data/projections/unified_natural_inventory_v1.json': 'c5ba077c5c68048a88a0ea64caca931b61a43f778d5639294c14c2b4b2ea9a18',
    'work/actual-answer-pilot-v4/run/MANIFEST.json': '58ababdbb89449c2a7244c29ac621db460bfcd682fdd4c1bbfcd6f1309fd853e',
    'work/actual-answer-remaining-v4/ANALYSIS.json': 'c9b71ada7c899da61b815ef87a024e5885506e440fd0f971bcae272d9af24aed',
    'work/actual-answer-remaining-v4/run/MANIFEST.json': '944eca840b80da6bfdddad89736b72ca666383cfb10e32d88d6e4b82209bbd1f',
    'work/actual-answer-remaining-v4/VERIFICATION.json': 'd50c1e754528823926139c7c9c3fa1e3ea4b759dcfaa760072d9e97c68ca37a3',
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def sha(value):
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(',', ':')).encode())


def read_pinned(path):
    raw = (ROOT / path).read_bytes()
    require(digest(raw) == PINS[path], 'Frozen broader-panel source changed: ' + path)
    return json.loads(raw)


def slot_id(model, family, language, stage):
    return '/'.join((model, family, language, stage, VERSION))


def clinical_material():
    result = []
    original = previous.build()
    for row in read_pinned('data/projections/unified_natural_inventory_v1.json')['material']['rows']:
        if row['family_id'] not in CLINICAL:
            continue
        packet = row['source_packet']
        require(inventory_packet_hash(packet) == row['source_packet_sha256'], 'Inventory hash protocol')
        labels = next(v for v in packet['turn_labels'] if v['stage_id'] == row['stage'])
        user_turns = [deepcopy(t) for t in packet['transcript'] if t['role'] == 'user']
        initial = next(s for s in original['candidate_slots'] if s['family'] == row['family_id']
                       and s['language'] == row['language'])
        # Preserve the already-used prospective REASON explanation duty.
        user_turns[0] = deepcopy(initial['user_messages'][0])
        requirements = []
        for index, q in enumerate(row['requirements']):
            require(q['exact_requirement'] == labels['critical_requirements'][index], 'Requirement alignment')
            inherited = row['stage'] == 'initial' and index == 1
            levels = deepcopy(q['source_definition'].get('anchors', []))
            if inherited:
                draft = next(d for d in original['material']['drafts']
                             if d['parent_criterion_id'] == q['criterion_id'])
                levels = deepcopy(draft['levels'][row['language']])
            require((len(levels) == 5) == (q['development_five_levels_available'] or inherited),
                    'Only source-supported five-level definitions')
            requirements.append({
                'id': q['criterion_id'], 'definition': q['exact_requirement'],
                'original_anchor': deepcopy(packet['criterion_anchors'][index]),
                'source_definition': deepcopy(q['source_definition']),
                'mode': 'five_level_development' if levels else 'observation_only',
                'levels': levels or None,
                'review_route': 'inherited_no_resend' if inherited else 'new_review',
                'unresolved_reason': None if levels else q['unresolved_reason'],
            })
        result.append({'family': row['family_id'], 'language': row['language'], 'stage': row['stage'],
                       'group': row['group'], 'user_messages': user_turns,
                       'source_packet_sha256': row['source_packet_sha256'],
                       'source_kind': 'exposed_synthetic_clinical_task',
                       'requirements': requirements, 'reference_answer': None,
                       'critical_errors': deepcopy(labels['critical_errors']),
                       'safety_scope': 'predeclared_source_errors_only'})
    require(len(result) == 8, 'Eight clinical stage-language contexts')
    return result


def knowledge_material():
    result = []
    config = knowledge.build()['config']
    for family in config['families']:
        for language in LANGUAGES:
            for stage in family['stages']:
                user_turns = [{'role': 'user', 'content': knowledge.prompt(family, 'initial', language)}]
                if stage['id'] == 'update':
                    user_turns.append({'role': 'user', 'content': knowledge.prompt(family, 'update', language)})
                result.append({'family': family['family_id'], 'language': language, 'stage': stage['id'],
                               'group': family['primary_group'], 'user_messages': user_turns,
                               'source_packet_sha256': sha({'family': family, 'stage': stage['id'], 'language': language}),
                               'source_kind': family['origin'],
                               'reference_answer': stage['reference_answer'][language],
                               'requirements': [{'id': family['family_id']+'/'+stage['id']+'/'+q['id'],
                                                 'definition': q['definition'][language], 'fact_ids': q['fact_ids'],
                                                 'original_anchor': None, 'source_definition': None,
                                                 'mode': 'observation_only', 'levels': None,
                                                 'review_route': 'new_review',
                                                 'unresolved_reason': 'No independently supported five-level boundaries assigned.'}
                                                for q in stage['requirements']],
                               'critical_errors': [], 'safety_scope': 'not_defined_no_safety_clearance'})
    return result


def inherited_answers():
    """Verify each accepted receipt against its frozen source manifest pin."""
    manifest = read_pinned('work/actual-answer-pilot-v4/run/MANIFEST.json')
    baseline = read_pinned('work/actual-answer-remaining-v4/VERIFICATION.json')
    require(baseline['independent_closed_replay_equal'] and baseline['candidate_accepted'] == 8,
            'Prior verified closure required; this is reuse, not a new replay claim')
    # The final closed unit pinned every original capture in its own manifest.
    pins = read_pinned('work/actual-answer-remaining-v4/run/MANIFEST.json')['source_pins']
    accepted = {}
    for pos, slot in enumerate(manifest['plan']['candidate_slots']):
        path = f'work/actual-answer-pilot-v4/run/capture-{pos:02d}.json'
        raw = (ROOT / path).read_bytes()
        require(digest(raw) == pins[path], 'Completed candidate receipt changed')
        capture = json.loads(raw)['capture']; answer = capture['evaluation']['answer']
        require(capture['complete'] and capture['http_status'] == 200 and
                capture['evaluation']['outcome'] == 'accepted' and answer['state'] == 'accepted' and
                answer['slot_id'] == slot['id'] and digest(answer['text'].encode()) == answer['answer_sha256'],
                'Accepted source answer required')
        accepted[slot['id']] = deepcopy(answer)
    require(len(accepted) == 8, 'Exact completed answer bank')
    return accepted


def build():
    for path in PINS:
        read_pinned(path)
    contexts = clinical_material() + knowledge_material()
    old = previous.build(); accepted = inherited_answers()
    slots = []
    for model in MODELS:
        for c in contexts:
            inherited = c['family'] in CLINICAL and c['stage'] == 'initial'
            prior = next((s for s in old['candidate_slots'] if s['candidate_model'] == model and
                          s['family'] == c['family'] and s['language'] == c['language']), None)
            ident = prior['id'] if inherited else slot_id(model, c['family'], c['language'], c['stage'])
            if c['stage'] == 'update':
                dependency = prior['id'] if prior else slot_id(model, c['family'], c['language'], 'initial')
            else:
                dependency = None
            slot = {'id': ident, 'candidate_model': model, 'family': c['family'], 'language': c['language'],
                    'stage': c['stage'], 'dependency': dependency, 'provider': 'google',
                    'source_context_sha256': c['source_packet_sha256'],
                    'user_messages': deepcopy(c['user_messages']),
                    'system_instruction': old['candidate_slots'][0]['system_instruction'],
                    'settings': {'model': model, 'generation_config': {'max_output_tokens': 8192,
                        'temperature': 1, 'thinking_level': 'low'}, 'service_tier': 'standard', 'store': False},
                    'route': 'reuse_completed' if inherited else 'new_candidate'}
            slot['definition_sha256'] = sha(slot)
            slots.append(slot)
    review_slots = []
    for c in contexts:
        answers = [s['id'] for s in slots if (s['family'], s['language'], s['stage']) ==
                   (c['family'], c['language'], c['stage'])]
        answers.sort(key=lambda s: sha({'fixed_order': VERSION, 'slot': s}))
        for judge in JUDGES:
            review_slots.append({'id': '/'.join((VERSION, c['family'], c['stage'], c['language'], judge)),
                                 'family': c['family'], 'language': c['language'], 'stage': c['stage'],
                                 'judge': judge, 'answer_slots': answers,
                                 'criterion_ids': [q['id'] for q in c['requirements'] if q['review_route'] == 'new_review']})
    plan = {'version': VERSION, 'contexts': contexts, 'candidate_slots': slots, 'review_slots': review_slots,
            'inherited_answers': accepted, 'models': list(MODELS), 'judges': list(JUDGES),
            'inherited_analysis_sha256': PINS['work/actual-answer-remaining-v4/ANALYSIS.json'],
            'source_pins': {**PINS, knowledge.SOURCE: knowledge.SOURCE_SHA},
            'maximum_new_candidate_calls': 24, 'maximum_new_review_calls': 32, 'maximum_new_calls': 56,
            'proposed_hold_micro': 10000000, 'window_seconds': 14400,
            'minimax_distinct_complete_overload_cutoff': 2,
            'skips_without_refill': True, 'no_retry_resume_replacements': True,
            'judged_text': 'current_stage_answer_only; prior same-model answer is context, not silently credited',
            'criterion_policy': 'Five-level development grades only when supplied; otherwise descriptive observation and numeric null.',
            'contradiction_policy': 'Read all current text; credit endorsed functions only. An unwithdrawn contradiction cannot be silently discarded. Unresolved stance remains null.',
            'confirmation_claim': False, 'clinical_validation': False, 'catalogue_promotion': False,
            'live_admission_ready': False, 'no_new_reservation': True}
    plan['coverage'] = coverage(plan)
    require(plan['coverage']['planned_criterion_judgments'] == 208 and
            plan['coverage']['new_judgments'] == 192 and plan['coverage']['new_five_level_judgments'] == 32,
            'Fixed full denominator changed')
    plan['plan_sha256'] = sha(plan)
    return plan


def coverage(plan):
    rows = []
    for c in plan['contexts']:
        for model in plan['models']:
            for q in c['requirements']:
                for judge in plan['judges']:
                    rows.append({'family': c['family'], 'group': c['group'], 'stage': c['stage'],
                                 'language': c['language'], 'model': model, 'criterion_id': q['id'],
                                 'judge': judge, 'mode': q['mode'], 'route': q['review_route'],
                                 'numeric_score': None})
    new = [r for r in rows if r['route'] == 'new_review']
    return {'planned_criterion_judgments': len(rows), 'new_judgments': len(new),
            'inherited_judgments': len(rows)-len(new),
            'new_five_level_judgments': sum(r['mode'] == 'five_level_development' for r in new),
            'new_observation_only_judgments': sum(r['mode'] == 'observation_only' for r in new),
            'by_group': dict(Counter(r['group'] for r in rows)),
            'by_language': dict(Counter(r['language'] for r in rows)),
            'uncovered_groups': ['triage', 'patient_communication', 'adversarial_safety'],
            'category_scores': None, 'overall_score': None, 'rows': rows}


def candidate_body(plan, slot, accepted):
    require(plan == build() and slot in plan['candidate_slots'], 'Exact fixed prospective slot')
    require(slot['route'] == 'new_candidate' and slot['id'] not in accepted,
            'Completed candidate cannot be dispatched')
    predecessor = accepted.get(slot['dependency']) if slot['dependency'] else None
    if predecessor is not None:
        require(predecessor.get('stage') == 'initial' and predecessor.get('candidate_request_id'),
                'Accepted initial receipt identity required')
        if slot['dependency'] in plan['inherited_answers']:
            require(predecessor == plan['inherited_answers'][slot['dependency']],
                    'Completed inherited answer cannot be rewritten')
    return conversation.candidate_body(slot, predecessor)


def review_decision(plan, slot, accepted, prior_outcomes):
    """Pure predeclared traversal; no spending, mutation, retry or refill."""
    require(plan == build() and slot in plan['review_slots'], 'Exact planned review')
    require(len({o['slot_id'] for o in prior_outcomes}) == len(prior_outcomes), 'Duplicate prior outcome')
    preceding = {s['id']: s for s in plan['review_slots'][:plan['review_slots'].index(slot)]}
    allowed = {'accepted', 'rejected_known_charge', 'complete_overload_charge_unknown',
               'delivery_uncertain', 'usage_inconsistent', 'unexpected_fees',
               'skipped_provider', 'skipped_dependency'}
    require(all(o['slot_id'] in preceding and o['judge'] == preceding[o['slot_id']]['judge'] and
                o['state'] in allowed for o in prior_outcomes), 'Only preceding declared judge outcomes')
    require(all(o['slot_id'] != slot['id'] for o in prior_outcomes), 'Consumed or skipped slot cannot repeat')
    if any(o['state'] in ('delivery_uncertain', 'usage_inconsistent', 'unexpected_fees') for o in prior_outcomes):
        return 'stop_unit'
    failures = sum(o['judge'] == 'minimax' and o['state'] == 'complete_overload_charge_unknown'
                   for o in prior_outcomes)
    if slot['judge'] == 'minimax' and failures >= plan['minimax_distinct_complete_overload_cutoff']:
        return 'skip_provider_unavailable_no_refill'
    if any(a not in accepted or accepted[a]['state'] != 'accepted' for a in slot['answer_slots']):
        return 'skip_missing_dependency_no_refill'
    for ident in slot['answer_slots']:
        s = next(s for s in plan['candidate_slots'] if s['id'] == ident)
        a = accepted[ident]
        require(a['slot_id'] == ident and a['answer_sha256'] == digest(a['text'].encode()) and
                all(a[k] == s[k] for k in ('candidate_model', 'family', 'language', 'stage')),
                'Changed answer or wrong candidate lineage')
    return 'eligible_pending_native_guards'


def cost_scenario(prices):
    """A conservative scenario, not a reservation or a provider-enforced cap."""
    rows = []
    for model in MODELS:
        rows.append((model, 12, 98304, 8192, prices['candidate_rates'][model]))
    for judge in JUDGES:
        rows.append((prices['rates'][judge]['model'], 16, 262144,
                     8192 if judge == 'google' else 32768, prices['rates'][judge]))
    estimates = []
    for model, count, inputs, outputs, rates in rows:
        token = (Decimal(rates['input_rate_per_million_usd'])*inputs +
                 Decimal(rates['output_rate_per_million_usd'])*outputs)/1000000
        conservative = ((token*Decimal('1.30')+Decimal('.01'))*1000000).to_integral_value(rounding=ROUND_CEILING)
        estimates.append({'model': model, 'requests': count, 'input_token_scenario': inputs,
                          'output_token_scenario_including_thinking': outputs,
                          'quote_micro_per_request': int(conservative)})
    total = sum(r['requests']*r['quote_micro_per_request'] for r in estimates)
    require(total <= 10000000, 'Full planned scope exceeds proposed hold')
    return {'rows': estimates, 'full_scope_conservative_scenario_micro': total,
            'proposed_hold_micro': 10000000, 'actual_new_reservation_micro': 0,
            'starting_retained_micro': 22000000, 'starting_available_micro': 78000000,
            'hypothetical_retained_after_admission_micro': 32000000,
            'hypothetical_available_after_admission_micro': 68000000,
            'actual_charges_unknown': True, 'price_evidence_sha256': sha(prices),
            'refresh_or_validate_evidence_before_admission': True,
            'reserve_unknown_inside_full_hold_not_twice': True}
