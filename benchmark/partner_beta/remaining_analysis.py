"""Descriptive analysis of the fixed remaining-22 development closeout only."""
from collections import Counter


def build(run):
    rows=run['rows']
    if run['state']!='closed' or not run['verification']['native_final_verification']:
        raise ValueError('Closed verified evidence required')
    if len(rows)!=22 or {r['original_slot'] for r in rows}!=set(range(2,24)):
        raise ValueError('Exact remaining scope required')
    groups=[]
    for criterion,judge,lang in sorted({(r['criterion_id'],r['judge'],r['language']) for r in rows}):
        group=[r for r in rows if (r['criterion_id'],r['judge'],r['language'])==(criterion,judge,lang)]
        numeric=[r['level'] for r in group if r['level'] is not None]
        groups.append({'criterion':criterion,'judge':judge,'language':lang,'planned':len(group),
            'accepted':sum(r['state']=='accepted' for r in group),'graded':len(numeric),
            'levels':dict(Counter(str(v) for v in numeric)),
            'accepted_unresolved':sum(r['state']=='accepted' and r['level'] is None for r in group),
            'missing_levels':len(group)-len(numeric)})
    numeric=[r['level'] for r in rows if r['level'] is not None]
    candidates=[]
    for model in sorted({r['candidate_model'] for r in rows}):
        group=[r for r in rows if r['candidate_model']==model]
        levels=[r['level'] for r in group if r['level'] is not None]
        candidates.append({'candidate_model':model,'planned':len(group),'graded':len(levels),
            'missing_levels':len(group)-len(levels),'levels':dict(Counter(str(x) for x in levels)),
            'overall_score':None})
    reasons=Counter(r['exact_decoder_error'] or 'unclassified rejection' for r in rows if r['state']=='rejected')
    quote_checks=[q for r in rows for q in r.get('invalid_quote_diagnostics',[])]
    return {'planned':22,'accepted':run['accepted'],'graded':len(numeric),
        'accepted_unresolved':sum(r['state']=='accepted' and r['level'] is None for r in rows),
        'grade_distribution':dict(Counter(str(v) for v in numeric)),
        'distinct_levels_observed':sorted(set(numeric)),'missing_levels':22-len(numeric),
        'groups':groups,'candidate_coverage':candidates,'pairs':run['answer_pairs'],
        'numeric_pair_count':sum(all(x is not None for x in p['levels'].values()) for p in run['answer_pairs']),
        'different_numeric_pairs':sum(p['interpretation']=='different numeric levels' for p in run['answer_pairs']),
        'rejection_reasons':dict(reasons),'invalid_quote_count':len(quote_checks),
        'invalid_quotes_found_in_prior_assistant':sum(any(m['role']=='assistant' for m in q['exact_context_matches']) for q in quote_checks),
        'invalid_quotes_found_in_user_context':sum(any(m['role']=='user' for m in q['exact_context_matches']) for q in quote_checks),
        'historical_regrading':False,'category_score':None,'overall_score':None,
        'clinical_validation':False,'population_score_estimable':False,
        'limitation':'Purposive, exposed saved answers and selected criteria. Accepted grades exclude missing reviews; neither a model ranking nor an independent generalization test.'}


def render(run,language='en'):
    a=build(run);b=run['budget'];zh=language=='zh-Hans';v=run['distinct_targets']
    lines=['## 当前开发评审结果' if zh else '## Current development review results','',
        (f"22 项批次已结项并核验：发送 {run['dispatched']}，接收 {run['accepted']}，拒收 {run['rejected']}，结果未知 {run['unknown']}，未发送 {run['not_dispatched']}。" if zh else
         f"The fixed 22-review unit is closed and verified: {run['dispatched']} dispatched, {run['accepted']} accepted, {run['rejected']} rejected, {run['unknown']} unknown and {run['not_dispatched']} not dispatched."),'',
        (f"其中 {a['graded']} 份有序数等级，{a['accepted_unresolved']} 份已接收但等级未决，{a['missing_levels']} 个等级缺失。等级分布 {a['grade_distribution']}；没有把 0–4 序数换成百分分数，也没有补零。" if zh else
         f"There are {a['graded']} ordinal grades, {a['accepted_unresolved']} accepted but unresolved reviews, and {a['missing_levels']} missing levels. Grade distribution: {a['grade_distribution']}. These 0–4 levels are not converted into percentage scores; missing is not zero."),'',
        (f"当前保留 ${b['total_retained_usd']}，可用 ${b['available_usd']}。本批已知保守估计 ${b['known_conservative_estimate_usd']}，token 估计 ${b['known_token_estimate_usd']}，均包含在 ${b['new_unit_retained_usd']} 预留中；未分类费用请求 {b['unknown_usage_requests']} 个，账单未知，旧预留未释放。" if zh else
         f"Retained exposure is ${b['total_retained_usd']}; ${b['available_usd']} remains. This unit's known conservative estimate is ${b['known_conservative_estimate_usd']} (token-only ${b['known_token_estimate_usd']}), included in its ${b['new_unit_retained_usd']} hold. There are {b['unknown_usage_requests']} unclassified-charge requests in this unit. Invoices are unknown and all prior holds remain."),'',
        '| Criterion | Judge | Language | Accepted/planned | Graded | Levels | Missing levels |',
        '|---|---|---|---:|---:|---|---:|']
    for g in a['groups']:
        lines.append(f"| {g['criterion']} | {g['judge']} | {g['language']} | {g['accepted']}/{g['planned']} | {g['graded']} | {g['levels']} | {g['missing_levels']} |")
    lines += ['', '| Candidate model | Planned reviews | Graded | Levels | Missing |',
              '|---|---:|---:|---|---:|']
    for c in a['candidate_coverage']:
        lines.append(f"| {c['candidate_model']} | {c['planned']} | {c['graded']} | {c['levels']} | {c['missing_levels']} |")
    lines += ['', ('候选模型覆盖数不同，源于旧目标排除及评审缺失；这张表不产生名次或总分。' if zh else
                   'Candidate coverage differs because of inherited exclusions and missing judge reviews. This table creates no ranking or overall score.')]
    lines += ['',
        (f"同一保存回答的双方数值评审有 {a['numeric_pair_count']} 对，其中 {a['different_numeric_pairs']} 对数值不同；缺一方或未决的配对另列，不当作一致。" if zh else
         f"{a['numeric_pair_count']} saved answers have numeric grades from both judges; {a['different_numeric_pairs']} of those pairs differ. Incomplete or unresolved pairs are listed separately and are not counted as agreement."),'']
    if len(a['distinct_levels_observed'])==1:
        lines += [('这批可用等级全部相同，未展示所选答案之间的等级区分。它不能证明量表只会给这一档，更不能通过调分来强行达到目标均值；还受选择样本及缺评影响。' if zh else
                   'All usable grades in this unit are the same, so this unit demonstrates no grade separation among these selected answers. It does not establish that the rubric can produce only this level. Selection and missing reviews limit interpretation; no target-mean fitting is warranted.'),'']
    lines += [f"Rejection diagnostics / 拒收原因: {a['rejection_reasons']}",
        ('评审输出被拒收不等于候选回答错误。不能用这些缺评来降低候选模型分数。' if zh else
         'Rejected judge output is not evidence that the candidate answer was wrong. These missing reviews cannot be used to lower candidate scores.'),
        (f"逐字引用诊断发现 {a['invalid_quote_count']} 项无效引用，其中 {a['invalid_quotes_found_in_prior_assistant']} 项在先前 assistant 回答中原样出现、{a['invalid_quotes_found_in_user_context']} 项在用户上下文中出现。这只是来源诊断，没有移动引用、补写证据或重评；同一引用可能同时匹配多处。" if zh else
         f"Literal-source diagnostics found {a['invalid_quote_count']} invalid quotations: {a['invalid_quotes_found_in_prior_assistant']} occur exactly in a prior assistant turn and {a['invalid_quotes_found_in_user_context']} in user context. A quote can match multiple sources. This is attribution diagnostics, not quote repair, semantic adjudication or regrading."),'',
        (f"原 24 个唯一目标目前为 {v['accepted']} 接收、{v['rejected']} 拒收、{v['unknown']} 未知、{v['not_dispatched']} 未发，缺失等级 {v['missing_levels']}。原第 0、1 项永久排除，旧记录保持原样；不把三批计划数相加当新样本。" if zh else
         f"Coverage across the original 24 distinct targets is {v['accepted']} accepted, {v['rejected']} rejected, {v['unknown']} unknown and {v['not_dispatched']} not dispatched, with {v['missing_levels']} missing levels. Original slots 0 and 1 stay excluded and old rows are unchanged. Unit plan counts are not added as new samples."),'',
        ('模型、端点、提示、参考、设置和真实对话保持不变；本批先 Google 后 MiniMax，超时分别 240/600 秒。完整且用量一致的格式拒收保留为缺失后继续下一不同请求，不修补结果。上述执行策略是前瞻变更，不与旧批次混称同一协议。' if zh else
         'Models, endpoints, prompts, references, generation settings and authentic conversations are unchanged. This unit runs Google first, with 240/600-second Google/MiniMax timeouts. Complete, accounted review-only rejections remain missing while the next distinct request can proceed. These prospective execution-policy differences are disclosed rather than pooling the units as one protocol.'),'',
        ('病例导出另有 8 份使用既有 Alpha 量表的惰性评审模板，4 份沟通病例继续阻塞；12 个版本、24/48 份缺失回答/评审均保留，没有新增严重度或方法采用。这里只是先前公开、已暴露的开发样本，不是独立验证或临床有效性证明。' if zh else
         'The category export separately includes eight inert templates using the existing Alpha rubric; four communication variants remain blocked. All twelve variants and 24/48 missing answers/reviews remain. No new severity or methodology is adopted. This exposed development sample is not independent confirmation or clinical validation.'),'']
    return '\n'.join(lines)
