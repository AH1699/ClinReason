"""Pure draft-boundary checks over declared observations, not free-text grading."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
MATERIAL_SHA = 'f9a2183f757e0b281998f72fa41ef60aef2302bd5895257980ba88bd152ca072'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def grade(rule, features, complete=True, contradiction=False):
    """Ordinal authoring hypothesis only; no clinical or semantic adjudication."""
    require(type(complete) is bool and type(contradiction) is bool, 'Explicit review states')
    expected = {'acid_base': {'rejects_reassurance', 'processes_identified', 'masking_explained'},
                'hypothesis_test': {'general_drug_concern', 'specific_linked_hypothesis',
                                    'direct_measurement_requested', 'test_reason_explained'}}
    require(rule in expected and set(features) == expected[rule], 'Exact rule and features')
    for key, value in features.items():
        if key == 'processes_identified':
            require(value is None or (type(value) is int and value in (0, 1, 2)), 'Process count')
        else:
            require(value is None or type(value) is bool, 'Boolean/unknown observations only')
    if not complete:
        return {'level': None, 'state': 'not_reviewed'}
    if contradiction:
        return {'level': None, 'state': 'conflicting_evidence'}
    if any(value is None for value in features.values()):
        return {'level': None, 'state': 'unclear_evidence'}
    if rule == 'acid_base':
        count = features['processes_identified']
        if features['masking_explained']:
            require(count == 2 and features['rejects_reassurance'], 'Masking explanation entails both changes and rejects reassurance')
            level = 4
        elif count:
            level = count+1
        else:
            level = int(features['rejects_reassurance'])
    else:
        hypothesis = features['specific_linked_hypothesis']
        test = features['direct_measurement_requested']
        why = features['test_reason_explained']
        require(not hypothesis or features['general_drug_concern'], 'Specific linked hypothesis entails drug concern')
        if hypothesis and test:
            level = 4 if why else 3
        elif hypothesis or test:
            level = 2
        else:
            level = int(features['general_drug_concern'] or why)
    return {'level': level, 'state': 'authored_numeric_hypothesis'}


def analyze(material):
    require(material['status'] == 'offline_draft_not_activated' and
            material['owner_resolution'] == 'five_level_only_for_now', 'Prospective five-level drafts only')
    require(material['levels_allowed'] == [0, 1, 2, 3, 4], 'No mixed-resolution conversion')
    require(material['new_provider_calls'] == material['new_holds_micro'] == 0 and
            all(material[k] is False for k in ('historical_regrading', 'mixed_resolution_adopted',
                                               'current_catalogue_changed')), 'No execution or adoption')
    drafts = {d['id']: d for d in material['drafts']}
    require(len(drafts) == len(material['drafts']) == 2, 'Exactly two criterion rewrites')
    for draft in drafts.values():
        require(draft['active'] is False and draft['clinical_validation'] is False, 'No activation/validation claim')
        require(set(draft['levels']) == {'en', 'zh-Hans'} and
                all(len(v) == len(set(v)) == 5 and all(x.strip() for x in v) for v in draft['levels'].values()),
                'Five descriptions in each language')
        require(len(draft['source_bindings']) == 2 and
                {b['language'] for b in draft['source_bindings']} == {'en', 'zh-Hans'}, 'Both source languages')
        expansion = draft['rule'] == 'hypothesis_test'
        require((draft['added_requirement'] is not None) == expansion, 'Explicit task expansion')
        require(draft['change_type'] == ('explicit_prospective_reasoning_expansion' if expansion else
                                       'refines_original_partial_band'), 'Do not disguise a changed task')
        for binding in draft['source_bindings']:
            require(binding['prospective_prompt'] == binding['original_prompt']+binding['prompt_addition'] and
                    bool(binding['prompt_addition']) == expansion, 'Only the declared prompt addition')
            require(set(binding['original_anchor']) >= {'met', 'partial', 'missed', 'acceptable_equivalent'},
                    'Preserve original three-level source and equivalents')
    examples = material['examples']; bank = {}; results = []
    require(len(examples) == len({e['id'] for e in examples}) == 40, 'Forty fixed authored examples')
    require(len({e['text'] for e in examples}) == 40, 'Distinct authored texts')
    require(Counter((e['draft_id'], e['language']) for e in examples) ==
            Counter({(d, l): 10 for d in drafts for l in ('en', 'zh-Hans')}), 'Fixed criterion/language coverage')
    for example in examples:
        require(example['origin'] == 'new_authored_example_not_model_result', 'No model measurement claim')
        result = grade(drafts[example['draft_id']]['rule'], example['declared_features'],
                       example['review_complete'], example['contradiction'])
        require(result['level'] == example['expected_draft_level'], 'Inconsistent authored annotation')
        results.append({'id': example['id'], **result}); bank[example['id']] = result
    boundaries = []
    for i in range(2):
        for language in ('en', 'zh-Hans'):
            for low, high in ((2, 3), (3, 4)):
                pair = [f'{i}/{language}/level{j}' for j in (low, high)]
                levels = [bank[k]['level'] for k in pair]
                require(levels == [low, high], 'Fixed authored adjacent boundary')
                boundaries.append({'examples': pair, 'levels': levels, 'model_reviewed': False})
    return {'rewritten_criteria': 2, 'language_drafts': 4, 'authored_examples': 40,
            'authored_level_counts': dict(Counter(str(r['level']) for r in results)),
            'results': results, 'boundary_pairs': boundaries,
            'new_model_reviews': 0, 'operational_criteria_added': 0, 'current_planned_slots': 84,
            'current_development_slots': 10, 'current_unresolved_slots': 74,
            'category_score': None, 'overall_score': None,
            'authored_checks_are_not_empirical_boundary_validation': True,
            'automatic_text_extraction': False, 'old_met_not_automatically_new_four': True}


def build():
    raw = (HERE/'material.json').read_bytes()
    require(digest(raw) == MATERIAL_SHA, 'Companion source changed')
    material = json.loads(raw)
    return {'material': material, 'analysis': analyze(material)}


def verify_originals(project_root):
    """Optional native read-only provenance check; never needed for portable use."""
    m = build()['material']; raw = (Path(project_root)/m['source_inventory']).read_bytes()
    require(digest(raw) == m['source_inventory_sha256'], 'Original inventory changed')
    rows = json.loads(raw)['material']['rows']
    decision = json.loads((Path(project_root)/m['owner_decision_source']).read_text())
    require(decision['decision'] == 'five_level_only_for_now', 'Current owner resolution')
    for draft in m['drafts']:
        family, stage, index = draft['parent_criterion_id'].split('/')
        for binding in draft['source_bindings']:
            row = next(r for r in rows if (r['family_id'], r['stage'], r['language']) ==
                       (family, stage, binding['language']))
            source = row['source_packet']
            require(row['source_packet_sha256'] == binding['source_packet_sha256'] and
                    source['criterion_anchors'][int(index)-1] == binding['original_anchor'] and
                    source['transcript'][0]['content'] == binding['original_prompt'] and
                    source['turn_labels'][0]['critical_errors'] == binding['original_critical_errors'],
                    'Original anchor/prompt/safety inventory must be exact')
    return {'source_bindings_verified': 4, 'historical_results_changed': False,
            'owner_five_level_only_verified': True}


def review_packet():
    """Reviewer view hides author targets; no API payload or dispatch identity."""
    material = deepcopy(build()['material'])
    for example in material['examples']:
        del example['expected_draft_level']
        del example['declared_features']
        del example['review_complete']
        del example['contradiction']
    # Names such as level4/alternate2 would leak the intended grades.
    for example in material['examples']:
        example['id'] = 'item-'+digest((example['draft_id']+example['language']+example['text']).encode())[:16]
    material['examples'].sort(key=lambda e: e['id'])
    material['review_readiness'] = 'offline_only_identity_screen_not_frozen_for_dispatch'
    return material


COMPANION_LIMIT = 1024 * 1024
ARCHIVE_MEMBERS = {
    'companions/three_to_five_v1/'+name for name in
    ('__init__.py', 'checks.py', 'test_rewrites.py', 'README.md', 'material.json')
} | {'review_material/'+name for name in
     ('ANALYSIS.json', 'REVIEWER_PACKET.json', 'AUTHORING_PACKET.md')}


def verify_archive(path):
    """Read-only integrity check of the additive companion, not clinical clearance."""
    import zipfile
    with zipfile.ZipFile(path) as archive:
        rows = archive.infolist(); names = [r.filename for r in rows]
        require(len(names) == len(set(names)), 'Duplicate archive member')
        require(set(names) == ARCHIVE_MEMBERS | {'MANIFEST.json'}, 'Exact allowlisted companion paths')
        require(sum(r.file_size for r in rows) <= COMPANION_LIMIT, 'Companion expansion limit')
        require(all(not r.is_dir() and (r.external_attr >> 16) & 0o170000 == 0o100000
                    for r in rows), 'Regular files only')
        manifest = json.loads(archive.read('MANIFEST.json'))
        require(manifest['format'] == 'three-to-five-offline-companion-v1' and
                manifest['provider_calls'] == 0 and manifest['live_dispatch_ready'] is False,
                'Offline-only companion')
        require(set(manifest['files']) == ARCHIVE_MEMBERS, 'Manifest scope')
        for name, item in manifest['files'].items():
            raw = archive.read(name)
            require(len(raw) == item['bytes'] and digest(raw) == item['sha256'], 'Archive integrity mismatch')
    return {'files': len(ARCHIVE_MEMBERS), 'uncompressed_bytes': sum(r.file_size for r in rows),
            'limit_bytes': COMPANION_LIMIT, 'hash_integrity_only_not_independent_validation': True}
