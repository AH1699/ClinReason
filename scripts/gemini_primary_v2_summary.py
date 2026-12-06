"""Read-only final bilingual summary of the separately versioned Gemini protocol."""
import argparse
from copy import deepcopy
from decimal import Decimal
from benchmark.partner_beta import gemini_primary_v2 as u


def build(report):
    u.require(not report['fixture_only'] and report['terminal_reason'] is not None,
              'Final readout requires closed real evidence')
    u.require(report['budget']['meta']['closed']=='true','Registry must be closed')
    card=report['gemini_primary_scorecard'];u.require(card is not None,'No measured scorecard')
    return {k:deepcopy(v) for k,v in report.items() if k not in ('fixture_scorecard',)}


def render(r,zh=False):
    c=r['gemini_primary_scorecard'];b=r['budget']
    dispatched_recoveries=r['physical_calls']-r['primary_calls']
    def value(a):
        point=a['point_display']
        if point is not None:
            return str(point)
        interval=a.get('scoring_interval')
        if a.get('status')=='complete_interval' and interval is not None:
            return f"{interval['lower_display']}–{interval['upper_display']}"
        return '未齐备' if zh else 'Unavailable'
    def language_delta(a):
        en,cn=a['en']['point_display'],a['zh-Hans']['point_display']
        if en is None or cn is None:
            return '不计算' if zh else 'Not calculated'
        return f'{Decimal(str(en))-Decimal(str(cn)):+.2f}'
    names={'triage':('分诊','Triage'),'medication_safety':('用药安全','Medication safety'),
           'clinical_reasoning':('临床推理','Clinical reasoning')}
    title='Gemini 主评第二版运行结果' if zh else 'Gemini primary v2 results'
    lines=['# '+title,'',
        (f"本轮已关闭，停止原因：`{r['terminal_reason']}`。实际发送 {r['physical_calls']} 次，覆盖 {r['primary_calls']}/236 个基础调用位置，另含 {dispatched_recoveries} 次格式恢复。" if zh else
         f"The version is closed: `{r['terminal_reason']}`. It sent {r['physical_calls']} requests covering {r['primary_calls']}/236 primary slots, including {dispatched_recoveries} linked validation recoveries."),'',
        (f"六份试运行{'通过' if r['pilot_passed'] else '未通过'}。原有36份候选答案没有重发；新接受候选答案 {r['new_valid_candidate_answers']}/100，合格新版评分 {r['valid_new_judgments']}/136。" if zh else
         f"The six-answer pilot {'passed' if r['pilot_passed'] else 'did not pass'}. All 36 saved candidate answers were retained without resend. New valid candidate answers: {r['new_valid_candidate_answers']}/100; valid new-version judgments: {r['valid_new_judgments']}/136."),'',
        (f"从未发送的基础位置 {r['never_dispatched_primary_slots']}；已发送但没有可核验结果 {r['dispatched_without_validated_outcome']}。结果状态：{r['counts']}。" if zh else
         f"Never-dispatched primary slots: {r['never_dispatched_primary_slots']}; dispatched without a validated outcome: {r['dispatched_without_validated_outcome']}. Attempt states: {r['counts']}."),'',
        '## 预算快照（估算，非账单）' if zh else '## Budget snapshot','',
        '| 项目 | 美元 |' if zh else '| Item | USD |','|---|---:|',
        f"| {'承接的历史占用' if zh else 'Inherited exposure'} | {b['base_exposure_usd']} |",
        f"| {'本版实际token估算' if zh else 'Version token estimate'} | {b['version_token_estimate_usd']} |",
        f"| {'本版估算及预留合计' if zh else 'Version estimate plus reserves'} | {b['version_exposure_usd']} |",
        f"| {'其中试运行占用' if zh else 'Pilot exposure included above'} | {b['pilot_exposure_usd']} |",
        f"| {'项目总占用' if zh else 'Project estimated and reserved exposure'} | {b['total_estimated_reserved_usd']} |",
        f"| {'原50美元授权剩余' if zh else 'Remaining from the same USD50 allowance'} | {b['remaining_usd']} |",'',
        ('这是估算，不是账单。本版上限5美元、试运行上限1美元；二者均在原50美元内。历史23美元预留（包括原5美元预留）未释放。token估算已包括在占用里，不再加一次。' if zh else
         'These are estimates, not invoices. The USD5 version cap and USD1 pilot cap are inside the original USD50 allowance. All USD23 historical holds, including the original USD5 reservation, remain retained. Token estimates are included in exposure, not added twice.'),'',
        '## 同一新协议下的分数' if zh else '## Scores under this new protocol','',
        (f"候选模型：{c['candidate']}；主评：{c['judge']}。总分：**{value(c['headline'])}**；点分数覆盖 {c['headline']['point_cells']}/{c['headline']['planned_cells']}，缺失 {c['headline']['missing_cells']}，仅区间 {c['headline']['interval_only_cells']}。" if zh else
         f"Candidate: {c['candidate']}; primary judge: {c['judge']}. Overall: **{value(c['headline'])}**. Point-score coverage: {c['headline']['point_cells']}/{c['headline']['planned_cells']}; missing: {c['headline']['missing_cells']}; interval-only: {c['headline']['interval_only_cells']}."),'',
        '| 类别 | 双语分数 | 英文 | 中文 | 英文减中文 | 点分数覆盖 |' if zh else '| Category | Bilingual score | English | Chinese | English minus Chinese | Point-score coverage |',
        '|---|---:|---:|---:|---:|---:|']
    for cat in u.runner.reporting.CATEGORIES:
        x=c['categories'][cat];a=x['bilingual']
        lines.append(f"| {names[cat][0 if zh else 1]} | {value(a)} | {value(x['en'])} | {value(x['zh-Hans'])} | {language_delta(x)} | {a['point_cells']}/{a['planned_cells']} |")
    lines+=['',('固定分母、权重和临床规则未改。缺失不补零；没有把不同评委或不同版本混算。分数是模型评委给出的暂定基准结果，不代表独立临床验证。' if zh else
        'Denominators, weights and clinical scoring rules are unchanged. Missing scores are not zero; judges and protocol versions are not pooled. These are provisional model-judged benchmark results, not independent clinical validation.'),'',
        ('如果原始评分只能给区间，就照原样显示区间，不取中点；这不是统计置信区间。英文减中文仅在两边都有完整点分数时计算，使用报告中显示的分数。它描述同一模型在本批双语病例上的差异，不代表差异显著，也不能据此判断整个语言能力。' if zh else
         'Original scoring intervals are preserved without midpoint imputation; they are not statistical confidence intervals. English minus Chinese is calculated only when both slices have complete point scores, using the displayed scores. This describes within-model differences on this panel, not statistical significance or general language proficiency.'),'',
        '## 比较与后续工作' if zh else '## Comparisons and next work','',
        ('旧版 Gemini、MiniMax M3 评分及其拒收记录仍在原报告中单独保存。新旧协议可以审计差异，但不能据此直接混排模型。合作伙伴的真实模型和接口资料尚未提供，因此还没有同协议下的合作伙伴对比结果。' if zh else
         'Legacy Gemini and MiniMax M3 results and rejections remain in their separate original reports. Protocol differences can be audited, but are not a basis for a pooled model ranking. Partner endpoint/model details are still unavailable, so no same-protocol partner comparison has been measured.'),'',
        ('本版不会自动启动后继实验。按现有结果和剩余预算交接给CC；若未完成，保留已完成、拒收和未知状态，不能重发来填补结果。专家临床和双语审核仍待后续安排。' if zh else
         'No successor experiment starts automatically. Hand the saved result and remaining budget to CC. If incomplete, preserve accepted, malformed and unknown states without resending to fill gaps. Expert clinical and bilingual review remains deferred.')]
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser();p.add_argument('--language',choices=('en','zh'),default='en');p.add_argument('--json',action='store_true');a=p.parse_args()
    r=build(u.report());print(u.encoded(r) if a.json else render(r,a.language=='zh'))

if __name__=='__main__':main()
