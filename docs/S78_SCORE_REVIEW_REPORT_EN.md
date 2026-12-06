# S78 Local scores with separate review status

Updated October 30, 2026. The local report now places each original conversation score beside its existing preliminary review status. It does not change the judge, labels, scores or review decisions. No paid requests were made.

## Open the report

The full [English report](../work/s78-report/score_review_en.md) and [Chinese report](../work/s78-report/score_review_zh.md) are local snapshots under the ignored `work/s78-report/` folder. They are not uploaded or included in Git. They contain all 216 planned conversations, grouped by family, plus the exact locations of existing follow-up items.

The [reproducible readiness record](../data/audit/s78_score_review_report_readiness.json) records counts, input bindings and report fingerprints. The report generator can also print a structured JSON view containing the exact original score objects, individual criterion joins and missing judge stages.

## What the report shows

| Field | Meaning |
|---|---|
| Original score | The saved draft-checklist result, without a review penalty or adjustment |
| Missing | No complete first score; never replaced by zero |
| Interval only | The original uncertainty interval, if present; never replaced by its midpoint |
| Preliminary concerns | Existing S76 support questions, follow-up items or an additional-claim finding |
| No objection in selected scope | No objection in the selected criteria only; not a whole-answer or clinical pass |
| Not reviewed in S76 | Outside the earlier targeted sample; not evidence that the answer is correct |
| Reviewed / available | Selected criterion judgments divided by available first-pass criterion judgments; missing judge stages are not in this denominator |
| Other holds | Existing control-review holds and issue IDs, separate from the clinical hold on every conversation |

There is no ranking, headline model average, new penalty or automatic adoption of S77. Review counts are not error rates, and overlapping categories must not be added as if they were independent failures. The 48 S77 examples remain unreviewed development materials, not findings about these saved answers.

## Current results and review coverage

- **715 accepted records** preserved; **722/1,116 physical requests** recorded.
- **163/216** first conversation scores; **53 missing**. All 163 available scores are point scores in this run.
- **48/108** controls and **0/72** complete repeat-score pairs.
- S76's **96 selected criterion judgments** belong to **44 conversations** and 48 stage answers. Of those conversations, **22 have preliminary concerns**, and **22 have no objection within the selected scope**. The remaining **172 conversations were outside S76**.
- **26 unresolved support rows**, **29 follow-up rows**, and **one additional-claim finding** remain open. These are overlapping counts, not 56 separate errors.
- The run contains **1,039 available first-pass criterion judgments**. Its broader evidence queue, which also includes other judgment fields and controls, has **1,593 entries**, of which **1,497 were outside S76**. These denominators are different on purpose.
- All **348 inherited clinical/language review positions** remain held. Inventory is still **135 draft families / 270 variants**; this reporting batch adds no cases.

For example, REASON-024 / MiniMax M3 / Chinese still shows its original **100**, alongside the existing S76-C01 additional-claim concern and quotation-support questions. The report makes the limitation visible without inventing a retrospective score.

Known cumulative estimated spending remains **$6.112859**, plus **$2** of earlier unknown-charge reserves, giving **$8.112859** for monitoring. Three requests have unknown costs; the final Google 402 remains unreserved. Reserves are neither actual charges nor verified bounds. The existing **$35 cumulative stopping threshold** is unchanged and does not authorize further calls.

## Checks and use

The generator replays the closed raw journals, verifies their before/after fingerprints and all 366 frozen files, then binds each displayed review to the exact cell, language, stage, criterion, request packet and judgment hash. A stale or cross-cell join is rejected. It reproduces S76's saved review readout and S77's saved readiness record. This verifies provenance and preservation, not the clinical truth of the earlier opinions.

The report exports no raw model answers, provider reasoning, author hypotheses or credentials. Display filters leave run-wide counts and spending unchanged. The command has no run/resume option and writes no files.

Verification: **101 scoped tests passed, including 17 new reporting tests**. The local raw-journal integration check ran with model transport, credential access, sockets and writer construction blocked. Saved bilingual reports and their fingerprints reproduce exactly. This is not a full-repository or clinical-validation claim.

```sh
python3 -m scripts.score_review_report_s78 --format markdown
python3 -m scripts.score_review_report_s78 --format markdown --language zh-Hans
python3 -m scripts.score_review_report_s78 --format markdown --family HC-MT-REASON-024 --model MiniMax-M3
python3 -m scripts.score_review_report_s78
python3 -m unittest tests.test_score_review_report_s78 -v
```

The default output is JSON with all 216 conversations. Filters apply only to Markdown. The local saved views are snapshots; regenerating them does not rerun models. On a checkout without the private journals, report generation is unavailable and the local integration test is explicitly skipped, not claimed as passed.

## Next work

Subsequent [S79 planning](S79_BROAD_CONTINUATION_PLAN_EN.md) resolves the request-count concern below: two unavailable repeats are dependency skips, so 395 − 2 + one proposed 402 resubmission = 394 requests. No ceiling increase is recommended; there is no retry cushion. The continuation is not implemented or approved, and five historical judge failures remain missing.

The score-plus-review reporting step is complete. The next main testing task is to finish the missing broad coverage, controls and identical-packet repeats while preserving successful results. Prepare a new continuation scope and cost check after Google funding is restored, then obtain explicit paid approval. Do not restart the closed writer or insert S77 into its frozen protocol. Another small paid diagnostic is not required by this report.

The old envelope has only **394 unused physical-request slots**, while **395 logical jobs were unreached**, before accounting for other missing/rejected work or any future failures. Those unused slots are not fresh authority and cannot guarantee completion. The continuation proposal must reconcile this gap explicitly rather than silently raise the 1,116-request limit.

Clinical/bilingual review remains deferred, not waived, and does not block separate source-backed case authoring. Any future numerical treatment of extra factual claims needs a separately versioned policy that addresses materiality and duplicate penalties. Lower-tier 60–70, average around 80 and premium around 90 remain diagnostic expectations, never fitted targets. Calibration is still incomplete.
