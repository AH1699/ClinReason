# Batch 3 paid run, stop 1 — Claude review, 4 December 2026

Reviewed:
- `work/broader-bank-v2/m8-batch3-freeze-v1/seal-attempt-1/paid-run-stop-1/` (handoff, summary, hashes, non-accepted attempts);
- `OWNER_GO.json` and the launch records;
- a byte copy of the closed run (book `2852a5b7…e0de`, plus objects and attempts).

All checks were read-only. I never opened the live book. With network calls blocked:
- `verify_saved` on my copy equals `VERIFICATION.json`: 454 events, 1,020 immutable objects, 225 captures, replay equal, hold conserved;
- a fresh `report()` equals `READOUT.json`.

The adapter, the M8 package, `docs/`, the live registry and the revision-6 book are byte-identical before and after.

**Verdict: the stop is correct and the closed run is sound.**
- The sealed rule stopped the run exactly as designed.
- Nothing was resent or regraded, and every saved result verifies.
- The cause is outside our account: Ling-3.1-Flash's only upstream endpoint was out of shared capacity.
- The OpenRouter credit warning played no part. No 402 was returned.

## What happened

- **Go and launch.**
  - `OWNER_GO.json` (`a52ecc6b…ce39`) carries the five true fields, the verbatim paid-go message, my seal check (`468eeea6…253c`) as evidence, and no contact details.
  - The launch came at 00:01, four minutes after the 23:57 go: one detached start, AC power, lid open, 38–39% free memory. The preflight and unit-1 boundary passed.
- **The run** lasted from 00:01:23 to 01:12:42 EST. It was entirely within unit 1.
  - Sends were sequential within each provider stream.
  - The six other models completed all 12 unit-1 answers each.
- **Ling's 12 unit-1 calls all failed:**
  - **9 × HTTP 429.** Each was from "Ant Digital", which is Ling's only OpenRouter endpoint. Each carried `provider_error_code: tpm_limit_exceeded` and `limit_source: upstream_provider_shared_pool`. That pool is shared by all OpenRouter users of the model. It is not a limit on our key.
  - **1 × HTTP 502.** This was Ant Digital again, with an empty error body (`TRIAGE-3-01` ZH).
  - **2 × `final_missing`.** These were complete HTTP 200 replies with no answer text:
    - `KNOWLEDGE-3-01` EN stopped at the sealed 16,384-token limit with every token spent on reasoning (`finish_reason: length`).
    - `TRIAGE-3-01` EN ended mid-stream after 4,817 reasoning tokens with `finish_reason: error`. OpenRouter billed $0 for it.
- **The stop.**
  - The 502 was the 10th complete qualifying transient reply on OpenRouter, so the sealed `ten_transient_replies:openrouter` stop fired.
  - Nothing was claimed after it. The runner closed the book itself, wrote `VERIFICATION.json` and `READOUT.json`, and exited.
  - The 10 queued recoveries were all Ling, each eligible 900 s after its error. All were abandoned at close, and none was issued.
- **Side effect on the other OpenRouter models.** Each Ling error started the 300-second OpenRouter cooldown, which also held Opus, DeepSeek and GLM. That accounts for about 50 of the run's 71 minutes.
- **Batch 2 comparison.** Batch 2 revision 5 hit the same Ant Digital pool only twice in about three hours. Today, 10 of 12 Ling calls failed over 70 minutes, including calls sent after five idle minutes.
  - OpenRouter's endpoint page showed 100% uptime at launch. Uptime does not reflect this shared-pool limit, so there is no free advance check.

## Independent checks

- **No resend.**
  - 225 attempts: 84 first candidate attempts, 140 first reviews and 1 E8. The E8 followed a MiniMax format reject and was accepted.
  - There were no recovery attempts.
  - Every claim respects its provider cooldown.
- **Classification.**
  - All 10 transient replies are complete JSON error bodies with no usage or answer.
  - The two `final_missing` replies are settled under the sealed rules. **I do not reclassify them.**
  - For reporting: `TRIAGE-3-01` EN failed on the provider's side, not the model's.
- **Accounting.**

  | Item | USD |
  |---|---:|
  | Known cost (sum of saved attempt costs) | 7.276624 |
  | Run hold (includes known cost) | 693.101537 |
  | Aggregate protected (264.182137 + 693.101537) | 957.283674 |
  | Uncommitted under the $1,050 cap | 92.716326 |

  - Each transient attempt keeps its full reserve.
- **Integrity.**
  - All 1,130 preparation pins are unchanged.
  - The seal, the preparation and the go file match `HASHES.json`.
  - The monitor used only copies, at 60-second intervals (72 samples).
  - No decision was placed.

## Position

| Scope | Answers | Google reviews | MiniMax reviews |
|---|---:|---:|---:|
| Unit 1, six models | 72/72 | 72/72 | 68/72 |
| Unit 1, Ling | 0/12 | — | — |
| Units 2–6 | 0/420 | 0/420 | 0/420 |
| **Batch 3** | **72/504** | **72/504** | **68/504** |

The four missing MiniMax reviews were never sent: two each for the Opus and GLM `TRIAGE-3-01` answers. They are not format failures.

**What remains:**
- 420 never-sent answers in units 2–6;
- the 10 Ling slots that were waiting for recovery;
- 868 never-sent reviews.

The two `final_missing` Ling slots stay permanently missing under the sealed rules.

## The decision for the owner

The 10-reply limit counts all of OpenRouter together, and the cooldown also applies to all of it. But the upstream pools differ by model. So one model's provider being out of capacity both slowed and stopped the other three OpenRouter models.

1. **Continue, with Ling last and per-model OpenRouter limits (revision 2). Recommended.**
   - **Main phase.** All remaining work for the six other models in units 1–6:
     - unit barrier and unit-3 checkpoint unchanged;
     - Ling sends nothing in this phase;
     - the four unsent unit-1 MiniMax reviews are included.
   - **Ling phase.** Starts only after the main phase, including its recovery phase, is final. It contains:
     - Ling's 60 never-sent answers;
     - the 10 abandoned slots, as named historical exceptions with one identical recovery each (the Batch 2 revision-6 precedent);
     - all their reviews.

     Because it runs hours later, the pool has time to recover.
   - **OpenRouter limits per model route.** The transient-reply counter and the 300-second cooldown are kept per model route for OpenRouter.
     - Google and MiniMax are unchanged.
     - Opus, DeepSeek and GLM start at 0.
     - Ling's 10 replies stay on its audit record. The Ling phase gets a fresh limit of 10, which needs owner approval.
   - **If Ling hits 10 again:**
     - no further Ling answer is sent;
     - reviews of Ling answers already accepted are still sent, because their providers are unaffected;
     - then the run closes.
   - **Unchanged:**
     - prompts, requests, routes and settings;
     - the classification, including `final_missing`, and scoring;
     - one recovery per transient slot;
     - the advisory OpenRouter credit check;
     - the $1,050 cap;
     - no resend of any settled attempt.
   - **Process.** As for the Batch 2 continuations:
     - a reviewed release of this run's hold;
     - a fresh free re-quote;
     - my seal check;
     - the owner's yes/no on Google and MiniMax minima at the go.
2. **Continue under the same rules later.** Not recommended. If the pool stays busy, Ling will stop the run again within a unit or two. Each Ling error also pauses the other three OpenRouter models for five minutes.
3. **Drop Ling from Batch 3.** Continue with six models and report Ling's Batch 3 cells as not collected because the provider was unavailable.
   - This is simplest, but it loses Ling's Batch 3 results.
   - It is the fallback if the option-1 Ling phase stops again.
4. **Your own Ant Digital key on OpenRouter ("BYOK").** Only worth it if you already have one. It moves Ling's billing outside OpenRouter and changes the price checks.

**For reporting, in any option:** Ling's missing Batch 3 answers are provider failures, not model failures, and the readout must label them that way. Missing answers are already excluded from scores, not scored as 0.

This review authorizes no release, re-quote, seal, go, launch or resend.
