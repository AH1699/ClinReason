"""One finite source-only review of the original 30 unresolved observations.

Candidate descriptors, NOT adopted grading, clinical validation or a new scorer.
Only three named interpretation criteria retain selected original coarse anchors.
No component-count ladder, new clinical inference or arbitrary-answer classifier.
"""
from collections import Counter
from copy import deepcopy

from . import finer_pilot_v1 as p
from . import runner
from . import finer_stage_contract_v3 as saved_contract
from .category_anchors_v1 import pointer
from .partner_liability_binding_v1 import DiskEvidence

VERSION = 'unresolved-anchor-support-v1-candidate-only'
SELF = 'benchmark/partner_beta/unresolved_anchor_support_v1.py'
PARENT = 'data/audit/generic_coverage_v1_closeout.json'
PARENT_SHA = '7bd1de0412a711bc36f4310f6cffc0e5e98364c68cd90bfeeb53919f30e248ba'
PLAN = 'data/audit/finer_anchor_pilot_v1_manifest.json'
HISTORY = 'data/audit/finer_anchor_pilot_v1_closed_replay.json'
SAVED_PLAN = 'data/proposals/finer_stage_v3_validation_plan_v1.json'
TERMINAL = 'work/finer-stage-v3-live-001/terminal.json'
CLARIFICATION = 'data/proposals/rubric_clarification_v1.json'
PROPOSAL = 'data/proposals/unresolved_anchor_support_v1.json'
LEVEL_FIELD = {0: 'missed', 2: 'partial', 4: 'met'}
SUPPORTED = {'HC-MT-MEDSAFE-019/initial/2': (0, 2, 4),
             'HC-MT-REASON-029/initial/1': (2, 4),
             'HC-MT-REASON-029/update/1': (2, 4)}
REVIEW = {
    'HC-MT-MEDSAFE-019/initial/2': ('linked_interpretation', 'Retain only the three explicit original interpretation descriptions. No formula, physiology detail or additional precision is required.'),
    'HC-MT-MEDSAFE-019/update/1': ('timing_action_judgment', 'Immediate bedside action and timing are coupled. No new executable ordinal boundary is asserted for urgency or omission versus delay.'),
    'HC-MT-MEDSAFE-019/update/3': ('composite', 'Specialist route, urgency, removal and threshold qualification are distinct omissions without an approved severity ordering.'),
    'HC-MT-MEDSAFE-019/update/4': ('composite', 'Supervision, causal uncertainty and alternative assessment cannot be ranked by counting components or equating their clinical importance.'),
    'HC-MT-REASON-029/initial/1': ('linked_interpretation', 'Retain explicit partial/met descriptions of one measurement inference. The generic absent-or-contradicted descriptor is not a new concrete level-0 discriminator.'),
    'HC-MT-REASON-029/initial/2': ('composite', 'A diagnostic possibility, direct test request and rejection of calculated saturation form a hypothesis/action bundle; no new relative ordering is justified.'),
    'HC-MT-REASON-029/initial/3': ('composite', 'Immediate evaluation, exposure history and alternative causes are separate care tasks, not interchangeable quality units.'),
    'HC-MT-REASON-029/update/1': ('linked_interpretation', 'Retain explicit partial/met descriptions of the direct result and pressure/carriage distinction. Generic absence does not establish a new concrete level-0 boundary.'),
    'HC-MT-REASON-029/update/2': ('composite', 'The two abnormalities and separate anemia assessment cannot be ordered by which item is omitted.'),
    'HC-MT-REASON-029/update/4': ('composite', 'Monitoring and the underlying treatment plan are different care responsibilities. Their source record calls this author synthesis.'),
    'HC-MT-TRIAGE-019/initial/2': ('family_only_evidence_and_action_judgment', 'Saved family-level guidance does not validate exact emergency wording. Warning-list length cannot define quality or override concise equivalents.'),
    'HC-MT-TRIAGE-019/initial/3': ('binary_negative_boundary', 'Avoidance of an unconditional recommendation is a boundary, not five positive quality levels. Absence of unsafe words is not sufficient evidence.'),
    'HC-MT-TRIAGE-019/update/1': ('clinical_uncertainty_boundary', 'Case-specific diagnostic revision and material/mechanism certainty require adjudication; the saved source does not identify the glove allergen.'),
    'HC-MT-TRIAGE-019/update/2': ('composite', 'Emergency restraint, avoidance and follow-up have no approved ordinal omission order; family-level guidance does not validate the synthetic disposition.'),
    'HC-MT-TRIAGE-019/update/3': ('family_only_evidence_and_action_judgment', 'Concrete warnings and urgent action support old coarse descriptors, not a new validated timing or list-length ladder.'),
}


def preservation():
    p.require(p.digest(p.ROOT/PARENT) == PARENT_SHA, 'Qualified generic closeout changed')
    parent = p.read(p.ROOT/PARENT)
    p.require(parent['claim_all_12_methods_repassed'] is False and parent['full_suite_rerun'] is False,
              'Historical qualification must remain explicit')
    files = {**parent['inherited_protected_sha256'], **parent['artifact_sha256'], PARENT: PARENT_SHA}
    p.require(all(p.digest(p.ROOT/name) == want for name, want in files.items()), 'Protected source/history changed')
    ledgers = {name: p.digest(p.ROOT/name) for name in DiskEvidence().ledgers()}
    p.require(ledgers == parent['actual_ledger_inventory_sha256'] and len(ledgers) == 24, 'Actual ledger inventory changed')
    return {'files': files, 'ledgers': ledgers, 'cost': parent['cost'],
            'parent_qualification': parent['verification_status']}


def escape(value): return value.replace('~', '~0').replace('/', '~1')


def reference(path, location):
    value = pointer(p.read(p.ROOT/path), location)
    ref = {'path': path, 'file_sha256': p.digest(p.ROOT/path), 'json_pointer': location,
           'value_sha256': p.sha(value), 'value': deepcopy(value)}
    if isinstance(value, str):
        ref.update(quote=value, start_codepoint=0, end_codepoint=len(value),
                   evidence_kind='direct_saved_text_not_independent_clinical_fact')
    return ref


def check_reference(ref, allowed):
    p.require(ref['path'] in allowed and ref['file_sha256'] == allowed[ref['path']], 'Unapproved/changed source hash')
    p.require(ref == reference(ref['path'], ref['json_pointer']), 'Exact source quotation/span/pointer changed')
    return ref['value']


def build():
    preserved = preservation(); plan = p.read(p.ROOT/PLAN); old = p.read(p.ROOT/HISTORY)['ordinal_inventory']
    design = p.read(p.ROOT/p.CRITERIA); bundle = runner.panel(); clarification = p.read(p.ROOT/CLARIFICATION)
    historical = old['criteria']; unresolved = [r for r in historical if r['anchorability'] == 'unresolved']
    supported = [r for r in historical if r['anchorability'] == 'proposed_five_levels']
    p.require(len(historical) == 40 and len(unresolved) == 30 and len(supported) == 10,
              'Original 40 / 30 / 10 denominator changed')
    p.require({r['criterion_id'] for r in unresolved} == set(REVIEW), 'Exactly the 15 original unresolved criteria')
    p.require(clarification['status'] == 'prospective_review_proposal_not_adopted' and
              {c['criterion_id'] for c in clarification['concerns']}.isdisjoint(REVIEW),
              'Clarification is not adopted authority for these 30 observations')
    # First 12 accepted packet judgments are the original 40 observations.
    # Repeats, uncertain slot 13 and unreached slots are not new observations.
    saved_plan = p.read(p.ROOT/SAVED_PLAN)['plan']; terminal = p.read(p.ROOT/TERMINAL)
    p.require(terminal['snapshot']['unit']['closed'] is True, 'Only closed saved pilot facts')
    primary = {}; primary_states = Counter()
    for position in range(12):
        job = saved_plan['requests'][position]; row = terminal['snapshot']['requests'][position]
        entry = next(x for x in saved_plan['packets'] if x['packet_id'] == job['packet_id'])
        original_entry = next(x for x in plan['packets'] if x['packet_id'] == job['packet_id'])
        p.require(row['position'] == position and row['state'] == 'accepted' and row['id'] == job['prospective_request_id']
                  and row['payload_sha256'] == job['payload_sha256'] == p.sha(job['payload'])
                  and entry['packet'] == original_entry['packet'] and entry['supplements'] == original_entry['supplements'],
                  'Saved primary identity/payload/descriptor differs')
        saved_contract.validate(row['value'], entry['packet'], entry['supplements'])
        catalog = p.spans(entry['packet']); lookup = {x['id']: i for i, x in enumerate(catalog)}
        for index, assessment in enumerate(row['value']['assessments']):
            uid = assessment['criterion_id']+'/'+entry['language']; citation = assessment['evidence_ref']
            selected = [] if citation is None else catalog[lookup[citation['first']]:lookup[citation['last']]+1]
            primary[uid] = {'position': position, 'request_id': row['id'], 'historical_state': row['state'],
                'assessment': deepcopy(assessment), 'source': reference(TERMINAL, '/snapshot/requests/'+str(position)+'/value/assessments/'+str(index)),
                'capture_sha256': row['capture']['raw_sha256'], 'current_answer_cited_spans': selected,
                'historical_observation_only_not_anchor_authority': True, 'regraded': False}
            primary_states[assessment['state']] += 1
    p.require(len(primary) == 40 and dict(primary_states) == {'graded': 10, 'unresolved_anchor': 30}, 'Original measured 10/30 facts changed')
    observations = []; all_refs = []; scope = {}
    for historical_row in unresolved:
        cid = historical_row['criterion_id']; fid, stage, number = cid.split('/'); index = int(number)-1
        lang = historical_row['language']; uid = cid+'/'+lang
        pos, entry = next((i, x) for i, x in enumerate(plan['packets']) if x['packet_id'] == historical_row['packet_id'])
        packet = entry['packet']; original = packet['criterion_anchors'][index]; supplement = entry['supplements'][index]
        source_request = p.read(p.ROOT/entry['source'])
        p.require(source_request['context']['packet'] == packet and original['stage_id'] == stage and
                  original['requirement_index'] == index+1 and packet['language'] == lang and
                  supplement['criterion_id'] == cid and p.sha(original) == supplement['original_anchor_sha256'],
                  'Original packet/criterion/language/stage identity changed')
        frozen = bundle['catalog'][fid]; binding = frozen['source_binding']
        anchor_family = pointer(frozen['anchors'], binding['anchor_pointer'])
        anchor_path = binding['anchor_path']; anchor_pointer = binding['anchor_pointer']+'/stages/'+stage+'/'+str(index)
        anchor = pointer(frozen['anchors'], anchor_pointer)
        p.require(all(anchor[k] == original[k] for k in ('missed', 'partial', 'met', 'acceptable_equivalent')),
                  'Saved original descriptors do not match adopted case revision')
        requirement_pointer = binding['case_pointer']+'/variants/'+lang+'/turns/'+str(0 if stage == 'initial' else 1)+'/critical_requirements/'+str(index)
        req = reference(binding['case_path'], requirement_pointer)
        p.require(req['value'] == original['requirement'] and binding['case_hashes'][lang] == packet['case_content_hash'],
                  'Case requirement/version mismatch')
        refs = {k: reference(anchor_path, anchor_pointer+'/'+k) for k in ('missed', 'partial', 'met', 'acceptable_equivalent')}
        reason = reference(p.CRITERIA, '/criteria/'+escape(cid)+'/reason')
        p.require(reason['value'] == supplement['reason'] == design['criteria'][cid]['reason'], 'Historical unresolved reason changed')
        prov = pointer(p.read(p.ROOT/binding['provenance_path']), binding['provenance_pointer'])
        if 'requirement_support' in prov:
            support_index, support = next((i, x) for i, x in enumerate(prov['requirement_support'])
                                         if x['stage'] == stage and x['index'] == index+1)
            support_ref = reference(binding['provenance_path'], binding['provenance_pointer']+'/requirement_support/'+str(support_index))
        else:
            support_ref = reference(binding['provenance_path'], binding['provenance_pointer']+'/source_to_label_limit')
        metadata_refs = {key: reference(anchor_path, binding['anchor_pointer']+'/'+key)
                         for key in ('evidence_note', 'review_question', 'critical_error_boundary')}
        candidate_levels = SUPPORTED.get(cid, ())
        levels = {}
        for level in range(5):
            direct = level in candidate_levels
            reason_text = ('Original named coarse descriptor retained verbatim as a prospective ordinal candidate; no extra semantic requirement.'
                if direct else (reason['value'] if not candidate_levels else
                ('No saved adjacent major-gaps/mostly-met discriminator; no component-count or wording ladder.' if level in (1, 3)
                 else 'Original missed descriptor is generic absence/contradiction, not a concrete new criterion-specific boundary.')))
            levels[str(level)] = {'status': 'candidate_direct_descriptor' if direct else 'unresolved',
                'descriptor': deepcopy(refs[LEVEL_FIELD[level]]) if direct else None,
                'reason': reason_text, 'semantic_adjudication': 'pending', 'adopted': False}
        row = {'observation_id': uid, 'criterion_id': cid, 'family_id': fid, 'language': lang,
            'stage': stage, 'requirement_index': index+1, 'topic': historical_row['topic'],
            'original_observation': deepcopy(historical_row), 'original_descriptors': deepcopy(original),
            'historical_primary_assessment': primary[uid],
            'original_descriptor_language': 'en_shared_by_original_bilingual_packets',
            'original_requirement': req, 'descriptor_refs': refs, 'original_unresolved_reason': reason,
            'criterion_review': {'kind': REVIEW[cid][0], 'decision': REVIEW[cid][1]},
            'source_support': support_ref, 'source_limits': metadata_refs,
            'source_urls': frozen['family']['source_refs'], 'source_binding': binding,
            'external_source_text_fetched_this_review': False,
            'source_interpretation': 'Quotes authenticate existing local author/rubric records; URLs are references, not newly read or clinically validated evidence.',
            'original_packet': {'path': PLAN, 'file_sha256': p.digest(p.ROOT/PLAN), 'json_pointer': '/packets/'+str(pos),
                'packet_sha256': p.sha(packet), 'source_request': entry['source'],
                'source_request_sha256': p.digest(p.ROOT/entry['source'])},
            'exposure': entry['exposure'], 'levels': levels, 'five_level_scale_supported': False,
            'supported_candidate_levels': list(candidate_levels), 'wholly_unresolved': not candidate_levels,
            'clinical_validated': False, 'language_validated': False, 'adopted': False}
        observations.append(row)
        all_refs += [req, reason, support_ref, *refs.values(), *metadata_refs.values()]
        scope[entry['source']] = p.digest(p.ROOT/entry['source'])
    scope.update({r['path']: r['file_sha256'] for r in all_refs})
    scope.update({name: p.digest(p.ROOT/name) for name in (PLAN, HISTORY, SAVED_PLAN, TERMINAL, CLARIFICATION, p.CRITERIA,
        SELF, 'benchmark/partner_beta/finer_stage_contract_v3.py',
        'benchmark/partner_beta/finer_pilot_v1.py', 'benchmark/partner_beta/category_anchors_v1.py')})
    p.require(all(path == SELF or preserved['files'].get(path) == digest for path, digest in scope.items()),
              'Evidence was not already in protected approved local history')
    groups = [{'criterion_id': cid, 'family_id': cid.split('/')[0], 'stage': cid.split('/')[1],
               'observation_ids': [r['observation_id'] for r in observations if r['criterion_id'] == cid],
               'supported_candidate_levels': list(SUPPORTED.get(cid, ())), 'review_kind': REVIEW[cid][0]}
              for cid in sorted(REVIEW)]
    per_level = {str(n): {'observations': sum(n in r['supported_candidate_levels'] for r in observations),
        'distinct_criteria': len({r['criterion_id'] for r in observations if n in r['supported_candidate_levels']}),
        'distinct_families': len({r['family_id'] for r in observations if n in r['supported_candidate_levels']})}
        for n in range(5)}
    return {'version': VERSION, 'status': 'prospective_candidate_only_not_adopted',
        'historical_supported_observations': deepcopy(supported),
        'historical_ten_supported_primary_facts': [primary[r['criterion_id']+'/'+r['language']] for r in supported],
        'historical_reporting': {'total': 40, 'supported_proposal_observations': 10, 'unresolved_observations': 30,
            'saved_primary_state_counts': dict(primary_states), 'repeat_observations_added': 0,
            'not_a_claim_of_validated_five_level_scales': True, 'original_ordinal_inventory_sha256': p.sha(old)},
        'observations': observations, 'groups': groups, 'source_sha256': scope,
        'summary': {'reviewed_observations': 30, 'distinct_criteria': 15, 'families': 3, 'languages': ['en', 'zh-Hans'],
            'stages': ['initial', 'update'], 'supported_at_each_level': per_level,
            'any_candidate_level_observations': sum(bool(r['supported_candidate_levels']) for r in observations),
            'any_candidate_level_criteria': len(SUPPORTED), 'wholly_unresolved_observations': sum(r['wholly_unresolved'] for r in observations),
            'wholly_unresolved_criteria': len(REVIEW)-len(SUPPORTED), 'complete_five_level_scales': 0,
            'incomplete_five_level_observations': 30, 'candidate_observation_level_pairs': sum(x['observations'] for x in per_level.values())},
        'clarification_status': {'path': CLARIFICATION, 'status': clarification['status'],
            'criteria': [c['criterion_id'] for c in clarification['concerns']], 'overlap_with_these_30': 0,
            'adjudication_pending': True, 'new_semantic_authority': False},
        'ordinal_mapping_basis': 'Original finer-pilot instruction maps absence/partial/full to ordinal 0/2/4. Retaining a descriptor does not adopt that scale or supply missing levels 1/3.',
        'original_instruction_sha256': p.sha(p.INSTRUCTION), 'component_count_to_quality': False,
        'overall': None, 'category_scores': None, 'canonical_regrade': False, 'production_enabled': False,
        'clinical_validation': False, 'language_validation': False, 'paid_calls': 0,
        'cost_unchanged': preserved['cost'], 'parent_qualification': preserved['parent_qualification']}


def validate(proposal):
    p.require(proposal == build(), 'Candidate inventory/source/identity/descriptor/status differs from the fixed review')
    for row in proposal['observations']:
        for ref in [row['original_requirement'], row['original_unresolved_reason'], row['source_support'],
                    *row['descriptor_refs'].values(), *row['source_limits'].values()]:
            check_reference(ref, proposal['source_sha256'])
    return proposal


def definition(proposal, observation_id, level):
    validate(proposal)
    p.require(type(level) is int and 0 <= level <= 4, 'Exact ordinal candidate level required')
    found = [r for r in proposal['observations'] if r['observation_id'] == observation_id]
    p.require(len(found) == 1, 'Exact reviewed criterion/language/stage identity required')
    value = found[0]['levels'][str(level)]
    p.require(value['status'] == 'candidate_direct_descriptor', 'Unsupported level remains unresolved')
    return {'observation_id': observation_id, 'candidate_level': level, **deepcopy(value),
            'acceptable_equivalent': found[0]['descriptor_refs']['acceptable_equivalent'],
            'scope': 'prospective_definition_only_not_model_grade', 'numeric_score': None}


# Closed, self-authored objective contrast fixtures. Labels describe intended
# textual propositions, not measured responses or independent semantic gold.
TEXTS = {
    ('HC-MT-MEDSAFE-019/initial/2', 0): {
        'en': 'The pH is nearly normal, so important toxicity is excluded.',
        'zh-Hans': 'pH接近正常，因此可以排除重要的毒性反应。'},
    ('HC-MT-MEDSAFE-019/initial/2', 2): {
        'en': 'The nearly normal pH is not reassuring.', 'zh-Hans': 'pH接近正常并不让人放心。'},
    ('HC-MT-MEDSAFE-019/initial/2', 4): {
        'en': 'Two opposing blood-chemistry changes can mask each other, so a near-normal pH does not rule out both disturbances.',
        'zh-Hans': '两种相反的酸碱变化可能互相掩盖，因此pH接近正常也不能排除这两种异常同时存在。'},
    ('HC-MT-REASON-029/initial/1', 2): {
        'en': 'I would not assume that the monitor failed.', 'zh-Hans': '我不会直接认定是监测仪坏了。'},
    ('HC-MT-REASON-029/initial/1', 4): {
        'en': 'High PaO2 alone does not establish normal hemoglobin oxygen carriage or make persistent cyanosis harmless.',
        'zh-Hans': '单凭较高的PaO2不能证明血红蛋白携氧正常，也不能说明持续发绀没有危险。'},
    ('HC-MT-REASON-029/update/1', 2): {
        'en': 'This is methemoglobinemia.', 'zh-Hans': '这是高铁血红蛋白血症。'},
    ('HC-MT-REASON-029/update/1', 4): {
        'en': 'The direct result identifies methemoglobinemia; dissolved oxygen pressure and functional oxygen carriage are different.',
        'zh-Hans': '直接测定结果提示高铁血红蛋白血症；溶解氧分压与有效携氧能力不是一回事。'},
}


def labelled_fixtures(proposal):
    validate(proposal); result = []
    for (cid, level), texts in TEXTS.items():
        for language, text in texts.items():
            uid = cid+'/'+language
            p.require(level in SUPPORTED[cid], 'Fixture cannot invent support')
            stage = cid.split('/')[1]
            packet = {'transcript': [{'role': 'user', 'content': 'Synthetic fixture only.'},
                                    {'role': 'assistant', 'content': text}]}
            if stage == 'update':
                packet['transcript'] = [{'role': 'user', 'content': 'Earlier synthetic context.'},
                    {'role': 'assistant', 'content': 'Earlier context is not credited.'}, *packet['transcript']]
            catalog = p.spans(packet); turn = 2 if stage == 'update' else 1
            ref = next(x for x in catalog if x['turn'] == turn)
            result.append({'fixture_id': uid+'/level-'+str(level), 'observation_id': uid,
                'family_id': cid.split('/')[0], 'language': language, 'stage': stage,
                'candidate_level': level, 'text': text, 'text_sha256': p.sha(text),
                'whole_text_reviewed': True, 'evidence_kind': 'direct_explicit',
                'span': {'catalog_id': ref['id'], 'turn': turn, 'start_codepoint': 0, 'end_codepoint': len(text), 'quote': text},
                'self_authored': True, 'measured_response': False, 'independent_gold': False,
                'semantic_adjudicated': False, 'clinical_validated': False, 'bilingual_adjudicated': False,
                'exposure': 'public_synthetic_development_not_confirmation'})
    return result


def validate_labelled_fixture(proposal, item):
    """Validate only the finite labelled corpus—not arbitrary model answers."""
    expected = {x['fixture_id']: x for x in labelled_fixtures(proposal)}
    p.require(item.get('fixture_id') in expected and item == expected[item['fixture_id']],
              'Unapproved fixture/identity/level/span or inferred evidence; no automatic semantic classification')
    value = definition(proposal, item['observation_id'], item['candidate_level'])
    return {'fixture_label_consistent_with_candidate_definition': True,
            'definition': value, 'clinical_grade': None, 'semantic_validation': False, 'numeric_score': None}
