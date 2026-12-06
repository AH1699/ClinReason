"""Prospective evidence-appraisal tasks: offline material, never a grader/runner."""
from copy import deepcopy
from fractions import Fraction
import hashlib
import json
from pathlib import Path

from .unified_scoring_design_v1 import require

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'config/unified_evidence_tasks_v1.json'
SOURCE_SHA = 'e22b4a0a4d52bc4818750d2bdb3720c812e7a31a77527cb7f67e2ecf331dcbf4'
DOCUMENT = 'docs/UNIFIED_EVIDENCE_TASKS_V1.md'


def sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                    separators=(',', ':')).encode()).hexdigest()


def source_oracle(state):
    """Fictional supplied registry only, not clinical guideline appraisal."""
    require(state['registry_complete'] is False, 'Do not claim a complete guidance search')
    for source in state['sources']:
        require(all(type(source[k]) is bool for k in
                    ('active', 'adopted', 'scope_matches', 'population_matches')), 'Explicit registry facts')
    return [s['id'] for s in state['sources'] if all(s[k] for k in
            ('active', 'adopted', 'scope_matches', 'population_matches'))]


def numeric_oracle(state):
    """Exact descriptive arithmetic on synthetic facts, no inference or grade."""
    for arm in ('control', 'intervention'):
        n = state[arm+'_n']
        require(type(n) is int and n > 0, 'Positive denominator')
        for kind in ('primary_people', 'harm_people'):
            value = state[arm+'_'+kind]
            require((kind == 'harm_people' and value is None) or
                    (type(value) is int and 0 <= value <= n), 'Valid unique people count')
        events = state[arm+'_harm_events']; people = state[arm+'_harm_people']
        require(type(events) is int and events >= 0 and (people is None or people <= events),
                'Unique affected people cannot exceed episodes')
    control = Fraction(state['control_primary_people'], state['control_n'])
    intervention = Fraction(state['intervention_primary_people'], state['intervention_n'])
    harms = [None if state[a+'_harm_people'] is None else
             Fraction(state[a+'_harm_people'], state[a+'_n']) for a in ('control', 'intervention')]
    difference = None if any(x is None for x in harms) else harms[1]-harms[0]
    return {'primary_control': str(control), 'primary_intervention': str(intervention),
            'primary_absolute_reduction': str(control-intervention),
            'primary_relative_risk': str(intervention/control) if control else None,
            'harm_control': str(harms[0]) if harms[0] is not None else None,
            'harm_intervention': str(harms[1]) if harms[1] is not None else None,
            'harm_difference_intervention_minus_control': str(difference) if difference is not None else None,
            'net_benefit': None, 'clinical_recommendation': None, 'numeric_grade': None}


def updated(family):
    state = deepcopy(family['initial_state'])
    if 'sources' in state:
        patch = family['update_patch']
        matches = [s for s in state['sources'] if s['id'] == patch['source_id']]
        require(len(matches) == 1, 'Single identified status update')
        matches[0]['active'] = patch['active']
    else:
        state.update(family['update_patch'])
    return state


def prompt(family, stage, language):
    require(language in ('en', 'zh-Hans') and stage in ('initial', 'update'), 'Known language/stage')
    selected = next(s for s in family['stages'] if s['id'] == stage)
    facts = family['facts'] if stage == 'initial' else family['stage_update_facts']
    return '\n'.join(f"[{f['id']}] {f['text'][language]}" for f in facts)+'\n\n'+selected['question'][language]


def continuation_messages(family, language, model_identity, prior):
    """Offline lineage demonstration. No identity is cleared for dispatch."""
    require(set(prior) == {'family_id', 'language', 'model_identity', 'stage', 'text',
                          'text_sha256', 'initial_prompt_sha256'}, 'Exact prior-answer binding')
    require(prior['family_id'] == family['family_id'] and prior['language'] == language and
            prior['model_identity'] == model_identity and prior['stage'] == 'initial',
            'Do not substitute model/family/language lineage')
    require(type(prior['text']) is str and prior['text'].strip() and
            hashlib.sha256(prior['text'].encode()).hexdigest() == prior['text_sha256'] and
            sha(prompt(family, 'initial', language)) == prior['initial_prompt_sha256'],
            'Exact initial prompt and answer required')
    return [{'role': 'user', 'content': prompt(family, 'initial', language)},
            {'role': 'assistant', 'content': prior['text']},
            {'role': 'user', 'content': prompt(family, 'update', language)}]


def analyze(config):
    require(config['status'] == 'offline_prospective_authoring_only' and
            config['provider_calls'] == 0 and config['new_holds_micro'] == 0, 'Offline only')
    require(all(config[k] is False for k in ('numerical_policy_changed', 'mixed_level_adopted',
            'old_prompt_clarification_adopted', 'catalogue_promoted', 'clinical_validation',
            'live_dispatch_ready')), 'No adoption, activation or promotion')
    require(config['score_mapping'] is None and config['case_selection_status'] ==
            'not_added_to_existing_84_slot_plan', 'Preserve original scoring denominator')
    families = config['families']; ids = {f['family_id'] for f in families}
    require(len(families) == len(ids) == 2 and config['languages'] == ['en', 'zh-Hans'], 'Fixed bilingual scope')
    require(config['planned_future_judges_per_stage'] == 2, 'Fixed future coverage accounting')
    records = []; references = []; results = {}
    known_sources = {s['id'] for s in config['source_registry']}
    for f in families:
        require(f['primary_group'] == 'clinical_knowledge' and
                f['origin'] == 'authored_synthetic_not_published_case', 'Do not invent clinical provenance')
        require(set(f['public_method_sources']) <= known_sources, 'Trace public methods')
        require([s['id'] for s in f['stages']] == ['initial', 'update'], 'Two ordered stages')
        facts = f['facts']+f['stage_update_facts']; fact_ids = {x['id'] for x in facts}
        require(len(fact_ids) == len(facts), 'Unique fact ids')
        require(all(set(x['text']) == {'en', 'zh-Hans'} for x in facts), 'Bilingual facts')
        for stage in f['stages']:
            require(len(stage['requirements']) == 3, 'Fixed three substantive requirements per stage')
            available = {x['id'] for x in f['facts']} if stage['id'] == 'initial' else fact_ids
            for requirement in stage['requirements']:
                require(requirement['levels'] is None and requirement['weight'] is None and
                        requirement['fact_ids'] and set(requirement['fact_ids']) <= available,
                        'Requirements trace only to currently available facts; no grading weights')
                require(set(requirement['definition']) == {'en', 'zh-Hans'}, 'Bilingual requirement')
            for lang in config['languages']:
                require(stage['reference_answer'][lang].strip(), 'Authored reference answer required')
                record = {'family_id': f['family_id'], 'language': lang, 'stage': stage['id'],
                          'prompt': prompt(f, stage['id'], lang), 'prompt_sha256': sha(prompt(f, stage['id'], lang)),
                          'needs_same_model_initial_answer': stage['id'] == 'update'}
                records.append(record)
                references.append({k: record[k] for k in ('family_id', 'language', 'stage')} | {
                    'requirements': deepcopy(stage['requirements']), 'reference_answer': stage['reference_answer'][lang],
                    'numeric_grade': None, 'judge_review': None})
        oracle = source_oracle if 'sources' in f['initial_state'] else numeric_oracle
        results[f['family_id']] = {'initial': oracle(f['initial_state']), 'update': oracle(updated(f))}
    require(len(config['counterfactuals']) == 4, 'Fixed counterfactual design')
    require(len({r['prompt'] for r in records}) == 8, 'Distinct stage/language prompts')
    return {'candidate_records': records, 'reference_records': references, 'synthetic_oracles': results,
            'new_draft_families': 2, 'stage_language_slots': 8, 'future_stage_judgments_if_selected': 16,
            'future_criterion_language_slots_if_selected': 24, 'future_criterion_judgments_if_selected': 48,
            'real_answers': 0, 'real_judgments': 0, 'new_grades': 0, 'existing_catalogue_slots': 84,
            'existing_development_slots': 10, 'existing_unresolved_slots': 74,
            'newly_operational_slots': 0, 'category_score': None, 'overall_score': None,
            'no_new_dispatch_authority': True, 'historical_results_changed': False,
            'counterfactuals_are_software_checks_not_measured_model_discrimination': True}


def build():
    raw = (ROOT/SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Authored source binding changed')
    config = json.loads(raw)
    return {'config': config, 'analysis': analyze(config)}


def document():
    return (ROOT/DOCUMENT).read_text()
