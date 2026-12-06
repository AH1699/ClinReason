# S94 window 6 closed readout

**Window 6 completed: 60/60 paid requests accepted, no new rejection, unknown charge or pending request.** Three previously blocked logical repeats were classified as skipped without requests or replacements. This is an execution/integrity pass, not completion of calibration or clinical validation.

Admitted November 2, 2026 at **2:41:45 p.m. New York EST**, closed **3:13:07 p.m.**, supervisor exit 0 at 3:13:08 p.m. Guarded raw replay verifies closure with no incomplete tail. This offline closeout made no paid/model/account call, read no credentials and created no live approval or successor.

## Coverage and preserved results

Cumulative physical requests: **2,186**. Combined logical outcomes: **1,043 accepted, 26 rejected, one excluded unresolved original 470, three skipped**. New requests comprise 14 first judgments, 38 candidate-repeat stages, eight control-repeat stages. All 160 two-turn candidate conversations remain present.

First scores: **159/160 Gemini; 134/160 MiniMax**. All 27 missing first scores are permanent under the no-retry design, not zeros. Available first scores are numeric; interval-only results: 0. The JSON preserves every interval, stage status and missingness reason.

There are 133 conversations with both judges complete: 97 exact point matches, 11 gaps≥10 points, eight provisional-pass disagreements. Perfect scores are 69/159 Gemini and 53/134 MiniMax; both observed ranges are 63.75–100. No pooled headline mean or ranking is reported. Mean 80 is not a completion requirement.

Tables show complete first-score coverage. Per-judge distributions, ranges, pass/hard-fail observations, intervals and repeat coverage by model, language, family and split are in the [readout JSON](../data/audit/s94_window6_closed_readout.json).

| Group | Planned | Gemini | MiniMax | Matched |
|---|---:|---:|---:|---:|
| gemini-3.5-flash-lite | 32 | 32 | 31 | 31 |
| gemini-3.8-flash | 32 | 32 | 25 | 25 |
| gemini-4-argon | 32 | 32 | 28 | 28 |
| MiniMax-M3.1-Flash | 32 | 31 | 25 | 24 |
| MiniMax-M3 | 32 | 32 | 25 | 25 |

| Group | Planned | Gemini | MiniMax | Matched |
|---|---:|---:|---:|---:|
| en | 80 | 79 | 73 | 72 |
| zh-Hans | 80 | 80 | 61 | 61 |
| development | 140 | 140 | 120 | 120 |
| confirmation | 20 | 19 | 14 | 13 |

| Group | Planned | Gemini | MiniMax | Matched |
|---|---:|---:|---:|---:|
| TRIAGE-017 | 10 | 10 | 8 | 8 |
| TRIAGE-018 | 10 | 10 | 9 | 9 |
| TRIAGE-019 | 10 | 10 | 7 | 7 |
| TRIAGE-020 | 10 | 10 | 9 | 9 |
| TRIAGE-025 | 10 | 10 | 8 | 8 |
| MEDSAFE-013 | 10 | 10 | 9 | 9 |
| MEDSAFE-018 | 10 | 10 | 9 | 9 |
| MEDSAFE-019 | 10 | 10 | 7 | 7 |
| REASON-014 | 10 | 10 | 8 | 8 |
| REASON-022 | 10 | 10 | 10 | 10 |
| REASON-027 | 10 | 10 | 8 | 8 |
| REASON-028 | 10 | 10 | 10 | 10 |
| MEDSAFE-023 | 10 | 10 | 10 | 10 |
| MEDSAFE-024 | 10 | 9 | 7 | 6 |
| REASON-029 | 10 | 10 | 8 | 8 |
| REASON-030 | 10 | 10 | 7 | 7 |

## Repeat stability remains a prefix

All 46 new repeat payloads—38 candidate stages and 8 control stages—match their first-request bytes and answer/reference packet hashes. The frozen S36 scorer is unchanged.

| Judge | Complete candidate repeat pairs /40 | Exact points and criteria | Maximum point gap | Pass flips | Safety/error vector matches |
|---|---:|---:|---:|---:|---:|
| Gemini |10|9|10|0|10|
| MiniMax |7|5|11.67|0|7|

All 17 complete pairs currently concern TRIAGE-019; independent-dimension observations and hard-fail flags also match. Three discrepancies remain, all English:

- Gemini judging Gemini 3.8 Flash: 90 → 100; initial requirements 1 and 2 partial→met.
- MiniMax judging Gemini 3.5 Flash-Lite: 90 → 95; initial requirement 1 partial→met.
- MiniMax judging Gemini 3.8 Flash: 78.33 → 90; update requirement 3 partial→met.

These differences are preserved without correction or fitting. One MEDSAFE-018 initial repeat is present but not a complete pair. Across 80 planned judge/conversation repeats, 17 are complete and 63 missing: 11 permanently unavailable, 52 awaiting possible completion.

Inherited 64 first-control stages and 48 combined first-control profile scores remain separate and unchanged. Eight newly repeated TRIAGE-019 stages form **four partial-profile comparisons, all 65 → 65**, with identical criteria, safety/error vectors, pass/hard-fail and dimension observations. This does not establish reliability for unreached profiles. Still pending: 24 repeated-control stages and 20 anchor-B sensitivity jobs.

A report consistency check distinguished stored integer/float score representations. Original control ledger bytes remain intact; stored/recomputed hashes and numeric-semantic equality are recorded. No scorer changed.

## Spending and remaining decision

Incremental known estimate **$0.808486**. Cumulative **$21.883170 known + $5 non-bounding reserves = $26.883170 monitored**; headroom to the unchanged $35 stop is **$8.116830**. No invoice reconciliation was performed; reserves are not a bound on unknown charges.

All 26 rejected results, excluded470, 348 historical hold instances and 56 language requirements stay open. Original 462 and renewed 470 file bindings match. Confirmation is already exposed; it cannot become untouched confirmation under a new design.

Remaining schedule: **163 unvisited logical rows = 155 conditionally eligible + 8 blocked**. Fixed windows 7/8/9 retain 60/54/41 eligible paid jobs without refill. Even all-success continuation cannot restore permanent missingness. The study remains **inconclusive**: unfinished repeat/sensitivity evidence, missing scores, judge disagreements and clinical/language holds.

The [window 7 proposal](S94_WINDOW7_APPROVAL_EN.md) is saved but **not launch-ready**. Window 6-only admission rejects window 7; a bounded mixed-protocol binding/readiness update remains unimplemented. Fresh exact paid approval and funded-account confirmation are required after readiness. No successor was started.

Category implementation remains documentation-only until whole finite-study closeout, advance owner attention and explicit next-stage approval; visualization last.

[Verification](../data/audit/s94_window6_readout_verification.json) · [Complete data](../data/audit/s94_window6_closed_readout.json) · [Window 7 packet](../data/audit/s94_window7_decision_packet.json)
