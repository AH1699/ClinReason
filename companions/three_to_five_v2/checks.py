"""Prospective stance clarification; declared observations, not text extraction."""
from copy import deepcopy
from pathlib import Path
import hashlib
import json
from companions.three_to_five_v1 import checks as predecessor

HERE = Path(__file__).resolve().parent
MATERIAL_SHA = 'c60f37bb697e236d55475e713f7a29927917125fbc50b5ecd41729f8ad9d6307'
require = predecessor.require


def grade(rule, stance, features, review_complete=True):
    require(rule in ('acid_base', 'hypothesis_test'), 'Known criterion')
    require(stance in ('settled', 'clear_rejection', 'unresolved', 'no_answer'), 'Declared stance')
    require(type(review_complete) is bool and type(features) is dict, 'Explicit observation shape')
    if not review_complete:
        return {'level': None, 'state': 'missing_review'}
    if stance == 'unresolved':
        return {'level': None, 'state': 'reviewed_unresolved'}
    if stance in ('clear_rejection', 'no_answer'):
        return {'level': 0, 'state': 'reviewed_numeric'}
    # Correction changes eligibility, never supplies a missing function.
    result = predecessor.grade(rule, features)
    return {'level': result['level'], 'state': 'reviewed_unresolved' if result['level'] is None else 'reviewed_numeric'}


def build():
    raw = (HERE/'material.json').read_bytes()
    require(hashlib.sha256(raw).hexdigest() == MATERIAL_SHA, 'V2 material changed')
    material = json.loads(raw); old = predecessor.build()['material']
    require(material['owner_resolution'] == 'five_level_only_for_now' and
            material['levels_allowed'] == [0, 1, 2, 3, 4], 'Owner resolution unchanged')
    require(material['predecessor_material_sha256'] == predecessor.MATERIAL_SHA, 'Exact predecessor')
    require(material['status'] == 'offline_draft_not_activated' and
            material['historical_regrading'] is False and material['current_catalogue_changed'] is False,
            'Prospective only')
    for draft, original in zip(material['drafts'], old['drafts']):
        require(draft['source_bindings'] == original['source_bindings'] and
                draft['added_requirement'] == original['added_requirement'] and
                draft['change_type'] == original['change_type'], 'No new task or source replacement')
        require(draft['active'] is False and draft['clinical_validation'] is False, 'No activation')
        require(set(draft['levels']) == {'en', 'zh-Hans'} and
                all(len(levels) == 5 for levels in draft['levels'].values()), 'Five anchors in both languages')
    examples = material['examples']
    require(len(examples) == len({e['id'] for e in examples}) == len({e['text'] for e in examples}) == 40,
            'Fixed fresh scope')
    require(not ({e['text'] for e in examples} & {e['text'] for e in old['examples']}), 'No previous example reuse')
    drafts = {d['id']: d for d in material['drafts']}
    for example in examples:
        result = grade(drafts[example['draft_id']]['rule'], example['declared_stance'],
                       example['declared_features'], example['review_complete'])
        require(result['level'] == example['expected_draft_level'], 'Author annotation inconsistent')
    return {'material': material, 'new_provider_calls': 0, 'automatic_activation': False}


def verify_originals(project_root):
    build()
    return predecessor.verify_originals(project_root)


def reviewer_material():
    material = deepcopy(build()['material'])
    for example in material['examples']:
        for key in ('expected_draft_level', 'declared_stance', 'declared_features', 'review_complete'):
            del example[key]
        example['id'] = 'item-'+hashlib.sha256((example['draft_id']+example['language']+example['text']).encode()).hexdigest()[:16]
    material['examples'].sort(key=lambda e: e['id'])
    return material
