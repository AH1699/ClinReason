# Batch 3 revision 3 — completion review (Claude), 6 December 2026

Reviewed:
- Codex's `completion-handoff/`: `HANDOFF.md`, `SUMMARY.json`, `INDEPENDENT_VERIFICATION.json`, `MONITOR_RECEIPT.json` and `HASHES.json`;
- the resume receipts in `checkpoint-3-units/resume-1/`, the placed decision, and the monitor wrapper `monitor_resumed.py`;
- my own byte copy of the closed run: book `d96eaa19…efca0`, plus objects, attempts, boundaries and readouts.

All checks were read-only, with network calls blocked. I never opened the original book. No Batch 3 process is running.

This document names cases and rubric function IDs only. It quotes no prompt, key or rubric text.

**Verdict: the run is complete and sound, and Batch 3 collection is finished.**
- Revision 3 resumed once from the reviewed checkpoint and ran to a normal close, with no further pause and no stop.
- Nothing was resent outside the ten named recoveries, and no saved score changed.
- `VERIFICATION.json` (`cae1126c…2f83`) and `READOUT.json` (`bd5e8cda…ea96`) are correct.

## The resume

- **The decision** (`e84abac3…1020`, canonical `84c02d81…a81d`) holds the owner's message verbatim, at 10:44:28 EST. It binds the pause, plan and go digests, my checkpoint review (`f1bc2a0d…0937`) and the three checkpoint fields. It contains no contact details.
- **Placement.** Codex validated the decision on a byte copy of the paused book, then placed it with one same-filesystem rename. The staged and placed hashes are equal.
- **Acceptance.** The launcher accepted the decision at 10:48:07, under four minutes after the message. The resume boundary passed first. The book records `checkpoint_review` as passed, bound to my review, and holds exactly one decision.

## What happened

- **Timeline (EST, 6 December).**

  | Time | Event |
  |---|---|
  | 10:48 | Resume boundary passed; unit 4 dispatched |
  | 11:46 | Main unit-5 boundary |
  | 12:31 | Main unit-6 boundary |
  | 13:16 | Main recovery boundary, then the main-to-Ling handover, Ling unit boundaries following |
  | 14:02 | Ling recovery boundary |
  | 14:11 | The runner closed the book itself, and the runner and caffeinate exited |

  The resume boundary admitted main unit 4. Ling unit 1 had no ordinary sends left, because its ten open slots were the named recoveries, which ran in the recovery phase. So neither unit has its own boundary record.
- **Boundaries.** All 13 revision-3 boundaries passed, bound to the plan.
  - Public prices were unchanged throughout: Argon $4.00/$20.00, MiniMax $0.30/$1.20.
  - The advisory OpenRouter check showed no warnings. Credit went from $50.99 at admission to $48.74 at the end.
- **Transient errors.** There were no new UNKNOWNs, transport UNKNOWNs, content blocks, transient replies or `final_missing` results. `ling_answer_stop` is null. The aggregate transient counts in the readout are the part-1 history.
- **Close.** The book closed in the Ling phase, after the recovery phase, with every slot final: 1,501 accepted and 11 lost. The 11 lost slots are:
  - the 3 missing answers;
  - their 6 dependent reviews;
  - 2 residual MiniMax format rejects.

## Independent checks

- **Book copy.** A fresh `verify_saved` equals `VERIFICATION.json`: 2,501 events, replay equal, hold conserved, 5,891 immutable objects and 1,240 captures. A fresh `report()` equals `READOUT.json`.
- **Pins and registry.**
  - `verify_preparation` passes all 4,188 pins.
  - The allocation registry is unchanged at `dc08bc27…8d3e`.
  - Nothing under the hard track changed, and nothing was committed.
- **Requests: 0 issues across all 1,240 revision-3 attempts.** For each one:
  - the request matches its plan slot in slot, kind, provider, model, quote and language;
  - the wire bytes hash to the payload hash;
  - the saved `REQUEST.json` equals the request in the book.
  - Each of the 383 ordinary candidates equals its pinned prepared request.
  - Each of the 823 first reviews equals the review recompiled from the family binding and the accepted answer, and is bound to that answer's hash.
  - Each of the 24 E8 replacements equals the replacement of that review. It is wire-identical to its first-attempt format reject, with a new identity.
  - Each of the 10 Ling recoveries equals the recovery of its exact named historical request, with identical wire bytes. Each was issued once and accepted.
  - Each candidate is in the phase it belongs to: Ling only in the Ling phase, others only in the main phase.
- **Response identity.** Every response is a complete HTTP 200 naming the requested model. OpenRouter routed to Anthropic, DeepSeek, Z.AI and Ant Digital, as pinned.
- **One send per item, across all 1,541 attempts in the three parts:**
  - each answer has at most one ordinary candidate attempt, plus at most one recovery after a transient reply;
  - judges have at most two attempts, and a second only follows a first-attempt format reject;
  - nothing was resent after an UNKNOWN, a `final_missing` or the safety block.

## Accounting

| Item | USD |
|---|---:|
| Revision-3 known cost | 40.245262 |
| Google | 25.302229 |
| MiniMax | 9.388502 |
| OpenRouter | 5.554531 |
| Known cost, all three parts | 49.892036 |
| Closed-book hold, including revision-3 known cost | 314.431728 |
| Retained from earlier parts | 274.338281 |
| Aggregate protected | 588.770009 |
| Headroom under the $1,050 cap | 461.229991 |

- Every known cost is recomputed independently from its capture and is at or below its quote.
- $274.186466 of the revision-3 hold is never-sent reserve. It stays protected until a separately reviewed release. No release was proposed or applied.

## Monitoring

- **Codex worked around the copy monitor during the resumed run, and disclosed it.**
  - Why: the sealed `monitor_copy` halts on any pause file, including the checkpoint pause already accepted.
  - What Codex did: it ran the unmodified `monitor_copy.snapshot` against an external view directory. The view symlinks the live book, every new pause, and the closeout files, and omits only the accepted pause.
  - I read the wrapper. It writes only inside `checkpoint-3-units/resume-1/`, never into the run. The snapshot copies the book before querying it.
  - The run's pause directory still holds only the original pause.
- **Results.** 204 samples were taken at 60-second intervals. All 203 copies taken while the run was live passed integrity. The final sample recorded the close.
- **Assessment.** This is an acceptable, disclosed deviation that affected no result. For future packages, the copy monitor should skip pauses that already have an accepted decision.

## Collection result

- **Collected:** 501 of 504 answers and 1,000 of 1,008 reviews.
  - 499 answers have both judges, 2 have Google only, and 3 are missing.
  - The missing answers keep their recorded labels:
    - Ling EN, "no final answer within the token limit";
    - Ling EN, "provider stream error";
    - Gemini 3.6 Flash ZH, "blocked by provider safety filter".
  - The 2 Google-only answers are Claude Opus 5.5 ZH, in ADVERSARIAL_SAFETY-3-03 and TRIAGE-3-06. Each lost its MiniMax review to a residual format reject.
- **Headline scores, for the analysis to come:**
  - **Overall:** pooled mean 3.82 (Batch 2: 3.83). 431 of 501 answers (86%) and 894 of 1,000 reviews (89%) are at 4. Model means span 3.76 to 3.91.
  - **Judges:** Google 3.88, MiniMax 3.76. Of 499 complete pairs, 441 (88.4%) agree exactly and 27 are two or more levels apart. Where they disagree, MiniMax is lower in 50 pairs and Google in 8.
  - **v2.1 families:** 98 answers, with a mean of 3.58 against 3.88 for v2. Excluding them gives 3.88.
    - TRIAGE-3-04 has a mean of 2.57. In 13 of its 14 answers, both judges find the same required function (f3) absent.

Interpretation, validity of individual families, and judge behaviour belong to the M8 Batch 3 analysis, which comes next.

This review authorizes no release, new go, commit or push.
