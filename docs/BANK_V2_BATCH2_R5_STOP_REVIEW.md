# Batch 2 revision-5 hard stop — review (Claude), 30 November 2026

Reviewed:
- Codex's `stop-handoff-1/`: the handoff, summary, terminal events, current attempts, lane readout and combined readout;
- a byte copy of the closed revision-5 run: book `a63404ad…0624` plus objects, attempts and readouts.

All checks were read-only. I never opened the live book.

**Verdict: the stop is correct and the closed run is sound.**
- The sealed rules classified the response correctly and stopped the run as designed.
- The rate-limit amendment worked as built.
- Nothing was resent or regraded, and every saved result verifies.

## What happened

- **The run.** It ran from 01:04 to 04:16 EST. The free boundaries for unit 4 (01:04), unit 5 (02:27) and unit 6 (04:10) all passed.
- **Two rate limits, handled without a stop.** OpenRouter returned two complete 429s for Ling-3.1-Flash ("temporarily rate-limited upstream", Ant Digital shared pool):
  - ZH `ADVERSARIAL_SAFETY-2-05` at 02:30;
  - EN `COMMUNICATION-2-06` at 04:15.

  Both pass `rate_limits.evidence`. Each slot moved to pending recovery and kept its $0.035560 reserve.
  - After the first, the next OpenRouter claim came 301 seconds later, so the 300-second cooldown held.
  - OpenRouter ends at 3 of 10 rate limits (the named GLM 429 plus these two). Google and MiniMax are at 0.
- **The stop.** At 04:16:37 Google `gemini-4-argon` returned a **complete HTTP 503**: `UNAVAILABLE`, "The service is currently unavailable.", with no usage. The body is Google's one-element JSON array wrapping an error object.
  - This was the Google first review of GLM-5.3-Flash's EN `COMMUNICATION-2-06` answer (`B2-B2V2-COMMUNICATION-2-06-m4-en-google`, attempt `f7152385…a6a7`).
  - The sealed amendment covers complete 429s only and expressly leaves 5xx unchanged. A complete 503 is therefore a generic `unknown`, which is the immediate `UNKNOWN_delivery_or_accounting` stop.
  - It was not resent. The full reserve of $0.563780 is kept.
- **The drain.**
  - No slot was claimed after the 503. The last in-flight call finished at 04:16:58.
  - The runner closed the book itself and wrote `VERIFICATION.json` and `READOUT.json`. The runner and caffeinate exited.
  - The recovery phase never started. The three queued recoveries (the named GLM EN slot and the two Ling slots) were abandoned at close and none was issued.
  - Peak sampled memory was 297 MiB.

## Independent verification (byte copy)

- **Records.**
  - `verify_saved` on the copy equals `VERIFICATION.json`: 822 events, 1,929 immutable objects, 408 captures, replay equal, hold conserved.
  - A fresh `report()` equals `READOUT.json`.
  - Rerunning the three-part combiner equals `COMBINED_READOUT.json` (`f9ae74a8…a7c9`).
- **No resend.**
  - 408 attempts, all in the approved scope, with at most one first attempt and one E8 per slot.
  - Each of the 10 E8s follows a first-attempt MiniMax format reject: 9 were accepted and 1 is a residual reject, which stays missing.
  - There were no recovery attempts and no blocked-identity hits.
  - Completion orders run 919–1326 without a gap.
- **Accounting.**
  - Known cost is $12.791417: Google $7.552201, MiniMax $3.373310, OpenRouter $1.865906. Every cost is at or below its quote.
  - Across revisions 3–5 the known cost is $42.839838, well under the $160.118976 forecast stop.
  - The run holds $202.445128, so aggregate protection is $445.982566 under the unchanged $947.203378 cap.
- **Integrity.**
  - All 1,366 preparation pins verify.
  - The revision-4 closed book, the seal, the preparation and the go file are unchanged.
  - The handoff contains no personal contact details.

## Batch 2 position (three parts combined)

| Unit | Answers | Google reviews | MiniMax reviews |
|---|---:|---:|---:|
| 1 | 84/84 | 84/84 | 82/84 |
| 2 | 84/84 | 84/84 | 84/84 |
| 3 | 83/84 | 83/84 | 83/84 |
| 4 | 80/84 | 79/84 | 80/84 |
| 5 | 83/84 | 83/84 | 82/84 |
| 6 | 24/84 | 19/84 | 5/84 |
| **Total** | **438/504** | **432/504** | **416/504** |

No saved score changed.

## What a further continuation would contain

- **Sendable answers.**
  - 59 never-sent unit-6 answers.
  - The three rate-limited slots, one identical recovery each: GLM EN `REASONING-2-04` (unit 4), Ling ZH `ADVERSARIAL_SAFETY-2-05` (unit 5) and Ling EN `COMMUNICATION-2-06` (unit 6).
- **Sendable reviews.**
  - 141 never-sent unit-6 reviews. This includes the MiniMax review of the answer whose Google review hit the 503.
  - The 6 reviews waiting on those three recoveries.
- **Permanently missing under the current rules.**
  - The residual MiniMax reject `ADVERSARIAL_SAFETY-2-05-m2-en-minimax`.
  - The 503'd Google review, unless the owner amends the rule (option 2 below).
- **Size.** About 210 calls, roughly 1–1½ hours plus the recovery phase. At revision 5's rate of about $0.031 per call, that is about $7.

## The rule question for the owner

The revision-5 amendment fixed rate limits. A provider that is briefly unavailable can still stop the whole batch. One complete 5xx in about 1,330 calls across revisions 3–5 means another stop during a 210-call continuation is unlikely but possible.

1. **Same rules (revision 6).** Continue the remaining work under the revision-5 amendment unchanged. The 503'd Google review stays permanently missing, so that answer is MiniMax-only.
2. **Extend the amendment to complete 5xx (revision 6). Recommended.** A complete HTTP 500, 502, 503 or 504 would get the same handling as a qualifying 429 when it carries:
   - a strict JSON error body, either an object with a non-empty `error` or a one-element array holding exactly such an object;
   - no usage or token field at any depth, no content and no conflicting model;
   - and is not a content block.

   That handling is: UNPROVEN, full reserve kept, a 300-second provider cooldown, then one identical recovery in the end-of-run recovery phase.
   - The 503 above becomes a named historical exception with one recovery, like the GLM 429.
   - 429s and qualifying 5xx replies share one per-provider counter, recovery replies included. The 10th stops the run, and each provider gets at most 9 recoveries. OpenRouter starts at 3 and Google at 1.
   - **Unchanged:**
     - incomplete responses stay transport UNKNOWNs;
     - every other generic UNKNOWN still stops at once, including a non-JSON 5xx and an error inside an HTTP 200;
     - closeout UNKNOWNs, content blocks, residual rejects and final_missing are never resent;
     - prompts, routes, requests and scoring are unchanged.
3. **Stop Batch 2 collection here.** Report 438 of 504 answers, with unit 6 at 24 of 84.

The cost difference between the options is a few dollars. Extending the amendment adds little risk: a complete 5xx with an error body and no usage reports that the request was not served, and its reserve stays protected regardless.
