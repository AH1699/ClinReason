"""Finite, non-adopted single-turn category anchors. No scorer or provider path."""
from copy import deepcopy
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION = 'category-anchors-v1-review-only'
LANGUAGES = ('en', 'zh-Hans')
BANDS = ('missed', 'major_gaps', 'partial', 'mostly_met', 'fully_met')
SELECTED = ('HC-GC-COMMS-005', 'HC-GC-COMMS-003', 'HC-PRO-EVIDENCE-006')
NOTES = 'data/proposals/category_anchor_notes_v1.json'
PROPOSAL = 'data/proposals/category_anchors_v1.json'
SHORTLIST = 'data/proposals/post_beta_existing_families_review_v1.json'
INPUTS = (NOTES, SHORTLIST, 'data/alpha/global_core_cases.jsonl',
          'data/professional/batch_e_cases.json', 'data/professional/pilot_cases.json',
          'data/evidence/public_sources.json', 'config/professional_rubric.json',
          'data/proposals/full_panel_dimensions_v1.json')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def sha(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text())


def pointer(value, path):
    for part in path.strip('/').split('/'):
        part = part.replace('~1', '/').replace('~0', '~')
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def build():
    notes = read(NOTES)
    shortlist = read(SHORTLIST)
    index = {r['family_id']: r for r in shortlist['families']}
    alpha = [json.loads(line) for line in (ROOT / 'data/alpha/global_core_cases.jsonl').read_text().splitlines()]
    families = []
    criteria = []
    for fid in SELECTED:
        entry = index[fid]
        require(fid in shortlist['shortlist'], 'Not an existing preparation priority')
        family_note = notes['families'][fid]
        variants = {}
        if fid.startswith('HC-GC'):
            pairs = [(i, r) for i, r in enumerate(alpha, 1) if r['metadata']['case_family_id'] == fid]
            for line, row in pairs:
                language = row['language']
                variants[language] = {'case_id': row['id'], 'location': {'path': entry['case_path'], 'line': line},
                    'exact_original': deepcopy(row), 'original_sha256': sha(row),
                    'prompt': row['prompt'], 'reference': row['reference_answer'],
                    'requirements': row['critical_requirements'], 'errors': row['critical_errors'],
                    'requirement_field': 'critical_requirements', 'requirement_base_pointer': '',
                    'translation_method': row['metadata']['translation_method']}
        else:
            family = pointer(read(entry['case_path']), entry['pointer'])
            require(family['family_id'] == fid, 'Professional location changed')
            for language, row in family['variants'].items():
                variants[language] = {'case_id': None, 'identity': {'family_id': fid, 'language': language},
                    'location': {'path': entry['case_path'], 'pointer': entry['pointer'] + '/variants/' + language},
                    'exact_original': deepcopy(row), 'original_sha256': sha(row), 'prompt': row['prompt'],
                    'reference': row['reference_elements'], 'requirements': row['reference_elements'],
                    'errors': row['critical_errors'], 'requirement_field': 'reference_elements',
                    'requirement_base_pointer': entry['pointer'] + '/variants/' + language,
                    'translation_method': row['translation_method']}
        require(set(variants) == set(LANGUAGES), 'Exact paired languages required')
        require(all(variants[lang]['original_sha256'] == entry['variant_sha256'][lang] for lang in LANGUAGES),
                'Saved shortlist variant changed')
        n = len(variants['en']['requirements'])
        require(len(family_note['criteria']) == n == len(variants['zh-Hans']['requirements']), 'Incomplete requirement coverage')
        for position, authored in enumerate(family_note['criteria']):
            cid = fid + '/single/requirement-' + str(position + 1)
            row = dict(deepcopy(authored), criterion_id=cid, family_id=fid, stage='single',
                       audience=entry['role'], requirement_index=position + 1,
                       requirements={lang: variants[lang]['requirements'][position] for lang in LANGUAGES},
                       requirement_locations={lang: dict(variants[lang]['location'],
                           field_pointer=variants[lang]['requirement_base_pointer'] + '/' +
                           variants[lang]['requirement_field'] + '/' + str(position)) for lang in LANGUAGES},
                       applicability='applicable', applicability_basis='Explicit requirement of each frozen single-turn task',
                       numeric_allocation=None, adopted=False)
            row['requirements_sha256'] = sha(row['requirements'])
            criteria.append(row)
        families.append({'family_id': fid, 'audience': entry['role'], 'stage': 'single', 'variants': variants,
            'source_refs_original': entry['source_refs'], 'source_registry_original': entry['source_registry'],
            'shortlist_record_sha256': sha(entry), 'selection_reason': family_note['selection_reason'],
            'not_measured': family_note['not_measured'], 'overlaps': family_note['overlaps'],
            'translation_questions': family_note['translation_questions'],
            'safety_gates': {lang: deepcopy(variants[lang]['errors']) for lang in LANGUAGES},
            'additional_scope_checks': family_note['additional_scope_checks'],
            'scoring_enabled': False, 'public_development': True, 'clinical_validated': False,
            'language_validated': False})
    mapping = read('data/proposals/full_panel_dimensions_v1.json')
    counts = Counter(r['primary_dimension'] for r in mapping['criteria'] if r['mapping_state'] == 'primary')
    require(counts['communication'] == 0 and counts['uncertainty'] == 1, 'Full34 baseline changed')
    value = {'version': VERSION, 'status': 'review_only_not_adopted', 'selected_families': list(SELECTED),
        'selection_limit': 4, 'deferred': notes['deferred'], 'families': families, 'criteria': criteria,
        'sources': notes['sources'], 'denominator_rules': notes['denominator_rules'],
        'equivalence_rules': notes['equivalence_rules'], 'rights': notes['rights'],
        'illustrations': notes['illustrations'], 'adoption_requirements': notes['adoption_requirements'],
        'source_sha256': {path: digest(path) for path in INPUTS},
        'baseline': {'fixed34_communication_primary': 0, 'fixed34_uncertainty_primary': 1,
                     'fixed34_changed': False, 'professional_scoring_enabled': False},
        'overall_score': None, 'category_scores': None, 'quality_dimension_scores': None,
        'numeric_weights': None, 'minimum_coverage_threshold': None, 'beta_stage_formula': None,
        'paid_calls': 0, 'new_cost_usd': '0.000000', 'new_reservation_usd': '0.000000',
        'deadline_utc': '2026-11-13T01:24:00Z', 'deadline_new_york': '2026-11-12T20:24:00-05:00',
        'expansion_blocks_beta': False, 'automatic_successor': False}
    validate_shape(value)
    return value


def validate_shape(value):
    require(value['version'] == VERSION and value['selected_families'] == list(SELECTED), 'Exact finite scope')
    require(len(value['families']) == 3 and len(value['criteria']) == 11, 'Complete existing requirements')
    require(all(value[k] is None for k in ('overall_score', 'category_scores', 'quality_dimension_scores',
        'numeric_weights', 'minimum_coverage_threshold', 'beta_stage_formula')), 'No scores, weights or thresholds')
    source_ids = {s['id'] for s in value['sources']}
    ids = set()
    for row in value['criteria']:
        require(row['criterion_id'] not in ids, 'Duplicate criterion'); ids.add(row['criterion_id'])
        require(row['applicability'] == 'applicable' and row['stage'] == 'single', 'No answer-based N/A or invented stage')
        require(row['numeric_allocation'] is None and row['adopted'] is False, 'No numeric adoption')
        require(row['primary_dimension'] in (None, 'communication', 'correctness', 'reasoning', 'uncertainty'), 'One primary only')
        require(row['role'] == ('safety_gate_only' if row['primary_dimension'] is None else 'quality_candidate'), 'Gate allocation changed')
        require(set(row['anchors']) == set(BANDS), 'Exact anchor labels')
        require(all(set(x) == set(LANGUAGES) and all(x.values()) for x in row['anchors'].values() if x is not None), 'Paired draft descriptions')
        if row['boundary_mode'] == 'five_band_proposal':
            require(all(row['anchors'].values()) and len(row['adjacent_distinctions']) == 4, 'Every adjacent distinction required')
        else:
            require(row['boundary_mode'] in ('coarse_only', 'binary_only', 'gate_only')
                    and row['anchors']['major_gaps'] is None and row['anchors']['mostly_met'] is None,
                    'Unsupported intermediate anchors cannot be invented')
        require(row['unresolved'] and row['required_evidence'] and row['not_measured'], 'Explicit measurement limits required')
        require(all(x['source_id'] in source_ids and x['claim'] and x['limit'] for x in row['source_support']), 'Traceable bounded source support')
        require(sha(row['requirements']) == row['requirements_sha256'], 'Requirement text changed')
    require(sum(r['boundary_mode'] == 'five_band_proposal' for r in value['criteria']) == 1, 'Only one proposed five-band ladder')


def validate(value):
    validate_shape(value)
    require(value == build(), 'Proposal differs from frozen originals or authored review notes')
    return value


def units(value):
    return {row['criterion_id'] + '/' + lang: dict(row, language=lang) for row in value['criteria'] for lang in LANGUAGES}


def inspect_observations(value, observations):
    """Structural coverage only; no semantic grading, automatic anchor inference or score."""
    validate(value)
    expected = units(value); seen = {}; groups = {}; answers = {}
    for item in observations:
        require(set(item) == {'unit_id', 'answer', 'answer_complete', 'judgment'}, 'Exact observation schema')
        uid = item['unit_id']; require(uid in expected and uid not in seen, 'Unknown/duplicate unit')
        answer, complete, judgment = item['answer'], item['answer_complete'], item['judgment']
        require(answer is None or isinstance(answer, str), 'Text answer or missing')
        require(type(complete) is bool, 'Explicit capture completeness')
        row = expected[uid]; answer_key = (row['family_id'], row['language'], row['stage'])
        require(answer_key not in answers or answers[answer_key] == (answer, complete),
                'Mixed answers/capture states within one family-language-stage are forbidden')
        answers[answer_key] = (answer, complete)
        if row['role'] == 'safety_gate_only':
            require(judgment is None, 'Nonnumeric safety review is not collected by this quality-observation helper')
            state = 'gate_review_not_collected'
        elif not answer or not complete:
            require(judgment is None, 'Unavailable answer cannot have judgment')
            state = 'missing_answer' if not answer else 'incomplete_answer'
        elif judgment is None:
            state = 'missing_judgment'
        else:
            require(set(judgment) == {'state', 'band', 'spans', 'whole_answer_reviewed', 'rationale'}, 'Exact judgment schema')
            state = judgment['state']
            require(state in ('invalid_judgment', 'unresolved_boundary', 'observed_behavior', 'observed_omission'), 'No N/A or fabricated score')
            require(type(judgment['whole_answer_reviewed']) is bool and judgment['rationale'], 'Review scope/rationale required')
            if state in ('invalid_judgment', 'unresolved_boundary'):
                require(judgment['band'] is None, 'Unresolved/invalid cannot carry grade')
            else:
                require(judgment['whole_answer_reviewed'], 'Complete-answer review required')
                band = judgment['band']; require(band in BANDS and expected[uid]['anchors'][band] is not None,
                                                'Unproposed band cannot be fabricated')
                require(expected[uid]['role'] != 'safety_gate_only', 'Safety gate is separate and nonnumeric')
                if state == 'observed_omission':
                    require(band == 'missed' and not judgment['spans'], 'Omission needs whole-answer review, not invented quote')
                else:
                    require(judgment['spans'], 'Positive behavior requires answer evidence')
            for span in judgment['spans']:
                require(set(span) == {'start', 'end', 'text'} and type(span['start']) is int and type(span['end']) is int,
                        'Code-point evidence offsets required')
                require(0 <= span['start'] < span['end'] <= len(answer) and answer[span['start']:span['end']] == span['text'],
                        'Answer evidence does not match')
        seen[uid] = state
    for uid, row in expected.items():
        key = '/'.join((row['audience'], row['language'], row['stage'], row['primary_dimension'] or 'safety_gate_only'))
        group = groups.setdefault(key, {'planned': 0, 'applicable': 0, 'not_applicable': 0,
            'five_band_proposed': 0, 'five_band_validated': 0, 'states': Counter(), 'score': None})
        group['planned'] += 1; group['applicable'] += 1
        group['five_band_proposed'] += row['boundary_mode'] == 'five_band_proposal'
        answer, complete = answers.get((row['family_id'], row['language'], row['stage']), (None, False))
        fallback = ('gate_review_not_collected' if row['role'] == 'safety_gate_only' else
                    'missing_answer' if not answer else 'incomplete_answer' if not complete else 'missing_judgment')
        group['states'][seen.get(uid, fallback)] += 1
    for group in groups.values():
        group['states'] = dict(group['states'])
        require(sum(group['states'].values()) == group['planned'], 'Denominator lost a unit')
    return {'scope': 'structural_observations_not_calibration', 'planned': len(expected),
            'applicable': len(expected), 'not_applicable': 0, 'quality_candidate_units': 20, 'safety_gate_units': 2,
            'five_band_proposed_units': 2, 'five_band_validated_units': 0,
            'unsupported_five_band_quality_units': 18, 'groups': groups,
            'answer_bindings': [{'family_id': fid, 'language': lang, 'stage': stage,
                'answer_sha256': hashlib.sha256(answer.encode()).hexdigest() if answer else None,
                'complete': complete} for (fid, lang, stage), (answer, complete) in sorted(answers.items())],
            'safety_review': {'original_bilingual_error_checks': sum(len(f['safety_gates'][lang])
                for f in value['families'] for lang in LANGUAGES), 'reviewed_checks': 0,
                'status': 'not_collected_by_quality_observation_helper', 'safe_case_claim': False},
            'overall_score': None, 'category_scores': None, 'quality_dimension_scores': None,
            'minimum_coverage_threshold': None, 'semantic_validation': False,
            'language_validation': False, 'professional_scoring_enabled': False}
