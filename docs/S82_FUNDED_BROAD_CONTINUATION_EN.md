# S82 Funded broad continuation

The owner confirmed **“ok try again now I reloaded the credit”** after the [S81 closed credit failure](S81_APPROVED_BROAD_CONTINUATION_EN.md). This is fresh authorization to continue the same Google/MiniMax broad test within the original limits, not an additional diagnostic or budget.

## Current state

**Closed and verified:** the run finished at 04:25:53 UTC on October 31, 2026, at 1,116/1,116 cumulative requests. All 393 new calls were accepted. Final coverage is 211/216 first scores, 108/108 controls and 69/72 repeat pairs. Known estimate $10.269913 + $4 reserves = $14.269913 monitored, with four historical charges still unknown. The reminder is deleted; no requests remain authorized. See [S83 full readout](S83_BROAD_COMPLETE_READOUT_EN.md). The launch checkpoints below are historical snapshots.

**Live continuation started.** The first request was reserved at **October 30, 2026, 9:59:42 p.m. New York time** (October 31, 01:59:42 UTC). The first two Google candidate requests were accepted. At the saved checkpoint, two requests had settled successfully and the third was in flight; there was no terminal report. This confirms that the earlier credit failure no longer blocked those requests, not that the whole benchmark is complete.

Run ID: `cb21d290-84c3-4606-9ac1-01e5b12d4297`; private journal: `work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297/`. The new single-use approval is consumed. Neither the closed S74 journal nor the single-event S80/S81 journal is reopened. Do not start another writer or reuse an approval.

After the first two settlements: **2/393 new requests accepted**, **717 total accepted jobs**, **725 settled cumulative attempts**; request 726 was reserved/in flight. Known usage estimate was **$6.125173**, reserves **$4**, and monitoring **$10.125173**. Four historical charges remain unknown. These are a timestamped progress checkpoint, not a terminal verification or current provider invoice. Both new accepted results are initial candidate answers, so complete scoring coverage has not yet increased.

The next progress check confirmed **4/393 new requests accepted**, including MiniMax M3.1 Flash as well as Google. That checkpoint had **719 accepted jobs / 727 settled cumulative attempts**, $6.131757 known usage estimate + $4 reserves = **$10.131757 monitored**, with no terminal stop. The active run may already be further ahead; no final verification is claimed.

The requested read-only completion follow-up is enabled in this chat. It stays quiet during normal progress, sends one verified completion/stop notification, then disables itself. It grants no new spending authority and cannot resume the writer.

## What carries forward

- **715 accepted jobs**, all saved candidate answers, valid judgments and existing scores.
- **723 physical attempts**, including both historical credit failures and the earlier retry. Historical attempt and failure counters are not reset.
- Known usage estimate **$6.112859**, four unknown-charge attempts and **$4 conservative reserves**. The starting monitor is **$10.112859**, leaving **$24.887141** below the unchanged $35 cumulative stopping threshold.
- Five rejected judge jobs remain missing; two dependent repeats are skipped without calls. Missing scores are never counted as zero.
- The same four Google/MiniMax candidates, Gemini 3.8 Flash judge, case selection, prompts, output limits, labels and scoring arithmetic.

The additional $1 reserve covers the newest historical 402 prospectively. It does not rewrite the previous run's accounting, prove the charge, or guarantee a billing ceiling. The owner accepts possible last-request overrun. No private Xi’an records or purchased originals are sent.

## Exact remaining scope

At most **393 new physical requests**, including any eligible retry; cumulative requests cannot exceed **1,116**. The originally scheduled 394th remaining request no longer fits. Keep original order and do not choose omissions using observed scores.

With no new failure or retry, the remaining plan is 96 candidate requests, 96 first judgments, 141 repeated judgments, 24 first controls and 36 repeated controls. The final update repeat for `HC-MT-REASON-028 / en / gemini-3.5-flash-lite` stays unreached because of the cap. The best-case coverage is **211/216 first scores, 108/108 controls and 69/72 complete repeat pairs**, not full completion.

The one named credit-failed candidate is resubmitted using its identical saved payload. Its next physical attempt is **attempt 3**, not attempt 1. A complete 503 on that request exhausts the inherited three-attempt limit. Other bounded 503 rules and all existing counters remain. Any new 402, unknown delivery/cost, interruption, changed frozen source, expired approval/pricing, or spending stop prevents further dispatch. Never restart this writer automatically.

## Verification record

The S82 implementation has **44 passing scoped tests** across S80/S82, including preservation, request caps, spending/unknown-cost stops, approval admission and durable replay. This is not a new full-repository test count. The full **393-request durable offline rehearsal and independent replay passed**, with network/credentials blocked, all historical banks and scores preserved, and the original request order matched. The cap stopped dispatch at 1,116 cumulative requests with one job unreached. See the [rehearsal evidence](../data/audit/s82_broad_continuation_rehearsal.json); simulated scores are not measured model results.

Protocol: `0f1dde7bdb2f81c9553d1f9d001ea9e446277bb40bb7b86387495c9209194568`. All **395 frozen public files**, the complete closed source chain and the new single-use approval are checked before dispatch. Pricing was checked at October 31, 2026, 00:47:29 UTC; freshness/approval expiry is November 1, 00:47:29 UTC.

## After the run

Keep the active writer untouched. Once it closes, use `python3 -m scripts.broad_continue_s82 replay --directory work/s82-runs/cb21d290-84c3-4606-9ac1-01e5b12d4297` for read-only verification and reconcile all request counts, accepted results, missing jobs, known estimates and unknown-charge reserves. Review broad control behavior, score distributions and repeatability without changing historical labels or fitting target score bands.

The inventory remains **135 draft families / 270 variants** toward at least 500. All **348 clinical/language holds** remain; professional review is deferred, not waived. Calibration is incomplete. Lower-tier 60–70, average around 80 and premium around 90 remain diagnostic aspirations, never fitted scores. No S77 adoption, new case authoring or public ranking is part of this retry.
