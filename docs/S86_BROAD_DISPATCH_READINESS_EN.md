# S86 — durable broad-test runner and final approval packet

Date: 2026-10-31. **Offline engineering only. Live allowance: zero.**

This completes the runner work that S85 previously placed after approval. The S85 case/model/split/scoring proposal is unchanged. No new cases, judges, preflight calls or diagnostics have been added. No credentials were read, no accounts were queried, and no model inference was sent.

## What is now implemented

- One serial dispatcher for the fixed 1,236-request schedule, with separate Gemini/MiniMax judge decoding and source-bound evidence checks.
- Durable reservation and exact request bytes saved before transport; raw response bytes retained before parsing, including rejected and interrupted responses.
- Single-use approval and protocol claims, exact scope/expiry checks, and a mandatory verified full-rehearsal gate before live admission. These are trusted-local-operator consent records, not cryptographic authentication against someone controlling the same OS account.
- Read-only reconstruction from raw captures. Saved parsed results and summaries are checked, not trusted. Open/incomplete journals are not labeled finally verified; an unsettled reservation gets a separate conservative reserve, not a zero charge or an automatic retry.
- Known-cost invalid replies remain rejected; dependent jobs are missing, while independent jobs may continue. Unknown delivery/usage, identity or account failures stop. No retry, fallback or automatic resume.
- Cost settlement uses actual captured usage and the fixed rates, including Gemini thinking tokens and the retained conservative M3 monitoring rate. One outstanding request can cross the stop; no next reservation is allowed afterward.

The new [runner](../scripts/broad_run_s86.py), [state machine](../scripts/broad_engine_s86.py) and [tests](../tests/test_broad_run_s86.py) are bound separately in the [S86 freeze](../config/broad_runner_s86_frozen_v1.json). Every earlier frozen input remains unchanged, including the 395 historical files and S85's complete package. Clinical holds, missing results and original scores are preserved.

## Rehearsal evidence

The [readiness audit](../data/audit/s86_broad_rehearsal.json) records the retained full mocked run, raw-tree fingerprint, replay result and tests. All responses, token counters and settlements in that rehearsal are synthetic. They demonstrate engineering behavior, **not model performance, actual spending, medical correctness or live feasibility**. Fixture scores are not published as benchmark scores.

There are 27 S86 tests and 115 passing tests in the combined S86/S85/S84/S83/S75/S82 suite. They cover both judges, exact-byte repeats, approval reuse, stale/changed scope, raw tampering, invalid evidence, interrupted writes, unknown charges, missing dependencies, request-size/call limits and the last-request overrun. This is not a full-repository-suite count.

The full retained rehearsal completed and passed raw replay: 1,236 settled synthetic exchanges comprising 320 candidate turns, 640 first judgments, 160 repeats, 64 first controls, 32 repeated controls and 20 B-scope judgments. Complete first conversation pairs are 160 per judge; repeated conversation pairs are 40 per judge. All 12,362 journal files are fingerprinted in the audit, and the actual live-admission rehearsal gate independently passed. This was not a paid run.

Frozen protocol fingerprint: `2a6a7cb05ddc64c381c05d5e67b00ad565c9592759c73f9a9d12e60539f88a84`. It binds 421 public files. Fresh consent must match this exact protocol (or a separately reviewed later evidence version), not an earlier broad-run approval.

## Fixed scope for approval

Candidates (exact IDs): `gemini-3.5-flash-lite`, `gemini-3.8-flash`, `gemini-4-argon`, `MiniMax-M3.1-Flash`, `MiniMax-M3`.

Judges: `gemini-3.8-flash` and `MiniMax-M3`, reported separately. Same-model/provider pairs are flagged, not treated as independent clinical agreement. MiniMax judge outputs use prompt-requested JSON with local validation; provider-enforced constrained output is not claimed.

The [S85 plan](S85_PROSPECTIVE_PACKAGE_EN.md) fixes 16 case IDs, English/Chinese, two turns, 14 development/two reserved confirmation families, and the A/B sensitivity comparison. Only public synthetic benchmark material and its provisional labels are sent. No Xi’an records or purchased raw assets are included. Output settings remain 32,768 tokens; no hidden fallback or extra preflight is permitted. Historical S36 arithmetic is unchanged; desired 60–70/~80/~90 score bands are not fitted.

## Exact spending decision

| Item | Proposal |
|---|---:|
| Previous physical calls, all authority consumed | 1,116 |
| Maximum new physical calls | 1,236 |
| Maximum old + new | 2,352 |
| Historical known estimate | $10.269913 |
| Historical unknown-charge reserves | $4 |
| Starting monitored amount | $14.269913 |
| Cumulative stopping threshold | $35 |
| Incremental monitored headroom | $20.730087 |

Central new-use estimate: **$11.83**. Longer-reasoning estimate: **$22.07**; stress estimate: **$41.95**. The $35 cumulative stop may leave the schedule incomplete, and the last request may overshoot. A new unknown-charge attempt adds a $1 bookkeeping reserve and stops immediately; that reserve is **not a charge bound**. These are estimates/reserves, not reconciled invoices. The simulated rehearsal cost is not added to actual historical spending.

Public [Google prices](https://ai.google.dev/gemini-api/docs/pricing), the [Argon model card](https://ai.google.dev/gemini-api/docs/models/gemini-4-argon), [MiniMax prices](https://platform.minimax.io/docs/pricing/overview) and public API documentation were rechecked at **2026-10-31 06:33:12 UTC**. The proposed IDs/rates/settings remain supported by those pages; account entitlement was not tested. See the [non-secret evidence record](../config/broad_price_check_s86_2026-10-31.json). Recheck within 24 hours before dispatch; a new price/evidence version must not overwrite a freeze.

One retained accounting limitation is explicit: reported input usage above 16,000 tokens or an unrecognized usage/tier shape is unknown-cost and stops. S85's 20,000-input stress estimate is a planning sensitivity, not an admitted runtime envelope. Large answers also remain subject to the 65,536-byte request guard. Neither limit permits silent truncation, retries or a replacement model.

## Remaining owner confirmations — no further engineering approval needed

1. Approve the exact frozen S85/S86 roster, public synthetic disclosure and up to **1,236 new requests / 2,352 cumulative**.
2. Accept the **$35 cumulative stop**, possible final-request overrun and possible incomplete coverage, with no retries, fallback or automatic resume.
3. Confirm the intended paid Google and MiniMax projects are funded/ready, while accepting that exact-model entitlement and live MiniMax judging remain unverified. The first approved scheduled calls—not extra preflights—will establish actual availability; failures stop under the recorded policy.

After these confirmations, record fresh, expiring, single-use consent bound to the S86 protocol fingerprint. The implementation and complete rehearsal precede that decision; only fresh evidence/consent checks remain before dispatch. Do not infer approval from this document or a passing fixture run.

After a paid completion or stop, produce one broad readout with missingness, costs/reserves, per-judge results, language/repeat differences, development/confirmation separation and the unresolved A/B scope. No automatic diagnostic loop or unqualified leaderboard. Expert review remains deferred and mandatory before validation claims.

## Read-only local checks

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_run_s86 proposal
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_run_s86 replay --directory work/s86-rehearsals/s86-full-20261031
```

The approval packet reports zero currently authorized calls. The live command has no preflight inference mode and refuses missing, expired, consumed or mismatched approval before reading credentials.
