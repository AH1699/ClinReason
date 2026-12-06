"""Fixed development material; no transport, pricing evidence or live admission.

All original requirements remain planned. Only the three existing five-level
MEDSAFE-019 criteria are reviewable; four unresolved criteria keep scores missing.
Authored boundary expectations are neither clinical gold nor model judgments.
"""
from copy import deepcopy
from pathlib import Path
import hashlib
import json

from . import unified_scoring_v1 as s, unified_collector_v1 as collector
from .unified_scoring_design_v1 import require, key

ROOT = Path(__file__).resolve().parents[2]
SOURCE = 'data/proposals/unified_five_level_panel_v1.json'
SOURCE_SHA = 'cf07e75f7dcf4ecf43a29c85252fca1982b43f6628bd9b1507ca54025b88377b'
CATALOG = 'config/finer_anchor_criteria_v1.json'
CONTEXTS = 'data/audit/finer_anchor_pilot_v1_manifest.json'
VERSION = 'unified-five-level-development-v1'


def load():
    raw = (ROOT / SOURCE).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE_SHA, 'Fixed development targets changed')
    value = json.loads(raw)
    for name, digest in value['source_sha256'].items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, 'Original anchor/context changed')
    require(value['mixed_resolution_adopted'] is False and value['clinical_signoff'] is False,
            'No new scoring resolution or clinical-validation claim')
    return value


def settings():
    # Preserved provider configuration candidates, not a current model/price check.
    return {
        'google': {'provider': 'google', 'model': 'gemini-3.8-flash', 'service_tier': 'standard',
                   'api_revision': '2026-05-20', 'generation_config': {'max_output_tokens': 8192, 'temperature': 1, 'thinking_level': 'low'}},
        'minimax': {'provider': 'minimax', 'model': 'MiniMax-M3', 'service_tier': 'standard',
                    'max_completion_tokens': 32768, 'temperature': 1, 'thinking': {'type': 'adaptive'}, 'reasoning_split': True}}


def build():
    material = load(); catalog = json.loads((ROOT / CATALOG).read_text())
    old = json.loads((ROOT / CONTEXTS).read_text())['packets']; family = material['family_id']
    packets = {(r['language'], r['stage']): r['packet'] for r in old if r['family_id'] == family}
    require(set(packets) == {(l, stage) for l in ('en', 'zh-Hans') for stage in ('initial', 'update')}, 'Complete original context inventory')
    configured = settings(); plans = []; targets = []; contexts = []
    for control in ('control-a', 'control-b', 'control-c'):
        plan = {'status': 'frozen_for_prospective_scoring', 'numerical_policy_adopted': True,
                'candidate_id': 'authored-' + control, 'protocol_version': s.PROTOCOL, 'policy_sha256': s.POLICY_SHA,
                'evidence_kind': 'prospective_model_reviews', 'judges': ['google', 'minimax'],
                'judge_models': {j: v['model'] for j, v in configured.items()},
                'judge_settings_sha256': {j: s.sha(v) for j, v in configured.items()},
                'criteria': [], 'execution_permitted': False,
                'development_only': True, 'original_family_exposed': True,
                'material_sha256': SOURCE_SHA, 'answers_are_authored_not_model_outputs': True}
        sources = {'answers': {}, 'contexts': {}, 'anchors': {}, 'critical_errors': {}}
        # Same source IDs have bilingual definitions; keep both, with no invented severity weights.
        for stage in ('initial', 'update'):
            en = packets['en', stage]['turn_labels'][0]['critical_errors']
            zh = packets['zh-Hans', stage]['turn_labels'][0]['critical_errors']
            require([e['id'] for e in en] == [e['id'] for e in zh], 'Bilingual safety identity differs')
            for e, z in zip(en, zh):
                require(e['severity'] == z['severity'], 'Original safety metadata differs')
                sources['critical_errors'][e['id']] = {
                    'id': e['id'], 'description': e['description'], 'description_zh_Hans': z['description'],
                    'original_severity_metadata_not_a_numeric_weight': e['severity'],
                    'source_sha256': material['source_sha256'][CONTEXTS], 'stage': stage}
        for language in ('en', 'zh-Hans'):
            sample = next(r for r in material['samples'] if r['control_id'] == control and r['language'] == language)
            first_prompt = deepcopy(packets[language, 'initial']['transcript'][0])
            require(first_prompt['role'] == 'user', 'First source message must be patient prompt')
            update_prompt = deepcopy([r for r in packets[language, 'update']['transcript'] if r['role'] == 'user'][-1])
            for stage in ('initial', 'update'):
                answer = sample[stage + '_answer']
                # User messages remain exact. The update uses this control's own preceding
                # answer, not a previous model answer borrowed from a sealed run.
                transcript = [first_prompt] if stage == 'initial' else [first_prompt,
                    {'role': 'assistant', 'content': sample['initial_answer']}, update_prompt]
                context = json.dumps(transcript, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
                answer_sha = s.text_sha(answer); context_sha = s.text_sha(context)
                sources['answers'][answer_sha] = answer; sources['contexts'][context_sha] = context
                targets.append({'control_id': control, 'language': language, 'stage': stage,
                                'answer_sha256': answer_sha, 'text': answer, 'origin': sample['origin']})
                contexts.append({'control_id': control, 'language': language, 'stage': stage,
                                 'context_sha256': context_sha, 'user_messages_unchanged': True,
                                 'preceding_answer': 'own_authored_control' if stage == 'update' else None})
                packet = packets[language, stage]; requirements = packet['turn_labels'][0]['critical_requirements']
                anchors = packet['criterion_anchors']
                require(len(anchors) == len(requirements), 'Cannot omit an original requirement')
                for original in anchors:
                    index = original['requirement_index']; cid = f'{family}/{stage}/{index}'; source = catalog['criteria'][cid]
                    require(original['requirement'] == requirements[index - 1], 'Original requirement order differs')
                    anchor = {'criterion_id': cid, 'version': VERSION, 'original_anchor': deepcopy(original),
                              'source_catalog_sha256': material['source_sha256'][CATALOG],
                              'source_context_sha256': material['source_sha256'][CONTEXTS],
                              'boundary_rule': catalog['boundary_rule'],
                              'clinical_validation': False, 'development_only': True}
                    if source['anchorability'] == 'proposed_five_levels':
                        require(len(source['anchors']) == 5, 'Five existing descriptions required')
                        anchor.update(boundary_mode='five_levels', levels={str(i): v for i, v in enumerate(source['anchors'])})
                    else:
                        require(source['anchorability'] == 'unresolved', 'Unknown source mode')
                        anchor.update(boundary_mode='unresolved', levels={}, unresolved_reason=source['reason'])
                    ah = s.sha(anchor); sources['anchors'][ah] = anchor
                    plan['criteria'].append({'family_id': family, 'case_id': family + '-' + language,
                        'language': language, 'stage_id': stage, 'criterion_id': cid, 'criterion_version': VERSION,
                        'group': 'medication_safety', 'applicable': True, 'audience': 'patient',
                        'answer_sha256': answer_sha, 'context_sha256': context_sha, 'anchor_sha256': ah,
                        'critical_error_ids': [e['id'] for e in packet['turn_labels'][0]['critical_errors']]})
        plan['critical_error_definitions_sha256'] = s.sha(sources['critical_errors']); plan = s.bind_plan(plan)
        review_packets = collector.packets(plan, sources)
        require(len(plan['criteria']) == 14 and len(review_packets) == 8, 'Fixed family and review scope')
        plans.append({'control_id': control, 'plan': plan, 'sources': sources, 'packets': review_packets,
                      'empty_projection': collector.project(plan, sources, [])})
    require(len({r['answer_sha256'] for r in targets}) == 12, 'Distinct target answers required')
    return {'format': VERSION, 'material_sha256': SOURCE_SHA, 'settings': configured,
            'plans': plans, 'targets': targets, 'context_lineage': contexts,
            'family_count': 1, 'authored_trajectories': 6, 'target_answers': 12,
            'planned_requests': 24, 'planned_criterion_observations': 84,
            'reviewable_criterion_observations': 36, 'unreviewable_criterion_observations': 48,
            'native_admission_ready': False, 'new_family_claim': False, 'actual_provider_calls': 0}


def summary():
    panel = build(); material = load()
    return {k: deepcopy(v) for k, v in panel.items() if k not in ('plans', 'targets')} | {
        'source_sha256': material['source_sha256'], 'clinical_evidence_check': material['public_evidence_check'],
        'target_hashes': [{k: t[k] for k in ('control_id', 'language', 'stage', 'answer_sha256')} for t in panel['targets']],
        'plans': [{'control_id': p['control_id'], 'plan_sha256': p['plan']['plan_sha256'],
                   'planned_requirements': len(p['plan']['criteria']),
                   'unreviewable_criteria': p['empty_projection']['result']['unreviewable_criteria'],
                   'expected_judge_requests': len(p['packets']), 'numeric_observations_received': 0,
                   'category_score': None, 'overall_score': None} for p in panel['plans']],
        'historical_scores_changed': False, 'mixed_resolution_adopted': False, 'measured_model_performance': False,
        'other_five_task_groups_measured': False, 'clinical_validation': False,
        'missing_denominators_preserved': True, 'expected_levels_not_sent_to_judges': True}


def authored_rehearsal():
    """Inject expected levels only in an explicitly authored software test lane."""
    panel = build(); material = load(); rows = []
    for prepared in panel['plans']:
        plan = deepcopy(prepared['plan']); plan['evidence_kind'] = 'authored_software_fixture'; plan = s.bind_plan(plan)
        receipts = []
        for packet in collector.packets(plan, prepared['sources']):
            language = packet['scope'][1]; stage = packet['scope'][2]
            sample = next(r for r in material['samples'] if r['control_id'] == prepared['control_id'] and r['language'] == language)
            reply = {'packet_id': packet['id'], 'answer_sha256': packet['payload']['answer_sha256'], 'whole_answer_reviewed': True,
                     'critical_errors': {e: {'state': 'absent', 'span_ids': [], 'rationale': 'Software fixture stipulates absence; not a clinical review.'}
                                         for e in packet['payload']['critical_error_definitions']}, 'criteria': {}}
            for i, criterion in enumerate(packet['criteria']):
                index = criterion['criterion_id'].rsplit('/', 1)[1]
                reply['criteria'][f'c{i}'] = {'level': sample['development_expectations'][stage + '/' + index],
                    'boundary_status': 'resolved', 'span_ids': [v['id'] for v in packet['payload']['target_spans']],
                    'rationale': 'Authored expected-level injection for missingness/software tests only.'}
            receipts.append(collector.capture(plan, packet, json.dumps(reply).encode()))
        result = collector.project(plan, prepared['sources'], receipts)
        require(result['numeric_criterion_observations'] == 12 and result['planned_criterion_observations'] == 28,
                'Keep unreviewable requirements in denominators')
        require(result['result']['raw_overall']['score'] is None and result['result']['eligible_overall'] is None,
                'Partial criterion panel cannot become an overall score')
        require(all(r['score'] is None for r in result['result']['six_groups'].values()), 'Incomplete category cannot receive a score')
        rows.append({'control_id': prepared['control_id'], 'replay': result})
    return {'origin': 'authored_expected_level_injection_not_model_reviews', 'plans': rows,
            'numeric_fixture_observations': 36, 'planned_observations': 84,
            'unreviewable_observations_preserved': 48, 'actual_calls': 0, 'all_category_and_overall_scores_missing': True}
