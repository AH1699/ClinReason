"""Read-only, coverage-aware beta summary. Never dispatches or regrades."""
import argparse
from copy import deepcopy
from benchmark.partner_beta import practical_v2 as live
from benchmark.partner_beta import analysis, runner
from benchmark.partner_beta.budget import require, dollars, ticks


def build(current, historical):
    require(not current['fixture_only'] and current['terminal_reason'] is not None,'Closed real run required')
    cards=current['measured_model_scores'];require(cards is not None,'Measured evidence required')
    views=[]
    for card in cards:
        views.append({'candidate':card['candidate'],'judge':card['judge'],
            'overall':deepcopy(card['headline']),
            'categories':{c:deepcopy(card['categories'][c]['bilingual']) for c in runner.reporting.CATEGORIES},
            'observed_conversations':[{'family_id':x['family_id'],'language':x['language'],
                'category':x['category'],'score':deepcopy(x['score'])} for x in card['case_cells'] if x['eligible']]})
    old=[{'candidate':c['candidate_model'],'judge':c['judge_model'],'overall':deepcopy(c['headline']),
          'categories':deepcopy(c['categories'])} for c in historical['scorecards']]
    b=current['budget']
    return {'version':'partner-beta-summary-v2','closed_unit_reason':current['terminal_reason'],
        'new_dispatches':current['new_dispatches'],'new_jobs_recorded':current['recorded_new_jobs'],
        'new_job_outcomes':deepcopy(current['new_outcomes']),'new_jobs_planned':30,
        'never_dispatched_jobs':30-current['new_dispatches'],
        'dispatched_without_validated_outcome':current['new_dispatches']-current['recorded_new_jobs'],
        'preserved_old_accepted_jobs':6,'planned_reference_jobs':408,
        'accepted_reference_jobs':6+current['new_outcomes'].get('accepted',0),
        'budget':{k:b[k] for k in ('old_retained_usd','new_estimated_reserved_usd','total_estimated_reserved_usd','remaining_usd','new_token_estimate_usd')},
        'all_post_authorization_token_estimate_usd':dollars(ticks('0.074805')+ticks(b['new_token_estimate_usd'])),
        'estimate_is_invoice':False,'current_scorecards':views,'diagnostics':analysis.diagnostics(cards),
        'historical_reference':{'source':runner.reporting.REPORT,'scorecards':old,
            'comparison':'Separate descriptive evidence only; do not pool, rank or imply matched current conditions'},
        'scope':'Frozen 34 families, 68 language conversations, 136 judge-specific conversation points',
        'missing_scores_are_zero':False,'scoring_changed':False,'clinical_validation':False,'partner_compatibility':False}


def render(v,zh=False):
    def point(x):
        p=x['point_display']; label=('未齐备' if zh else 'Unavailable') if p is None else str(p)
        return f"{label} ({x['point_cells']}/{x['planned_cells']})"
    b=v['budget']
    lines=['# 测试版结果与预算' if zh else '# Beta results and budget','',
        f"{v['closed_unit_reason']}: {v['new_dispatches']}/30 calls; {v['new_job_outcomes']}",'',
        (f"未发送 {v['never_dispatched_jobs']}；已发送但尚无可核对结果 {v['dispatched_without_validated_outcome']}。两者不能混为一谈。" if zh else
         f"Never dispatched: {v['never_dispatched_jobs']}; dispatched without a validated outcome: {v['dispatched_without_validated_outcome']}. These are distinct states."),'',
        (f"原有预留 ${b['old_retained_usd']}；新增估算与预留 ${b['new_estimated_reserved_usd']}；累计占用 ${b['total_estimated_reserved_usd']}；剩余 ${b['remaining_usd']}。" if zh else
         f"Old reserves ${b['old_retained_usd']}; new estimated/reserved ${b['new_estimated_reserved_usd']}; total exposure ${b['total_estimated_reserved_usd']}; remaining ${b['remaining_usd']}."),'',
        (f"本授权期所有已记录 token 费用估算：${v['all_post_authorization_token_estimate_usd']}，并非账单。旧费用已由原有预留覆盖，不重复加算。" if zh else
         f"Recorded token-cost estimate across this authorization: ${v['all_post_authorization_token_estimate_usd']}, not an invoice. Old estimates are covered by the old reserves, not added twice."),'',
        '## 本轮参考模型' if zh else '## Current reference model','',
        '| Candidate | Judge | Overall | Triage | Medication safety | Reasoning |',
        '|---|---|---:|---:|---:|---:|']
    for c in v['current_scorecards']:
        lines.append('| '+c['candidate']+' | '+c['judge']+' | '+point(c['overall'])+' | '+
                     ' | '.join(point(c['categories'][cat]) for cat in runner.reporting.CATEGORIES)+' |')
    lines+=['',('括号内是已有点分数／原定分母。缺失分数为空，不补零、不缩分母；两位评委不取平均。' if zh else
                'Parentheses show available point scores / original denominator. Missing scores stay null; judges are not averaged.'),'',
            '## 已完成对话的暂定分数' if zh else '## Completed conversation scores','',
            '| Family | Language | Judge | Provisional score |','|---|---|---|---:|']
    for c in v['current_scorecards']:
        for x in c['observed_conversations']:
            s=x['score'];value=s['point_score'] if s['point_score'] is not None else str(s.get('score_interval','Interval only'))
            lines.append(f"| {x['family_id']} | {x['language']} | {c['judge']} | {value} |")
    lines+=['','## 历史模型参照' if zh else '## Historical model reference','',
            ('以下为旧结果原样读取。测试时间、设置与覆盖不同，不能与新结果合并排名；空白不代表模型能力为零。' if zh else
             'Saved historical results remain separate. Different times, settings and coverage prevent pooling or ranking against the new reference.'),'',
            '| Candidate | Judge | Historical overall and coverage |','|---|---|---:|']
    for c in v['historical_reference']['scorecards']:
        lines.append('| '+c['candidate']+' | '+c['judge']+' | '+point(c['overall'])+' |')
    lines+=['','## 下一步' if zh else '## Next step','',
            ('继续补齐同一冻结面板，不通过改标签、权重或目标平均分修饰成绩。合作伙伴端点和模型接入仍待提供；临床与语言人工审核后置。' if zh else
             'Continue the same frozen panel toward complete category and overall coverage. Do not tune labels or weights to reach a target average. Actual partner endpoint/model access and deferred expert review remain outstanding.')]
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser();p.add_argument('--language',choices=('en','zh'),default='en');p.add_argument('--json',action='store_true')
    a=p.parse_args();v=build(live.report(),runner.read(runner.ROOT/runner.reporting.REPORT))
    print(runner.encoded(v) if a.json else render(v,a.language=='zh'))

if __name__=='__main__':main()
