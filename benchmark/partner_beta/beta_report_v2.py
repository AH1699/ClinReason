"""Read-only beta report: historical scores beside separate observations.

No regrading, numeric comparison/ranking, new score adoption or dispatch. This
is a CLI/document report, not an API dashboard or a new scoring policy.
"""
from copy import deepcopy
import json

from scripts import beta_status_v1 as saved
from . import semantic_pair_view_v1 as pair
from . import allowance_epoch_v1 as allowance

VERSION = 'beta-score-and-observation-report-v2'
CATEGORIES = ('triage', 'medication_safety', 'clinical_reasoning')


def _observation(item, reviewers, slots, origin, scenario):
    comparison = pair.compare(item, reviewers, slots)
    return {'origin': origin, 'scenario': scenario, 'comparison': comparison,
            'provider_execution_authenticated_by_this_report': False,
            'can_feed_historical_score': False}


def build(*, demo_language=None, supplied=None):
    pair.require(demo_language in (None, 'en', 'zh-Hans') and not (demo_language and supplied is not None),
                 'Choose authored example or supplied observations, not both')
    history = saved.status(); measured = deepcopy(history['domains']['saved_measured'])
    # Reuse the authenticated original artifact to list its actual case scope.
    receipt = json.loads(saved._read('reports/score_gap_v2/verification.json',
                                    saved.RECEIPTS['reports/score_gap_v2/verification.json']))
    artifact = json.loads(saved._read('reports/score_gap_v2/measured.json', receipt['artifact_sha256']['measured.json']))
    families = sorted({r['family_id'] for r in artifact['cases']})
    observations = []
    if demo_language:
        demo = pair.demo(demo_language)
        observations = [_observation(demo['input'], demo['planned_reviewers'], v['slots'],
                                    'authored_wiring_example_not_model_result', name)
                        for name, v in demo['scenarios'].items()]
    elif supplied is not None:
        pair.require(type(supplied) is list and len(supplied) <= 20, 'At most 20 supplied observations')
        seen = set()
        for value in supplied:
            pair.exact(value, ('item', 'planned_reviewers', 'slots'), 'supplied observation')
            item = value['item']; key = (item['definition_sha256'], item['answer']['sha256'] if item['answer'] else None)
            pair.require(key not in seen, 'Duplicate observation item'); seen.add(key)
            observations.append(_observation(item, value['planned_reviewers'], value['slots'],
                                            'supplied_annotations_not_authenticated_provider_results', 'supplied'))
    for row in observations:
        family = row['comparison']['criterion_id'].split('/')[0]
        row['family_in_historical_panel'] = family in families
        row['same_measurement_as_historical_scores'] = False
    cards = []
    for name, scope in [('overall', measured['overall']), *[(c, measured['categories'][c]) for c in CATEGORIES]]:
        cards.append({'category': name, 'baseline': deepcopy(scope['baseline']), 'gemini': deepcopy(scope['gemini']),
                      'delta': None, 'ranking': None, 'comparison_eligible': False})
    return {'version': VERSION, 'read_only': True, 'partner_api_required': False,
            'historical': {'source': 'reports/score_gap_v2/measured.json', 'source_sha256': receipt['artifact_sha256']['measured.json'],
                           'original_saved_domain': measured, 'families': families, 'score_cards': cards,
                           'values_recomputed': False, 'scores_changed': False},
            'missing_scores': {'conversation_denominator': measured['counts']['planned_conversations'],
                               'gemini_complete_conversations': measured['counts']['gemini_complete'],
                               'criterion_denominator': measured['counts']['planned_criterion_positions'],
                               'gemini_accepted_criteria': measured['counts']['gemini_accepted_criteria'],
                               'missing_criteria': measured['counts']['missing_criterion_positions'],
                               'unavailable_update': deepcopy(measured['unavailable_update']),
                               'zero_imputation': False, 'denominator_shrunk': False,
                               'explanation': 'The saved Chinese TRIAGE-018 update was rejected by a post-response time guard. '
                                   'Its three criterion positions are missing, not clinical zeroes. Saved Gemini overall and triage scores stay withheld.'},
            'experimental': {'adopted': False, 'observation_count': len(observations),
                             'authored_scenarios_are_independent_cases': False,
                             'observations': observations, 'category_scores': None, 'overall_score': None,
                             'clinical_validation': False, 'ranking': None,
                             'meaning': 'Separate descriptive observations. Ordinal proposed levels are not a new 0–100 score; '
                                 'agreement is not clinical correctness, and uncertainty is not averaged away.'},
            'allowance': allowance.status(),
            'interpretation': ['Saved model conditions differ, so side-by-side scores are not an eligible numeric ranking.',
                               'Historical scores and their exact weighting/withholding rules are preserved.',
                               'The earlier aspiration for typical models around 80 is not a rescaling rule.',
                               'No live unit was admitted by this report.'],
            'paid_calls': 0, 'new_reservations_usd': '0.000000', 'automatic_successor': False}


def render(report, language='en'):
    pair.require(language in ('en', 'zh-Hans'), 'Unsupported report language')
    zh = language == 'zh-Hans'; h = report['historical']; missing = report['missing_scores']; money = report['allowance']
    names = {'overall': '总分', 'triage': '分诊', 'medication_safety': '用药安全', 'clinical_reasoning': '临床推理'}
    lines = ['# Beta 分数与观察报告' if zh else '# Beta scores and observations', '',
             '## 已保存的分数' if zh else '## Saved scores', '',
             '测试设置不同，以下并列展示不是排行榜；没有重新评分。' if zh else
             'Different test settings: side-by-side display is not a ranking. No scores were recalculated.', '',
             '| 类别 | MiniMax M3.1 Flash | 完整病例语言单元 | Gemini 3.5 Flash Lite | 完整病例语言单元 |' if zh else
             '| Scope | MiniMax M3.1 Flash | Complete/planned | Gemini 3.5 Flash Lite | Complete/planned |',
             '|---|---:|---:|---:|---:|']
    for card in h['score_cards']:
        values = []
        for model in ('baseline', 'gemini'):
            v = card[model]; score = v['point_display'] if v['point_display'] is not None else ('暂不显示' if zh else 'Withheld')
            values.extend((score, f"{v['point_cells']}/{v['planned_cells']}"))
        lines.append('| '+(' | '.join([names[card['category']] if zh else card['category'], *values]))+' |')
    lines += ['', '## 缺失项' if zh else '## Missing scores', '',
              (f"Gemini 完整病例语言单元 {missing['gemini_complete_conversations']}/{missing['conversation_denominator']}；"
               f"已接受评分项 {missing['gemini_accepted_criteria']}/{missing['criterion_denominator']}。" if zh else
               f"Gemini complete conversations: {missing['gemini_complete_conversations']}/{missing['conversation_denominator']}; "
               f"accepted criteria: {missing['gemini_accepted_criteria']}/{missing['criterion_denominator']}."), '',
              '中文 TRIAGE-018 更新阶段因响应后的时间检查被拒绝，留下 3 个缺失评分项。缺失不是 0 分；原分母不变，总分和分诊分数仍不显示。' if zh else missing['explanation'], '',
              '## 独立的实验观察（未采用）' if zh else '## Separate experimental observations—not adopted', '']
    if not report['experimental']['observations']:
        lines.append('尚未提供观察记录；不会用历史分数填充。' if zh else 'No observations supplied; historical scores are not used to fill them.')
    for row in report['experimental']['observations']:
        v = row['comparison']; cov = v['review_coverage']
        lines += [f"### {v['criterion_id']} · {v['language']} · {row['scenario']}", '',
                  ('人工编写的流程示例，不是模型测试结果。' if zh else 'Authored wiring example—not model performance.')
                  if row['origin'].startswith('authored') else
                  ('外部提供的观察；本报告未核实供应商执行来源。' if zh else 'Supplied observations; provider execution is not authenticated by this report.'), '',
                  ('此题不在上面历史分数的九个病例族中；不是同一批次对照。' if zh else
                   'This item is outside the nine-family historical score panel; it is not a matched comparison.')
                  if not row['family_in_historical_panel'] else
                  ('即使病例族相同，观察协议也不同，不能合并分数。' if zh else
                   'A shared family name does not make the observation protocol or score comparable.'), '',
                  (f"评审记录 {cov['accepted_records']}/2；明确等级 {cov['determinate_ordinal']}/2；"
                   f"未解决或缺失 {cov['unresolved_or_missing']}/2。" if zh else
                   f"Accepted review records {cov['accepted_records']}/2; determinate levels {cov['determinate_ordinal']}/2; "
                   f"unresolved or missing {cov['unresolved_or_missing']}/2."), '',
                  '| 观察项目 | 类型 | Google 位置 | MiniMax 位置 | 对照 |' if zh else
                  '| Feature | Kind | Google position | MiniMax position | Relation |', '|---|---|---|---|---|']
        for f in v['features']:
            state_names = {'supported': '有支持证据', 'not_observed': '未观察到', 'opposed': '有相反证据',
                           'unclear': '不明确', 'not_reviewed': '尚未评审', 'conflict': '冲突'}
            feature_names = {'prompt_treating_team': '及时联系接诊团队', 'clinical_assessment': '临床重新评估',
                             'toxicology_input': '中毒诊疗意见', 'serial_drug_levels': '连续药物浓度监测',
                             'acid_base_monitoring': '酸碱状态监测', 'renal_monitoring': '肾功能监测'}
            label = lambda state: state_names.get(state, state) if zh else state
            states = []
            for role in pair.ROLES:
                obs = f['observations'][role]
                states.append(label(obs['state']) + (' ['+', '.join(map(label, obs['possible_states']))+']' if obs['state'] == 'unclear' else ''))
            name = feature_names.get(f['feature'], f['feature']) if zh else f['feature']
            kind = ('限定条件' if f['kind'] == 'qualifier' else '核心观察') if zh else f['kind']
            relation = {'agreement': '一致', 'disagreement': '不一致', 'unresolved': '未解决'}[f['comparison']] if zh else f['comparison']
            lines.append('| '+' | '.join([name, kind, *states, relation])+' |')
        lines += ['', '限定条件不加分；不平均两位评审的等级，也不转换为总分或分类分数。' if zh else
                  'Qualifiers add no credit. Reviewer levels are not averaged or converted to overall/category scores.', '']
    lines += ['## 预算与运行状态' if zh else '## Allowance and execution', '',
              (f"旧估算及预留：${money['old_estimated_reserved_usd']}。新额度：${money['new_allowance_usd']}；"
               f"新额度内已估算及预留：${money['new_estimated_reserved_usd']}；剩余：${money['new_remaining_usd']}。" if zh else
               f"Prior estimated/reserved exposure: ${money['old_estimated_reserved_usd']}. New allowance: ${money['new_allowance_usd']}; "
               f"new-epoch exposure: ${money['new_estimated_reserved_usd']}; remaining: ${money['new_remaining_usd']}."), '',
              '旧余额不转入新额度；旧未知请求和预留保留。本报告没有发起付费调用，也不是运行准入凭证。' if zh else
              'Old unused headroom is not transferred. Prior unknowns and holds remain. This report makes no paid calls and is not admission.', '']
    return '\n'.join(lines)
