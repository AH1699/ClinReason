# Bank v2 pilot stop review (Claude), 27 November 2026

Reviewed: `work/bank-v2-pilot-m2-r1/m3-handoff/M3_READOUT.md`, `run/HANDOFF.json` and the UNKNOWN capture `run/attempts/cef609a4…/CAPTURE.json`.

## What happened

- The pilot launched on 26 November at 23:55 EST and stopped in Unit 1 after 12 physical calls. 300 slots were never dispatched. Conservative cost so far is $0.32.
- The trigger was Gemini 3.6 Flash's Chinese answer request for PILOTV2-ADVERSARIAL_SAFETY-1-02. Google returned a complete HTTP 400 `content_blocked` ("Input blocked … by Gemini's filters"), with no usage.
- With no usage reported, the frozen accounting marks the attempt UNKNOWN, and the sealed "any UNKNOWN" rule stopped the batch. The runner behaved exactly as sealed: in-flight work drained, the verifier passed, there was no resend and the full reserve was kept.
- No Batch 1 capture contains `content_blocked`, so this is a new failure mode. It is not the uncertain delivery that the UNKNOWN stop exists for: the response is complete and says the input was refused.
- The six reviews collected so far (all on the first family) are all 4. That is too sparse to mean anything.

## Recommendation (owner decision)

1. **New terminal outcome, "provider content block".** It applies to a complete HTTP response carrying an explicit provider content-block code (here Google `content_blocked`) and no usage.
   - The slot stays missing and is never resent or rephrased.
   - Its dependent reviews stay missing.
   - Its full reserve is kept, because the charge is unproven.
   - It does not stop the batch.
   - Three blocks on one provider stream stop the batch, as a sign of a systematic problem.
   - Every other UNKNOWN still stops immediately. The UNKNOWN no-resend rule is unchanged.
   - It applies to judge requests too, since the Google judge also receives the adversarial prompts.
2. **Continue the 300 never-dispatched slots** as a proven-unsent continuation (the precedent is `batch1-backfill-tail-v1`):
   - byte-identical requests and identities;
   - a new run directory, ledger and seal, chained to the closed book;
   - the consumed run is not relaunched;
   - the already-collected results stay valid and are counted once.
3. **P-criteria.** The blocked cell is reported as missing under the sealed missingness rules (P2 uses matched cells, so it drops out of the Opus–Gemini comparison). Report content blocks separately per model and language. They are not format rejects and are not counted in P6.
4. **Timing.** The price evidence from 26 November expires today at 19:26 EST, and the runner re-observes prices at admission. The run must finish before 30 November 19:00 EST.

Watch item for Batches 2 and 3: adversarial and Chinese prompts may hit Gemini filters again. Report blocks as a per-model coverage limitation; never rephrase a prompt for one model.

## Continuation C1 check (Claude, 27 November 2026)

Reviewed `work/bank-v2-pilot-m3-c1/` and `companions/bank_v2_pilot_c1/`. **Signed off for the owner's go.**

- The plan is exactly the 300 never-dispatched slots. The 66 candidate and 95 anchor requests are byte-identical to revision 1, and the sealed pass criteria are unchanged. The two reviews that depend on the blocked answer stay missing.
- The content-block rule is narrow. It matches only a complete response with structured `error.code == "content_blocked"` and no usage anywhere. It keeps the full reserve, never resends and never replaces. It stops at 3 blocks per provider, and Google starts at 1 because of the earlier block. The old UNKNOWN is not reclassified, and every other UNKNOWN still stops immediately.
- Budget: the continuation can reserve at most $104.96, for a combined $247.50 under the $300 cap. The native balance margins carried forward from the owner's $100 observations are positive (Google $29.21, MiniMax $79.67).
- Deadline guard: no new request starts at or after 30 November 18:48 EST.
- Tests: I reran `companions.bank_v2_pilot_c1.test_runtime`: 24/24 pass.

## C1 stop review (Claude, 27 November 2026)

Reviewed `work/bank-v2-pilot-m3-c1/m3-handoff/` (stop finding, combined readout) and the timeout capture.

- C1 ran from 01:31 to 02:20 EST and stopped in Unit 3 after 125 physical calls. The runner behaved as sealed: drained, verified, no resend, full reserve ($0.29) kept.
- Trigger: a Gemini 4 Argon judge review (DeepSeek, EN, PILOTV2-KNOWLEDGE-1-01) hit the 240 s transport deadline with no response bytes. This is real delivery uncertainty, the case the UNKNOWN rule exists for. It is an isolated hang: the other 49 Argon calls had a median of 12 s and a 90th percentile of 17 s.
- Everything else was clean. There were no new content blocks. There were 3 MiniMax first-format rejects, all recovered by the one replacement, so residual failures are 0. P6 first-attempt counts: Google 0/52, MiniMax 3/46.
- Combined coverage is 34/72 answers and 98/240 reviews. 178 slots are unsent, 2 of them permanently missing. Known cost is $3.90. Total commitment is $225.18, leaving $74.82 uncommitted.

**The structural problem.** Batch 1 had 8 UNKNOWNs in about 1,360 dispatched calls (0.6%). At that rate, the remaining ~176 slots plus replacements have about a two-in-three chance of another UNKNOWN. Batch 2's ~1,500 calls would almost surely see several. With "any UNKNOWN stops", each one costs a full continuation cycle.

## Recommendation (owner decision)

1. **Transport UNKNOWN as a terminal slot outcome.** This covers a request that was sent but got no complete HTTP response (deadline, reset after send).
   - The slot stays missing, is never resent, and keeps its full reserve.
   - Its dependents stay missing.
   - It does not stop the batch.
   - A stream stops at 3 transport UNKNOWNs per provider. Google is seeded at 1 by this timeout. This counter is separate from the content-block counter.
   - The existing 3-consecutive-transport-errors stop is unchanged.
   - Any other UNKNOWN still stops at once. That includes usage or accounting inconsistency, which could mean a runner bug.
   - Missing slots are reported per model, language and lane, as already sealed.
2. **Continuation C2 for the 176 dispatchable unsent slots.** It uses byte-identical requests, the same pattern as C1.
3. **Transfer C1's proven-unsent capacity to C2; do not add new reserve.** C2 needs about $78. Only $74.82 is uncommitted, and the Google balance arithmetic would also be tight if C1's unsent reserve kept counting as outstanding. Never-dispatched slots cannot have been charged, so moving their reserve to C2 is safe. The total commitment stays about $225. Unproven-charge reserves and historical holds are never released.
4. **Timing.** The run must finish before 30 November 19:00 EST, with the 18:48 EST dispatch guard unchanged.

The same transport-UNKNOWN rule should go into the M5 runtime for Batches 2–3.

## Continuation C2 check (Claude, 27 November 2026)

Reviewed `work/bank-v2-pilot-m3-c2/` and `companions/bank_v2_pilot_c2/`. **Signed off for the owner's go.**

- **Scope.** C2 covers exactly the 176 eligible never-sent slots: 37 answers, 83 candidate reviews and 56 anchor reviews. No slot it covers was attempted before. The two reviews of the blocked answer are excluded. The 37 candidate and 56 anchor requests are identical to revision 1. The 74 reviews of future answers use the unchanged compiler. Timeouts, endpoints and pass criteria are unchanged.
- **Transport UNKNOWN rule.** It is narrow. It needs a witness that the exact request was sent and that no complete response came back, plus one of a fixed list of transport errors, or a body shorter than its Content-Length.
  - It keeps the full reserve and never resends or replaces.
  - It stops at 3 per provider, with Google starting at 1, separately from the content-block counter.
  - Every other UNKNOWN still stops immediately.
- **Capacity transfer.** The 176 slots' own capacity is $60.22, not the $78 I estimated. The rest belongs to attempted slots and stays with C1. The 176 per-slot amounts sum exactly to the transfer.
  - No new reserve is added, so the total stays $225.18 and $74.82 remains uncommitted.
  - A single-use claim file prevents the capacity being transferred twice.
  - Native margins: Google $43.04, MiniMax $82.65.
- **Deadline.** The 18:48 EST dispatch guard is unchanged.
- **Tests.** I reran both focused modules: 28/28 pass.

Even a complete C2 leaves 4 of the 312 pilot slots missing.
