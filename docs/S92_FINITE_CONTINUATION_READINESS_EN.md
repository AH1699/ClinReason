# S92 — Finish the existing broad-test evidence in a finite sequence

Subsequent outcome: **window 1 closed at its one-hour boundary, with 98/120 settled (96 accepted, two rejected).** See the [closed readout](S92_WINDOW1_READOUT_EN.md). Its early-stop rule blocks original window 2; windows 2–6 were never approved. The [S93 exact-tail correction](S93_EXACT_TAIL_APPROVAL_EN.md) requires a new decision. The proposal and offline evidence below remain the historical pre-run record, not permission for a successor or reuse of the consumed approval.

Historical readiness status: **verified at 2026-11-01 04:24:05 UTC.** At that checkpoint there were no S92 paid requests, real approval records or live launches. The proposal itself does not grant permission to spend.

## What this work is for

Complete as much of the already-declared Google/MiniMax experiment as the limits allow. This is not a new diagnostic panel, a scoring change, or a case-expansion batch.

S91 already finished: 120 settled requests, 117 accepted and three rejected. Together with S86, we preserve 574 accepted jobs, 15 rejected jobs, and unresolved original request 470. There are 646 unreached original jobs. Four repeat judgments cannot be used because their first judgments were rejected, leaving **642 conditionally eligible requests**. “Eligible” assumes earlier new dependencies succeed; it is not a promise of 642 usable results.

The new adapter replays both original journals, binds the exact saved answers, judgments, payloads and spending state, and keeps their bytes unchanged. It does not restart either writer or resend an old failure.

## The finite plan

Each row below is a separate window requiring a fresh decision. The job lists and original-order hashes are in [the frozen manifest](../config/broad_envelope_s92_frozen_v1.json).

| Window | Maximum new requests | Cumulative maximum | Main work | Central / expanded / stress additional estimate |
|---|---:|---:|---|---:|
| 1 | 120 | 1,826 | 40 answer stages; 80 first judgments | $1.161600 / $2.175800 / $4.159600 |
| 2 | 120 | 1,946 | 32 answers; 72 first judgments; 16 controls | $1.132410 / $2.112600 / $4.014000 |
| 3 | 120 | 2,066 | 38 answers; 66 first judgments; 16 controls | $1.176240 / $2.202425 / $4.208050 |
| 4 | 120 | 2,186 | 20 answers; 54 first judgments; 8 repeated controls; 38 repeated judgments | $1.143720 / $2.123500 / $4.004600 |
| 5 | 120 | 2,306 | 24 repeated controls; 96 repeated judgments | $1.103400 / $2.029500 / $3.771000 |
| 6 | 42 | 2,348 | 22 repeated judgments; 20 anchor-B comparisons | $0.386190 / $0.710325 / $1.319850 |
| **Finite total** | **642** | **2,348** | Original experiment only | **$6.103560 / $11.354150 / $21.477100** |

These are stage requests, not 642 new cases. Remaining work includes 442 development and 200 reserved-confirmation jobs. The confirmation set is still only two families: HC-MT-MEDSAFE-024 and HC-MT-REASON-030.

Each window stops between requests after one hour from admission, at the $35 cumulative monitoring threshold, at its fixed range/cap, or at authority/price expiry. A request already in flight may finish after the hour or cross the threshold. Neither the time boundary nor token setting is a hard billing ceiling.

## Budget and price evidence

Actual starting monitoring is **$21.225590**: $16.225590 known token-price estimate plus $5 provisional reserves for unresolved charges. Those reserves are bookkeeping allowances, not upper bounds on the bills. Headroom to the $35 stopping threshold is **$13.774410**.

Completing all eligible jobs would produce monitored scenarios of $27.329150 central, $32.579740 expanded, or $42.702690 stress. The first two fit the remaining headroom; the stress scenario does not. These estimates have no assigned probability. The stress calculation assumes 20k input tokens, exceeding the retained 16k reported-input guard, so it is sensitivity analysis—not an executable completion forecast.

Public evidence was checked at **2026-11-01 04:00:19 UTC** and expires for admission/dispatch at **2026-11-02 04:00:19 UTC** (November 1, 11:00:19 p.m. New York, EST). Later execution requires a new evidence version and renewed verification; no silent extension is allowed.

| Candidate model | Input / output estimate, USD per million tokens |
|---|---:|
| gemini-3.5-flash-lite | 0.30 / 2.50 |
| gemini-3.8-flash | 0.75 / 3.75 |
| gemini-4-argon | 2.00 / 10.00 |
| MiniMax-M3.1-Flash | 0.15 / 0.60 |
| MiniMax-M3 | 0.45 / 1.80 conservative monitoring |

Judges remain **gemini-3.8-flash** and **MiniMax-M3**, reported separately. Gemini rates come from its [official pricing tables](https://ai.google.dev/gemini-api/docs/pricing). MiniMax M3's actual standard rate at this context length is lower, 0.30/1.20; monitoring deliberately retains the existing higher estimate without requesting priority service. See [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview) and [saved public evidence](../config/broad_price_check_s92_2026-11-01.json).

Settings stay frozen: 32,768 output tokens including reasoning in billed-output accounting; Gemini medium thinking; MiniMax adaptive thinking and M3.1 Flash max effort; 16k reported-input and 65,536-byte payload guards. No fallback model, automatic retry, paid priority, batch, tools, grounding or assumed cache discount. Public documentation checks do not verify an account's funding, access or actual invoice.

## What happens when something goes wrong

- A structurally rejected answer/judgment with known cost stays rejected, never a zero clinical score. Independent jobs may continue within the same fixed window; dependent jobs are skipped and are not replaced to fill the cap.
- Unknown delivery/cost, funding/permission/rate errors, identity/accounting failures, time or spending stops halt the window. Save what exists; do not retry, repair or resume.
- A killed process may have an unsettled request. Read-only replay distinguishes a pending capture, a captured result without settlement, and a settled but unclosed journal. An incomplete journal cannot certify completion or admit a successor.
- Only a fully traversed fixed range, verified closed replay, spending below the threshold, and a separate exact fresh approval can admit the next planned window. New rejections may reduce its eligible work without refilling it.
- An early stop halts this envelope for reconciliation and a genuine owner decision. There is no automatic next window, replacement range, seventh window or use of leftover request allowance.

“Pass” here means execution/integrity checks, not clinical validity. An integrity or enforcement violation fails the run. Missing, rejected or unknown evidence leaves the corresponding scientific conclusion inconclusive.

## What completion can—and cannot—establish

If every remaining eligible response validates, first-pass coverage could reach 160 Gemini and 144 MiniMax complete conversations, with 40 and 36 repeated conversation judgments respectively. Original failures remain missing. Repeated controls and anchor-B comparisons become available for the predeclared analyses.

This would improve evidence about scoring boundaries, repeatability, bilingual consistency and judge disagreements. It cannot establish global model rankings, clinical validity, professional-use readiness or a representative worldwide benchmark. Two confirmation families are a narrow check, not a new Gold Set. Same-provider/self-judging limitations remain.

The broader-mix average near 80, lower-tier 60–70 and premium near 90 remain provisional design aspirations, **not score-fitting targets**. No frozen case, anchor, weight or threshold is changed after seeing confirmation results. Expert review, existing holds and Batch T exclusions stay in place.

## Implementation and verification

- [Adapter](../scripts/broad_envelope_s92.py): exact source/state/scope binding, exclusive claims, raw capture/accounting and read-only replay.
- [Finite launcher](../scripts/broad_launch_s92.py): one child and one window, observable exit, no automatic restart.
- [Offline six-window harness](../scripts/broad_rehearse_s92.py) and [tests](../tests/test_broad_envelope_s92.py): mock transport only; no credentials or network.
- Future lifecycle metadata has the correct live/fixture label. The stale historical S91 heartbeat label remains untouched, with its existing report caveat.
- Successful simulation and S91's completed window do not prove the executor will survive an arbitrary multi-hour run.

Final protocol: `b40b7c5e9cb32b2a84f3b2efbec07699ab41add741b331d2b7098107f15c6046`, binding **445 files**. All historical 421/430/435-file bindings and the original S86/S91 journal trees still match.

**45 focused tests passed** (32 adapter tests and 13 saved-readout regression tests). The final six-window rehearsal settled **120/120/120/120/120/42** mocked requests, all with normal recorded exits and successful raw replay. At its simulated end, 1,216 accepted +15 rejected +1 excluded +4 skipped jobs conserve the original 1,236-row schedule. Simulated coverage reaches the optimistic 160/144 first and 40/36 repeat conversations; those are fixture completeness checks, not real model performance.

All five owned-child forced-kill probes passed: before connection, after send without response, partial capture, after complete capture and after settlement. The first three preserve an additional pending reserve; a complete capture can be reconstructed without claiming a durable settlement; a settled but unclosed journal still cannot certify completion or admit a successor. No old journal was edited and no new credential or paid transport was used.

Evidence: [final verification](../data/audit/s92_offline_verification.json), [six-window rehearsal](../data/audit/s92_dispatch_rehearsal.json), [forced-kill records](../data/audit/s92_lifecycle_rehearsal.json), [test log](../data/audit/s92_offline_test_log.txt), [decision packet](../data/audit/s92_approval_packet.json). The earlier `finite-six-v1` trial is superseded as readiness evidence by `finite-six-v2`; it is preserved, not resumed.

Offline reproduction from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s92 plan
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.broad_envelope_s92 replay --directory work/s92-rehearsals/finite-six-v2/window-6/journal
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_broad_envelope_s92 tests.test_broad_readout_s91 -v
```

The tests generate disposable synthetic journals; the replay does not write to saved journals. None of these commands authorizes or sends paid calls.

## Historical window-1 proposal, now accepted

The owner subsequently accepted **window 1 only**, not all six. Its separate approval permits sending public benchmark cases, authored answers, draft labels and judge instructions to Google/MiniMax. No raw purchased assets or private Xi’an records are included. The wording below is preserved as the proposal, not a reusable approval.

Proposed approval wording (not an approval record):

> I authorize S92 window 1 only, up to 120 paid requests and 1,826 cumulative requests, with the frozen original-order scope. Stop between requests after one hour, at the $35 cumulative monitoring threshold, or at approval/price expiry. I permit the public benchmark materials to be sent to Google and MiniMax and accept possible final-request cost/time overrun, unresolved charges, incomplete coverage and executor interruption. No retry, fallback, resume, replacement jobs or next window.

Before live admission, verify a fresh owner response, current funding/access confirmation, the exact frozen protocol and source-state hashes, and all retained offline evidence. This file grants **zero paid requests**.
