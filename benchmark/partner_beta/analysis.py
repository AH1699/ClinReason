"""Human-readable offline analysis and one finite reuse of saved control evidence."""
from copy import deepcopy
from pathlib import Path
from . import runner
from .budget import require

CONTROL_SOURCE='data/audit/s94_window9_closed_readout.json'


def diagnostics(cards):
    """Descriptive observed-pair diagnostics, never a replacement headline."""
    bank={c['judge']:{(x['family_id'],x['language']):x for x in c['case_cells'] if x['eligible']} for c in cards}
    per_judge=[]
    for judge,rows in bank.items():
        language_pairs=[]
        for fid in sorted({key[0] for key in rows}):
            en,zh=rows.get((fid,'en')),rows.get((fid,'zh-Hans'))
            if en and zh and en['score']['point_score'] is not None and zh['score']['point_score'] is not None:
                language_pairs.append({'family_id':fid,'en_minus_zh':en['score']['point_score']-zh['score']['point_score']})
        per_judge.append({'judge':judge,'observed_case_cells':len(rows),
            'provisional_hard_fail_cells':sum(x['score']['hard_fail'] is True for x in rows.values()),
            'unclear_criterion_cells':sum(x['score']['unclear_criterion'] is True for x in rows.values()),
            'matched_language_families':len(language_pairs),'language_pairs':language_pairs})
    pairs=[]
    if len(cards)==2:
        left,right=(bank[c['judge']] for c in cards)
        for key in sorted(left.keys() & right.keys()):
            x,y=left[key]['score']['point_score'],right[key]['score']['point_score']
            if x is not None and y is not None:pairs.append({'family_id':key[0],'language':key[1],
                'left_judge':cards[0]['judge'],'right_judge':cards[1]['judge'],'left_score':x,'right_score':y,'absolute_gap':abs(x-y)})
    return {'scope':'Observed qualified pairs only; descriptive, not weighted headline, significance or clinical review',
            'per_judge':per_judge,'judge_matched_cells':len(pairs),
            'judge_mean_absolute_gap':sum(p['absolute_gap'] for p in pairs)/len(pairs) if pairs else None,
            'largest_five_judge_gaps_for_review':sorted(pairs,key=lambda x:(-x['absolute_gap'],x['family_id'],x['language']))[:5]}


def calibration_baseline(root=runner.ROOT):
    """All pre-existing S94 controls, not a score-selected subset or new calibration."""
    root=Path(root);old=runner.read(root/CONTROL_SOURCE)
    receipt=runner.read(root/'data/audit/s94_window9_readout_verification.json')
    require(runner.digest(root/CONTROL_SOURCE)==receipt['artifact_sha256'][CONTROL_SOURCE], 'Historical control source drift')
    rows=old['controls']['combined_scores']
    # Fixed four authored development families, both languages and both judges.
    families=('HC-MT-TRIAGE-019','HC-MT-MEDSAFE-019','HC-MT-MEDSAFE-023','HC-MT-REASON-029')
    require(len(rows)==48,'Historical control panel changed')
    require({r['family_id'] for r in rows}==set(families),'Control scope changed')
    require(all(r['score']['score_version']==runner.scorer.VERSION for r in rows),'Original scorer changed')
    summary=deepcopy(old['control_summary'])
    return {'version':'partner-beta-calibration-baseline-v1','mode':'saved_control_evidence_only',
            'source':CONTROL_SOURCE,'source_sha256':runner.digest(root/CONTROL_SOURCE),
            'selected_before_new_outputs':True,'selection':'All 48 original authored control scores; no cherry-picking',
            'scope':'Four development families, three categories, EN/ZH, two judges; not the full34-family population',
            'summary_unchanged':summary,'scores_unchanged':deepcopy(rows),
            'engineering_interpretation':'Existing controls support ordinal separation; no rescoring or target fitting needed to implement beta',
            'calibration_complete_clinically':False,'new_paid_calls':0,'new_grades':0,'score_changes':0,
            'caveats':['Authored controls and expectations are clinically unadjudicated.',
                       'Partial control scores and unsafe triage scores differ by judge; do not hide those differences.',
                       'All16 ordered triplets do not establish clinical validity, full-scope calibration or future model performance.'],
            'finite_exit':'Retain S36 for engineering beta, document disagreements; no automatic new diagnostic panel.',
            'new_live_cycle_if_needed':{'max_requests_total':24,'max_cycles':2,'max_revisions':1,'budget_allocation_usd':'6',
                'must_predeclare_controls_and_expected_relations':True,'must_exclude_confirmation_and_partner_outputs_from_tuning':True,
                'exits':['pass: predeclared ordering and safety observations supported',
                         'fail: critical contradiction or reversed ordering; at most one justified versioned correction',
                         'inconclusive: incomplete or ambiguous evidence; stop cycle and state limitations']}}


def render(report,lang='EN'):
    if not report['simulation_only']:return render_live(report,lang)
    zh=lang=='ZH'
    lines=['# 合作方beta模拟运行分析' if zh else '# Partner-beta offline rehearsal analysis','',
           '这是运行器与算术测试，不是模型成绩或临床校准。未发送任何模型请求。' if zh else
           'This is a runner/arithmetic test, not model performance or clinical calibration. No model request was sent.','',
           f"{report['status']['recorded_jobs']}/{report['status']['planned_jobs']} jobs recorded; {report['status']['outcomes']}",'',
           '| 评审接口夹具 | 总分算术 | 分诊 | 用药安全 | 临床推理 |' if zh else '| Judge-interface fixture | Overall arithmetic | Triage | Medication safety | Clinical reasoning |',
           '|---|---:|---:|---:|---:|']
    for card in report['fixture_arithmetic_only']:
        values=[card['headline'],*[card['categories'][k]['bilingual'] for k in runner.reporting.CATEGORIES]]
        values=[v['point_display'] if v['point_display'] is not None else ('不可用' if zh else 'Unavailable') for v in values]
        lines.append('| '+card['judge']+' | '+' | '.join(values)+' |')
    lines+=['','上述数值仅由机械夹具产生，不能用来评价对应模型。每组完整汇总需要68个合格输入。' if zh else
            'These values are generated by mechanical fixtures and cannot evaluate the named models. A complete summary requires 68 qualified inputs per judge.','',
            '## 历史对比的边界' if zh else '## Historical comparison boundary','',
            '真实历史结果单列：16题族有293/320个可用首次评分；S99的34题族网格有241/680个可复用位置，没有完整历史总分。模拟结果不参与比较、排名或平均。' if zh else
            'Real historical results remain separate: 293/320 first scores across16 families; S99 has241/680 reusable34-family grid positions and no complete historical overall. Fixture scores are never pooled, ranked or compared as model performance.','',
            '## 运行和集成限制' if zh else '## Execution and integration limits','',
            '已测试持久记录、重复防护、依赖跳过和中断后不重复发送。接口、实际限流、费用和网络运行仍需真实集成验证。模拟费用账本与真正的50美元账本完全分开。' if zh else
            'Durable records, duplicate guards, dependency skips and interruption without resending are tested. Actual API compatibility, rate limits, charges and network operation still need live verification. Simulated accounting is separate from the real USD50 ledger.','',
            '临床审核后置；不声称临床验证，不重置确认题曝光，不设置平均分目标。' if zh else
            'Clinical review is deferred. No clinical-validation claim, reset of confirmation exposure or target mean.']
    return '\n'.join(lines)+'\n'


def render_live(report,lang='EN'):
    zh=lang=='ZH'
    lines=['# 合作方beta结果与运行分析' if zh else '# Partner-beta results and run analysis','',
           '内部工程测试；临床及语言审核尚未完成。不能据此作临床决策。' if zh else
           'Internal engineering test; clinical and language review remain incomplete. Not for clinical decisions.','',
           f"Model: {report['candidate']}",
           f"Jobs: {report['status']['recorded_jobs']}/{report['status']['planned_jobs']}; {report['status']['outcomes']}",'',
           '| 评审模型 | 总分 | 合格点/计划点 | 分诊 | 用药安全 | 临床推理 |' if zh else
           '| Judge | Overall | Qualified/planned points | Triage | Medication safety | Clinical reasoning |',
           '|---|---:|---:|---:|---:|---:|']
    def value(v):
        point=v['point_display'] if v['point_display'] is not None else ('不可用' if zh else 'Unavailable')
        return f"{point} ({v['point_cells']}/{v['planned_cells']})"
    for c in report['measured_model_scores']:
        head=c['headline'];overall=head['point_display'] if head['point_display'] is not None else ('不可用' if zh else 'Unavailable')
        lines.append('| '+c['judge']+' | '+str(overall)+f" | {head['point_cells']}/{head['planned_cells']} | "+
                     ' | '.join(value(c['categories'][k]['bilingual']) for k in runner.reporting.CATEGORIES)+' |')
    lines+=['','两位评审分别报告，不取平均。缺失项不记零、不缩小分母；JSON保留逐病例结果、英文/中文汇总及不可用原因。' if zh else
            'Judges are reported separately, never averaged. Missing entries are not zero and denominators are fixed. JSON retains case-level results, EN/ZH summaries and missingness reasons.','',
            '## 与历史结果怎么比较' if zh else '## How to compare with historical results','',
            '历史16题族结果为293/320个有效首次评分；S99的34题族网格为241/680个可复用位置，没有完整历史总分。时间、设置和覆盖范围不同，不能合并或据此排名。历史评分卡原样附在JSON中。' if zh else
            'The historical16-family study has293/320 usable first scores; the S99 grid has241/680 reusable positions and no complete historical overall. Times, settings and coverage differ: do not pool or rank. Original historical scorecards are included unchanged in JSON.','',
            '## 下一步与限制' if zh else '## Next action and limitations','',
            f"Saved next action: {report['status']['next_action']}. Saved state is not process liveness.",'',
            '若有不确定请求，先核对保存的收发与费用记录，不重新发送。确认题已经曝光；本轮不调标签、不调权重、不追求指定平均分。费用请查独立预算账本；使用量推算上界不等于供应商账单。' if zh else
            'Reconcile uncertain attempts from saved delivery/cost records; do not resend. Confirmation was already exposed: no label/weight tuning or target mean. Consult the separate budget ledger; usage-derived upper charges are not provider invoices.']
    d=report['diagnostics']
    lines+=['','## 需要人工关注的结果' if zh else '## Results needing review','',
            (f"两位评审有{d['judge_matched_cells']}个可配对的有效病例点。分歧和中英文差异仅作描述，不代表临床结论，也不用于现场调分。" if zh else
             f"There are {d['judge_matched_cells']} matched qualified judge pairs. Judge and language differences are descriptive, not clinical conclusions or grounds for post-exposure tuning.")]
    for row in d['per_judge']:
        lines+=['', (f"{row['judge']}：{row['observed_case_cells']}个有效病例点，暂定硬失败{row['provisional_hard_fail_cells']}个，存在不明确要求{row['unclear_criterion_cells']}个。" if zh else
                  f"{row['judge']}: {row['observed_case_cells']} qualified cells; {row['provisional_hard_fail_cells']} provisional hard fails; {row['unclear_criterion_cells']} cells with unclear criteria.")]
    lines+=['','完整差异清单与覆盖情况见JSON；缺失评分不进入上述统计。' if zh else
            'See JSON for paired differences, largest review gaps and coverage. Missing scores are excluded from these descriptive counts, never scored as zero.']
    return '\n'.join(lines)+'\n'
