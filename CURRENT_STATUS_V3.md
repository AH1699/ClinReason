# ClinReason partner beta — current closeout

Updated November 6, 2026, after the 2:10 p.m. New York close. This additive entry supersedes the budget/progress numbers in the frozen older `CURRENT_STATUS.md`; it does not replace the historical file or study results.

## Outcome

The one bounded coverage unit finished all 48 planned calls: 24 MiniMax M3.1 Flash candidate answers and 24 Gemini 3.8 Flash first judgments. There are 47 accepted results and one rejected Gemini judgment. No retry, fallback, resume, replacement, missing delivery or successor occurred. All 36 earlier calls, including the original completed MiniMax call and earlier rejected judgment, remain preserved.

The current reference panel has **82 accepted jobs of 408**, two rejected jobs and 324 never-dispatched jobs. There are **22 usable judge-specific conversation scores of 136**: Gemini 17/68 and MiniMax M3 5/68. The remaining 114 scores are missing, not zero. The original 34 families, both languages, scoring rules and denominators are unchanged. The 24 deferred M3 judgments in this unit remain planned.

The 11 new usable conversation scores span 83.33–100, with five at 100. These are preliminary case results, not a calibrated population score, a clinical validation claim or a ranking against differently configured historical runs.

## Budget under the same $50 allowance

| Component | USD |
|---|---:|
| Older reservations retained, including the original $5 hold | 23.000000 |
| Prior practical-v2 estimate and cushion | 0.691346 |
| This unit's actual-token estimate | 0.307783 |
| This unit's additional fee/uncertainty cushion | 0.572354 |
| **Total estimated and reserved exposure** | **24.571483** |
| **Remaining allowance** | **25.428517** |

Peak exposure, including the full in-flight reservation, was $25.348247. The $0.683613 recorded token estimate across this authorization is already included in the exposure above, not an additional amount. Estimates are not invoices. No old reservation was released, and no billing export is needed to plan further work. Future units must carry this aggregate registry and all consumed identities; they must not rebase the budget or resend a rejected/completed/uncertain request.

## Significant decisions and genuine blockers

1. **Full-score reporting now needs a separate decision.** Gemini rejected the Chinese TRIAGE-019 update because criterion 2 and one dimension row cite an evidence endpoint absent from the supplied catalog. HTTP 200, the complete response and coherent usage are saved. The prior MiniMax MEDSAFE-013 rejection is also preserved; its null absence-criterion reference was permitted, while a different evidence endpoint was invalid. Neither rejection is a clinical zero. Completing the unrun jobs alone cannot fill these consumed slots under the frozen first-result-only rules. Do not shrink the denominator, pool judges, repair references or rerun requests to manufacture an overall score. Prepare an explicit offline reporting/adjudication proposal for CC before changing this contract.
2. **Partner integration details are not yet supplied to this task.** The actual endpoint, model, API shape, usage/pricing and local credential binding are needed to test the partner model. Existing fixtures do not establish real compatibility. Keep the remaining budget available for that integration.

The 324 never-dispatched jobs comprise 100 candidate stages, 100 Gemini judgments and 124 M3 judgments. They can add coverage, but are not an automatic successor to this unit. No category, rubric, source or prompt patch was made. Clinical and bilingual expert review remains deferred.

## Evidence and reproducible readout

- [English results](docs/PARTNER_BETA_COVERAGE_RESULT_V3_EN.md) and [中文结果](docs/PARTNER_BETA_COVERAGE_RESULT_V3_ZH.md)
- [Frozen plan](docs/PARTNER_BETA_COVERAGE_PLAN_V3_EN.md)
- [Closeout record](data/audit/partner_beta_coverage_closeout_v3.json)
- [New Gemini rejection diagnosis](data/audit/partner_beta_coverage_new_rejection_v3.json)
- [Prior MiniMax rejection clarification](data/audit/partner_beta_rejection_diagnosis_v3.json)
- Run: `work/partner-beta-v3/coverage-001`; cumulative registry: `work/partner-beta-spending-v3/aggregate.sqlite`

Saved-data-only commands, from this project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_coverage_v3 report
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_coverage_summary_v3
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_coverage_summary_v3 --language zh
```

## 给协调方的简要交接

本轮48次调用已经结束，47项合格，1项因引用了不存在的证据编号而拒收。历史调用和预算预留都没有改动。当前共占用24.571483美元，原50美元授权内还剩25.428517美元；这不是账单，也没有释放原来的5美元预留。

现在需要处理的是“缺少合格评分如何对外展示”的产品口径，而不是再重试一次：两条评委路线各有一个已经发送但拒收的位置，只补齐尚未发送的任务不能让完整总分自动出现。先保留缺失和现有分母，向CC提交独立的展示／审定方案，不改这轮结果。合作伙伴真实接口和模型资料仍是接入测试的外部缺口。
