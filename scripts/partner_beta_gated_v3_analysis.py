"""Read-only score/analysis view for the closed gated-v3 offline rehearsal."""
import argparse
from copy import deepcopy
from pathlib import Path
from benchmark.partner_beta import gated_controller_v3 as u


def build(result):
    u.require(result['final_closed_replay'] is True and result['fixture_only'] is True
              and result['measured_model_scores'] is False,'Only verified closed fixture reports')
    return {'fixture_only':True,'model_performance_measured':False,'clinical_validation':False,
            'coverage_proposal_effective':False,'live_gate_enabled':False,'states':deepcopy(result['states']),
            'mock_http_dispatches':result['dispatches'],
            'scorecards':deepcopy(result['scorecards']),
            'budget':{k:v for k,v in result['budget'].items() if k not in ('requests','intents','units','dispatch_ids')},
            'warning':'Mechanical fixtures are not model scores, invoices or live compatibility evidence.'}


def render(result,language='en'):
    value=build(result);zh=language=='zh';u.require(language in ('en','zh'),'Unsupported report language')
    def display(a):
        if a['point_display'] is not None:return a['point_display']
        interval=a.get('scoring_interval')
        if a['status']=='complete_interval' and interval:return f"{interval['lower_display']}–{interval['upper_display']}"
        return '暂不出分' if zh else 'Withheld'
    lines=['# 统一接入流程的离线演练报告' if zh else '# Gated partner runner offline rehearsal','',
           '仅为机械模拟，不代表模型能力、临床验证或真实接口兼容性。' if zh else
           'Mechanical fixtures only: not model performance, clinical validation or real API compatibility.','',
           (f"模拟HTTP请求：{value['mock_http_dispatches']}；真实收费请求：0。" if zh else
            f"Mock HTTP requests: {value['mock_http_dispatches']}; actual paid requests: 0."),'']
    names={'triage':'分诊','medication_safety':'用药安全','clinical_reasoning':'临床推理'}
    for item in value['scorecards']:
        card=item['fixture_scorecard'];h=card['headline']
        lines += [f"## {card['candidate']}",'',
                  (f"机械总分：{display(h)}；点分数覆盖{h['point_cells']}/{h['planned_cells']}，区间{h['interval_only_cells']}，缺失{h['missing_cells']}。" if zh else
                   f"Mechanical overall: {display(h)}; point coverage {h['point_cells']}/{h['planned_cells']}, interval-only {h['interval_only_cells']}, missing {h['missing_cells']}."),'',
                  '| 类别 | 双语 | 英文 | 中文 |' if zh else '| Category | Bilingual | English | Chinese |','|---|---:|---:|---:|']
        for category in u.p.shared.runner.reporting.CATEGORIES:
            a=card['categories'][category]
            lines.append('| '+(names[category] if zh else category)+' | '+' | '.join(display(a[k]) for k in ('bilingual','en','zh-Hans'))+' |')
        lines+=['']
    b=value['budget']
    lines += [('真实估算及预留未变：' if zh else 'Unchanged real estimated/reserved baseline: ')+f"USD {b['baseline_usd']}; "+
              ('真实余额：' if zh else 'real remaining: ')+f"USD {b['real_remaining_usd']}.",'',
              ('模拟新增风险金额：' if zh else 'Simulated additional exposure: ')+f"USD {b['simulated_additional_exposure_usd']}. "+
              ('不记入真实预算，不是账单。' if zh else 'Not charged to the real budget; not an invoice.'),'',
              ('缺失不补零，区间不取中点，低分不重选；完整输入规则未变，覆盖率提案未启用。' if zh else
               'Missing is not zero, intervals are not midpoints, and low scores are not retried. Complete-input scoring is unchanged; the coverage proposal remains inactive.')]
    return '\n'.join(lines)+'\n'


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--language',choices=('en','zh','json'),default='en');args=parser.parse_args(argv)
    report=u.report(args.directory)
    print(u.encoded(build(report)) if args.language=='json' else render(report,args.language))


if __name__=='__main__':main()
