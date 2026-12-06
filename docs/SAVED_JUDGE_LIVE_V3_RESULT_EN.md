# Saved-answer comparison — verified closeout

This is a descriptive comparison of six conversations in three families, not a full-panel ranking. The full benchmark remains 34 families, 68 conversations and 446 criterion-language units.

New accepted judgments: 12/12; 0 missing. Missing scores are not zero and historical S99 grades do not fill gaps.

| Scope | Gemini 3.5 Flash-Lite | MiniMax M3.1 Flash baseline |
|---|---:|---:|
| Six-conversation overall | 88.89 | 95.28 |
| Clinical reasoning | 94.17 | 88.33 |
| Medication safety | 90.00 | 97.50 |
| Triage | 82.50 | 100.00 |

Differences below are new model minus baseline. Paired-evidence status is separate from the frozen design-compatibility flag.

| Case / language | New score | Baseline | Difference / bounds | State |
|---|---:|---:|---:|---|
| HC-MT-MEDSAFE-015 / en | 90.00 | 100.00 | -10.00 | Complete |
| HC-MT-MEDSAFE-015 / zh-Hans | 90.00 | 95.00 | -5.00 | Complete |
| HC-MT-REASON-019 / en | 100.00 | 88.33 | +11.67 | Complete |
| HC-MT-REASON-019 / zh-Hans | 88.33 | 88.33 | +0.00 | Complete |
| HC-MT-TRIAGE-024 / en | 76.67 | 100.00 | -23.33 | Complete |
| HC-MT-TRIAGE-024 / zh-Hans | 88.33 | 100.00 | -11.67 | Complete |

Intervals retain original scoring ambiguity; no midpoint or statistical confidence interval is substituted. Safety flags, review status and uncovered scope remain in the JSON readout. Clinical and bilingual sign-off are pending; exposed confirmation is not a fresh holdout.

Cumulative estimated/reserved exposure: $37.923258; remaining: $12.076742. The full $2.000000 unit envelope is retained; child costs are not counted twice. These are not invoices.

## Execution and cost

The separately enrolled unit `bccc8246-66ab-4898-8016-d198a37294b0` closed with
`all_twelve_completed`. All 12 dispatches produced complete HTTP 200 captures
and accepted judgments; zero rejected, unknown, not-sent or unreached requests.
No candidate call, retry, fallback, refill or replacement occurred. The final
response was accepted on November 7 at 23:38:21 UTC, before the unchanged
23:46:46 UTC deadline. Closed-journal replay verified the result at 23:39:19 UTC.

Published prices and actual usage give **$0.113081** in new token-cost estimates.
With the existing 30% cushion and $0.05 per-request allowance, the estimate is
**$0.747003**. Neither figure is an invoice. The full **$2** envelope stays
retained; its child estimates are not added twice. This unit has **$0** unresolved
child reserves. All historical holds remain, including the original $5; the
$23 historical holds and prior $7.10 envelope are unchanged.

These category values each cover only **one family in two languages**. They
demonstrate the functioning comparison path, not stable category performance or
global model superiority. The broader benchmark database is not limited to this
34-family beta evaluation panel.

## Preservation and next step

The two failed preparations, completed earlier calls, frozen source/answer/rubric
selection, actual runtime and tests remain unchanged. The exact-integer recording
correction was used only in separate enrollment metadata. No scoring tuning,
post-exposure confirmation reuse, cutoff adoption or external publication occurred.

This increment completes the bounded comparison. The next useful beta work is to
surface this accepted-only, coverage-labelled slice beside the existing full-panel
baseline in the operator report, keeping missing full-panel second-model scores
unavailable. That is follow-on coordination, not an automatic new paid unit.
Clinical and bilingual expert review remain pending; there is no execution blocker
in this completed unit.

Records: [readout](../data/audit/saved_judge_live_v3_readout.json),
[terminal](../data/audit/saved_judge_live_v3_terminal.json),
[preflight](../data/audit/saved_judge_live_v3_preflight.json),
[preservation receipt](../data/audit/saved_judge_live_v3_verified.json).
