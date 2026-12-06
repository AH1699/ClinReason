# S80 Broad continuation readiness

**Subsequent live outcome:** the owner approved this scope, but [S81 stopped on the first Google request with another prepaid-credit 402](S81_APPROVED_BROAD_CONTINUATION_EN.md). The report was verified and the approval is consumed. This page preserves the earlier offline-readiness record; it does not authorize a restart.

Updated October 30, 2026 New York time (October 31 UTC).

The separately versioned continuation is **built, fully rehearsed and ready for a fresh approval decision**. Independent read-only replay verified all 394 simulated requests and preservation of the saved banks and existing scores. **155 scoped regression tests pass, including 22 new S80 tests.** No new model requests, paid approval or score changes have been made.

## What is ready for approval

The continuation imports the exact closed S74 run and checks its original journals before proceeding. It preserves all **715 accepted jobs**, their answer/judgment banks, existing scores, original repeat-packet bytes and failure counters. It never reopens the S74 writer or overwrites its files.

The schedule follows [S79's plan](S79_BROAD_CONTINUATION_PLAN_EN.md):

| Remaining work | Maximum calls in the no-new-failure schedule |
|---|---:|
| Candidate answers: 24 each for four models | 96 |
| First candidate judgments | 96 |
| Repeated candidate judgments | 142 |
| First controls | 24 |
| Repeated controls | 36 |
| Total | **394** |

Candidates remain Gemini 3.5 Flash Lite, Gemini 3.8 Flash, MiniMax M3.1 Flash and MiniMax M3. Gemini 3.8 Flash remains the judge. No Grok, private Xi’an records, new cases, S77 review-overlay adoption, changed labels, changed scoring instructions or model substitutions are included.

The first request would resubmit the unchanged **MEDSAFE-021 / Chinese / Gemini 3.8 Flash initial answer** whose complete historical response said prepaid credits were depleted. This requires a fresh funding confirmation and explicit approval. The five earlier judge failures remain missing, not zero; two dependent update repeats are skipped without requests. A new 402 or ambiguous delivery/cost stops the run. Existing complete-400 quarantine, bounded 503 handling, lane circuit breakers and single-request concurrency remain.

## Actual results versus simulation

The actual benchmark remains at **722 physical requests, 715 accepted jobs, 163/216 complete first conversation scores, 48/108 controls and 0/72 complete repeat pairs**. No rehearsal output is a new measured model result.

If all 394 proposed requests succeed, the resulting coverage would be **211/216 first scores, 108/108 controls and 70/72 repeat pairs**. There is no retry cushion: any bounded 503 retry consumes the same 394-call allowance and may leave later work unreached. No replacement of missing results or request-limit increase is authorized.

All **348 inherited clinical/language holds** remain. This engineering milestone does not finish scoring calibration or validate the benchmark. The 60–70 / around 80 / around 90 score expectations remain diagnostic difficulty goals, never targets for fitting scores.

## Spending and authorization

| Item | USD |
|---|---:|
| Historical known usage estimate, not an invoice | 6.112859 |
| Historical unknown-charge reserves, unchanged in S74 | 2.00 |
| Additional proposed reserve for the old 402, in the new continuation only | 1.00 |
| Starting cumulative monitoring balance if continuation is approved | **9.112859** |
| Remaining monitored headroom to the existing $35 stop | **25.887141** |

The three historical unknown charges remain unresolved. Reserves are planning allowances, not verified charges or upper bounds. S79 estimates additional usage at roughly **$4.17** from observed means or **$5.30–$11.15** in central/high planning scenarios; those are not completion guarantees.

The limits remain **394 new / 1,116 cumulative requests** and a **$35 cumulative stopping threshold**, not another $35 budget or a hard ceiling. A final request may overrun it. Any retry consumes an existing request slot.

Before dispatch, obtain the owner's confirmation that Google funding is restored and a fresh, source-bound approval covering the exact scope, $1 old-402 reserve, retained missing results and possible final-request overrun. The runner rejects old approvals, absent funding confirmation, expired approval/pricing, duplicate source claims and changed frozen inputs. Prices must have been checked within 24 hours of dispatch. Public prices do not establish account funding. No approval file has been created by this offline batch.

## Implementation and verification

- [New recovery logic](../scripts/broad_recovery_s80.py): reconstructs the closed S74 source, imports banks and counters, and makes only the named prospective recovery disposition.
- [New runner and read-only replay](../scripts/broad_continue_s80.py): fresh approval consumption, durable reservations and captures, interruption refusal, exact-packet repeat checks and a network-blocked full rehearsal.
- [Frozen execution manifest](../config/broad_recovery_s80_frozen_v1.json): pins 389 public files plus the source-journal/receipt chain. Historical freezes stay unchanged.
- [Regression tests](../tests/test_broad_recovery_s80.py): preservation, exact scope, funding/expiry, duplicate claims, failure policies, spending/request caps, active/interrupted replay and tamper detection.

The 155-test result is scoped to S71/S73/S74 recovery, S75–S79 analysis/reporting/planning and S80. It is not a full-repository or clinical-review claim. The rehearsal blocks credential reads, provider transport and real sockets; its new answers and usage values are fabricated fixtures.

The [saved readiness evidence](../data/audit/s80_broad_continuation_rehearsal.json) records 394 verified events, 1,116 cumulative physical attempts, 1,109 accepted logical jobs, five rejected jobs, two dependency skips and zero unreached jobs in simulation. All 715 historical accepted jobs and their existing scores were preserved. Simulated coverage is 211 first scores, 108 controls and 70 repeat pairs; all 348 holds remain. Rehearsal cost fields combine historical estimates with fabricated usage and are not new API charges. Protocol: `63a061e2921c8a83177c3fc1b9cebede605d9ba08b59d1bf0d30d8e2b2358cb6`.

After a closed rehearsal, read its records without running requests:

```sh
python3 -m scripts.broad_continue_s80 replay --directory work/s80-rehearsal/credit-recovery-v1
python3 -m unittest tests.test_broad_recovery_s80 -v
```

To independently repeat the offline rehearsal, use a fresh child directory of the existing ignored work folder; never reuse an existing journal:

```sh
python3 -m scripts.broad_continue_s80 rehearse --directory work/s80-rehearsal-another
```

## Next decision

Confirm restored Google funding and obtain fresh paid approval for this scope. After the approved broad continuation closes, produce the broad repeatability/control/difficulty readout from accepted records with explicit missing denominators. Do not start another small paid diagnostic by default.

Case expansion remains a separate workstream: **135 draft families / 270 variants**, with 365 more families needed for the 500-family goal. This batch added no cases. Source-backed complex cases can continue without changing this frozen run. Expert review remains deferred but required before release; Xi’an stays local.

