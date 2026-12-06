# S94 window 7 — closed readout

Window 7 finished its original slice on **November 2, 2026 at 9:56:22 p.m. New York EST**: **60/60 paid requests settled, 59 accepted, one rejected judgment**, plus one dependency-blocked logical row skipped without a request. The supervisor exited normally. This is verified execution closure, not completed calibration or clinical validation.

The offline closeout replays the saved raw responses and checks the seven-journal chain, frozen file hashes, prior results, request payloads and accounting. It does not repair the rejected response, rejudge answers, change scoring, read API credentials or make provider requests.

## What is preserved

Cumulative physical requests: **2,246**. Combined logical outcomes: **1,102 accepted, 27 rejected, one excluded original request 470, four no-call skips**. All 160 two-turn candidate conversations, inherited first scores, controls, holds and confirmation-exposure records remain unchanged. New accepted repeat judgments and the rejected/null result remain in their original journal.

| Score coverage | Gemini judge | MiniMax judge |
|---|---:|---:|
| Complete first scores | 159/160 | 134/160 |
| Missing first scores | 1 | 26 |
| Complete candidate repeat scores | 19/40 | 16/40 |
| Missing candidate repeat scores | 21 | 24 |

All 27 missing first scores are permanent under this no-retry design. Missing repeat scores include both permanent gaps and work not yet reached. Missing means unavailable, **never zero**. The [machine-readable closeout](../data/audit/s94_window7_closed_readout.json) retains fixed-denominator coverage, distributions, intervals and missingness by candidate model, judge, language, family and development/confirmation split.

## Repeat agreement: an incomplete prefix

All **60 new request payloads** match their saved first-request bytes and answer/reference packets, including the response that failed validation. Only the **59 valid judgments** enter stage-vector comparisons. Request equality does not imply valid output or score agreement.

| Candidate repeat comparison | Gemini | MiniMax |
|---|---:|---:|
| Complete first/repeat pairs | 19 | 16 |
| Exact point matches | 17 | 13 |
| Largest absolute point gap | 10 | 11.67 |
| Provisional-pass flips | 0 | 0 |

Criterion, safety-error, independent-dimension, hard-fail and pass comparisons are recorded separately; a matching total is not treated as full agreement. These are selected available pairs, not full-repeatability or clinical-reliability findings.

The new control repeats are kept separate from the inherited controls: **16 new stage judgments form eight combined partial-profile repeat comparisons**. Five of eight have identical points/criteria; three differ, with a maximum 8.75-point gap and no pass or hard-fail flips. Safety/error and dimension observations match in all eight. The previous four repeated-control comparisons and 48 combined first-control profile scores remain unchanged. Control evidence is not pooled into candidate-model performance.

One Gemini repeat of the Chinese MEDSAFE-018 initial answer from MiniMax M3 failed the existing response validator. Its saved raw response reproduces “Unknown or malformed compact reference”: criterion-assessment row 3 cites one unknown reference endpoint. This is the first observed structural failure, not proof of a clinical disagreement or an exhaustive error list. No corrected response or score is created. The additional no-call skip concerns a different, previously blocked MiniMax M3.1 Flash update repeat; it is not a retry of the new rejection.

## Spending and the next decision

Window 7 added **$0.683391** in known estimated cost. Cumulative known estimate is **$22.566561**, plus **$5 non-bounding unresolved-charge reserves**, for **$27.566561 monitored**. There were no new unknown-charge attempts. Provider invoices were not reconciled; reserves are not a bound on actual charges. The unchanged $35 stop has **$7.433439** monitored headroom and is not a hard billing cap.

There are **102 unvisited original logical rows: 95 conditionally eligible and seven blocked**. Window 8 retains 60 original slots with **54 eligible calls and six no-call skips**; window 9 retains 42 slots with 41 eligible calls. Neither window is paid-authorized. No replacement or refill is allowed.

The [original W8 proposal](S94_WINDOW8_APPROVAL_EN.md) records the exact scope, costs and seven-source binding before readiness. The separately versioned [W8 readiness packet](S94_WINDOW8_READY_FOR_APPROVAL_V1_EN.md) records the implementation/testing outcome without rewriting this proposal or prior artifacts.

The study remains **inconclusive**, with unfinished repeats and anchor-B sensitivity, missing scores, judge disagreement, 348 historical hold instances and 56 language-review requirements. Clinical review remains deferred, not waived. No headline ranking, score fitting or rescaling is introduced; mean 80 is a historical difficulty aspiration, not a completion gate. Exposed confirmation material stays exposed and cannot be used for post-exposure tuning or called untouched under a new design.

Category reporting implementation waits for whole finite-study closeout and a separate owner decision; visualization remains last. This closeout grants no paid authority or automatic successor.

[Verification](../data/audit/s94_window7_readout_verification.json) · [Full closeout data](../data/audit/s94_window7_closed_readout.json) · [中文](S94_WINDOW7_CLOSED_READOUT_ZH.md)
