# Gemini primary v2 results

The version is closed: `complete_gemini_primary_v2`. It sent 236 requests covering 236/236 primary slots, including 0 linked validation recoveries.

The six-answer pilot passed. All 36 saved candidate answers were retained without resend. New valid candidate answers: 100/100; valid new-version judgments: 136/136.

Never-dispatched primary slots: 0; dispatched without a validated outcome: 0. Attempt states: {'accepted': 236}.

## Budget snapshot

| Item | USD |
|---|---:|
| Inherited exposure | 24.571483 |
| Version token estimate | 1.367164 |
| Version estimate plus reserves | 4.137422 |
| Pilot exposure included above | 0.127392 |
| Project estimated and reserved exposure | 28.708905 |
| Remaining from the same USD50 allowance | 21.291095 |

These are estimates, not invoices. The USD5 version cap and USD1 pilot cap are inside the original USD50 allowance. All USD23 historical holds, including the original USD5 reservation, remain retained. Token estimates are included in exposure, not added twice.

## Scores under this new protocol

Candidate: MiniMax-M3.1-Flash; primary judge: gemini-3.8-flash. Overall: **96.65**. Point-score coverage: 68/68; missing: 0; interval-only: 0.

| Category | Bilingual score | English | Chinese | English minus Chinese | Point-score coverage |
|---|---:|---:|---:|---:|---:|
| Triage | 98.21 | 97.14 | 99.29 | -2.15 | 14/14 |
| Medication safety | 96.96 | 95.58 | 98.33 | -2.75 | 26/26 |
| Clinical reasoning | 94.79 | 94.20 | 95.39 | -1.19 | 28/28 |

Denominators, weights and clinical scoring rules are unchanged. Missing scores are not zero; judges and protocol versions are not pooled. These are complete-case model-judged benchmark results, not independent clinical validation.

Original scoring intervals are preserved without midpoint imputation; they are not statistical confidence intervals. English minus Chinese is calculated only when both slices have complete point scores, using the displayed scores. This describes within-model differences on this panel, not statistical significance or general language proficiency.

## Comparisons and next work

Legacy Gemini and MiniMax M3 results and rejections remain in their separate original reports. Protocol differences can be audited, but are not a basis for a pooled model ranking. Partner endpoint/model details are still unavailable, so no same-protocol partner comparison has been measured.

No successor experiment starts automatically. All planned scores are present. CC receives the saved result and remaining budget; the original failed and uncertain histories remain untouched. Expert clinical and bilingual review remains deferred.

## What this result establishes

The finite engineering run finished on November 6, 2026 at 21:49:19 UTC, or 4:49:19 p.m. New York. It reused 36 saved candidate-stage answers and accepted all 100 new candidate answers and 136 new judgments. The report covers 34 families and both languages, with both stages required for each of the 68 scored conversations. The six-answer pilot was part of these calls, not an extra batch.

Independent saved-data replay exactly matches the saved report. The closed run contains 1,659 files, preserved under tree hash `679453c154a0ccf5dddd43fd4ff577ad982787e436bcf0a40f3d216d97cd35e1`. Peak estimated/reserved exposure was $4.559418 for this version, $0.531914 for its pilot and $29.130901 for the whole project. All three remained within their respective $5, $1 and $50 limits. The all-post-authorization token estimate of $2.050777 is already included in project exposure; it is not an additional charge. Existing $23 holds, including the original $5 reservation, are unchanged.

The retained scoped checks comprise 35 protocol tests, 87 scoring/history tests and 27 report/closeout tests, all passed previously against the preserved source versions. This closeout reused them and independently checked saved evidence; it did not rerun the full repository or send any provider requests.

## What still needs work

The 96.65 headline and category scores near the top of the scale raise a ceiling/discrimination concern. One candidate judged under one new protocol cannot establish calibration across weaker and stronger models, judge agreement, or readiness for clinical use. We have not rescaled the results to a preferred score, tuned criteria after confirmation exposure, or declared the scoring calibration finished.

MiniMax M3.1 Flash is the only candidate in this new protocol. Older Gemini and MiniMax judge results are separate historical evidence, not a directly comparable ranking. A real partner comparison still needs the partner endpoint, model identifier, API contract and securely configured credentials. Expert clinical and bilingual review remains deferred.

A separately documented prospective coverage policy may govern future runs only after its exact threshold and arithmetic are agreed. It does not reinterpret this complete-case result, change its denominator or replace its scoring semantics. Existing safety flags, original scoring intervals, canonical A and frozen B interpretation remain in the preserved evidence.

## Saved evidence

- [Final audit receipt](../data/audit/gemini_primary_v2_closeout.json)
- [Immutable saved report](../work/partner-beta-gemini-v2/run-001/report.json)
- [Read-only closeout tool](../scripts/gemini_primary_v2_closeout.py)
- [中文结果](GEMINI_PRIMARY_V2_RESULT_ZH.md)
