"""Read-only replay, then new companion reports; no provider calls or regrading."""
import json
from benchmark.partner_beta import actual_answer_review_native_v4 as n
from benchmark.partner_beta import actual_answer_review_analysis_v4 as report


def main():
    closed=n.replay(n.RUN,n.BOOK);n.require(closed==n.read(n.WORK/'CLOSEOUT.json'),'Independent closed replay equality')
    from collections import Counter
    from decimal import Decimal
    original=n.read(n.preceding.WORK/'CLOSEOUT.json')
    checkpoint=n.read(n.preceding.WORK/'CLOSED_CHECKPOINT.json')
    n.require(checkpoint['closed_replay_equal_before_append'] and checkpoint['book_sha256']==n.BEFORE_HASH,'Preserved original closure proof')
    n.require(original['request_outcomes']=={'accepted':8,'not_dispatched':8},'Exactly saved candidates plus unconsumed reviews')
    manifest=n.read(n.RUN/'MANIFEST.json');bundles=manifest['bundles']
    outcomes=Counter(closed['request_outcomes']);outcomes['accepted']+=8
    joined={**closed,'accepted_candidates':8,'review_captures':sum(g['captured_requests'] for g in closed['groups']),
        'planned_requests':16,'request_outcomes':dict(outcomes),
        'new_known_conservative_estimate_micro':original['new_known_conservative_estimate_micro']+closed['known_conservative_estimate_micro'],
        'new_token_price_estimate_usd':str(Decimal(original['new_token_price_estimate_usd'])+Decimal(closed['token_price_estimate_usd'])),
        'analysis_input_kind':'derived_join_of_closed_collection_and_first_review_units',
        'collection_closeout_sha256':n.sha(original),'review_closeout_sha256':n.sha(closed),
        'original_unconsumed_review_placeholders_preserved':8,'no_duplicate_paid_requests':True}
    n.write_new(n.WORK/'JOINED_CLOSEOUT.json',joined)
    result=report.analyze({'plan':bundles[0]['config'],'manifest_sha256':manifest['manifest_sha256']},joined,bundles)
    closed=joined
    n.write_new(n.WORK/'ANALYSIS.json',result)
    lines=['# Genuine-model-answer pilot v4','',
        f"Combined unique physical request outcomes: {closed['request_outcomes']} /16; stop: {closed['stop_reason']}.",
        f"Candidate answers: {result['accepted_answers']}/8; accepted joint reviews: {result['accepted_review_calls']}/8.",
        f"Target observations: {result['numeric']} numeric, {result['reviewed_null']} reviewed null, {result['missing']} missing /16.",'',
        'Original collection: eight accepted candidates/eight never-dispatched review placeholders. The distinct review unit consumes only the eight verified-unsent first reviews; the original stop and holds remain.',
        'These are actual generated answers. No authored controls are pooled into the results.',
        'Two Google candidates; two judges; anonymous paired presentation shares context.',
        'The prompts are exposed development material; no clinical validation or confirmation claim.','',
        '| Model | Family | Language | Google | MiniMax | Target score /100 |',
        '|---|---|---|---:|---:|---:|']
    for p in result['pairs']:
        a,b=p['levels_google_minimax'];value=p['paired_score']
        lines.append(f"| {p['candidate_model']} | {p['family']} | {p['language']} | {a if a is not None else 'missing/null'} | {b if b is not None else 'missing/null'} | {value if value is not None else 'missing'} |")
    lines+=['','The table measures only the selected criterion. It is not a case, category or overall score.',
        'Each model keeps12 planned initial-stage criteria /24 judge observations: four measured target criteria and eight unmeasured requirements. No available-only averaging.',
        'All category/overall scores remain missing; current catalogue remains10 development/74 unresolved slots. Four communication variants remain observation-only.','',
        '## Judge and language coverage','',json.dumps({'judge':result['by_judge'],'language':result['by_language']},ensure_ascii=False),'',
        '## Review concerns','']
    for r in result['critiques']:
        issues=[k+': '+v['rationale'] for k,v in r['critique'].items() if v['status']!='acceptable']
        lines.append(f"- {r['criterion_id']} / {r['language']} / {r['judge']}: {r['verdict']}. "+(' '.join(issues) or 'No flagged critique.'))
    lines+=['','Explanation-quality observations and every predeclared critical-error state/rationale/evidence ID are retained separately in ANALYSIS.json. High target grades do not establish safety. Evidence IDs prove source linkage, not clinical entailment.',
        'The mixed correct/incorrect explanation edge remains prospective and cannot be called validated merely because it does not occur.','',
        '## Costs and records','',
        f"Combined collection+review token-price estimate: ${closed['new_token_price_estimate_usd']}; conservative estimate: ${closed['new_known_conservative_estimate_micro']/1e6:.6f}.",
        f"Retained exposure: ${closed['fresh_retained_micro']/1e6:.2f}; available: ${closed['fresh_available_micro']/1e6:.2f} within the fresh$100 allowance.",
        'Estimates are inside retained holds, not added twice. Actual charges remain unknown. All prior holds, uncertain exclusions, inherited records and audit prefixes remain protected; separate older liabilities remain separate.',
        'No completed or uncertain request was resent. No historical score, rubric or catalogue activation.','',
        '中文：本轮使用模型实际生成的回答，和之前手写的边界示例分开统计。两个候选模型都来自 Google，联合评审也不是彼此完全独立的观测。单项得分不能代替整题、类别或总分；没评的要求仍在分母里，缺分不填零。费用是含余量的估计，原有准备金全部保留。','']
    n.write_new(n.WORK/'REPORT_BINDING.json',{'analysis_sha256':n.old.binding.digest(n.WORK/'ANALYSIS.json'),'review_closeout_sha256':n.old.binding.digest(n.WORK/'CLOSEOUT.json'),'joined_closeout_sha256':n.old.binding.digest(n.WORK/'JOINED_CLOSEOUT.json'),'collection_closeout_sha256':n.old.binding.digest(n.preceding.WORK/'CLOSEOUT.json'),'independent_replay_equal':True,'source_rows_equal':closed['prior_rows_and_audit_prefix_equal'],'new_provider_calls':0})
    (n.WORK/'READOUT.md').write_text('\n'.join(lines))
    print(json.dumps({k:result[k] for k in ('accepted_answers','accepted_review_calls','numeric','reviewed_null','missing','current_catalogue')},indent=2))

if __name__=='__main__':main()
