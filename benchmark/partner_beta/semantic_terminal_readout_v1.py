"""Read-only terminal narrative; preserves the original report and all grades.

The original v1 renderer is frozen by its acceptance receipt. This separate
projection corrects provider-role attribution, not scoring or validation.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from scripts import beta_saved_scores_v1 as saved

ROOT = Path(__file__).resolve().parents[2]
INITIAL = {
    'reports/semantic_native_v1/report.json': 'ab8b69b4b1b7f25e48a819ca6edd9dea689295d7c4e32d43642fccbb8c36bd2f',
    'reports/semantic_native_v1/REPORT_EN.md': 'a2182d6ab7c2c7aaebdb89778fc3032e70ec93afa9bcdcfe8bb3392fc211fa56',
    'reports/semantic_native_v1/REPORT_ZH.md': '6f7f4d4ee1d47e9e87a528b7f3951856ea527a9e7cf65bd89b32a846819142b4',
}


def source():
    for name, expected in INITIAL.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != expected:
            raise ValueError('Initial report generation changed: '+name)
    return json.loads((ROOT/'reports/semantic_native_v1/report.json').read_text())


def project(value):
    comparison = value['experimental']['observation']['comparison']
    states = {r: v['record_state'] for r, v in comparison['reviews'].items()}
    if (not value['execution']['closed_verified'] or
            value['execution']['dispatches'] != 2 or
            value['execution']['request_states'] != {'accepted': 1, 'rejected': 1} or
            states != {'review_google': 'rejected', 'review_minimax': 'not_dispatched'} or
            comparison['review_coverage']['accepted_records'] != 0):
        raise ValueError('Not the exact closed terminal outcome')
    return {
        'version': 'semantic-terminal-narrative-v1',
        'original_report_sha256': INITIAL,
        'narrative_only': True,
        'historical': deepcopy(value['historical']),
        'missing_scores': deepcopy(value['missing_scores']),
        'execution': deepcopy(value['execution']),
        'budget_at_closeout': deepcopy(value['allowance']),
        'review_states': states,
        'review_coverage': deepcopy(comparison['review_coverage']),
        'features': deepcopy(comparison['features']),
        'planned_provider_correlation': 'MiniMax was planned as candidate and one reviewer; its review was never dispatched.',
        'canonical_score': None, 'category_scores': None, 'ranking': None,
        'historical_scores_changed': False, 'provider_calls_by_readout': 0,
        'current_balance_after_closeout_not_claimed': True,
    }


def diagnose(text, item):
    """No output repair/adoption. Counterfactual envelope test is diagnostic only."""
    from . import semantic_unit_v1 as semantic
    from .adapter import strict_json
    result = {'output_text_sha256': hashlib.sha256(text.encode()).hexdigest(),
              'diagnostic_only': True, 'review_accepted': False,
              'grade': None, 'original_response_modified': False,
              'counterfactual_envelope_test': None}
    try:
        strict_json(text.encode(), 2097152)
        result['strict_json_error'] = None
    except ValueError as error:
        result['strict_json_error'] = str(error)
    # This does not change the producer's rejection or save any repaired review.
    if text.startswith('```json\n') and text.rstrip().endswith('\n```'):
        check = {'performed': True, 'accepted': False, 'grade': None}
        try:
            payload = text.removeprefix('```json\n').rstrip().removesuffix('\n```')
            review = strict_json(payload.encode(), 2097152)
            semantic.anchors.evaluate({**item, 'review': review})
            check['validation_error'] = None
        except ValueError as error:
            check['validation_error'] = str(error)
        result['counterfactual_envelope_test'] = check
    return result


def render(value, language='en'):
    if language not in ('en', 'zh-Hans'):
        raise ValueError('Unsupported language')
    zh = language == 'zh-Hans'
    e, a, coverage = value['execution'], value['budget_at_closeout'], value['review_coverage']
    lines = [saved.render(value, language),
        '## 已关闭的小规模测试' if zh else '## Closed bounded observation test', '',
        (f"已核验：发出 {e['dispatches']}/{e['planned_requests']} 次请求；1 次接受、1 次拒收、1 次未发送。拒收后按原计划停止，没有重试。" if zh else
         f"Verified: {e['dispatches']}/{e['planned_requests']} requests sent; 1 accepted, 1 rejected, 1 not dispatched. The unit stopped on rejection without retry."), '',
        '| 任务 | 模型 | 实际结果 |' if zh else '| Role | Model | Actual result |',
        '|---|---|---|',
        '| 候选回答 | MiniMax M3.1 Flash | 接受 |' if zh else '| Candidate answer | MiniMax M3.1 Flash | Accepted |',
        '| Google 评审 | Gemini 3.8 Flash | 拒收；不是零分 |' if zh else '| Google review | Gemini 3.8 Flash | Rejected; not a zero score |',
        '| MiniMax 评审 | MiniMax M3 | 未发送 |' if zh else '| MiniMax review | MiniMax M3 | Not dispatched |', '',
        (f"可用评审 {coverage['accepted_records']}/2；明确等级 {coverage['determinate_ordinal']}/2；未解决或缺失 {coverage['unresolved_or_missing']}/2。所有观察项均无可用评审，不能比较或汇总为分数。" if zh else
         f"Usable reviews {coverage['accepted_records']}/2; determinate levels {coverage['determinate_ordinal']}/2; unresolved or missing {coverage['unresolved_or_missing']}/2. No features can be compared or aggregated into a score."), '',
        'Google 已返回 HTTP 200，但输出包在 Markdown 代码块里，不符合冻结的 JSON 格式。离线去除外层代码块后，原验证器仍报引用不匹配。这里只定位原因，未修复或接纳该评审。' if zh else
        'Google returned HTTP 200, but wrapped the output in Markdown rather than the frozen JSON format. An offline envelope-only diagnostic still failed exact citation validation. This identifies the failure; it does not repair or accept the review.', '',
        '原计划让 MiniMax 同时提供候选回答和一位评审，存在同供应商相关性；实际上 MiniMax 评审未发送。本例已曝光，仅作开发记录，不构成临床验证。' if zh else
        'The planned provider roles share MiniMax for the candidate and one reviewer, a potential correlation. In fact, the MiniMax review was not dispatched. This exposed development example is not clinical validation.', '',
        '## 关闭时的预算记录' if zh else '## Budget snapshot at closeout', '',
        (f"实际 token 用量估算 ${e['known_token_estimate_usd']}；含余量的子请求估算 ${e['child_estimated_reserved_usd']}，已包含在保留的 ${e['outer_hold_retained_usd']} 单元额度内，不重复相加。新增 $50 额度剩余 ${a['new_remaining_usd']}。" if zh else
         f"Actual-token estimate ${e['known_token_estimate_usd']}; conservative child estimate ${e['child_estimated_reserved_usd']} is contained within the retained ${e['outer_hold_retained_usd']} unit envelope, not added twice. Remaining from the new $50 allowance: ${a['new_remaining_usd']}."), '',
        (f"此前估算及保留额度 ${a['old_estimated_reserved_usd']} 不变，其中原有 $5 保留额未释放。以上不是账单，也不代表关闭后任意时刻的实时余额。" if zh else
         f"Prior estimated/reserved exposure ${a['old_estimated_reserved_usd']} is unchanged, including the original $5 hold. These are not invoices or a live balance after closeout."), '',
        '## 保存与后续' if zh else '## Preservation and next step', '',
        '原报告和代码完整保留。本版只纠正“计划角色”与“实际执行”的表述，不改分数、标签、原始回答或验证器。下一步可离线测试结构化输出与证据引用的兼容性；当前拒收记录不得补成有效分数。本次没有后续付费单元。' if zh else
        'The initial report and source remain intact. This narrative corrects planned versus actual roles only; no scores, labels, raw answers or validators changed. Next is offline compatibility testing of structured output and evidence citations, without salvaging this rejected record. No successor paid unit was launched.', '']
    return '\n'.join(lines)
