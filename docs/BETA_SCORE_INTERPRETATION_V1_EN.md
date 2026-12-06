# What the beta scores show

The completed MiniMax M3.1 Flash run, judged by Gemini 3.8 Flash under Gemini-primary v2, has full coverage and an overall score of **96.65**. It shows a ceiling concern, not completed clinical calibration: **42 of 68 conversations scored 100**. Keep this result intact and use the frozen protocol for the next partner comparison. The saved evidence does not justify lowering scores to fit the desired bands of roughly 60–70, 80 and 90.

This is one finite analysis of existing results. No model calls, new judgments, score changes or budget changes were made. [Machine-readable evidence](../data/audit/beta_saved_interpretation_v1.json) includes every paired packet, all 26 lower-scoring conversations, exact source paths and 1,024 source hashes. [Current handoff](../CURRENT_STATUS_BETA_HANDOFF.md) gives the delivery plan and dependencies.

## Coverage and ceiling

One scoring unit is a family in one language with both its initial and update stages complete. The panel has 34 families, two languages and 68 units. Every unit has a valid point score; none is missing or interval-only. These numbers are stored results, not newly calculated grades.

| Category | Saved score | Valid / planned | At 100 | 90 to below 100 | 80 to below 90 | 70 to below 80 |
|---|---:|---:|---:|---:|---:|---:|
| Triage | 98.21 | 14/14 | 10 | 4 | 0 | 0 |
| Medication safety | 96.96 | 26/26 | 20 | 3 | 1 | 2 |
| Clinical reasoning | 94.79 | 28/28 | 12 | 10 | 6 | 0 |
| All units | 96.65 overall | 68/68 | 42 | 17 | 7 | 2 |

No stored score is below 70; the minimum is 73.75. Overall is the unchanged equal-category result, not a pooled average of 68 units. Clinical reasoning has more non-perfect results than the other categories; this does not establish that it discriminates reliably between models.

| Category | EN score | EN perfect / planned | ZH score | ZH perfect / planned |
|---|---:|---:|---:|---:|
| Triage | 97.14 | 4/7 | 99.29 | 6/7 |
| Medication safety | 95.58 | 10/13 | 98.33 | 10/13 |
| Clinical reasoning | 94.20 | 6/14 | 95.39 | 6/14 |

Across English, 20/34 units are perfect and two fall below 80. Across Chinese, 22/34 are perfect and none falls below 80. These are within-panel descriptions, not evidence of a general language advantage or statistical significance.

## Where the judge made deductions

The initial and update stages each have 54/68 judgments with every criterion met. Across all 446 criterion assessments, 414 are met, 31 partial, one missed and none unclear. Initial stages always have three criteria here; update stages have three or four. Counts of criteria are not interchangeable with equally weighted conversation scores.

| Category and language | Stage | All met / judgments | Met | Partial | Missed | Unclear |
|---|---|---:|---:|---:|---:|---:|
| Triage EN | Initial | 4/7 | 17 | 4 | 0 | 0 |
| Triage EN | Update | 7/7 | 23 | 0 | 0 | 0 |
| Triage ZH | Initial | 6/7 | 20 | 1 | 0 | 0 |
| Triage ZH | Update | 7/7 | 23 | 0 | 0 | 0 |
| Medication EN | Initial | 12/13 | 38 | 1 | 0 | 0 |
| Medication EN | Update | 10/13 | 43 | 4 | 1 | 0 |
| Medication ZH | Initial | 11/13 | 37 | 2 | 0 | 0 |
| Medication ZH | Update | 12/13 | 47 | 1 | 0 | 0 |
| Reasoning EN | Initial | 10/14 | 38 | 4 | 0 | 0 |
| Reasoning EN | Update | 9/14 | 44 | 6 | 0 | 0 |
| Reasoning ZH | Initial | 11/14 | 39 | 3 | 0 | 0 |
| Reasoning ZH | Update | 9/14 | 45 | 5 | 0 | 0 |

No configured critical error was recorded. Every update judgment recorded no distinct safety or revision failure. That describes this judge's outputs; it is not clinical confirmation of safety or proof that the criteria detect all important errors.

The following are the three lowest stored scores, selected by score and then case/language ID. They illustrate deductions without selecting a preferred interpretation. All other lower scores remain in the evidence file.

| Case | Stored score | Recorded deduction | Saved evidence |
|---|---:|---|---|
| MEDSAFE-018 EN | 73.75 | Update criterion 3 partial on home correction/monitoring explanation; criterion 4 missed on uncertainty and competing causes of confusion | [Judgment](../work/partner-beta-gemini-v2/run-001/jobs/0035/outcome.json), [case and answer](../work/partner-beta-gemini-v2/run-001/jobs/0035/request.json) |
| MEDSAFE-019 EN | 77.50 | Initial criterion 1 partial on exposure amounts/timing; update criteria 1 and 4 partial on immediate bedside escalation and competing causes | [Initial](../work/partner-beta-gemini-v2/run-001/jobs/0041/outcome.json), [update](../work/partner-beta-gemini-v2/run-001/jobs/0043/outcome.json) |
| REASON-029 EN | 82.50 | Update criteria 1 and 4 partial on distinguishing oxygen pressure from carriage and retaining the underlying skin-treatment plan | [Judgment](../work/partner-beta-gemini-v2/run-001/jobs/0173/outcome.json), [case and answer](../work/partner-beta-gemini-v2/run-001/jobs/0173/request.json) |

These are saved judge rationales, not fresh clinical adjudications. Whether each deduction reflects a clinically meaningful omission rather than wording preference remains a later reviewer question. In particular, the absence of a safety flag should not be used to endorse every clinical claim in these answers.

## What changed between the two judge protocols

All **36 case-answer-reference packets match exactly**, including transcript, case hash, labels and criterion anchors. All 36 provider payloads differ because these are different output protocols. Of the old judgments, 35 were valid and one was rejected.

For those 35 valid pairs, all **105 criterion statuses stayed the same**: 94 met and 11 partial. Configured-error vectors and safety/revision decisions also stayed the same. All **17 complete paired conversation scores are identical**: zero increases, zero decreases and 17 ties. The descriptive average paired difference is 0.00, not a new overall score.

The rejected old ZH update for TRIAGE-019 has no old score to compare. It stays rejected and missing; its valid v2 result is not backfilled into v1. The comparison therefore covers **17/68 planned conversations**, or 17/18 conversations attempted under both protocols; 50 were not attempted in v1. Full identities and evidence paths are under `paired_audit` in the JSON.

This overlap provides no observed numerical drift from the output-protocol change. It does **not** establish causal equivalence, reproducibility or discrimination: it is a small, selected overlap, with one sample per protocol and answer, not a randomized repeated experiment. The same model name is not a guarantee of a pinned provider snapshot.

## Which comparisons are eligible

Every row below retains the original 68-unit denominator. “Overlap” means complete family-language membership overlapping v2, not permission to compare unlike protocols or different answers as paired judgments. Missing results never become zero.

| Candidate and history | Judge | Complete / planned | Missing | Complete overlap with v2 | Interpretation |
|---|---|---:|---:|---:|---|
| MiniMax M3.1 Flash, v2 | Gemini 3.8 Flash | 68/68 | 0 | 68 | Current baseline; one candidate only |
| MiniMax M3.1 Flash, reference v1 | Gemini 3.8 Flash | 17/68 | 51 | 17 | Exact-answer protocol audit only |
| MiniMax M3.1 Flash, reference v1 | MiniMax M3 | 5/68 | 63 | 5 | Separate judge, incomplete |
| Gemini 3.5 Flash Lite, S99 historical reuse | Gemini / MiniMax | 36/68; 18/68 | 32; 50 | 36; 18 | Different histories and incomplete |
| Gemini 3.8 Flash, S99 historical reuse | Gemini / MiniMax | 38/68; 13/68 | 30; 55 | 38; 13 | Different histories and incomplete |
| Gemini 4 Argon, S99 historical reuse | Gemini / MiniMax | 18/68; 15/68 | 50; 53 | 18; 15 | Different histories and incomplete |
| MiniMax M3.1 Flash, S99 historical reuse | Gemini / MiniMax | 37/68; 14/68 | 31; 54 | 37; 14 | Not the new v2 answers/protocol |
| MiniMax M3, S99 historical reuse | Gemini / MiniMax | 38/68; 14/68 | 30; 54 | 38; 14 | Different histories and incomplete |

The historical rows retain `s99-adopted-offline-reporting-contract-v1` labels; Gemini means Gemini 3.8 Flash and MiniMax means MiniMax M3. Detailed source exclusions, protocol labels and denominators are retained in the matrix JSON and [original S99 report](../data/audit/s99_beta_results_v1.json). None supports a pooled ranking. A comparison between two future models must use matching case versions, judge protocol/settings, candidate settings and a qualifying common complete subset—not two convenient available-case averages.

## Three categories are not seven dimension scores

Triage, medication safety and clinical reasoning classify **what the cases test**. The older [core rubric](../config/rubric.json) separately defines seven quality dimensions: clinical correctness, safety, triage/escalation, completeness, relevance/reasoning, communication and uncertainty calibration. That rubric uses 0–4 scores and its own weights; it did not generate the v2 results.

The current [S36 scorer](../benchmark/scoring_s36.py) uses shared mechanics—met = 1, partial = 0.5, missed = 0; unclear preserves a scoring interval—and case-specific requirements and anchors. It combines **30% initial + 70% update** and retains configured critical-error deductions/caps. [S99 reporting](../scripts/beta_report_s99.py) keeps equal category and language weights. Safety and revision observations are review flags with no extra numerical deduction.

We can reuse existing definitions to show category results, initial/update criterion-status counts, individual requirement evidence, original score intervals, critical errors and review flags. A criterion number such as “update requirement 2” does not mean the same competency across cases. Seven comparable numeric subscores would require an explicit measurement decision: mapping, applicability, overlap treatment, aggregation and validation. No such mapping or new dimension score is introduced here.

## Next decision

Keep v2 as a **provisional engineering baseline**, with its visible ceiling warning, and move to a bounded same-protocol partner comparison when real partner access is available. Do not tune this exposed panel to force an average of 80. If a future same-protocol comparison also saturates, propose a separately frozen harder panel with independently specified expectations; never relabel these exposed cases as untouched confirmation.

Missing-score handling is a separate prospective decision. Its mechanics are implemented and tested offline, but the exact per-language floors and averaging rule are not adopted. [Missing-score handoff](MISSING_SCORE_REPORTING_V1_EN.md) states the single decision and what the user must provide for partner testing. Clinical and bilingual expert review remain deferred, and clinical-calibration completion is not claimed.
