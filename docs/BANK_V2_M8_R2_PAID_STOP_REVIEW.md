# Batch 3 revision 2 paid-run stop — Claude review, 5 December 2026

Reviewed:
- `work/broader-bank-v2/m8-batch3-continuation-r2/paid-run-stop-1/` (`HANDOFF.md`, `STOP_SUMMARY.json`);
- `OWNER_GO.json` `6588c86d…0768`;
- a byte copy of the closed run (`book.sqlite` `4330ec89…1ac6`).

All checks were read-only. With network calls blocked:
- `verify_saved` on my copy equals `VERIFICATION.json`: 157 events, replay equal, hold conserved, 415 immutable objects and 76 captures;
- a fresh `report()` equals `READOUT.json`.

**Verdict: the stop is correct and the closed run is sound.**

## What happened

- **The run.** Launched once at 22:38 EST under the go. Preflight, admission, and the unit-1 and unit-2 boundaries passed, with all 2,816 pins verified. OpenRouter showed no credit warnings.
- **The trigger.**
  - At 22:49 the Gemini 3.6 Flash ZH candidate call for `B3-B3V2-KNOWLEDGE-3-02-m0-zh-Hans` returned a complete HTTP 400.
  - The body was `{"error":{"code":"safety","message":"This request was blocked by Gemini's filters. They can occasionally trigger by mistake on … biology-related queries…"}}`. It had no usage and no content.
- **Why it stopped.** The sealed content-block exception recognises only `error.code == "content_blocked"`. This reply didn't match, so it was classified `unknown`, and the sealed `UNKNOWN_delivery_or_accounting` stop fired.
  - In-flight calls drained, then the runner closed the book itself.
  - **I do not reclassify the attempt.** Its full $0.153770 reserve stays protected.
- **The block was content- and language-specific, or intermittent.**
  - The same model answered the EN version of this family, and the Google judge reviewed that EN answer.
  - Nothing in the record shows a broader Gemini outage.

## Independent checks

- **76 attempts:** 36 accepted answers, 39 accepted reviews (23 Google, 16 MiniMax) and 1 UNKNOWN.
  - At most one attempt per slot. No resend, E8 or recovery.
  - No Ling answer was sent, as designed for the main phase.
- **Combined Batch 3 position:**
  - 108 of 504 answers and 179 of 1,008 reviews accepted.
  - Unit 1 is complete. Unit 2 has 36 answers and 35 reviews. Units 3–6 were not entered.
- **Accounting:**

  | Item | USD |
  |---|---:|
  | Known r2 cost | 2.370150 |
  | Known cost, both parts | 9.646774 |
  | r2 hold, including known cost | 619.457008 |
  | Aggregate protected | 891.271369 |

  - This is under the $1,050 cap.

## Position

The sealed rule worked. One provider safety-filter false positive, on a reply with no delivery ambiguity, stopped a run that was otherwise healthy.

Under the current rules, any further Gemini safety block also stops the run. That includes the Google judge reviewing answers to the same family in ZH. No prompt may be rephrased for one model.

## Recommended decision: revision 3

1. **Narrow classifier extension, prospective only.** Treat exactly this Google reply shape as the existing `provider_content_block` outcome:
   - provider `google`;
   - a complete HTTP 400;
   - a strict JSON body whose `error.code` is `"safety"`;
   - no usage, answer, content or candidate fields.

   The outcome is terminal and never resent, keeps the full reserve, and the slot's answer or review is missing, labelled "blocked by provider safety filter". It applies to Google candidates and Google reviews. Every other unrecognised reply still stops the run.
   - Implement it in revision 3's own module. Do not modify the shared `content_blocks` module that closed packages pin.
2. **A guard.** Content blocks on a route spanning **3 or more distinct families** pause the run for an owner decision. Blocks clustered in one family are expected; blocks spread across families suggest a wider filter problem.
3. **The historical attempt.**
   - It stays `unknown` in the revision-2 book.
   - In revision 3 its slot and its two reviews are permanently missing and never resent.
   - Reports label it "blocked by provider safety filter", citing the saved capture. This is a reporting label, not a reclassification.
4. **Carry forward everything else unchanged:**
   - all accepted results from M8 and revision 2, plus the full attempt history;
   - the main-then-Ling order;
   - per-route counters and cooldowns, and the Ling limit;
   - the unit-3 checkpoint;
   - the lane coverage guard;
   - prompts, requests, routes and settings;
   - classification otherwise, and scoring;
   - the advisory OpenRouter credit check;
   - the cap.

   Undispatched-at-close losses return to pending, as revision 2 did for M8.
5. **Process.** All free, with no paid step before my seal check:
   - release revision 2's never-sent hold;
   - port all 91 revision-2 tests and add tests for the extension, including near-miss shapes that must still stop;
   - gate;
   - one free re-quote;
   - seal.

This review authorizes no release, re-quote, seal, go or launch.
