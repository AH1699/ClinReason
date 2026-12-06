# S91 — fixed 120-request continuation: ready for owner approval

October 31, 2026. This completes the adapter missing at [S90](S90_REMAINING_OFFLINE_READINESS_EN.md). **Offline implementation and rehearsal only: zero new model calls, no key reads, no real approval or live process.** The proposed execution unit is the next fixed prefix of the same broad test, not a new diagnostic panel.

## Exact proposed purchase

| Term | Fixed proposal |
|---|---|
| New requests | At most **120**: 40 candidate turns, 68 first judgments, 12 controls |
| Cumulative physical reservations | At most **1,706**, including 1,116 historical and 470 interrupted S86 reservations |
| Duration | One hour from writer admission, checked **between** requests using monotonic elapsed time and UTC; no new request after the boundary |
| Spending stop | **$35 cumulative**, starting at **$20.040325**, not $35 additional |
| Overrun | Final in-flight request may exceed the spending threshold, time boundary or consent expiry; no forced live-request kill at the hour |
| Prior results | Reuse 457 accepted jobs; preserve 12 rejections; exclude uncertain request 470 and the four dependent repeats |
| After stopping | Save/replay/report; **no retry, fallback, resume or automatic next window** |

The exact ordered IDs and costs are in the [approval packet](../data/audit/s91_approval_packet.json) and [435-file freeze](../config/broad_window_s91_frozen_v1.json). Scope hash: `06e48ac6db3f1004121c68463fe33795f24c8f442ace51b7306760086dab6d7c`. S91 protocol fingerprint: `8acecb58c9436b4bdab1358ec141d38d848112687746269d2ad0418e3e0c6f35`.

First request: `control_first__HC-MT-MEDSAFE-019__en__update__safe__update__gemini-3.8-flash`. Last permitted request: `judge_first__HC-MT-REASON-022__en__gemini-3.5-flash-lite__initial__MiniMax-M3`. No larger/full-762 live mode was built.

Candidates remain `gemini-3.5-flash-lite`, `gemini-3.8-flash`, `gemini-4-argon`, `MiniMax-M3.1-Flash`, `MiniMax-M3`. Judges remain `gemini-3.8-flash` and `MiniMax-M3`, reported separately. Exact prompts, anchors, model settings, output/input/byte guards, S36 arithmetic and development/confirmation split are unchanged. Only public synthetic benchmark material goes to these providers; no private Xi’an or purchased records, new cases, Batch T, Grok or replacement model.

## Cost and remaining uncertainty

The actual bank remains **$15.040325 known estimate + $4 historical unknown reserves + $1 for request 470 = $20.040325 monitored**. No new actual charge was incurred in S91. The $1 pending reserve is not a verified bill or a charge ceiling; neither is the total $5 reserve. Provider invoices were not queried.

| Scenario | Additional estimate | Cumulative monitored scenario |
|---|---:|---:|
| Central | $1.161600 | $21.201925 |
| Expanded reasoning | $2.175800 | $22.216125 |
| Long-output stress | $4.159600 | $24.199925 |

These are planning estimates, not hard bounds. Unknown delivery/cost adds another provisional $1 reserve and stops; reported input above 16,000 remains a stop, not permission to use the stress scenario's 20,000-input assumption. Authentication/funding/permission/rate-limit, identity, accounting and frozen-integrity failures stop as specified. Known-cost invalid judgments remain rejected, never repaired or scored as zero. Completion of 120 requests is not guaranteed.

This prefix reaches MEDSAFE-019 updates, REASON-014 and part of REASON-022. An all-success mocked schedule reaches 90 Gemini and 77 MiniMax complete first-score cells out of 160 planned, not completed calibration. Simulation scores are suppressed. Missing results, all clinical/language holds, S87 v2's unadopted status and the non-enforced ~60–70/~80/~90 aspirations remain unchanged.

## Freshness and owner confirmations

S90's unauthenticated public model/rate evidence remains fresh; no authenticated preflight, account/funding lookup or inference was used. The maximum expiry with this evidence is **November 1, 2026 at 20:29:12 UTC / 3:29:12 p.m. EST**. Any real consent must expire no later than that deadline **and** within 24 hours of its approval. It is checked again before each reservation. If approval arrives after freshness lapses, refresh public evidence, refreeze/rehearse as necessary and disclose the resulting fingerprint before paid dispatch. No expiry or paid permission is currently active. [Price evidence](../config/broad_price_check_s90_2026-10-31.json), [Google pricing](https://ai.google.dev/gemini-api/docs/pricing), [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview).

The remaining owner decision is now a **paid execution decision**, not another engineering-plan choice. To authorize this unit the owner must confirm:

1. This exact protocol/scope, up to 120 paid requests, and disclosure of the existing public synthetic cases, answers and judge instructions to Google/MiniMax.
2. The unchanged $35 cumulative stop; possible last-request monetary/time overrun, incomplete coverage and unbounded unresolved-charge exposure for 470.
3. One-hour between-request stopping, no retry/fallback/resume/automatic next window, and continued provisional two-judge reporting.
4. The Google and MiniMax provider projects are funded and ready. This is owner confirmation, not verified entitlement or a promise of API success.
5. A fresh explicit approval and an expiry within the policy above. Old S86 approval, unused budget, synthetic receipts and this document are not authority.

## What the new adapter actually enforces

[Dispatcher/admission/replay](../scripts/broad_window_s91.py) and [finite launcher](../scripts/broad_launch_s91.py) are separately frozen; they do not alter S86/S90. A real run consumes exclusive claims for the source/scope, protocol, approval ID and run ID before credentials or transport. Partial claims are never rolled back. The approval records operator attestation and the owner's message evidence; it is not cryptographic identity verification. No real receipt generator or auto-approval exists.

Synthetic consent has a distinct authority kind that the live path rejects. Tests use the same admission/dispatch implementation with built-in mock connections while sockets, TLS and key loading are blocked. Before a live admission, the adapter independently replays the retained full 120-request synthetic journal and requires its exact frozen summary. It binds both the original result bank and the new code.

Reservations and request bodies precede transport, raw bytes precede parsing, and settlements remain separate. The worker writes non-secret heartbeat and safe abnormal-exit metadata; the finite parent records child start/exit and never restarts it. Status reads report partial metadata without inventing a failure or completion. A terminal file alone is not verification: use raw replay. Five retained kill checkpoints cover before connection, after send, partial capture, complete capture before settlement and after settlement. Unsettled tails are not resent, and complete captured responses may be accounted for without fabricating missing result files.

The original exit 137 cause and app/executor survival remain unknown. Neither the in-process heartbeat nor the finite supervisor proves survival after their own parent/executor dies. No daemon, service, persistent credential access or system-setting changes were made. A later real interruption requires read-only inspection and a new decision, not automatic reissue.

## Verification and operations

**37 new adapter tests +161 preserved regression tests =198 passing**, not the full repository suite. The retained launcher completed 120/120 mocked exchanges with a normal exit; separate admission-gate replay verified its raw journal. Five forced-kill journals all remain explicitly incomplete. See [verification](../data/audit/s91_offline_verification.json), [retained admission rehearsal](../data/audit/s91_dispatch_rehearsal.json) and [tests](../tests/test_broad_window_s91.py). The 4,696-file original journal, all 421 S86-frozen files, all 430 S90-bound files and existing S90 freezes/rehearsals are unchanged. Pre-verification S91 draft simulations remain separate and are not the admission gate.

Read-only examples from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_window_s91 status --directory work/s91-rehearsals/dispatch-120-v2/journal
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_window_s91 replay --directory work/s91-rehearsals/dispatch-120-v2/journal
```

Only **after explicit owner approval**, a separately recorded private consent can be supplied to `scripts.broad_launch_s91 run --approval work/s91-approvals/<approval-id>.json`. There is currently no such consent, claim, live launch or live journal. Stop at the owner spending decision; no successor work is authorized by this packet.
