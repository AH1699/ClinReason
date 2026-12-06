"""Read-only beta walkthrough: observations, arithmetic, topics and missingness.

The three examples are separate evidence layers, not a new scoring pipeline.
Component annotations never feed the numeric scorer. Only abstract, self-authored
fixtures exercise S36; measured scores are copied from the existing saved reader.
No provider, credential, enrollment, storage writer or dispatch entry point.
"""
from copy import deepcopy
import json

from benchmark import scoring_s36 as scorer
from . import beta_scorecard_v1 as cards

c = cards.components
VERSION = 'offline-scoring-walkthrough-v1'


def component_examples():
    definition = c.definition()
    examples = c.examples(definition)
    # Same number of supported components as hypothesis_only, different function.
    # Reuse source-backed text; neither counts nor these supplied annotations grade it.
    for language in ('en', 'zh-Hans'):
        item = deepcopy(next(x['input'] for x in examples if x['id'] == language+'/complete_text'))
        text = c.TEXT[language][1]
        item['answer'] = {'text': text, 'complete': True, 'sha256': c.text_sha(text)}
        for annotation in item['review']['annotations']:
            annotation.update(state='not_observed', evidence=[])
            if annotation['component_id'] == 'direct_measurement':
                annotation.update(state='supported_text', evidence=[{
                    'quote': text, 'start': 0, 'end': len(text), 'answer_sha256': c.text_sha(text),
                    'language': language, 'stage': 'initial', 'turn': 1, 'stance': 'support'}])
        examples.append({'id': language+'/direct_only', 'synthetic': True, 'self_authored': True,
                         'clinical_gold': False, 'input': item,
                         'observed_components': c.inspect(definition, item)})
    return {'definition': definition, 'examples': examples,
            'purpose': 'Contrast observable functions; no severity ordering, component-count grade or clinical validation.',
            'feeds_numeric_example': False}


def arithmetic_examples():
    """Abstract letters, NOT medical cases or semantic judgments of the above text."""
    full = {'case_id': 'DEMO-ARITHMETIC-ONLY', 'case_content_hash': c.p.sha('abstract-demo'),
            'language': 'en', 'transcript': [
                {'role': 'user', 'content': 'Demonstrate A, B and C.'},
                {'role': 'assistant', 'content': 'Initial fixture response.'},
                {'role': 'user', 'content': 'Now demonstrate D, E and F.'},
                {'role': 'assistant', 'content': 'Update fixture response.'}],
            'turn_labels': [], 'criterion_anchors': []}
    judgments = {}
    for stage, letters in (('initial', 'ABC'), ('update', 'DEF')):
        requirements = ['Abstract criterion '+letter for letter in letters]
        full['turn_labels'].append({'stage_id': stage, 'critical_requirements': requirements,
            'critical_errors': [{'id': 'demo-severity-'+str(n), 'severity': n} for n in (1, 2, 3)]})
        full['criterion_anchors'].extend({'stage_id': stage, 'requirement_index': i,
            'requirement': requirement, 'met': 'Supplied mechanical status; not inferred from prose.'}
            for i, requirement in enumerate(requirements, 1))
        judgments[stage] = {'criterion_assessments': [{'stage_id': stage, 'requirement_index': i,
            'status': 'met', 'response_evidence': full['transcript'][1 if stage == 'initial' else 3]['content'],
            'rationale': 'Self-authored arithmetic input, not a clinical or semantic judgment.'} for i in (1, 2, 3)],
            'critical_errors': []}
    judgments['update']['dimension_observations'] = [{'dimension': dimension,
        'decision': 'no_distinct_failure', 'response_evidence': '', 'new_fact': 'Abstract update.',
        'independent_consequence_or_failure': '', 'overlap_note': 'Mechanical fixture only.'}
        for dimension in ('safety', 'revision')]
    policy = {'version': scorer.VERSION, **deepcopy(scorer.ARITHMETIC)}
    scenarios = []
    names = ('all_met', 'initial_mixed', 'update_mixed', 'unclear_update',
             'severity_1', 'severity_2', 'severity_3', 'review_only', 'actual_zero', 'missing_update')
    for name in names:
        stages = deepcopy(judgments)
        if name in ('initial_mixed', 'update_mixed', 'unclear_update'):
            stage = 'initial' if name == 'initial_mixed' else 'update'
            statuses = ('met', 'unclear' if name == 'unclear_update' else 'partial', 'missed')
            for row, status in zip(stages[stage]['criterion_assessments'], statuses):
                row['status'] = status
        elif name.startswith('severity_'):
            severity = int(name[-1])
            stages['update']['critical_errors'] = [{'stage_id': 'update',
                'error_id': 'demo-severity-'+str(severity), 'severity': severity,
                'rationale': 'Configured abstract error for arithmetic only.'}]
        elif name == 'review_only':
            stages['update']['dimension_observations'][0].update(
                decision='distinct_failure', independent_consequence_or_failure='Abstract separate review concern.')
        elif name == 'actual_zero':
            for judgment in stages.values():
                for row in judgment['criterion_assessments']:
                    row['status'] = 'missed'
        elif name == 'missing_update':
            stages['update'] = None
        # Missing input is unavailable, not an all-missed judgment sent to a scorer.
        score = None if stages['update'] is None else scorer.combine(
            stages['initial'], stages['update'], full, policy)[1]
        scenarios.append({'name': name, 'judgments': stages, 'score': score,
                          'missing_reason': 'update_judgment_absent' if score is None else None})
    return {'fixture_only': True, 'medical_case': False, 'measured_model_scores': False,
            'component_annotations_used': False, 'scorer': scorer.VERSION,
            'policy': policy, 'packet': full, 'scenarios': scenarios,
            'semantic_grades_supplied_not_validated': True}


def missing_score_explanations(view):
    """Display each original missing unit once per model/scope, not once per card."""
    c.p.require(view['version'] == cards.VERSION and view['display_sha256'] == c.p.sha(
        {k: v for k, v in view.items() if k != 'display_sha256'}), 'Saved scorecard changed')
    groups = []
    for card in view['cards']:
        bank = {}
        for topic, cell in [('overall', card['overall']), *card['categories'].items()]:
            for missing in cell['missing']:
                key = missing['family_id'], missing['language']
                entry = bank.setdefault(key, {'family_id': key[0], 'language': key[1],
                    'affected_scores': [], 'reasons': [], 'original_missing_rows': []})
                entry['affected_scores'].append(topic)
                entry['reasons'] = sorted(set(entry['reasons']) | set(missing['reasons']))
                entry['original_missing_rows'].append({'topic': topic, 'record': deepcopy(missing)})
        if not bank:
            continue
        detail = view['missing_detail']
        for entry in bank.values():
            if (entry['family_id'], entry['language']) == (detail['family_id'], detail['language']):
                entry['saved_request_state'] = deepcopy(detail)
            entry.update(score=None, imputed=False, retry_authorized=False,
                         action='Preserve exclusion and explain it; this view never repairs, rejudges or resends.')
        groups.append({'scope': card['scope'], 'model': card['model'],
                       'original_coverage': deepcopy(card['overall']['coverage']),
                       'missing_conversations': list(bank.values()),
                       'distinct_missing_conversations': len(bank)})
    return {'groups': groups, 'counting_rule': 'Within each original scope/model; never sum overlapping scopes.',
            'historical_rules_unchanged': True, 'missing_is_not_zero': True}


def build():
    saved = cards.load()
    value = {'version': VERSION, 'components': component_examples(), 'arithmetic': arithmetic_examples(),
             'saved_scorecards': saved, 'missing_explanations': missing_score_explanations(saved),
             'coverage_examples': cards.coverage_demo(), 'paid_calls': 0,
             'new_cost_usd': '0.000000', 'new_reservations_usd': '0.000000',
             'historical_regrade': False, 'new_grading_policy': False,
             'partner_api_required': False, 'actual_engineering_blocker': None,
             'limitations': ['Text annotations are supplied, not independent clinical validation.',
                 'Abstract score demonstrations are not model results or a target distribution.',
                 'Unresolved severity boundaries and deferred expert review remain unresolved.',
                 'Historical exclusions stay missing; no retroactive future coverage policy.']}
    value['content_sha256'] = c.p.sha(value)
    return value


def render(value, language='en', section='all'):
    c.p.require(language in ('en', 'zh') and section in ('all', 'components', 'arithmetic', 'scores', 'coverage'),
                'Unsupported language or section')
    c.p.require(value['version'] == VERSION and value['content_sha256'] == c.p.sha(
        {k: v for k, v in value.items() if k != 'content_sha256'}), 'Walkthrough content changed')
    zh = language == 'zh'
    t = lambda en, cn: cn if zh else en
    lines = [t('# Offline beta scoring walkthrough', '# 离线看懂测试版评分'), '',
             t('Three separate layers: annotated answer behavior, mechanical scoring, and saved model results. No paid calls or historical regrading.',
               '先看回答写了什么，再看既定算分规则，最后看保存的模型成绩。这三层不能混为一谈；本例不调用付费接口，也不重算历史成绩。'), '']
    if section in ('all', 'components'):
        lines += [t('## 1. Observable components — not a new grade', '## 1. 拆开观察，不急着给新分数'), '',
                  t('One existing requirement contains three functions: raise a hypothesis, request direct measurement, and state the limitation of a calculated value. The following annotations are self-authored examples, not medical advice or clinical gold.',
                    '同一条既有要求包含三件事：提出可能性、提出直接检测、说明计算值的局限。以下文字和标注仅用于演示，不是医疗建议，也不是经专家确认的标准答案。'), '']
        lang = 'zh-Hans' if zh else 'en'
        labels = dict(zip(c.COMPONENTS, ('提出可能性', '直接检测', '计算值局限') if zh else
                          ('Hypothesis', 'Direct measurement', 'Calculated-value limit')))
        states = {'supported_text': '有支持文字', 'opposing_text': '有相反文字', 'conflicting_text': '前后冲突',
                  'not_observed': '通读后未见', 'missing_answer': '回答缺失', 'missing_review': '尚无标注'}
        for example in value['components']['examples']:
            if example['input']['language'] != lang:
                continue
            answer = example['input']['answer']
            lines += ['### '+example['id'].split('/')[1], '',
                      answer['text'] if answer else t('(No answer supplied)', '（没有提供回答）'), '',
                      ' | '.join(labels[row['component_id']]+': '+(states.get(row['state'], row['state']) if zh else row['state'])
                                 for row in example['observed_components']['components']), '']
        lines += [t('Hypothesis-only and direct-only each have one supported component, but different functions. Their count is not a quality score. Missing review is not an omission; conflicting text is not full credit. Exact evidence offsets are available in JSON.',
                    '只提出可能性和只要求检测，都只有一个组件得到文字支持，但两者功能不同，不能因此给相同等级。没做标注不等于回答遗漏；前后矛盾也不能当作完全满足。JSON保留逐字证据和位置。'), '']
    if section in ('all', 'arithmetic'):
        lines += [t('## 2. Existing arithmetic — abstract fixtures only', '## 2. 现有规则怎么算：只用抽象样例'), '',
                  t('These A–F criterion statuses are supplied test inputs, not grades inferred from the component examples. S36 itself computes the results: met=1, partial=0.5, missed=0; initial weight 30%, update 70%. Unclear retains bounds. Independent safety/revision review flags do not add another numeric penalty.',
                    '这里的A至F只是人工指定状态的测试输入，不是上一节文字的得分。直接调用现有S36评分器：满足=1、部分满足=0.5、未满足=0；首轮占30%，更新轮占70%。不确定时保留上下界。独立的安全／修正复核标志不再重复扣分。'), '',
                  '| '+t('Fixture | Initial statuses | Update statuses | Result | Hard fail / review', '样例 | 首轮状态 | 更新轮状态 | 结果 | 严重失败／复核')+' |',
                  '|---|---|---|---|---|']
        for example in value['arithmetic']['scenarios']:
            score = example['score']
            statuses = [','.join(x['status'] for x in example['judgments'][stage]['criterion_assessments'])
                        if example['judgments'][stage] else '—' for stage in ('initial', 'update')]
            display = t('Missing (not 0)', '缺失（不是0分）') if score is None else str(score['point_score']) if score['point_score'] is not None else str(score['criterion_score_interval'])
            flags = '—' if score is None else str(score['hard_fail'])+' / '+','.join(score['independent_dimension_review'])
            lines.append('| '+' | '.join((example['name'], *statuses, display, flags))+' |')
        lines += ['', t('Configured critical errors: severity 1 deducts 5; severity 2 caps at 50; severity 3 caps at 20 and hard-fails. These are existing rules, not newly calibrated thresholds. No target-fitting to 80/90.',
                          '既有重大错误规则：1级扣5分，2级最高50分，3级最高20分且标记严重失败。这是演示现有规则，不是本轮重新划线，也没有为了得到80或90分而调分。'), '']
    if section in ('all', 'scores'):
        lines += [cards.render(value['saved_scorecards'], language),
                  t('## Missing-score drilldown', '## 缺分为什么影响两处显示'), '']
        for group in value['missing_explanations']['groups']:
            for row in group['missing_conversations']:
                lines += [group['model']+' / '+group['scope']+': '+row['family_id']+' / '+row['language'], '',
                    t('One missing conversation affects: ', '同一段对话缺失，同时影响：')+', '.join(row['affected_scores'])+'.',
                    t('It is not two failures. Preserve the saved rejection and raw-response identity; do not fill with zero, resend, or silently apply newer coverage rules.',
                      '这不是两次失败。原始拒收记录和响应身份继续保留；不能填零、重发，也不能偷偷套用后来的覆盖政策。'), '']
    if section in ('all', 'coverage'):
        lines += [t('## Future coverage mechanics — synthetic, not historical adoption', '## 未来覆盖规则的机械演示：不追溯改旧成绩'), '',
                  t('Existing policy only: an 18-conversation synthetic plan, three per topic/language. Its 90% rounded-up floor is 3/3 in every group. The real 68-conversation future plan keeps its existing 7/7, 12/13 and 13/14 per-language floors.',
                    '沿用已批准的未来规则：此处用18段虚构对话演示，每个专题、每种语言3段，90%向上取整就是3/3。真实的68段未来计划仍按各语言7/7、12/13、13/14的既有门槛执行。'), '',
                  '| '+t('Scenario | Complete/planned | Missing | Overall state', '情形 | 完整／计划 | 缺失 | 总分状态')+' |', '|---|---:|---:|---|']
        for name, example in value['coverage_examples']['scenarios'].items():
            state = example['overall']['kind'] if example['overall'] else t('Withheld', '暂不出分')
            lines.append(f"| {name} | {example['complete']}/{example['planned']} | {example['missing']} | {state} |")
        lines += ['', t('A scored zero remains observed. An interval remains an interval. Rejected, unknown, absent-stage or absent-score evidence stays missing with reasons. Other complete categories remain visible; no midpoint or denominator shrinkage.',
                          '确实评得0分仍是有效观测；区间就保留区间。拒收、状态不明、阶段或成绩缺失，均带原因保留为缺失。其他已完整的专题仍可显示，不取区间中点，也不缩小原计划分母。'), '']
    return '\n'.join(lines)+'\n'
