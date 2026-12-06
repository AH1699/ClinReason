# S94 window 7 — offline-ready approval packet (v1)

Window 7's admission code and offline verification are complete. It is ready for a fresh paid decision, **not authorized to run**. No live consent was created, no credentials were read and no paid requests were sent. Current live allowance is **0**.

This version supersedes only the readiness status in the [original proposal](S94_WINDOW7_APPROVAL_EN.md). That proposal, the [window 6 closeout](S94_WINDOW6_CLOSED_READOUT_EN.md), historical code, frozen inputs and all saved journals remain unchanged.

## What your decision would authorize

| Item | Window 7 only |
|---|---|
| Paid requests | At most 60 new; 2,246 cumulative, starting at 2,186 |
| Work | 44 candidate-answer repeat judgments + 16 control repeat judgments; no candidate generation |
| Judges | 30 Gemini 3.8 Flash + 30 MiniMax M3 |
| Languages / split | 29 English + 31 Simplified Chinese; 54 development + 6 already-exposed confirmation jobs |
| Order | Original frozen 60-job order; 61 logical rows include one known dependency skip with no call or replacement |
| Disclosure | Frozen public prompts, saved candidate answers, reference labels and judge instructions to Google and MiniMax; no private Xi’an or purchased raw records |

The [ready decision packet](../data/audit/s94_window7_ready_decision_packet_v1.json) lists every job, predecessor journal and binding. Windows 8–9 are neither admitted by this adapter nor approved. No retries, fallback, resume, replacements, refill or automatic next window.

## Cost and time

Actual starting monitoring stays **$26.883170**: $21.883170 known estimated spending plus $5 in non-bounding unresolved-charge reserves. Headroom to the unchanged $35 stopping threshold is $8.116830.

| Scenario | Additional estimate | Cumulative monitored scenario |
|---|---:|---:|
| Central | $0.551700 | $27.434870 |
| Expanded reasoning | $1.014750 | $27.897920 |
| Long-output stress | $1.885500 | $28.768670 |

These are scenarios, not cost bounds or billing promises. The 20k-input stress sensitivity does not change the retained 16k reported-input guard. Unknown charges can exceed the reserve.

Stop **between requests** after one hour from admission, at $35 cumulative monitoring, at consent/evidence expiry, or at an existing safety stop. The final in-flight request can overrun time and cost. Incomplete coverage and executor interruption remain possible.

The saved price evidence has not been refreshed or extended. Its fixed expiry is **November 3, 2026, 1:48:19 p.m. New York EST (18:48:19 UTC)**. Fresh consent must expire by that time or 24 hours after approval, whichever is earlier. Expired evidence means stop for a new decision—not silently extend this packet.

## What was implemented and verified

- A separately versioned window 7-only adapter and one-child launcher reuse the existing request, transport, scoring, stop and lifecycle logic. Other windows default to denied.
- Mixed-source replay checks windows 1–5 against original S94 and window 6 against its renewal, then requires the exact ending state. The original 462-file and renewal 470-file bindings remain intact; the new binding covers 484 files.
- One exact 60-request **mocked** rehearsal and raw replay passed. All 60 paid-slot outcomes were accepted in the simulation, with the single known logical row skipped. All 60 repeated request payloads matched their saved first-request bytes. Simulated scores/costs are not new benchmark results or real spending.
- Twenty focused guard tests passed: consent scope/expiry, default-deny windows, source tampering, duplicate source-scope claims, no resume, unknown-charge stops, interruption, time/spending stops and launcher behavior. Retained nine-window dispatcher evidence and exact window 7 readiness were replay-verified offline.
- The shared source-scope claim prevents duplicate execution across protocol adapters or new run IDs. Missing/fake consent is rejected before credentials or child launch. No account-readiness check or funding inference was made.

Execution protocol: `c9e112f8408e32d9466643e1f31a088002141951ec264d054576622f86474dfa`  
Scope: `a1f7906d231d1b7f2b66a157e4ba92fb3ac8a6ead49f065161d06c4a4ad1772f`  
Starting state: `9a0a1e18571c88f578ff6345a7a5ed3e8def8d1451faea14107fca533b0902fc`

Verification history is retained: the first draft's interruption test incorrectly expected a separate pending reserve even though raw replay had already classified the charge as unknown. Only that test assertion was corrected to count the $1 reserve once. The draft binding, test source/output and mock journal are preserved; the corrected final binding received its own exact 60-request mock rehearsal. No dispatcher, payload, scoring, scope or deadline changed.

The real bank remains 1,043 accepted jobs, 26 rejected, excluded original request 470 and three prior no-call skips. Complete first scores remain Gemini 159/160 and MiniMax 134/160. All 27 missing first scores remain missing, never zero. No holds were released.

This is engineering readiness, not completed scoring calibration or clinical validation. Confirmation has already been exposed: no post-exposure tuning or reuse as untouched confirmation. Mean 80 remains an observation target, not a completion gate. Category implementation and visualization remain deferred pending whole-study closeout and explicit next-stage approval.

## Fresh owner decision

Suggested wording, **not itself consent**:

> I authorize S94 window 7 only under the v1 ready packet and its window 7-only binding: up to 60 new paid Google/MiniMax requests, 2,246 cumulative maximum, in the frozen order, starting at $26.883170 monitored including $5 in non-bounding unresolved-charge reserves. Both accounts are funded and ready. I permit sending the frozen public prompts, saved candidate answers, reference labels and judge instructions. Stop between requests after one hour from admission, at the $35 cumulative threshold or consent/evidence expiry, no later than November 3, 2026 at 1:48:19 p.m. New York EST. I accept final-request time/cost overrun, unresolved charges, incomplete coverage, executor interruption, dependency skips without refill and provisional two-judge reporting. Preserve existing results, frozen scoring and exposed-confirmation restrictions. No retries, fallback, resume, replacements or later window.

Only fresh specific human approval and provider-ready confirmation can allow live admission. The implementation rechecks expiry, source bindings, exclusive claims and limits at admission/dispatch; this document grants no authority.

[Offline verification](../data/audit/s94_window7_offline_readiness_verification_v1.json) · [Retained rehearsal](../data/audit/s94_window7_dispatch_readiness_v1.json) · [中文](S94_WINDOW7_READY_FOR_APPROVAL_V1_ZH.md)
