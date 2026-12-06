"""Saved-data-only bilingual coverage readout; no provider calls or new grades."""
import argparse
from copy import deepcopy
from benchmark.partner_beta import coverage_v3 as u


def build(r,m):
    u.require(not r['fixture_only'] and r['terminal_reason'] is not None,'Closed real evidence required')
    b=r['budget'];cards=r['measured_model_scores']
    u.require(cards is not None,'Measured cards missing')
    selected=set(u.FAMILIES)
    return {'version':'partner-beta-coverage-summary-v3','terminal_reason':r['terminal_reason'],
        'dispatches':r['new_dispatches'],'planned_calls':48,'outcomes':deepcopy(r['new_outcomes']),
        'never_dispatched_in_unit':r['never_dispatched_in_unit'],
        'dispatched_without_validated_outcome':r['dispatched_without_validated_outcome'],
        'reference_accepted_jobs':r['reference_accepted_jobs'],'reference_planned_jobs':408,
        'reference_never_dispatched_jobs':r['reference_never_dispatched_jobs'],
        'all_post_boundary_token_estimate_usd':r['all_post_boundary_token_estimate_usd'],
        'budget':{k:b[k] for k in ('old_retained_usd','prior_practical_exposure_usd','base_exposure_usd',
            'unit_exposure_usd','total_estimated_reserved_usd','remaining_usd','unit_token_estimate_usd')},
        'coverage':[{'candidate':c['candidate'],'judge':c['judge'],'overall':deepcopy(c['headline']),
            'categories':{k:deepcopy(c['categories'][k]['bilingual']) for k in u.runner.reporting.CATEGORIES}}
            for c in cards],
        'selected_conversations':[{'judge':c['judge'],'family_id':x['family_id'],'language':x['language'],
            'eligible':x['eligible'],'score':deepcopy(x['score']),'reasons':deepcopy(x['reasons'])}
            for c in cards for x in c['case_cells'] if x['family_id'] in selected],
        'prior_judge_points_preserved':11,'prior_rejected_preserved':r['prior_rejected_preserved'],
        'gemini_full_headline_blocked_by_consumed_rejection':bool(r['new_outcomes'].get('rejected',0)),
        'minimax_full_headline_blocked_by_consumed_rejection':bool(r['prior_rejected_preserved']),
        'minimax_selected_positions_still_planned':24,'calibration_complete':False,'clinical_validation':False,
        'automatic_successor':False,'original_manifest_sha256':m['original_manifest_sha256']}


def render(v,zh=False):
    def display(a):
        point=a['point_display'] if a['point_display'] is not None else ('未齐备' if zh else 'Unavailable')
        return f"{point} ({a['point_cells']}/{a['planned_cells']})"
    b=v['budget']
    lines=['# Gemini 优先覆盖结果' if zh else '# Gemini priority coverage results','',
        f"{v['terminal_reason']}: {v['dispatches']}/48 calls; {v['outcomes']}",'',
        (f"未发送 {v['never_dispatched_in_unit']}；已发送但尚无可核对结果 {v['dispatched_without_validated_outcome']}。" if zh else
         f"Never dispatched: {v['never_dispatched_in_unit']}; dispatched without a validated outcome: {v['dispatched_without_validated_outcome']}."),'',
        '## 预算承接' if zh else '## Cumulative budget','',
        '| 项目 | 美元 |' if zh else '| Item | USD |','|---|---:|',
        f"| {'原有预留保持不变' if zh else 'Old reserves retained'} | {b['old_retained_usd']} |",
        f"| {'上一轮估算与缓冲' if zh else 'Prior practical-v2 exposure'} | {b['prior_practical_exposure_usd']} |",
        f"| {'本轮估算与缓冲' if zh else 'This unit estimate plus cushion'} | {b['unit_exposure_usd']} |",
        f"| {'合并占用' if zh else 'Total estimated and reserved exposure'} | {b['total_estimated_reserved_usd']} |",
        f"| {'原50美元预算内的剩余金额' if zh else 'Remaining under the same 50 USD allowance'} | {b['remaining_usd']} |",'',
        (f"本轮 token 估算 ${b['unit_token_estimate_usd']}；本授权期已记录 token 估算累计 ${v['all_post_boundary_token_estimate_usd']}。它们不是账单；已包含在上表占用中，不另加一次。" if zh else
         f"This unit's token estimate is ${b['unit_token_estimate_usd']}; the recorded estimate across this authorization is ${v['all_post_boundary_token_estimate_usd']}. These are not invoices and are already covered by the exposure above, not added again."),'',
        '## 原面板覆盖' if zh else '## Coverage of the original panel','',
        (f"合格调用结果：{v['reference_accepted_jobs']}/408；原面板中尚未发送的任务：{v['reference_never_dispatched_jobs']}。" if zh else
         f"Accepted jobs: {v['reference_accepted_jobs']}/408. Never dispatched in the reference panel: {v['reference_never_dispatched_jobs']}."),'',
        '| 评委 | 总分 | 分诊 | 用药安全 | 临床推理 |' if zh else '| Judge | Overall | Triage | Medication safety | Reasoning |','|---|---:|---:|---:|---:|']
    for c in v['coverage']:
        lines.append('| '+c['judge']+' | '+display(c['overall'])+' | '+' | '.join(display(c['categories'][cat]) for cat in u.runner.reporting.CATEGORIES)+' |')
    lines+=['',('每位评委仍有68组原定语言对话。数字是已有点分数／原定分母；缺失不补零，也不合并评委。MiniMax本轮24个暂缓请求仍然列在原计划中，旧拒收项仍然缺失。' if zh else
        'Each judge still has 68 planned language conversations. Counts are available point scores / original denominators. Missing scores are not zero; judges are not pooled. The 24 deferred MiniMax requests remain planned and the prior rejection remains missing.'),'',
        '## 本轮 Gemini 对话分数' if zh else '## Gemini conversation scores in this unit','',
        '| 病例族 | 语言 | 暂定分数 |' if zh else '| Family | Language | Provisional score |','|---|---|---:|']
    for x in v['selected_conversations']:
        if x['judge']!='gemini-3.8-flash':continue
        point=('缺失' if zh else 'Missing') if not x['eligible'] else (
            x['score']['point_score'] if x['score']['point_score'] is not None else ('仅区间' if zh else 'Interval only'))
        lines.append(f"| {x['family_id']} | {x['language']} | {point} |")
    if v['gemini_full_headline_blocked_by_consumed_rejection']:
        lines+=['',('本轮出现新的 Gemini 拒收项。只完成尚未发送的任务，已无法满足 Gemini 全面板总分的齐备条件；MiniMax 也有上一轮留下的拒收缺口。这是已消费请求的缺失，不是等待发送，也不是模型得零分。保留原始状态，不重试、不替换、不缩小分母。' if zh else
            'A new Gemini result was rejected. Completing never-dispatched jobs alone can no longer satisfy Gemini full-panel headline coverage; MiniMax also retains its prior rejected slot. These consumed requests are missing scores, not pending calls or clinical zeros. Preserve them without retry, replacement or denominator shrinkage.')]
    lines+=['','## 解释与下一步' if zh else '## Interpretation and next step','',
        ('这是同一面板里的执行顺序调整，不是新的抽样、双评委校准完成或临床验证。分数不能与旧的不同条件结果混合排名。原拒收的空引用符合该项“避免某行为”的标准，真正错误是另一个不存在的证据终点；没有修复、重试或替换。' if zh else
         'This is scheduling within the same panel, not a new sample, completed two-judge calibration or clinical validation. Do not pool unlike historical conditions for ranking. In the prior rejection, null was permitted for the absence criterion; the actual defect was another nonexistent evidence endpoint. No repair, retry or replacement occurred.'),'',
        ('后续未发送任务仍可增加病例覆盖；是否采用新的、明确区分拒收与临床分数的产品展示契约，需要单独决定，不能修改本轮口径来凑出总分。合作伙伴实际端点、模型、用量结构和价格仍待提供。此单元已关闭，没有自动下一轮；日常授权仍受原50美元累计上限约束。' if zh else
         'Never-dispatched jobs can still add coverage. A new product-reporting contract that distinguishes rejection from clinical performance is a separate decision; do not change this frozen contract to manufacture a headline. Actual partner endpoint, model, usage schema and pricing are still required. This unit is closed with no automatic successor; routine authority remains bounded by the same cumulative $50 cap.')]
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser();p.add_argument('--language',choices=('en','zh'),default='en');p.add_argument('--json',action='store_true')
    a=p.parse_args();r=u.report();m=u.runner.read(u.runner.ROOT/u.DIRECTORY/'manifest.json');v=build(r,m)
    print(u.encoded(v) if a.json else render(v,a.language=='zh'))

if __name__=='__main__':main()
