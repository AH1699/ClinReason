# S79 Broad test continuation scope and budget

Updated October 30, 2026 New York time; public prices checked October 31 UTC. **Recommendation: prepare a separate continuation for up to 394 new requests, retaining the existing 1,116 cumulative request limit and $35 cumulative stopping threshold.** This is a planning proposal, not a runnable recovery or paid approval. No model calls were made and no historical results changed.

## The request gap is resolved without raising the ceiling

S78 correctly recorded 395 unreached logical jobs and 394 unused physical-request slots. Dependency analysis now shows why those numbers do not imply a mandatory ceiling increase:

| Reconciliation | Requests |
|---|---:|
| Unreached logical jobs | 395 |
| Two repeat judgments whose first judgments were rejected; skip without dispatch | −2 |
| One proposed resubmission of the completely received, credit-depleted 402 request | +1 |
| New calls if all are accepted | **394** |
| Already recorded physical requests | 722 |
| Cumulative total in that no-new-failure scenario | **1,116** |

There is **zero retry cushion** in this recommendation. Existing bounded 503 retries would consume the same 394-call allowance, potentially leaving later jobs unreached. A request cap is not a completion guarantee. Neither unused slots nor this proposal authorizes dispatch.

## Exactly what would run

| Work remaining | Calls |
|---|---:|
| Candidate answers, 24 per model | 96 |
| First judgments of candidate answers | 96 |
| Identical-packet repeated candidate judgments | 142 |
| First controls | 24 |
| Repeated controls | 36 |
| Total | **394** |

Keep Gemini 3.5 Flash Lite, Gemini 3.8 Flash, MiniMax M3.1 Flash and MiniMax M3 as candidates; Gemini 3.8 Flash remains the judge. No Grok, private Xi’an records, model substitutions, new cases, S77 adoption or changed scoring instructions are included.

The proposed first request is the unchanged initial-turn payload for **MEDSAFE-021 / Chinese / Gemini 3.8 Flash**. Its earlier response was a fully captured Google 402 stating depleted prepaid credits. Rebuilding the request from the frozen inputs matches the saved payload. This does not prove funding has been restored or that the unknown charge was zero.

After that one explicitly approved resubmission, continue the original remaining schedule. Keep every one of the **715 accepted jobs**: 336 candidate answers, 331 first judgments and 48 first controls. Do not regenerate successful answers or choose which results to repeat based on scores. Repeated judging must use the original saved request bytes, not newly reconstructed variants.

The [local ordered job list](../work/s79-plan/continuation_manifest.json) contains all 394 proposed IDs and bindings; it is ignored by Git. The [public planning readout](../data/audit/s79_broad_continuation_plan.json) records counts, hashes, costs and missing work. The generator can print the full proposed job metadata without contacting providers.

## Five earlier judge failures remain missing

| Family | Language | Candidate | Failed stage | Historical failure |
|---|---|---|---|---|
| TRIAGE-018 | English | MiniMax M3.1 Flash | Update | HTTP 400, quarantined |
| TRIAGE-020 | Chinese | MiniMax M3.1 Flash | Update | Response validation |
| REASON-015 | Chinese | Gemini 3.5 Flash Lite | Update | Response validation |
| REASON-020 | English | Gemini 3.5 Flash Lite | Update | Response validation |
| REASON-020 | Chinese | Gemini 3.5 Flash Lite | Update | Response validation |

These are technical missing results, not clinical zeros. The two REASON-020 update repeats have no accepted first judgment, so they are the two dependency skips above. Do not repair, selectively rejudge or replace these five failures in this continuation.

If every proposed call succeeds and no earlier stop intervenes, coverage would become **211/216 valid first conversation scores, 108/108 controls and 70/72 complete repeat-score pairs**. That would finish the executable remainder under the preserved failure rules, not create 216 valid scores, prove clinical validity or finish calibration automatically. All 348 inherited clinical/language holds remain.

A lower-scope alternative is to leave the 402 cell missing as well: **390 calls**, four spare request slots, and at best **210/216 first scores, 108/108 controls and 70/72 repeat pairs**. The recommendation is the 394-call option because it recovers that candidate cell without changing the ceiling; it still requires a new, explicit recovery decision.

## Cost estimate and stopping policy

Official prices still match the original accounting: [Google standard text pricing](https://ai.google.dev/gemini-api/docs/pricing) and [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview). Google 3.8's current promotional rates run through December 31, 2026. No cache or free-tier discount is assumed; reasoning tokens are included in output accounting. MiniMax M3's higher published priority rates remain the conservative monitoring fallback for an ambiguous default-tier echo, not a request to change service tier.

| Basis for 394 calls | Additional estimated usage cost |
|---|---:|
| Extrapolate accepted historical usage by model and task type | **$4.17** |
| Original central token assumptions, conservative M3 monitoring | **$5.30** |
| Original high-usage assumptions, conservative M3 monitoring | **$11.15** |

The historical extrapolation uses 84 accepted answers per candidate, 331 first candidate judgments and 48 first controls. Repeat costs are extrapolated from first-pass usage; there are no completed broad repeats to measure. New case content may be longer. These are scenarios, not a statistical confidence interval, invoice ceiling or allowance for retries.

Keep the **$35 cumulative stopping threshold**, not a new $35 budget. Existing known usage estimate is **$6.112859**, and existing unknown-charge reserves are **$2**, for the unchanged historical monitoring balance of **$8.112859**. Propose adding a **$1 planning reserve for the historical 402** in the new continuation only. The proposed starting monitoring balance becomes **$9.112859**, leaving **$25.887141** to the stopping threshold.

With that reserve, central and high-usage scenarios end near **$14.41** and **$20.27** cumulative monitoring. A conditional 16,000-input/32,768-output-token envelope would cost about **$47.63 more**, so the $35 stop could occur well before all calls complete. That envelope is not a hard upper bound. Historical unknown charges remain unresolved; reserves are not actual charges or verified bounds, and a final request can overrun the stopping threshold.

## Required before any paid execution

1. Implement a separately versioned continuation and rehearse it offline. The S74 writer stays closed; the new runner must consume fresh source-bound approval and refuse duplicate source claims.
2. Import the verified accepted banks and physical-attempt history unchanged. Carry forward lane-invalid counters, earlier 400/503 unknown-charge counters, spending, holds and identical-repeat payloads. Do not reset failure counters for a fresh run directory.
3. Allow only the named historical 402 resubmission after funding confirmation. A new 402, ambiguous delivery, unexpected identity or other unknown cost stops; it does not enter an automatic retry loop. Existing 400 quarantine, bounded 503 handling, single in-flight request and circuit breakers stay bounded by the cumulative limits.
4. Confirm Google funding has been restored. Public price pages do not establish the account balance. Refresh prices within 24 hours of dispatch and verify the final frozen scope.
5. Obtain fresh approval for up to 394 new requests, the unchanged cumulative limits, the proposed $1 unknown-charge reserve, retained missing judgments and possible last-request overrun. No authorization is recorded by this planning batch.

Next deliverable is that **offline-built and rehearsed continuation**, not another paid diagnostic. Case authoring can continue separately; expert review remains later but required. Inventory is unchanged at 135 draft families / 270 variants. Lower-tier 60–70, average around 80 and premium around 90 remain diagnostic difficulty expectations, never targets for score fitting.

## Reproduce

```sh
python3 -m scripts.broad_continuation_plan_s79 --summary
python3 -m scripts.broad_continuation_plan_s79
python3 -m unittest tests.test_broad_continuation_plan_s79 -v
```

The read-only planner replays the closed source, checks S78's binding and 366 frozen files, compares the credit-failed payload and verifies unchanged source trees. It has no run/approval mode, reads no credentials and writes no files. The local integration test requires the private run journals; a checkout without them explicitly skips that check.

Verification completed: **117 scoped tests passed, including 16 new planning tests**. The saved planning summary and local ordered manifest reproduce exactly. The live-source replay checks ran with provider transport, credential reads, sockets and writer construction blocked. All 366 frozen files match. This is not a full-repository, executable-runner or clinical-validation claim.
