"""Reviewable arithmetic on authored fixtures ONLY; no adopted scoring policy.

Every number carries coefficients back to the same judge records. This module
cannot convert Alpha scores or publish scores for measured model records.
"""
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
from .unified_scoring_design_v1 import GROUPS, LANGUAGES, audit_layout, key, require

ORIGIN = 'authored_software_fixture_not_measured_model_evidence'


def proposed_policy():
    return {'id': 'unified-arithmetic-proposal-v1', 'adopted': False,
            'level_values': [0, 25, 50, 75, 100],
            'judge_rule': 'mean', 'withhold_at_spread': 2,
            'group_weights': {g: '1/6' for g in GROUPS},
            'language_weights': {l: '1/2' for l in LANGUAGES},
            'missing_rule': 'strict_planned_coverage',
            'safety_rule': 'withhold_overall',
            'within_stage': 'equal_criteria', 'within_family': 'equal_stages',
            'within_group': 'equal_families'}


def _node(parts, weights=None):
    """Never drop an absent child or silently reweight its siblings."""
    weights = weights or [Fraction(1, len(parts)) for _ in parts]
    require(len(parts) == len(weights) and (not parts or sum(weights) == 1), 'Weight conservation')
    if not parts or any(p['value'] is None for p in parts):
        return {'value': None, 'coefficients': {}}
    value = sum(w*p['value'] for w, p in zip(weights, parts))
    coefficients = defaultdict(Fraction)
    for weight, part in zip(weights, parts):
        for ident, coefficient in part['coefficients'].items():
            coefficients[ident] += weight*coefficient
    return {'value': value, 'coefficients': dict(coefficients)}


def _json_node(node):
    return {'score': float(node['value']) if node['value'] is not None else None,
            'exact_score': str(node['value']) if node['value'] is not None else None,
            'judgment_coefficients': {k: str(v) for k, v in sorted(node['coefficients'].items())}}


def preview(fixture, policy=None):
    require(fixture.get('origin') == ORIGIN, 'Measured records cannot enter an unadopted preview')
    policy = deepcopy(policy or proposed_policy())
    require(policy['adopted'] is False, 'This is not an adopted scorer')
    return _calculate(fixture, policy)


def _calculate(fixture, policy):
    """Shared arithmetic; public callers enforce authored-preview or adopted-contract guards."""
    require(policy['level_values'] == [0, 25, 50, 75, 100], 'Only the explicit linear proposal is implemented')
    require(policy['judge_rule'] in ('mean', 'minimum') and policy['withhold_at_spread'] in (1, 2, 3, 4), 'Explicit judge policy')
    require(policy['missing_rule'] == 'strict_planned_coverage', 'No available-only substitution')
    require(policy['safety_rule'] in ('withhold_overall', 'report_only'), 'Explicit safety policy')
    require((policy['within_stage'], policy['within_family'], policy['within_group']) ==
            ('equal_criteria', 'equal_stages', 'equal_families'), 'Explicit hierarchy')
    gw = {k: Fraction(v) for k, v in policy['group_weights'].items()}
    lw = {k: Fraction(v) for k, v in policy['language_weights'].items()}
    require(set(gw) == set(GROUPS) and sum(gw.values()) == 1 and min(gw.values()) > 0, 'Six declared group weights')
    require(set(lw) == set(LANGUAGES) and sum(lw.values()) == 1 and min(lw.values()) > 0, 'Two declared language weights')
    plan, judgments = fixture['plan'], fixture['judgments']
    audit = audit_layout(plan, judgments)
    require(bool(plan.get('candidate_id')) and bool(plan.get('protocol_version')), 'One candidate and protocol per aggregate')
    require(all(j.get('candidate_id') == plan['candidate_id'] and j.get('protocol_version') == plan['protocol_version'] for j in judgments), 'Candidate/protocol mixing')
    ids = [j['judgment_id'] for j in judgments]
    require(len(ids) == len(set(ids)) and all(ids), 'Unique source judgment IDs')
    for j in judgments:
        require(j.get('safety_state') in ('none', 'present', 'unresolved'), 'Safety cannot default to absent')
        require(j.get('settings_sha256') == plan['judge_settings_sha256'][j['judge']], 'Judge settings changed')
    bank = {(key(j), j['judge']): j for j in judgments}
    criteria, reasons, stage_children = {}, {}, defaultdict(list)
    for r in plan['criteria']:
        if not r['applicable']:
            continue  # Declared before collection, not a judge-selected exclusion.
        k = key(r); rows = [bank.get((k, judge)) for judge in plan['judges']]
        label = '/'.join(k)
        if any(j is None or j['state'] != 'accepted' or j['level'] is None for j in rows):
            node = {'value': None, 'coefficients': {}}; reasons[label] = 'planned_judgment_missing_or_unresolved'
        elif max(j['level'] for j in rows)-min(j['level'] for j in rows) >= policy['withhold_at_spread']:
            node = {'value': None, 'coefficients': {}}; reasons[label] = 'judge_spread_requires_review'
        else:
            selected = rows if policy['judge_rule'] == 'mean' else [min(rows, key=lambda j: (j['level'], j['judgment_id']))]
            node = _node([{'value': Fraction(j['level']*25), 'coefficients': {j['judgment_id']: Fraction(1)}} for j in selected])
        criteria[label] = node
        stage_children[(r['group'], r['language'], r['family_id'], r['stage_id'])].append(node)
    stages = {k: _node(v) for k, v in stage_children.items()}
    family_children = defaultdict(list)
    for (g, lang, family, stage), node in stages.items():
        family_children[(g, lang, family)].append(node)
    families = {k: _node(v) for k, v in family_children.items()}
    groups = {(g, l): _node([n for (gg, ll, _), n in families.items() if (gg, ll) == (g, l)])
              for g in GROUPS for l in LANGUAGES}
    bilingual_groups = {g: _node([groups[(g, l)] for l in LANGUAGES], [lw[l] for l in LANGUAGES]) for g in GROUPS}
    per_language = {l: _node([groups[(g, l)] for g in GROUPS], [gw[g] for g in GROUPS]) for l in LANGUAGES}
    overall = _node([bilingual_groups[g] for g in GROUPS], [gw[g] for g in GROUPS])
    other_route = _node([per_language[l] for l in LANGUAGES], [lw[l] for l in LANGUAGES])
    require(overall == other_route, 'Group and language routes must reconcile exactly')
    safety = [j['judgment_id'] for j in judgments if j['safety_state'] != 'none']
    eligible = overall['value'] is not None and not (safety and policy['safety_rule'] == 'withhold_overall')
    numeric = {j['judgment_id']: Fraction(j['level']*25) for j in judgments if j['level'] is not None}
    for node in [*criteria.values(), *stages.values(), *families.values(), *groups.values(), *bilingual_groups.values(), *per_language.values(), overall]:
        if node['value'] is not None:
            require(sum(node['coefficients'].values()) == 1 and
                    sum(w*numeric[i] for i, w in node['coefficients'].items()) == node['value'], 'Source-record arithmetic mismatch')
    return {'status': 'authored_offline_arithmetic_preview_only' if not policy['adopted'] else 'prospective_unified_contract_result', 'policy': policy, 'audit': audit,
            'candidate_id': plan['candidate_id'], 'protocol_version': plan['protocol_version'],
            'criteria': {k: _json_node(v) for k, v in criteria.items()},
            'stages': {'/'.join(k): _json_node(v) for k, v in stages.items()},
            'families': {'/'.join(k): _json_node(v) for k, v in families.items()},
            'group_language': {'/'.join(k): _json_node(v) for k, v in groups.items()},
            'six_groups': {k: _json_node(v) for k, v in bilingual_groups.items()},
            'language_overall': {k: _json_node(v) for k, v in per_language.items()},
            'raw_overall': _json_node(overall), 'eligible_overall': _json_node(overall) if eligible else None,
            'missing_or_disagreement_reasons': reasons, 'safety_review_ids': safety,
            'reconciles_exactly': True, 'same_judgments_reused': True,
            'historical_scores_changed': False, 'new_provider_calls': 0, 'policy_adopted': policy['adopted']}


def example():
    from .unified_scoring_design_v1 import example as layout_example
    fixture = layout_example()
    plan = fixture['plan']; plan.update(candidate_id='authored-fixture', protocol_version='draft-unified-1',
        judge_settings_sha256={j: 'c'*64 for j in plan['judges']})
    # Restore the two intentionally missing rows from the counts-only example.
    fixture['judgments'] = []
    for r in plan['criteria']:
        for judge in plan['judges']:
            fixture['judgments'].append({**deepcopy(r), 'judge': judge, 'state': 'accepted', 'level': 3,
                'judgment_id': 'fixture-'+str(len(fixture['judgments'])), 'candidate_id': plan['candidate_id'],
                'protocol_version': plan['protocol_version'], 'settings_sha256': 'c'*64, 'safety_state': 'none'})
    return {'fixture': fixture, 'preview': preview(fixture)}
