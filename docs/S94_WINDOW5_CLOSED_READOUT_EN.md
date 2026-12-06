# S94 window 5 — consolidated offline closeout

November 2, 2026. **The declared window is complete; scoring calibration remains incomplete and inconclusive.** This report uses saved responses and the unchanged frozen validator only. It creates no new judgments, repaired scores, clinical adjudication or paid authority.

## Closure, preserved results and money

Window 5 stopped at **12:10:02 a.m. New York EST** (05:10:02.737351 UTC), with `declared_window_complete`, after 2,430.351357583 seconds. Supervisor exit 0 followed at 05:10:04.323789 UTC. **60/60 requests settled: 56 accepted, four rejected, zero skipped or pending.** All 20 candidate stages were accepted; first judgments were 36 accepted /four rejected.

The inherited bank of 927 accepted /22 rejected /one excluded becomes **983 accepted /26 rejected /one excluded**. Original unresolved request 470 remains excluded, never resent. Physical requests increase **2,066 →2,126**. All 160 two-turn candidate conversations are now present: 140 development and 20 confirmation. A candidate answer is not a complete judge score.

Window known estimate **$0.790090**; cumulative known estimate **$21.074684 + $5 non-bounding unresolved-charge reserves = $26.074684 monitored**. No new unknown-charge attempts. Headroom to the unchanged $35 stopping threshold is **$8.925316**. Neither reserves nor the stopping threshold bound the bill; provider invoices remain unverified.

## First-score coverage and descriptive findings

Judges are Gemini 3.8 Flash and MiniMax M3. Every model has 32 planned conversations, irrespective of missing judgments. These are coverage counts, not rankings.

| Candidate | Planned conversations | Gemini usable / missing | MiniMax usable / missing | Both usable |
|---|---:|---:|---:|---:|
| gemini-3.5-flash-lite | 32 | 32 / 0 | 31 / 1 | 31 |
| gemini-3.8-flash | 32 | 31 / 1 | 24 / 8 | 24 |
| gemini-4-argon | 32 | 30 / 2 | 27 / 5 | 27 |
| MiniMax-M3.1-Flash | 32 | 29 / 3 | 24 / 8 | 23 |
| MiniMax-M3 | 32 | 30 / 2 | 23 / 9 | 23 |

English: **75/80 Gemini and 69/80 MiniMax** usable, 68 matched. Chinese: **77/80 and 60/80**, 60 matched. Overall: **152/160 and 129/160**, with **8/31 missing**, never zero-imputed.

Each family has ten planned conversations. Full score histograms, ranges, perfect-score counts and provisional-pass counts by model, language, family and split are in the [machine-readable readout](../data/audit/s94_window5_closed_readout.json); first-score records retain nulls and stage statuses.

| Family (HC-MT- omitted) | Gemini usable / missing | MiniMax usable / missing | Matched |
|---|---:|---:|---:|
| TRIAGE-017 | 10 / 0 | 8 / 2 | 8 |
| TRIAGE-018 | 10 / 0 | 9 / 1 | 9 |
| TRIAGE-019 | 10 / 0 | 7 / 3 | 7 |
| TRIAGE-020 | 10 / 0 | 9 / 1 | 9 |
| TRIAGE-025 | 10 / 0 | 8 / 2 | 8 |
| MEDSAFE-013 | 10 / 0 | 9 / 1 | 9 |
| MEDSAFE-018 | 10 / 0 | 9 / 1 | 9 |
| MEDSAFE-019 | 10 / 0 | 7 / 3 | 7 |
| REASON-014 | 10 / 0 | 8 / 2 | 8 |
| REASON-022 | 10 / 0 | 10 / 0 | 10 |
| REASON-027 | 10 / 0 | 8 / 2 | 8 |
| REASON-028 | 10 / 0 | 10 / 0 | 10 |
| MEDSAFE-023 | 10 / 0 | 10 / 0 | 10 |
| MEDSAFE-024 | 9 / 1 | 7 / 3 | 6 |
| REASON-029 | 10 / 0 | 8 / 2 | 8 |
| REASON-030 | 3 / 7 | 2 / 8 | 2 |

Across the available evidence, **128 conversations have both first scores**: 94 exact point matches, 11 gaps ≥10 points and eight provisional-pass differences. Perfect scores remain frequent: **64/152 Gemini and 51/129 MiniMax**. All observed scores are clinically unreviewed. Missingness differs across models/languages and judges include same-model/provider assessments; these descriptive results do not establish ranking, independence, clinical safety or successful calibration. No pooled headline mean is published. Mean ~80 is not a completion gate or a target to fit.

## Development and confirmation stay separate

Development coverage is **140/140 Gemini and 120/140 MiniMax**, 120 matched; 90 exact matches, ten gaps ≥10 and eight pass differences. REASON-029 now has 10/10 Gemini and 8/10 MiniMax scores. Its new Chinese Gemini 4 Argon pair is **82.5 versus 68.75: provisional pass versus fail**. Requirement 3 is met/partial at both stages; error and dimension-observation vectors agree. The earlier English Flash Lite 77.5/68.75 pass difference remains visible. No criterion or threshold was changed.

Confirmation coverage is **12/20 Gemini and 9/20 MiniMax**, only eight matched; four exact matches, one gap ≥10 and zero observed pass differences. MEDSAFE-024 remains 9/10 and 7/10. REASON-030 begins in this window: all ten candidate conversations are present, but only **3/10 Gemini and 2/10 MiniMax** full first scores are usable. Its two matched Flash Lite conversations are Chinese **100/100** and English **100/86.25**. The English difference is initial requirement 3 and update requirement 4, met/partial; neither side hard-fails. Two matched conversations cannot establish confirmation success.

All 20 new REASON-030 candidate-stage exposures are bound to reservation time, protocol, schedule, split, family, anchors, exact answer and payload hashes. Earlier exposure records are preserved separately and in the combined history. MEDSAFE-024 exposure began in window 2; REASON-030 began in window 5. Neither is untouched material for a redesigned experiment. No post-exposure tuning, relabeling or reuse as unexposed confirmation.

## Four strict rejections and exact downstream effects

All four are MiniMax judgments with HTTP 200 and known token estimates. HTTP success is not valid scoring. The unchanged validator reproduces these first failures from saved bytes:

| Event | Candidate / family / language / stage | Structural finding | Later dependency effect |
|---|---|---|---|
| 0008 | Gemini 4 Argon /REASON-029 /EN /update | Criterion row 1: one unknown reference endpoint | No scheduled dependent; this first conversation score stays incomplete |
| 0034 | Gemini 4 Argon /REASON-030 /ZH /initial | Criterion row 1: two unknown endpoints | Blocks its MiniMax initial repeat in window 8 |
| 0038 | MiniMax M3.1 Flash /REASON-030 /ZH /initial | Criterion row 1: two unknown endpoints; row 2: one | Blocks its MiniMax initial repeat in window 8 |
| 0060 | Gemini 3.8 Flash /REASON-030 /ZH /update | Criterion row 1 points to one whitespace-only character, failing required nonblank evidence | Blocks its MiniMax update repeat in window 9 |

The numeric scores remain **null**. Structural findings do not establish semantic disagreement or identify every possible defect. Nothing was repaired, rejudged or silently accepted. For the two rejected initial judgments, future first-update judgments remain in their original scope because their dependencies are candidate answers; they cannot restore a full first score without a valid initial.

All 22 earlier rejections remain unchanged. Three newly blocked repeats increase blocked rows **8 →11**. Remaining original rows: **226 =215 conditionally eligible +11 blocked**. Four inherited blocks predate the finite S94 window allocation; within original windows 6–9 the eligible slot counts are **60, 60, 54, 41**, with no refill or reordering. Even if every remaining eligible request succeeds, maximum full first scores are **159/160 Gemini and 134/160 MiniMax**; full repeat scores at most **39/40 and 30/40**. The design's all-valid requirements cannot be passed by removing failures.

## Controls, verification and next decision

No controls ran in window 5. The hash-verified window-4 control readout is carried forward with original provenance: **64/64 first-control stages**, 32 per judge, 48 combined authored-profile scores and nine recorded criterion/error disagreements. The Chinese REASON-029 partial control remains 82.5/91.25. Existing safety/revision flags remain review evidence, not added numerical deductions.

Candidate repeats **0/160 stages**, control repeats **0/32**, and anchor-B **0/20** remain unrun. First-control completion does not demonstrate repeatability.

Guarded raw replay verifies the five closed S94 journals, accounting, inherited sources and **462 frozen bindings**. Eight bounded reporting tests pass; the existing adapter/readiness is reused. No new framework, full rehearsal, provider/account call, credential access, live approval or successor launch.

- [Readout JSON](../data/audit/s94_window5_closed_readout.json)
- [Offline verification](../data/audit/s94_window5_readout_verification.json)
- [Original window-6 proposal](S94_WINDOW6_APPROVAL_EN.md) and [exact decision packet](../data/audit/s94_window6_decision_packet.json)
- Reproduce offline: `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_readout_s94_window5`.

Window-5 tree: `527d0f0d14bd112e6b19a5464770b6f8bc10ff95ee2f151ce9d9a8bd3a986c52`. All 348 historical hold instances and 56 unreviewed language requirements remain open. Frozen S36 arithmetic, 30/70 stage weighting, 70-point threshold, critical-error rules and unclear intervals are unchanged; S87 tolerances are not adopted. Professional clinical/bilingual review remains deferred, not waived.

**Stop at the owner's specific window-6 paid decision.** Its scope is the original 60 jobs, not a new experiment. Public-price evidence expires **today at 11:07:23 a.m. EST /16:07:23 UTC**; stale evidence requires refresh and any necessary new approval before dispatch. Windows 6–9 are unapproved. Category implementation requires whole finite-study completion or explicit closeout and a separate owner decision; visualization is last.
