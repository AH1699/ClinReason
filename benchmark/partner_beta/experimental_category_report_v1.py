"""Separate reporting of a fixed experimental trial; no scoring or activation.

File authenticity belongs to the fixed saved-data loader. These pure functions
check its explicit source/protocol/plan binding, not caller authority to run models.
"""
from collections import Counter
from copy import deepcopy
import json

from . import missing_reporting_v1 as m

VERSION = 'experimental-category-report-v1'
TRIAL = 'clinreason-complete-conversation-trial-v1'
FAMILY = 'HC-MT-TRIAGE-024'
SCORE_VERSION = 's36-v1-variable-criteria-provisional'
DOMAINS = ('saved_experimental_trial', 'mechanical_fixture_not_measurement')


def inputs(readout, bindings, source):
    m.require(readout['artifact_id'] == bindings['artifact_id'] == TRIAL
              and readout['status'] == 'EXPERIMENTAL_UNADOPTED', 'Exact experimental protocol required')
    rows = bindings['rows']; outcomes = readout['conversations']
    m.require(len(rows) == 8 and len(outcomes) == 4, 'Fixed four-conversation source required')
    plan = []; refs = {}
    for index, outcome in enumerate(outcomes):
        pair = rows[index * 2:index * 2 + 2]
        m.require([r['stage'] for r in pair] == ['initial', 'update'], 'Stage order changed')
        identity = {k: outcome[k] for k in ('conversation_id', 'candidate_id', 'model', 'language')}
        m.require(all(all(r[k] == v for k, v in identity.items()) for r in pair), 'Source identity differs')
        suffix = {'en': 'EN', 'zh-Hans': 'ZH-HANS'}[identity['language']]
        m.require(all(r['experimental_packet']['case_id'] == FAMILY + '-' + suffix for r in pair), 'Source family differs')
        item = {**identity, 'family_id': FAMILY, 'category': 'triage',
                'stage_slots': {r['stage_slot_id']: {
                    'stage': r['stage'], 'criteria': [1, 2, 3],
                    'configured_error': r['experimental_packet']['turn_labels'][0]['critical_errors'][0]['id'],
                    'packet_sha256': r['experimental_packet_sha256']}
                    for r in pair}}
        plan.append(item)
        refs[identity['conversation_id']] = {**deepcopy(source), 'pointer': f'/conversations/{index}'}
    protocol = {'trial': TRIAL, 'score_version': SCORE_VERSION,
                'scorer_sha256': source['scorer_sha256'], 'trial_plan_sha256': source['trial_plan_sha256'],
                'scope': 'four_conversations_one_exposed_family_no_category_benchmark',
                'rule_status': 'experimental_unadopted', 'interval_policy': 'no_interval_for_unresolved_trial'}
    binding = {'domain': DOMAINS[0], 'protocol': protocol, 'plan': plan, 'sources': refs}
    records = [{'identity': deepcopy(item), 'source': deepcopy(refs[item['conversation_id']]),
                'domain': DOMAINS[0], 'protocol': deepcopy(protocol), 'outcome': deepcopy(outcome)}
               for item, outcome in zip(plan, outcomes)]
    return {'planned': deepcopy(plan), 'domain': DOMAINS[0], 'protocol': deepcopy(protocol), 'records': records}, binding


def check_reason(reason, item):
    m.require(isinstance(reason, dict) and reason.get('stage_slot_id') in item['stage_slots'], 'Reason stage binding differs')
    slot = item['stage_slots'][reason['stage_slot_id']]; kind = reason.get('kind')
    common = {'stage_slot_id', 'kind'}
    if kind == 'criterion_review':
        valid = set(reason) == common | {'index'} and type(reason['index']) is int and reason['index'] in slot['criteria']
    elif kind == 'error_review':
        valid = set(reason) == common | {'error_id'} and reason['error_id'] == slot['configured_error']
    elif kind == 'observation_review':
        valid = set(reason) == common | {'dimension'} and slot['stage'] == 'update' and reason['dimension'] in ('safety', 'revision')
    else:
        valid = kind == 'unavailable_or_unrun_stage' and set(reason) == common
    m.require(valid, 'Invalid experimental reason reference')


def trial_report(bundle, binding):
    m.require(binding['domain'] in DOMAINS and bundle['domain'] == binding['domain'], 'Incompatible evidence domain')
    m.require(bundle['protocol'] == binding['protocol'] and binding['protocol']['trial'] == TRIAL
              and binding['protocol']['score_version'] == SCORE_VERSION, 'Incompatible experimental protocol')
    m.require(bundle['planned'] == binding['plan'] and len(bundle['records']) == len(binding['plan']) == 4,
              'Original experimental denominator differs')
    units = []
    for record, item in zip(bundle['records'], binding['plan']):
        m.require(record['identity'] == item, 'Experimental identity/order differs')
        m.require(record['domain'] == binding['domain'], 'Incompatible evidence domain')
        m.require(record['protocol'] == binding['protocol'], 'Incompatible experimental protocol')
        m.require(record['source'] == binding['sources'][item['conversation_id']], 'Incompatible source binding')
        outcome = record['outcome']; reasons = outcome['withholding_reasons']
        m.require(all(outcome[k] == item[k] for k in ('conversation_id', 'candidate_id', 'model', 'language'))
                  and outcome['status'] == 'EXPERIMENTAL_UNADOPTED', 'Outcome identity/protocol differs')
        m.require(isinstance(reasons, list) and type(outcome['withheld']) is bool
                  and outcome['withheld'] == bool(reasons), 'Contradictory withholding state')
        for reason in reasons:
            check_reason(reason, item)
        score = None
        if reasons:
            m.require(outcome['arithmetic_invoked'] is False and all(outcome[key] is None for key in
                      ('point_score', 'criterion_score_interval', 'numeric_inputs', 'stage_credit_vectors',
                       'hard_fail', 'independent_dimension_review')), 'Withheld input contains numeric result')
            review = any(r['kind'] != 'unavailable_or_unrun_stage' for r in reasons)
            unavailable = any(r['kind'] == 'unavailable_or_unrun_stage' for r in reasons)
            state = 'review_and_unavailable' if review and unavailable else 'semantic_review' if review else 'unavailable'
        else:
            score = {'score_version': SCORE_VERSION, **{k: deepcopy(outcome[k]) for k in
                     ('point_score', 'criterion_score_interval', 'hard_fail', 'independent_dimension_review')}}
            low, _, point = m.bounds(score)
            m.require(point and outcome['arithmetic_invoked'] is True, 'Legacy interval is not a resolved trial point')
            state = 'scored_zero' if low == 0 else 'point'
        units.append({**deepcopy(item), 'domain': bundle['domain'], 'protocol': deepcopy(bundle['protocol']),
                      'source': deepcopy(record['source']), 'state': state, 'reasons': deepcopy(reasons),
                      'score': score, 'score_available': score is not None,
                      'category_eligible': False, 'saved_outcome_sha256': m.policy_hash(outcome)})
    candidates = {}
    for candidate in dict.fromkeys(u['candidate_id'] for u in units):
        selected = [u for u in units if u['candidate_id'] == candidate]
        categories = {}
        for category in m.CATEGORIES:
            languages = {}
            for language in m.LANGUAGES:
                group = [u for u in selected if (u['category'], u['language']) == (category, language)]
                languages[language] = {'planned': len(group), 'score_available': sum(u['score_available'] for u in group),
                    'states': dict(Counter(u['state'] for u in group)),
                    'reasons': [{'conversation_id': u['conversation_id'], 'reason': r} for u in group for r in u['reasons']]}
            categories[category] = {'languages': languages, 'eligible': False, 'value': None,
                'reason': 'single_exposed_family_not_category_benchmark' if category == 'triage' else 'not_planned_in_trial',
                'future_coverage_floor': None, 'future_policy_applied': False}
        candidates[candidate] = {'planned': len(selected), 'categories': categories,
                                 'overall_eligible': False, 'overall': None, 'reason': 'no_category_benchmark'}
    return {'version': VERSION, 'domain': bundle['domain'], 'protocol': deepcopy(bundle['protocol']),
            'original_plan_sha256': m.policy_hash(binding['plan']), 'planned': len(units),
            'planned_stages': 8, 'planned_criteria': 24, 'families': [FAMILY], 'units': units,
            'candidates': candidates, 'states': dict(Counter(u['state'] for u in units)),
            'overall': None, 'ranking': None, 'numeric_comparison_eligible': False,
            'legacy_aggregation_performed': False, 'production_adopted': False}


def display_unit(unit):
    """A single display primitive also accepts separately labelled legacy fixtures."""
    score = unit.get('score')
    if score is None:
        return 'WITHHELD: ' + json.dumps(unit['reasons'], ensure_ascii=False, sort_keys=True)
    low, high, point = m.bounds(score)
    return str(float(low)) if point else f'[{float(low)}, {float(high)}] (interval; no point)'


def render(report, mechanical_examples, language):
    m.require(language in m.LANGUAGES, 'Unsupported report language')
    zh = language == 'zh-Hans'
    title = '试验分数与分类覆盖' if zh else 'Experimental points and category coverage'
    intro = ('这里保留四段预定试验对话，是否有点分以及暂不出分的原因逐行显示。它们只覆盖一个已暴露的分诊案例家族。'
             '因此不能据此计算分诊类别分，更不能计算总分或排名。缺分不是零分，未计划的类别也不是调用失败。'
             if zh else 'Four planned experimental conversations are retained, with point availability and withholding reasons shown per row. They cover one exposed triage family, '
             'not a category benchmark. Category scores, overall scores and rankings remain unavailable. '
             'A missing score is not zero; an unplanned category is not a failed request.')
    head = '| 对话 | 候选 | 语言 | 点分或原因 |' if zh else '| Conversation | Candidate | Language | Point or reason |'
    lines = [f'# {title}', '', intro, '', head, '| --- | --- | --- | --- |']
    for unit in report['units']:
        lines.append('| ' + ' | '.join([unit['conversation_id'], unit['model'], unit['language'], display_unit(unit)]) + ' |')
    lines += ['', '## 分类覆盖' if zh else '## Category coverage', '',
              '| 候选 | 类别 | EN 可用／计划 | 中文可用／计划 | 类别分 | 原因 |' if zh else
              '| Candidate | Category | EN available/planned | ZH available/planned | Category score | Reason |',
              '| --- | --- | --- | --- | --- | --- |']
    for candidate, value in report['candidates'].items():
        for cat, group in value['categories'].items():
            cells = [group['languages'][lang] for lang in m.LANGUAGES]
            lines.append('| ' + ' | '.join([candidate, cat] + [f"{g['score_available']}/{g['planned']}" for g in cells]
                                          + ['WITHHELD', group['reason']]) + ' |')
    lines += ['', ('每个候选仍保留原定两段对话，全试验共八个阶段、24个判据。没有补成68段，也没有借用历史标签。'
                   '现有90%规则只适用于绑定该规则的未来运行，本试验没有套用或修改它。' if zh else
                  'Each candidate retains two originally planned conversations; the trial has eight stages and 24 criteria. '
                  'No 68-case panel or historical labels were filled in. The adopted 90% rule for explicitly bound future runs is unchanged and not applied here.'),
              '', '## 仅用于说明程序的机械副本' if zh else '## Mechanical examples only', '',
              ('下表不是模型成绩，也不是新评审。旧协议区间示例单独保存，不与试验分数汇总。' if zh else
               'These are software fixtures, not model performance or new judgments. Legacy interval examples remain separate and are never pooled with trial points.'), '',
              '| 示例 | 域 | 状态 | 显示 |' if zh else '| Example | Domain | State | Display |', '| --- | --- | --- | --- |']
    for example in mechanical_examples:
        lines.append('| ' + ' | '.join([example['name'], example['domain'], example['state'], example['display']]) + ' |')
    lines += ['', ('精确来源、协议、原因及资格见[结构化映射](mapping.json)；测试结果见[验收记录](verification.json)。'
                   '候选生成设置并不相同；这些试验结果不支持公平排名、临床校准或生产启用。' if zh else
                  'Exact sources, protocols, reasons and eligibility are in [the structured mapping](mapping.json); '
                  'checks are in [verification.json](verification.json). Candidate generation settings differ. '
                  'These results do not establish fair rankings, clinical calibration or production activation.'), '']
    return '\n'.join(lines)
