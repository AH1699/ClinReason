"""Read-only topic scorecards and explicitly synthetic coverage examples.

No new score formula, historical activation of the future coverage policy, or
conversion of component counts into grades. Real cards copy authenticated saved
scores; synthetic demos exercise the existing future coverage arithmetic only.
"""
from copy import deepcopy
from fractions import Fraction

from scripts import partner_beta_handoff_summary_v2 as saved
from . import coverage_policy_v1 as coverage
from . import observable_components_v1 as components

p = components.p
VERSION = 'beta-scorecard-v1-readonly'
CATEGORIES = tuple(coverage.m.CATEGORIES)
LABELS = {'overall': ('Overall', '总分'), 'triage': ('Triage', '分诊'),
          'medication_safety': ('Medication safety', '用药安全'),
          'clinical_reasoning': ('Clinical reasoning topic', '临床推理专题')}


def score_cell(aggregate):
    """Display an existing aggregate without computing any replacement score."""
    a = deepcopy(aggregate)
    keys = ('planned_cells', 'point_cells', 'interval_only_cells', 'missing_cells')
    p.require(all(type(a.get(k)) is int and a[k] >= 0 for k in keys)
              and a['planned_cells'] > 0 and a['planned_cells'] == sum(a[k] for k in keys[1:]), 'Score coverage denominator differs')
    p.require(a.get('missing_is_not_zero') is True and isinstance(a.get('withholding_reasons'), list)
              and isinstance(a.get('missing'), list), 'Explicit missing reasons required')
    point, interval = a.get('point'), a.get('scoring_interval')
    if a['missing_cells']:
        p.require(point is None and interval is None and a.get('point_exact') is None
                  and a.get('point_display') is None and a['withholding_reasons'], 'Historical incomplete headline cannot be promoted')
        status = 'withheld'
    elif point is not None:
        p.require(type(point) in (int, float) and 0 <= point <= 100 and interval is None
                  and a['interval_only_cells'] == 0 and a.get('point_display') is not None
                  and a.get('point_exact') is not None, 'Point score requires complete point coverage')
        exact = Fraction(int(a['point_exact']['numerator']), int(a['point_exact']['denominator']))
        p.require(0 <= exact <= 100 and abs(float(exact)-point) <= 0.005001, 'Displayed and exact scores differ')
        status = 'available_point'
    elif interval is not None:
        p.require(a.get('point_exact') is None and a.get('point_display') is None
                  and a['interval_only_cells'] > 0, 'Do not replace an interval with a midpoint')
        status = 'available_interval'
    else:
        p.require(a['withholding_reasons'], 'Unavailable score requires an explicit reason')
        status = 'withheld'
    return {'status': status, 'score': point, 'display': a.get('point_display'),
            'score_exact': deepcopy(a.get('point_exact')), 'scoring_interval': deepcopy(interval),
            'coverage': {'complete': a['point_cells']+a['interval_only_cells'], 'planned': a['planned_cells'],
                         'point': a['point_cells'], 'interval': a['interval_only_cells'], 'missing': a['missing_cells']},
            'withholding_reasons': deepcopy(a['withholding_reasons']), 'missing': deepcopy(a['missing']),
            'original_aggregate': a}


def compile_view(view):
    p.require(view['version'] == saved.VERSION and view['display_sha256'] == p.sha({k: v for k, v in view.items() if k != 'display_sha256'}),
              'Authenticated saved handoff required')
    models = {name: view['protocols'][name]['candidate_model'] for name in ('baseline', 'matched_candidate')}
    scope = view['broader']['scope']
    scopes = [
        ('full_baseline', 'baseline', 34, view['baseline']['canonical']['headline'],
         {c: view['baseline']['canonical']['categories'][c]['bilingual'] for c in CATEGORIES}),
        ('matched_six', 'baseline', 3, view['previous_six']['overall']['baseline'],
         {c: view['previous_six']['categories'][c]['baseline'] for c in CATEGORIES}),
        ('matched_six', 'matched_candidate', 3, view['previous_six']['overall']['new'],
         {c: view['previous_six']['categories'][c]['new'] for c in CATEGORIES}),
        ('broader_eighteen', 'baseline', 9, scope['overall']['baseline'],
         {c: scope['categories'][c]['baseline'] for c in CATEGORIES}),
        ('broader_eighteen', 'matched_candidate', 9, scope['overall']['gemini'],
         {c: scope['categories'][c]['gemini'] for c in CATEGORIES}),
    ]
    cards = []
    for scope_id, role, families, overall, categories in scopes:
        cards.append({'scope': scope_id, 'candidate_role': role, 'model': models[role], 'families': families,
                      'overall': score_cell(overall), 'categories': {c: score_cell(categories[c]) for c in CATEGORIES}})
    value = {'version': VERSION, 'as_of_date': '2026-11-08', 'measurement_kind': 'preserved_saved_model_results',
             'cards': cards, 'category_order': list(CATEGORIES), 'category_meaning': 'clinical_topic_not_quality_dimension',
             'quality_dimensions': {'score': None, 'state': 'not_adopted',
                                    'reason': 'Observable components and proposed dimension mappings do not establish a validated quality scale.'},
             'component_example': {'path': 'data/proposals/observable_components_v1.json', 'affects_scores': False},
             'missing_detail': deepcopy(view['missing']), 'protocols': deepcopy(view['protocols']),
             'candidate_settings': deepcopy(view['candidate_settings']), 'judge_settings': deepcopy(view['judge_settings']),
             'comparison_conditions': deepcopy(view['comparison_conditions']),
             'comparison_rule': 'Compare only compatible protocols and the same named scope; no cross-scope ranking or imputation.',
             'historical_coverage_rule_unchanged': True, 'future_coverage_policy_retroactively_applied': False,
             'ranking': None, 'regraded': False, 'new_calls': 0,
             'budget': deepcopy(view['budget']), 'source_handoff_sha256': view['display_sha256'],
             'source_refs': deepcopy(view['sources']), 'clinical_signoff': False, 'partner_api_required': False}
    value['display_sha256'] = p.sha(value)
    return value


def load():
    before = components.preservation()
    result = compile_view(saved.load())
    p.require(result['budget']['estimated_reserved_total_usd'] == before['cost']['estimated_reserved_total_usd']
              and result['budget']['remaining_usd'] == before['cost']['remaining_usd'], 'Current budget differs')
    p.require(before == components.preservation(), 'Historical evidence changed during display')
    return result


def render(value, language='en'):
    p.require(language in ('en', 'zh') and value['version'] == VERSION and
              value['display_sha256'] == p.sha({k: v for k, v in value.items() if k != 'display_sha256'}), 'Invalid scorecard or language')
    zh = language == 'zh'
    t = lambda en, cn: cn if zh else en
    rows = [c for c in value['cards'] if c['scope'] == 'broader_eighteen']
    baseline, candidate = rows
    lines = [t('# Beta topic scores — preserved results', '# 测试版专题分数：保存结果只读展示'), '',
             t('Broader scope: nine families, 18 planned conversations. These are provisional historical measurements, not newly calibrated scores.',
               '本表采用九个病例族、18段计划对话的扩展范围。数值来自原有暂定评分，不是本轮重新校准所得。'), '',
             '| '+t('Topic', '专题')+' | '+baseline['model']+' | '+t('Complete/planned', '完整/计划')+' | '+candidate['model']+' | '+t('Complete/planned', '完整/计划')+' |',
             '|---|---:|---:|---:|---:|']
    for topic in ('overall', *value['category_order']):
        cells = [row['overall'] if topic == 'overall' else row['categories'][topic] for row in rows]
        values = []
        for cell in cells:
            values.extend([cell['display'] if cell['status'] == 'available_point' else
                           t('Interval (see JSON)', '区间（见JSON）') if cell['status'] == 'available_interval' else t('Withheld', '暂不出分'),
                           str(cell['coverage']['complete'])+'/'+str(cell['coverage']['planned'])])
        lines.append('| '+LABELS[topic][int(zh)]+' | '+' | '.join(values)+' |')
    missing = value['missing_detail']
    lines += ['', t('Missing score: ', '缺失分数：')+'`'+missing['family_id']+' / '+missing['language']+' / '+missing['stage']+'`.',
              t('The saved response was excluded by the original post-response timing guard. It remains missing, not zero. No retry, replacement or retroactive coverage-policy change.',
                '原响应被当时的响应后计时规则拒收，仍按缺失处理，不填零。本轮没有重发、替换，也没有把新覆盖政策追溯套用到旧成绩。'), '',
              t('These are clinical-topic scores. Reasoning, correctness, safety and communication as quality dimensions are a different measurement; no new dimension score or component-count grade is adopted.',
                '这里的分诊、用药安全、临床推理是病例专题。推理质量、正确性、安全性和沟通质量属于另一组质量维度，不能混为一谈；本轮不把组件数量当分数，也不采用新的维度分数。'), '',
              t('JSON also preserves the complete MiniMax baseline and the earlier matched six-conversation comparison. Different scopes must not be ranked against each other.',
                'JSON还保留MiniMax完整基线和此前六段配对比较。不同范围、不同分母不能拼成排行榜。'), '',
              t('Estimated/reserved: $', '估算及预留占用：$')+value['budget']['estimated_reserved_total_usd']+
              t('; remaining: $', '；剩余：$')+value['budget']['remaining_usd']+t('. New spending: $0. Not an invoice.', '。本轮新增费用为0；这些数字不是发票金额。')]
    return '\n'.join(lines)+'\n'


def coverage_demo():
    """Small mechanical test population, never an enrolled or measured run."""
    protocol = {key: 'synthetic-'+key for key in coverage.m.PROTOCOL_FIELDS}
    planned, records = [], []
    for category, point in zip(CATEGORIES, (30, 50, 70)):
        for number in range(3):
            for language in coverage.m.LANGUAGES:
                row = {'family_id': 'SYNTHETIC-'+category+'-'+str(number), 'language': language,
                       'category': category, 'case_hash': p.sha([category, number, language])}
                planned.append(row)
                records.append({**row, 'protocol': deepcopy(protocol),
                    'stages': {s: {'candidate': 'accepted', 'judge': 'accepted'} for s in coverage.m.STAGES},
                    'score': {'score_version': 's36-v1-variable-criteria-provisional', 'point_score': point,
                              'criterion_score_interval': [point, point], 'hard_fail': False, 'independent_dimension_review': []}})
    config = coverage.config_for(planned)
    scenarios = {}
    for name in ('complete', 'actual_zero', 'interval', 'rejected_update', 'unknown_update', 'absent_score', 'absent_record'):
        bank = deepcopy(records)
        if name == 'actual_zero':
            bank[0]['score'].update(point_score=0, criterion_score_interval=[0, 0], hard_fail=True)
        elif name == 'interval':
            bank[0]['score'].update(point_score=None, criterion_score_interval=[10, 30])
        elif name in ('rejected_update', 'unknown_update'):
            bank[0]['stages']['update']['judge'] = name.split('_')[0]
            bank[0]['score'] = None
        elif name == 'absent_score': bank[0]['score'] = None
        elif name == 'absent_record': bank.pop(0)
        units = coverage.m.inventory(planned, bank, protocol)
        scenarios[name] = coverage.aggregate(units, config)
    return {'version': 'beta-scorecard-coverage-demo-v1', 'fixture_only': True, 'measured_model_scores': False,
            'original_plan': planned, 'original_plan_sha256': p.sha(planned), 'protocol': protocol,
            'policy_sha256': coverage.POLICY_SHA256, 'registered_future_run': False,
            'synthetic_score_basis': 'Mechanical constants 30, 50 and 70 test arithmetic only, not a target score distribution.',
            'scenarios': scenarios, 'historical_regrade': False, 'paid_calls': 0}
