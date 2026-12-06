# Broad continuation stopped early — verified result

The approved Google/MiniMax continuation **stopped on October 28, 2026 at 11:40:21 p.m. New York time** (October 29, 03:40:21 UTC). It started at 11:06:50 p.m. The first retry of the earlier 503 succeeded, but a later Gemini judge request returned HTTP 400, so the original S71 policy correctly stopped the run. It is no longer running and was not restarted.

## What was preserved

The [read-only combined audit](../data/audit/s72_broad_continuation_result.json) reconstructed the raw journal under its original frozen protocol and verified the terminal report.

| Measure | Verified result |
|---|---:|
| New physical requests | 103 |
| Newly accepted records | 102 |
| Earlier accepted records retained | 54 |
| Total accepted answer/judgment records | 156 |
| Cumulative physical requests | 158 |
| Complete first-pass conversations | 36 / 216 |
| Accepted controls | 0 / 108 |
| Complete repeat-score pairs | 0 / 72 |
| Unreached logical jobs | 959 |

There are 180 missing first-pass conversation scores, not 180 clinical failures. The partial prefix cannot establish broad model difficulty or ranking. All 348 review positions remain; clinical review, language review and calibration are incomplete.

## Why it stopped

The rejected job was the **Gemini 3.8 Flash judge** evaluating the English update from MiniMax M3.1 Flash for `HC-MT-TRIAGE-018`. This was not a failed MiniMax candidate call; that candidate answer was already accepted and remains saved.

The complete response was HTTP 400, an 86-byte error saying “Request contains an invalid argument.” It supplied no usage. The recorded end state is `unknown_delivery_or_cost`. There was no automatic retry. The offline investigation and prospective continuation are documented in [S73](S73_BROAD_CONTINUATION_READINESS_EN.md); they do not rewrite this historical stop.

Known cumulative usage is **$1.288808 estimated**, not an invoice. Two error attempts have unresolved charges: the earlier 503 and this 400. S71's recorded monitoring balance was **$2.288808**, comprising known usage plus its existing $1 reserve for the 503. S71 did not reserve the new 400 because its policy stopped on that error. Do not report either unknown charge as zero or treat a reserve as a verified upper bound.

## Execution identity and next action

Run `24722937-6820-49ef-824e-c9a67c6d526b` used protocol `11eed86f09cce45c8a97db464e0abee4cacfc712a4b9786027f31894ccb9fe1d`. The approval is consumed. The original 1,061-new-request allowance was a maximum, not permission to reuse this closed writer. Raw replies, reservations and accounting remain in the ignored local directory; keys and purchased records were not published.

At this closed-run checkpoint, the owner authorized offline diagnosis and preparation, not new paid calls. S73 preserved these 156 records and all 36 complete first-pass results while leaving the rejected judgment missing. The owner subsequently approved that continuation; [S74 records its launch with freshly verified identical prices](S74_APPROVED_BROAD_CONTINUATION_EN.md). No automatic small diagnostic or notification automation was created; the owner elected to check back here.

Inventory stays at **135 draft families / 270 language variants**, toward at least 500 families. No labels, scoring arithmetic, model settings or historical scores changed. The 60–70 / around 80 / around 90 aspirations remain diagnostic expectations, never fitted targets.
