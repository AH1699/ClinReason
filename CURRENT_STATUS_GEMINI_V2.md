# Gemini primary v2 closed and prospective policy decision

November 6, 2026. The admitted writer finished at **21:49:19 UTC / 4:49:19 p.m. New York**, with terminal reason `complete_gemini_primary_v2`. All **236/236 calls were accepted**. There were no recoveries, rejections, unknown or pending calls, and no undispatched planned slots. This unit is closed; do not restart or resume it.

It reused 36 saved candidate-stage answers without resending them and accepted 100 new candidate answers plus 136 new-version Gemini judgments. The six-answer pilot is included, not additional.

## Complete-case results

Candidate: **MiniMax M3.1 Flash**. Judge: **Gemini 3.8 Flash**. Scope: **34 families, 68 bilingual two-stage conversations**.

| Result | Score | Complete point coverage |
|---|---:|---:|
| Overall | 96.65 | 68/68 |
| Triage | 98.21 | 14/14 |
| Medication safety | 96.96 | 26/26 |
| Clinical reasoning | 94.79 | 28/28 |

No missing or interval-only cells remain in this run. All original cases, scoring rules, category weights, safety flags, denominators, holdout exposure and A/B interpretation are preserved. Historical judge/protocol results remain separate.

These are complete-case engineering results, **not a declaration that clinical calibration is finished**. Scores near the top of the scale raise a ceiling/discrimination concern. Only one candidate has been tested under this new judge protocol. No partner compatibility, model-tier separation or clinical validity is claimed.

[English results and analysis](docs/GEMINI_PRIMARY_V2_RESULT_EN.md) · [中文结果与分析](docs/GEMINI_PRIMARY_V2_RESULT_ZH.md)

## Final cost checkpoint

| Item | USD |
|---|---:|
| Inherited estimated/reserved exposure | 24.571483 |
| New-version token estimate, already included below | 1.367164 |
| New-version estimated/reserved exposure | 4.137422 |
| Pilot exposure, included in the version | 0.127392 |
| Project estimated/reserved exposure | **28.708905** |
| Remaining from the same original $50 allowance | **21.291095** |

All $23 historical holds, including the original $5 reservation, remain retained. The all-post-authorization token estimate is $2.050777 and is already included, not added again. Estimates are not invoices; this closeout and the prospective documentation made **zero new provider calls**.

Peak estimated/reserved exposure was $4.559418 for the version, $0.531914 for the pilot and $29.130901 project-wide, within the respective $5/$1/$50 limits.

## Verification and immutable evidence

The saved report exactly matches independent read-only replay. Frozen source bindings, old histories and the closed ledger are unchanged. The 1,659-file run tree is `679453c154a0ccf5dddd43fd4ff577ad982787e436bcf0a40f3d216d97cd35e1`; the registry is `a8cb0c4ef055a3a492da5351a6b01356568bb7be1078143b21375bc4ec5a4100`.

- [Final audit receipt](data/audit/gemini_primary_v2_closeout.json)
- [Result delivery freeze](data/audit/gemini_primary_v2_delivery_verified.json), completed before the prospective-policy work
- [Saved report](work/partner-beta-gemini-v2/run-001/report.json)
- [Original readiness](data/audit/gemini_primary_v2_ready.json), [authority](data/audit/gemini_primary_v2_approval_provenance.json) and [price/API evidence](data/audit/gemini_primary_v2_evidence.json)
- Read-only repeat verification: `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.gemini_primary_v2_closeout`

Retained passing checks: 35 v2 protocol + 87 scoring/history + 27 reporting/closeout = **149 scoped tests**, with the tested source hashes unchanged. The new prospective count and wording proposal adds **ten passing offline tests**. The full repository suite and independent clinical/bilingual review were not run; those are not implied by these checks.

## Prospective plan amendment

The owner approved the framework of limited technical recovery and coverage-based provisional reporting. The [English roadmap amendment](docs/PARTNER_BETA_ROADMAP_AMENDMENT_V1_EN.md) and [中文路线调整](docs/PARTNER_BETA_ROADMAP_AMENDMENT_V1_ZH.md) now record that forward direction.

The **exact threshold/arithmetic is still proposed, not effective**. Recommended bundle: per-category, per-language 90% rounded upward; observed-conversation means within each language; equal language/category weights; original intervals; matched-case comparisons. That means medication 12/13 in each language, reasoning 13/14 and triage 7/7. Overall availability requires every category to qualify, not an invented 95% overall gate.

[Exact English proposal](docs/COVERAGE_ELIGIBILITY_PROPOSAL_V1_EN.md) · [中文具体方案](docs/COVERAGE_ELIGIBILITY_PROPOSAL_V1_ZH.md) · [Machine-readable proposal and verbatim approval](docs/proposals/coverage_eligibility_v1.json)

No proposed coverage rule was applied to v2, no scorer/runtime configuration changed, no new post-hoc scores were calculated, and no successor was started. The proposed six technical recoveries share one frozen manifest/version across runtime windows; only specifically permitted confirmed malformed new-judge responses qualify, never valid/completed candidate or uncertain requests. The next material policy decision is whether to adopt or revise this single bundle, not routine-call reapproval. Real partner comparison also needs the partner endpoint/model/API contract and securely configured credentials. Clinical review stays later. CC receives the final paths, hashes, balance and decision; private delivery is CC's responsibility, not a publication by this task.

## Historical checkpoints

The [pilot](data/audit/gemini_primary_v2_pilot_verified.json), [20:59 UTC live checkpoint](data/audit/gemini_primary_v2_live_checkpoint.json) and [21:12 UTC handoff checkpoint](data/audit/gemini_primary_v2_handoff_checkpoint.json) remain dated records. Their in-flight balances and active status are historical, superseded by the verified terminal totals above.

## 中文交接

本轮已于纽约时间11月6日下午4:49:19关闭，236次调用全接受；无恢复、无拒收、无未知或在途请求，也没有未发送位置。36份已存答案没有重发，新答案100份、新评分136份全部完成。候选模型MiniMax M3.1 Flash由Gemini 3.8 Flash评审，68/68完整对话总分96.65，分诊98.21、用药安全96.96、临床推理94.79。

流程完成不等于临床校准完成；高分接近上限，区分能力仍需后续验证。原评分、分母、旧失败记录、安全标记和确认集曝光状态没有改写。项目最终估算加预留为28.708905美元，原50美元内剩余21.291095美元；23美元历史预留及其中原5美元继续保留，估算不是账单。

新路线已另存双语文档，但逐语言90%及其具体汇总办法仍待一次完整决定，没有生效，更没有回套本轮成绩。十项数量与措辞检查通过，只核对原计划数量、向上取整和技术恢复边界；拟定六次恢复额度跨窗口共用，不能重置，不新增常规调用人工批准环节。既有149项范围内测试结果保留；本次没有新付费调用、重评分、自动续跑或发布。实际合作方对比仍需接口与模型资料，专家审核继续后置。
