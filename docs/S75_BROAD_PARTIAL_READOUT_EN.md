# Broad test: useful partial evidence, calibration not finished

Subsequent checkpoint: [S76](S76_BROAD_EVIDENCE_REVIEW_EN.md) completed a separate preliminary semantic review of 96 selected criterion entries, with 26 unresolved support rows and one source-checked additional-claim discrepancy. The S75 statistics and historical scores below remain unchanged; its next-step list records the plan before that review.

Updated October 30, 2026, New York time. This is the offline analysis of the closed [S74 continuation](S74_APPROVED_BROAD_CONTINUATION_EN.md). **No new API calls, repairs to rejected replies, historical rescoring or label changes.**

## Bottom line

The saved results support the owner's concern about scores clustering too high: **73 of 163 available conversation scores are 100 (44.8%), and 112 are at least 90 (68.7%)**. There is also real numerical spread: 15 are below 80, with a range of 60–100. This means the current panel is not uniformly trivial, but its ceiling deserves focused review.

These are provisional scores from an incomplete, selected development panel with a single Gemini judge. They do not establish clinical correctness, model-tier averages or a global ranking. The expectation of lower-tier roughly 60–70, average roughly 80 and premium roughly 90 remains a **difficulty diagnostic, never a target to force by changing scores**.

## What completed and what did not

The run stopped October 30 at **12:52:54 a.m. New York time** (04:52:54 UTC). The provider's fully received HTTP 402 response explicitly reported depleted prepaid credits. It was a Gemini 3.8 Flash **candidate** request for the Chinese initial turn of `HC-MT-MEDSAFE-021`, not a failed MiniMax request and not our $35 threshold being reached.

The [machine-readable audit](../data/audit/s75_broad_partial_readout.json) is derived by [the new read-only analyzer](../scripts/broad_result_s75.py), which first independently replays the complete S74 journal and its ancestors. The terminal report verifies; no incomplete tail remains.

| Measure | Verified count |
|---|---:|
| Earlier accepted records preserved | 156 / 156 |
| New requests / accepted records | 564 / 559 |
| Cumulative physical requests | 722 / 1,116 maximum |
| Total accepted records | 715 |
| Accepted candidate answers | 336 |
| Accepted first-pass stage judgments | 331 |
| Complete two-stage conversation scores | 163 / 216 |
| First-pass controls accepted | 48 / 72 |
| Repeat controls accepted | 0 / 36 |
| Complete repeated conversation-score pairs | 0 / 72 |
| Unreached logical jobs | 395 |

There are **53 missing conversation scores**, not 53 failed clinical answers. Seventeen families have all eight candidate/language scores; four have six or seven; six have none. The five missing scores among the first 21 families come from the old HTTP 400 judgment and four new invalid judge replies. The final six families account for the other 48 missing scores. Some candidate generation had started for the next family before the stop.

Repeated judgments were deliberately scheduled after first-pass breadth, so their absence is not evidence of consistency. There are 80 complete English–Chinese score pairs out of 108 and 37 family/language cells with all four models scored out of 54. Coverage is not random, so unpaired model totals should not be interpreted as a fair ranking.

## Cost and stop accounting

Known cumulative token-based estimate: **$6.112859**. Earlier unknown-charge planning reserves: **$2**. Recorded monitoring balance: **$8.112859**, not an invoice or complete cost.

Three attempts have unknown charges: the historical 503, historical 400 and final 402. The first two have reserves; the 402 has none because the policy stopped immediately. Do not call it free, subtract the reserve as savings, or claim a verified remaining dollar budget. The 394 unused physical request slots are planning capacity only, **not authority to restart**. A later continuation requires restored Google billing, fresh scope/price verification, a bound approval and preservation of all existing results.

The requested completion reminder delivered the stop notification and was deleted. No monitoring or paid writer is being restarted here.

## What the scoring evidence tells us

| Observed score band | Available conversations |
|---|---:|
| Below 60 | 0 |
| 60 to below 70 | 5 |
| 70 to below 80 | 10 |
| 80 to below 90 | 36 |
| 90 to below 100 | 39 |
| 100 | 73 |

All 163 are numeric provisional results; missing scores are excluded from this histogram, not replaced with zero. The audit retains separate model/language/category histograms without headline means or ranks.

- **Ceiling checks:** `HC-MT-REASON-014` and `HC-MT-REASON-022` received eight 100s each. First inspect whether the saved answers actually satisfy each existing anchor and whether the prompt reveals the intended answer too directly. Keep these as possible routine anchors; do not simply add retrospective penalties or replace them after seeing outcomes.
- **Useful differentiation:** `HC-MT-MEDSAFE-018` spans 60–100, and `HC-MT-MEDSAFE-019` spans 72.5–91.25. MEDSAFE-018 update requirement 4 was not fully met by three of four candidates in each language. MEDSAFE-019 update requirement 4 was not fully met by any candidate in either language; H148 remains open. These are places to inspect evidence and anchor interpretation, not proof that the lowest-scoring answer is clinically wrong.
- **Uniform deductions:** TRIAGE-017 and TRIAGE-020 initial requirement 2 was marked partial for all four candidates in both languages. REASON-025 update requirement 3 was also partial for all eight answers, producing eight 88.33s; H145/H156 remain open. Uniform deductions can reflect a shared omission, an overly specific anchor or judge interpretation. The next offline review must distinguish those explanations.
- **Language differences:** 18 of 80 available paired scores differ by at least ten points. The largest is TRIAGE-018 / Gemini 3.5 Flash Lite: English 100 versus Chinese 66.67; H125 already flags an interpretation issue. Ten points is a post-run review-priority threshold, not a newly defined failure rule. This does not prove translation error or language bias.

Across the 331 accepted first-pass judgments, the judge assigned **900 met, 126 partial and 13 missed criterion statuses**. These 1,039 status observations are correlated within cases and are not 1,039 independent clinical tests. No configured critical errors were flagged in these accepted candidate judgments; that is not a safety certification. Safety/revision observations remain review flags, with no added numerical penalty.

## Controls and rejected judgments

The 48 accepted first-pass controls cover six of nine control families in both languages: 12 shared-initial, 12 safe-update, 12 partial-update and 12 unsafe-update judgments. All 12 unsafe controls triggered their configured expected error; the other 36 did not trigger unexpected configured errors. Thus the available error-presence checks have **zero mismatches**, but the remaining controls and all repeats are missing. Criterion-status hypotheses are not clinically adjudicated, and this is not a complete calibration pass.

Four new judge replies returned HTTP 200 with known usage but failed the local evidence contract:

| Candidate answer being judged, update stage | Preserved reason |
|---|---|
| TRIAGE-020, Chinese, MiniMax M3.1 Flash | Unknown/malformed evidence ID, criterion 3 |
| REASON-015, Chinese, Gemini 3.5 Flash Lite | Unknown/malformed evidence ID, criterion 3 |
| REASON-020, English, Gemini 3.5 Flash Lite | Null evidence for a `met` criterion 4 requiring a reference |
| REASON-020, Chinese, Gemini 3.5 Flash Lite | Null evidence for a `met` criterion 4 requiring a reference |

The exact request packets reconstruct to their saved hashes, and each rejection reproduces under the unchanged validator. The last two fail the required-reference rule; the generic validator message alone would not justify calling them cross-turn quotations. No reply is repaired, rejudged or treated as a clinical zero. No extra paid diagnostic is needed to establish these local failure types.

## Next work, without another small paid diagnostic

1. **Offline evidence review:** inspect the saved answer, cited span, criterion and anchor together for the ceiling cases, uniform deductions and largest bilingual gaps above. Record “supported / insufficient / disputed” separately from historical scores. Do not claim this review is already done: 1,593 evidence entries remain pending, including 616 marked for local review.
2. **Continue the broad test only after billing is restored and a new continuation is explicitly approved.** Finish missing breadth, control coverage and repeated judgments using preserved answers wherever compatible. Keep the $35 cumulative stopping policy unless the owner changes it; no automatic restart or new budget.
3. **Expand difficulty prospectively:** continue original, source-backed cases with conflicting evidence, changing facts, contraindications and decision trade-offs. Keep new cases outside this frozen run and label reasoning demands before seeing model scores. Do not tune this historical panel to produce an average of 80.
4. **Keep expert review deferred, not waived.** All 348 inherited clinical/language positions stay held. Public draft inventory remains **135 families / 270 language variants**, with 365 families still needed to reach 500; no new cases were authored in this analysis step. Xi'an and purchased source material remain local.

Calibration is still incomplete. This checkpoint supplies a reproducible broad partial readout and a bounded offline review queue, not a launch-ready score or a ranking. S36 arithmetic, S65 evidence rules and S69/S71/S73/S74 frozen files are unchanged.

## Reproduce locally

```sh
python3 -m scripts.broad_result_s75 --directory work/s74-runs/afd4c033-2f58-4a2e-a7ce-5bf3b33899c8
python3 -m unittest tests.test_broad_result_s75 -v
```

The analyzer prints allowlisted audit data only; raw replies, keys and provider reasoning are not copied into the public report. The live-journal audit was run with credential reads and API transport blocked. **50 scoped regression tests passed, including 11 new readout tests; all 366 S74-frozen file hashes still match.** New tests cover source preservation, missingness, costs/reserves, holds, rejected-reference classification and active-run refusal. This is not a new full-suite test claim.
