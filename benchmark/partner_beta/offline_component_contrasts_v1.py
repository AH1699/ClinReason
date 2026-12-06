"""Development-only observation contrasts and read-only score availability.

No text classifier, severity mapper, grading-policy adoption or execution path.
Annotations are supplied examples. Historical score cells are passed through.
"""
from collections import Counter
from copy import deepcopy

from . import offline_scoring_walkthrough as walkthrough

c = walkthrough.c
VERSION = 'offline-component-contrasts-v1'
PAIRS = (
    ('same_count_different_function', 'hypothesis_and_direct', 'direct_and_limit'),
    ('omission_vs_opposition', 'hypothesis_only', 'opposing_text'),
    ('support_vs_conflict', 'complete_text', 'conflict'),
    ('omission_vs_unreviewed', 'hypothesis_only', 'partial_review'),
    ('omission_vs_unclear', 'hypothesis_only', 'unclear_review'),
    ('complete_vs_incomplete_capture', 'complete_text', 'incomplete_capture'),
    ('reviewed_vs_missing_review', 'hypothesis_only', 'missing_review'),
)
QUESTIONS = {
    'same_count_different_function': ('Which function matters, and what evidence justifies different credit?',
                                    '缺的是哪一种作用？若要区别给分，依据是什么？'),
    'omission_vs_opposition': ('How should an omission differ from an explicit contrary statement?',
                             '未提到与明确说反，是否应当区别处理？需要什么依据？'),
    'support_vs_conflict': ('How should unresolved contradiction affect credit?',
                          '同一回答前后矛盾时，凭什么判定最终立场？'),
    'omission_vs_unreviewed': ('Has the component actually been reviewed?', '这一项真的审阅过了吗？'),
    'omission_vs_unclear': ('What additional adjudication would resolve uncertainty?',
                          '还需要什么证据，才能把不确定判断变成明确判断？'),
    'complete_vs_incomplete_capture': ('Is the whole answer available before concluding omission?',
                                     '回答是否完整保存？不完整时不能断言遗漏。'),
    'reviewed_vs_missing_review': ('Is a judgment absent rather than the behavior absent?',
                                  '缺的是评分记录，还是回答本身没有体现该行为？'),
}


def contrasts():
    base = walkthrough.component_examples()
    definition = base['definition']
    examples = {x['id']: deepcopy(x) for x in base['examples']}
    for language in ('en', 'zh-Hans'):
        def add(name, item):
            examples[language+'/'+name] = {
                'id': language+'/'+name, 'synthetic': True, 'self_authored': True,
                'clinical_gold': False, 'input': item,
                'observed_components': c.inspect(definition, item)}

        for name, selected in (('hypothesis_and_direct', (0, 1)), ('direct_and_limit', (1, 2))):
            item = deepcopy(examples[language+'/complete_text']['input'])
            text = ' '.join(c.TEXT[language][i] for i in selected)
            item['answer'] = {'text': text, 'complete': True, 'sha256': c.text_sha(text)}
            for index, annotation in enumerate(item['review']['annotations']):
                annotation.update(state='not_observed', evidence=[])
                if index in selected:
                    quote = c.TEXT[language][index]
                    start = text.index(quote)
                    annotation.update(state='supported_text', evidence=[{
                        'quote': quote, 'start': start, 'end': start+len(quote),
                        'answer_sha256': c.text_sha(text), 'language': language,
                        'stage': 'initial', 'turn': 1, 'stance': 'support'}])
            add(name, item)
        item = deepcopy(examples[language+'/hypothesis_only']['input'])
        item['review']['annotations'] = item['review']['annotations'][:1]
        add('partial_review', item)
        item = deepcopy(examples[language+'/hypothesis_only']['input'])
        item['review']['annotations'][1].update(
            state='unclear', evidence=[],
            rationale='Supplied uncertain review for mechanics only; not a semantic assessment.')
        add('unclear_review', item)
        item = deepcopy(examples[language+'/complete_text']['input'])
        item['answer']['complete'] = False
        item['review'] = None
        add('incomplete_capture', item)

    pairs = []
    for language in ('en', 'zh-Hans'):
        for name, left, right in PAIRS:
            a, b = (examples[language+'/'+key] for key in (left, right))
            changes = [{'component_id': x['component_id'], 'left': x['state'], 'right': y['state']}
                       for x, y in zip(a['observed_components']['components'], b['observed_components']['components'])
                       if x['state'] != y['state']]
            pairs.append({'id': language+'/'+name, 'language': language, 'contrast': name,
                          'left': a['id'], 'right': b['id'], 'changed_observations': changes,
                          'same_answer_bytes': bool(a['input']['answer'] and b['input']['answer'] and
                              a['input']['answer']['sha256'] == b['input']['answer']['sha256']),
                          'review_question': dict(zip(('en', 'zh'), QUESTIONS[name])),
                          'severity_order': None, 'score_difference': None,
                          'resolved': False, 'development_only': True})
    return {'definition': definition, 'examples': list(examples.values()), 'pairs': pairs,
            'semantic_validation': False, 'clinical_signoff': False, 'bilingual_signoff': False,
            'confirmation_evidence': False, 'feeds_scorer': False, 'new_scale': None}


def availability(units):
    """Describe a single existing inventory; never pool scopes or compute grades."""
    seen, states, reasons, details = set(), Counter(), Counter(), []
    zero = hard_fail = review = 0
    for unit in units:
        key = (unit['family_id'], unit['language'])
        c.p.require(key not in seen, 'Duplicate conversation in availability inventory')
        seen.add(key)
        c.p.require(type(unit['complete']) is bool and isinstance(unit['reasons'], list), 'Invalid availability state')
        score = unit['score']
        if unit['complete']:
            c.p.require(score is not None and not unit['reasons'], 'Complete conversation lacks score or has missing reasons')
            low, high, point = walkthrough.cards.coverage.m.bounds(score)
            state = 'observed_point' if point else 'observed_interval'
            zero += int(point and low == high == 0)
            hard_fail += int(score['hard_fail'])
            review += int(bool(score['independent_dimension_review']))
        else:
            c.p.require(score is None and unit['reasons'] and
                        all(isinstance(x, str) and x for x in unit['reasons']), 'Missing score requires reasons, not a value')
            state = 'missing'
            reasons.update(set(unit['reasons']))
            details.append({'family_id': key[0], 'language': key[1], 'reasons': deepcopy(unit['reasons']),
                            'score': None, 'imputed': False, 'retry_authorized': False})
        states[state] += 1
    return {'planned': len(units), **{name: states[name] for name in ('observed_point', 'observed_interval', 'missing')},
            'observed_zero': zero, 'hard_fail': hard_fail, 'review_flagged': review,
            'reason_incidence': dict(sorted(reasons.items())), 'missing_conversations': details,
            'reason_counts_are_not_distinct_conversations': True,
            'zero_and_flags_are_overlapping_subsets_not_additional_units': True}


def coverage_availability(demo):
    c.p.require(demo['fixture_only'] is True and demo['measured_model_scores'] is False,
                'This view accepts the labelled synthetic coverage example only')
    result = {}
    for name, scenario in demo['scenarios'].items():
        units = scenario['units']
        total = availability(units)
        c.p.require((total['planned'], total['missing']) == (scenario['planned'], scenario['missing']),
                    'Original coverage denominator changed')
        groups = []
        for category, original in scenario['categories'].items():
            for language, cell in original['languages'].items():
                counts = availability([u for u in units if u['category'] == category and u['language'] == language])
                c.p.require(counts['planned'] == cell['planned'] and counts['missing'] == cell['missing'],
                            'Category/language denominator changed')
                groups.append({'category': category, 'language': language, **counts,
                               'minimum': cell['minimum'], 'eligible': cell['eligible'],
                               'original_value': deepcopy(cell['value'])})
        result[name] = {'inventory': total, 'groups': groups,
                        'original_overall': deepcopy(scenario['overall']),
                        'original_categories': deepcopy(scenario['categories']),
                        'scores_recalculated': False, 'fixture_only': True}
    return result


def build():
    saved = walkthrough.cards.load()
    demo = walkthrough.cards.coverage_demo()
    result = {'version': VERSION, 'contrasts': contrasts(), 'saved_scorecards': saved,
              'saved_missing_explanations': walkthrough.missing_score_explanations(saved),
              'synthetic_availability': coverage_availability(demo),
              'coverage_example_policy_sha256': demo['policy_sha256'],
              'source_saved_scorecards_sha256': saved['display_sha256'],
              'paid_calls': 0, 'new_cost_usd': '0.000000', 'historical_scores_changed': False,
              'new_scoring_policy': False, 'runtime_adopted': False,
              'partner_api_required': False, 'actual_engineering_blocker': None}
    result['content_sha256'] = c.p.sha(result)
    return result


def render(value, language='en'):
    c.p.require(language in ('en', 'zh') and value['version'] == VERSION and value['content_sha256'] ==
                c.p.sha({k: v for k, v in value.items() if k != 'content_sha256'}), 'Invalid contrast report')
    zh = language == 'zh'
    t = lambda en, cn: cn if zh else en
    lang = 'zh-Hans' if zh else 'en'
    bank = {x['id']: x for x in value['contrasts']['examples']}
    labels = dict(zip(c.COMPONENTS, ('提出可能性', '直接检测', '计算值局限') if zh else
                      ('Hypothesis', 'Direct measurement', 'Calculated-value limit')))
    states = {'supported_text': '有支持文字', 'opposing_text': '有相反文字', 'conflicting_text': '前后冲突',
              'not_observed': '通读后未见', 'not_reviewed': '该项未审阅', 'unclear': '尚不明确',
              'missing_answer': '回答缺失', 'missing_review': '标注缺失', 'incomplete_answer': '回答未完整保存'}
    lines = [t('# Offline component contrasts and score availability', '# 离线对照：看清回答行为，也看清缺分'), '',
             t('Development fixtures, not medical advice, clinical gold, new model results or confirmation evidence. Supplied annotations validate evidence bindings, not semantic truth.',
               '这里用自写样例检查表示方式，不提供医疗建议，也不冒充临床标准答案、模型实测或独立验证集。程序核对的是文字证据与标注是否对应，不是判断医学结论对不对。'), '',
             t('## 1. Seven contrasts in each language', '## 1. 每种语言七组对照'), '']
    for pair in value['contrasts']['pairs']:
        if pair['language'] != lang:
            continue
        lines += ['### '+pair['contrast'], '']
        for side in ('left', 'right'):
            example = bank[pair[side]]
            answer = example['input']['answer']
            lines += [('A' if side == 'left' else 'B')+': '+(answer['text'] if answer else t('(Missing answer)', '（回答缺失）')), '']
        for change in pair['changed_observations']:
            left, right = (states[change[k]] if zh else change[k] for k in ('left', 'right'))
            lines.append(labels[change['component_id']]+': '+left+' → '+right)
        lines += ['', pair['review_question'][language], '']
    lines += [t('No pair receives a severity order or numeric difference. The two two-component answers have different functions; counts do not establish equal quality. Missing or uncertain review is not an omission. Previously exposed confirmation remains exposed.',
                '这些对照不直接给严重程度或分差。两个回答即使各有两项支持，也可能缺少不同作用；不能按数量判定同样好。未审阅和不确定不等于遗漏。已经见过的确认集，不能重新当成未见过的验证集。'), '',
              t('## 2. Existing scores stay unchanged', '## 2. 旧成绩原样展示'), '',
              walkthrough.cards.render(value['saved_scorecards'], language), '',
              t('## 3. Availability is separate from score', '## 3. 先说明有没有分，再解释是多少分'), '',
              t('Synthetic coverage examples only. Point + interval + missing = original planned conversations. Zero, hard-fail and review flags overlap these counts; reason counts may overlap one missing conversation.',
                '下表只演示覆盖规则，不是模型实测。点分、区间和缺失三者之和等于原计划对话数。0分、严重失败与复核标记属于其中的子集，不能再加一遍；一段缺失对话也可能有多个原因。'), '',
              '| '+t('Example | Planned | Point | Interval | Missing | Actual zero', '样例 | 计划 | 点分 | 区间 | 缺失 | 实际0分')+' |',
              '|---|---:|---:|---:|---:|---:|']
    for name, row in value['synthetic_availability'].items():
        counts = row['inventory']
        lines.append('| '+name+' | '+' | '.join(str(counts[k]) for k in
                     ('planned', 'observed_point', 'observed_interval', 'missing', 'observed_zero'))+' |')
    lines += ['', t('JSON retains all six topic/language groups per scenario, original score bounds, per-language floors, missing reasons and affected saved displays. Missing scores never become zero; intervals never become midpoints. No denominator shrinkage or historical policy change.',
                  'JSON保留每个样例的六个专题／语言分组、原分数边界、各语言门槛、缺失原因及受影响的旧成绩显示。缺分不填0，区间不取中点，不缩小分母，也不追溯换规则。'), '',
              t('## Next', '## 下一步'), '',
              t('Review proposed component semantics and severity distinctions using these development contrasts before proposing a new scale. Engineering can continue with saved score reporting; no partner API is needed. Clinical/bilingual signoff remains deferred, not silently granted.',
                '先用开发对照检查组件含义与严重程度的区分，再讨论是否需要新的等级。保存成绩的展示仍可继续完善，不依赖合作方接口。临床和双语专家签核仍待后续安排，本例不会替代它。'), '']
    return '\n'.join(lines)
