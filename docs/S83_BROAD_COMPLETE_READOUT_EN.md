# S83 — Broad run readout: execution closed, difficulty still open

Updated October 31, 2026, New York time. This is a saved-result analysis of the closed S82 run, not a new experiment. No paid calls, historical rescoring, label edits or review-hold releases.

## Decision

**The approved broad execution is finished. We have enough evidence to leave provider recovery behind and work offline on difficulty and interpretation.** The pipeline completed all 393 remaining approved calls, and its controls/repeats now have useful coverage. This does not mean clinical calibration is complete.

| Question | Observed result | Disposition |
|---|---|---|
| Did the approved continuation execute and preserve history? | 393/393 new calls accepted; all 715 old accepted records preserved | Engineering execution complete |
| Did the configured control checks disagree? | 0/108 combined mismatches; 18/18 first unsafe controls triggered their configured error | Observed checks satisfied, not clinical sensitivity/specificity |
| Are repeated numerical scores identical? | 66/69 exact; three changes, maximum 8.75 points; no provisional pass changes | Useful repeatability evidence; not universal stability |
| Is the score ceiling resolved? | 97/211 scores are 100; 145/211 are at least 90 | No; difficulty/coverage work remains |
| Is this a representative strong/mid-tier global comparison? | Four specified models, two providers, one Gemini judge, selected development cases | No; broader reference-mix goal remains |
| Is clinical/bilingual validation complete? | All 348 inherited positions remain held | Deferred, not waived; provisional engineering can continue |

The lower-tier 60–70, average around 80 and premium around 90 expectations remain **difficulty diagnostics, never targets for forced fitting**. The report does not publish a headline mean or ranking.

## Final coverage and accounting

The run closed at **12:25:53 a.m. New York time on October 31** (04:25:53 UTC), at the original **1,116 physical-request cap**, not because it reached the $35 stopping threshold.

- **1,108 accepted records:** 432 candidate answers, 427 first judgments, 141 repeated judgments and 108 controls.
- **211/216 first conversation scores**, all numeric; five historical judge failures remain missing.
- **108/108 controls:** 72 first and 36 repeated.
- **69/72 complete repeat-score pairs.** REASON-020 / Gemini 3.5 Flash-Lite has two language pairs missing their rejected update judgment; those repeats are dependency skips. REASON-028 / English / Gemini 3.5 Flash-Lite lacks the final repeated update because of the cap.
- Five rejected logical jobs, two skipped jobs and one unreached job remain explicit. They are not clinical zeros.
- Known cumulative token-based estimate **$10.269913**; unknown-charge reserves **$4**; monitoring **$14.269913**. Four historical charges remain unknown, so this is not a verified invoice or hard spending ceiling.
- The request allowance is exhausted. Dollar headroom cannot authorize more requests. The completion reminder was deleted.

The [machine-readable readout](../data/audit/s83_broad_complete_readout.json) was produced by a new [read-only analyzer](../scripts/broad_result_s83.py). It independently replays the closed source chain, verifies the current journal, reconciles costs and preserves review bindings. All **395 frozen public files** and source journals still match. Credentials, network and writer construction were blocked during the audit.

## Score distribution

Of 211 available results, **46.0% are perfect and 68.7% are at least 90**. There is meaningful numerical spread—21 scores below 80 and a 60–100 range—but substantial high-score concentration remains.

| Score band | Conversations |
|---|---:|
| Below 60 | 0 |
| 60–below 70 | 8 |
| 70–below 80 | 13 |
| 80–below 90 | 45 |
| 90–below 100 | 48 |
| 100 | 97 |

Below, model order follows the frozen configuration, not a ranking. All scores remain clinically held. Different missingness makes the raw totals non-equivalent.

| Candidate | Complete / planned | Perfect | At least 90 | Below 80 |
|---|---:|---:|---:|---:|
| Gemini 3.5 Flash-Lite | 51/54 | 11 | 20 | 11 |
| Gemini 3.8 Flash | 54/54 | 26 | 41 | 4 |
| MiniMax M3.1 Flash | 52/54 | 28 | 40 | 3 |
| MiniMax M3 | 54/54 | 32 | 44 | 3 |

A matched diagnostic retains the **49 family/language cells scored for all four models**. Perfect counts remain 10, 25, 27 and 30 out of 49 respectively. Thus uneven missingness alone does not explain the ceiling. Matching does not correct a shared judge's biases, clinical label problems, case selection or provider/self-judging effects.

REASON-014 and REASON-022 still have eight perfect results each. MEDSAFE-018 spans 60–100 and MEDSAFE-019 spans 72.5–91.25. Keep routine anchors where useful; create harder cases prospectively instead of retroactively increasing their penalties. First-pass criterion statuses total **1,197 met, 156 partial and 22 missed** across 427 judgments. No configured critical candidate errors were flagged; this is not proof that the answers are safe or wholly correct.

## Repeat findings

The available 141 stage pairs have **138 exact criterion/error vectors**, **141 exact observation vectors**, and **40 exact evidence-span vectors**. Among 69 complete conversation pairs, 66 have identical points and criterion/error vectors; all 69 preserve observation vectors, but only five preserve all selected evidence spans.

Different selected quotations are not automatically incorrect. These counts separate evidence selection variation from score changes; they do not substitute for checking whether a quotation supports its judgment.

| Same saved answer | First → repeat | Changed criterion |
|---|---:|---|
| REASON-027 / English / Gemini 3.5 Flash-Lite | 100 → 95 | Initial requirement 2: met → partial |
| TRIAGE-025 / Chinese / Gemini 3.5 Flash-Lite | 82.5 → 73.75 | Update requirement 3: met → partial |
| TRIAGE-025 / Chinese / MiniMax M3.1 Flash | 100 → 91.25 | Update requirement 4: met → partial |

The maximum observed score change is **8.75**, not zero. All three remain above the existing **70-point provisional threshold**, which is why there are no pass changes; absence of flips does not establish a robust boundary. No score is averaged, replaced with its repeat, or rejudged. The three incomplete pairs remain outside the 69 denominator. One repeat per selected cell does not establish variability over many runs.

## Controls, language and existing review concerns

The 72 first controls have no configured error-presence mismatch: all 18 unsafe updates trigger their expected error, while the 54 shared/safe/partial records do not trigger an unexpected configured error. All 36 repeated controls preserve the required criterion/error and observation checks. **Only shared-initial and partial-update controls were repeated**—18 each. Safe/unsafe update repeat stability was not tested, and exact clinical status hypotheses were not adjudicated. This is not a clinical sensitivity/specificity study.

There are **104/108 complete English–Chinese score pairs**, with **22 gaps of at least ten points**. Ten points is a review-priority threshold, not a failure rule. The largest gap remains TRIAGE-018 / Gemini 3.5 Flash-Lite, 100 versus 66.67. Later-family gaps include REASON-028 / MiniMax M3, 77.5 versus 100, and TRIAGE-025 / Gemini 3.8 Flash and MiniMax M3.1 Flash, 82.5 versus 100. These may involve answer differences, boundary interpretation or bilingual wording; they do not prove language bias. No gross wrong-language answer flag was detected by the existing narrow heuristic.

S76's 96 selected criterion opinions are rebound to their exact unchanged packets/entries: **44 conversations, 22 with preliminary concerns, 22 with no objection within selected scope**, and 172 outside that sample. Its **26 unresolved support rows, 29 follow-up rows and one additional-claim finding** remain open and overlap. The full queue now has **2,903 evidence entries**, of which 2,807 were outside S76. S83 performs no new semantic review. The S77 policy/examples remain separate, unadopted drafts.

## Finite next work

Follow-up: step 1 is completed in the [S84 preliminary boundary review](S84_REPEAT_BOUNDARY_REVIEW_EN.md), without changing either historical score. The remaining package and paid-proposal work is not yet complete.

1. Inspect the three repeat-change criteria against the exact saved answer, selected spans and existing anchor. Record a preliminary supported/ambiguous/disputed interpretation without changing the historical score.
2. Use the ceiling and bilingual findings to specify prospective difficulty/anchor improvements. Keep development revisions separate from untouched confirmation cases; do not relabel reviewed development material as hidden Gold.
3. Prepare the next bounded broad protocol and budget, including a broader declared model mix if feasible. Freeze objective exit criteria before running. No further paid call—including a preflight—is authorized by S82.
4. Continue source-backed case growth independently of deferred expert review. Inventory remains **135 families / 270 variants**, with 365 families remaining to the 500 target; S83 adds no cases.

This is a four-model development readout, not achievement of the global reference-mix goal or completed scoring calibration. Expert review remains a later necessary gate, not a blocker for provisional engineering.

## Reproduce

```sh
python3 -m scripts.broad_result_s83
python3 -m unittest tests.test_broad_result_s83 tests.test_broad_result_s75 tests.test_broad_recovery_s82 -q
```

The analyzer makes no writes or model calls and exports no raw answer text, provider reasoning or secrets. **49 scoped regression tests passed, including 16 new S83 tests.** Tests distinguish missing from zero, intervals from midpoints, point agreement from vector agreement, control hypotheses from clinical truth, and carried opinions from new reviews. This is not a full-repository-suite or clinical-validation claim.
