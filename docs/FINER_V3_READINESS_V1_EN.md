# Finer scorer execution readiness

The corrected finer scorer now has a tested prospective execution path connected to the existing atomic project-budget guard. It is still **offline only**: production resolution stops before file, credential or provider access. No model calls, real reservations, score changes or clinical adoption occurred in this batch.

## What is ready

The public `run_authorized` facade and its temporary fixture enrollment use the same execution core. One exclusive project lock covers cooperating writers in the same enrolled store; arbitrary outside writers are not controlled. The existing admission writer checks current liabilities and reserves the entire proposed unit once; each request then receives a durable identity claim before mocked transport. Child allocations are not added to that outer reservation again. Completed, uncertain and frozen older-pilot identities and payloads stay excluded. The four preplanned repeats have distinct identities but byte-identical payloads; they are not retries. These at-most-once tests cover the shared temporary store, not a deployed cross-process production registry.

The frozen design remains 12 primary packets and four fixed blind repeats, including four unsupported controls. Every response passes the shared v3 stage, criterion, evidence, ordinal and safety validator. Unsupported controls must remain ungraded. An unresolved proposed boundary, malformed response, uncertain charge or failed integrity check stops the unit without retries, replacements, refill or automatic continuation.

Captured bodies are retained for accepted and rejected responses. Incomplete bodies retain available bytes and an explicit incomplete flag; oversized captures are bounded and marked truncated. Each capture has a byte count and digest. A complete response is preserved even when the next-call deadline has expired. A post-response source or timing failure stops further requests and remains visible in the saved record.

## Time and source checks

The existing liability inspection expires after 300 seconds. Before each request boundary, a new read-only inspection is made under the same execution lock. Its liabilities, holds, source marks and ledger inventory must match the admitted anchor. This refresh changes no reservation, request identity, public-evidence expiry or unit deadline.

The entire 240-second request timeout must fit both the fresh inspection and the earlier of the one-hour unit deadline and public-evidence expiry. The clock is checked again after evidence verification and immediately before transport; a 61-second verification delay must not silently consume the inspection margin. A returned response does not need another future timeout merely to be saved. Advancing-clock fixtures demonstrate both outcomes: all 16 requests fit at 180 seconds each; a slower between-request clock stops after 14, leaving two unobserved rather than scored as zero. A mock exchange exceeding its 240-second allowance preserves its response and stops. No guarantee that a real unit will finish all 16 requests is implied.

Bindings include the frozen proposal, exact payloads, refreshed public evidence, inherited scoring sources, the new controller and public CLI, and the atomic/liability/journal helpers. Checks run before dispatch and after a response. This is local drift detection, not adversary-proof code signing or a tested provider timeout guarantee.

## Public evidence and costs

Google’s indexed official [model documentation](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash?authuser=3) identifies `gemini-3.8-flash`, low thinking and structured outputs. The [API reference](https://ai.google.dev/api/interactions-api?authuser=5&hl=en) documents the frozen `v1beta/interactions` route. The settings remain low thinking, 8,192 output tokens, no tools, no streaming and `store=false`.

The observed [Standard price](https://ai.google.dev/gemini-api/docs/pricing?gclsrc=aw.ds) is $0.75 per million input tokens and $3.75 per million output tokens including thinking through December 31, 2026. No free credits, cache or batch discount is assumed. [Thinking documentation](https://ai.google.dev/gemini-api/docs/thinking?authuser=09&hl=en) describes the output setting as a combined thinking-plus-visible-output limit; the frozen 32,768-token cost scenario is deliberately larger, not a claim that thinking is excluded from 8,192.

Exact request scenarios still total **$6.003633**. The proposed **$7.10** envelope includes the existing cushions and remains entirely unreserved. Coherent usage is priced using input plus output and thought tokens once, then a 30% margin and $0.01 per-request cushion. Unknown or inconsistent usage retains the request allowance and stops. Estimates are not invoices; billing exports are not required. An unexpected measured overage is displayed rather than hidden by the envelope.

Current real estimated and reserved exposure is **$28.823258**, leaving **$21.176742** of the original $50. All **$23 historical holds**, including the original $5, remain. This batch added **$0** cost and **$0** reservation.

## What remains unresolved

This version implements the shared control flow, atomic claims, temporary storage, decoding and mock transport. Its facade accepts only the concrete fixture runtime and an inert credential sentinel. **There is no enabled real runtime, production storage binding, authorization/credential provider or real HTTP adapter for this v3 path.** Live use therefore requires a reviewed implementation of those seams, not a registry toggle. Existing older live pilots are closed and are not reused as this adapter.

The [structured-output guide](https://ai.google.dev/gemini-api/docs/structured-output?authuser=683989221) documents `anyOf`, nullability and cardinality features, but the exact frozen combination with its regex patterns has not been established as supported or tested by the provider. No schema was silently simplified. Live readiness remains false.

Public evidence was observed November 6 at 11:43:23 p.m. New York time, with a local review checkpoint expiring November 7 at the same time. Direct base-page opens failed because the reader could not handle the returned Markdown MIME type; official indexed content was available, with crawl ages of weeks to two months. The 24-hour checkpoint is not a promise of provider freshness or availability. Recheck sooner if contrary evidence appears.

Mocked acceptance is not semantic calibration. The finite rule still requires at least three of four repeated ordinal vectors to match, at most a one-level shift in the fourth, identical repeated safety/error decisions, supported evidence and separate semantic review of the anchors. No such real semantic review or new v3 observations were produced. Existing overall and topic scores remain unchanged; dimension eligibility and scorer adoption remain unselected.

## Verification and next step

The saved rehearsal retains all 16 fictional responses and reproduces their decoding. **159 scoped tests passed: 60 new and 99 retained regressions.** They distinguish engineering checks from measured or clinical evidence; the full repository suite was not run. Prior sealed artifacts and all 18 ledger hashes are preserved.

Run `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.finer_atomic_v3 verify` from the project directory to verify the saved receipt, captures, prior seals and ledger hashes without model calls. Production `run` is intentionally denied before I/O.

The next bounded decision is how to resolve exact provider schema compatibility and implement and review the missing real runtime, storage, authorization, credential and HTTP connections to this core. This handoff does not launch that work or authorize a schema patch. Partner access is not blocking the completed offline work. Once real observations exist, semantic review must remain a separate gate; no tuning to a desired score distribution is permitted.
