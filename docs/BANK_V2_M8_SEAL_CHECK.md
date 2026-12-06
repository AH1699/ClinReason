# Batch 3 seal — Claude check, 3 December 2026

Checked: `work/broader-bank-v2/m8-batch3-freeze-v1/seal-attempt-1/` (`HANDOFF.md` `da8014f8…`), the OpenRouter credit amendment, and the adapter `companions/bank_v2_batch3_m8/`.

**Verdict: the seal passes. The owner may send a paid go.**
- The owner's amendment is implemented exactly as decided: only the OpenRouter credit comparison became advisory, and every other check still blocks.
- The second free re-quote passed with all 1,512 quotes unchanged.
- The seal binds the reviewed sources.

## What I verified

### The amendment
- **Owner record.** `OWNER_CREDIT_AMENDMENT.json` (`99efbfc6…7d52`) records "The openrouter balance check should never be a hard block" verbatim. It binds the first failure (`4d0d265d…f7b0`) and my attempt-1 check (`42f9b008…71ed`, unchanged). It authorizes one additional free re-quote and no paid action.
- **Code changes.** Against the preserved pre-amendment sources, only five modules change, plus one new module and two test files:
  - `credit`: a new advisory comparison;
  - `preflight`, `native`, `requote`, `finalize_preparation`.
- **Advisory behaviour.**
  - At re-quote, admission and every unit, recovery and resume boundary, the credit/key observation is saved and compared with the full or remaining OpenRouter reserve.
  - Low, unavailable, expired or malformed observations produce saved warnings, which also appear in the report.
  - None can stop, pause, refuse a seal or launch, or create a free-check failure.
- **What stays hard.**
  - Price freshness/expiry is split into its own hard check at the re-quote, admission and boundaries. The claim-time price expiry check is unchanged.
  - Credentials, prices, routes, settings, bounds, memory, power/lid, source pins, go age and the cap all remain hard.
  - The new code no longer calls the old guard function anywhere.
- **Holds and the owner's go.**
  - The full OpenRouter hold (55,309,941) stays in accounting, and the test confirms `held_micro` is still 745,209,423.
  - The owner's go now confirms Google and MiniMax only; the OpenRouter allocation check is skipped only for OpenRouter.
- **Reply classification is unchanged.** A complete 402 from OpenRouter is still a generic UNKNOWN that stops the run, and a test pins this.

### The re-quote
- **Run once.** The re-quote ran in `requote-02/`, gated on the amendment and the failure hash.
- **Attempt 1 preserved.** All 20 preserved attempt-1 files still match, including `REQUOTE_FAILED.json`, `OPENROUTER_OBSERVATION.json` and `prices/`.
- **Prices.**
  - The bound prices differ from attempt 1 only in observation times and the MiniMax page's source hash. Every rate is identical.
  - All 1,512 re-quoted rows equal the plan's quotes.
- **OpenRouter.** Credit was $51.786984 against the $55.309941 full hold. That was recorded as the warning `openrouter_credit_below_reserve`, and the re-quote continued.

### The seal
- **Plan and rules.**
  - The plan changes only by the new `credit_amendment_sha256` and the rules hash. All slots are unchanged.
  - The rules gain only the `openrouter_credit` block: advisory mode, `price_freshness: hard`, hold unchanged, and the five scopes.
  - Unit membership is unchanged.
- **Preparation and seal.**
  - `EXECUTION_PREPARATION.json` (`6e0db8c3…1579`): all **1,130** pins verify.
  - `SEAL.json` (`1b5a69f3…34d1`): its pins equal the preparation's, it binds the preparation file hash, and its state is `FROZEN`.
  - `OFFLINE_SEAL_CHECK.json` passes, and its hashes match the files.
- **Go bindings.** `GO_BINDINGS_NOT_AUTHORITY.json` (`b07e9e6f…21ba`):
  - plan digest `78e22665…8957`, which I recomputed;
  - rules and units file hashes;
  - release, cap, re-quote and both amendments;
  - Google and MiniMax minima only;
  - all owner and Claude go fields null.
- **No go exists yet.** There is no `OWNER_GO.json` and no `execution/` directory.
- **Untouched state.** The live registry is still `d5ba2b67…95f6`, with no `-wal` file. The revision-6 book is still `4ce1573f…`.
- **Tests.** My rerun passes all 67 test executions (62 distinct tests) with network calls blocked. The adapter, the M8 package, `docs/`, the registry and the revision-6 book are byte-identical before and after.

## Budget at the go

| Item | USD |
|---|---:|
| Cap | 1,050.000000 |
| Already protected | 264.182137 |
| Whole-batch hold, including the recovery pool of $10.544751 | 745.209423 |
| Remaining under the cap after admission | 40.608440 |
| Forecast for the whole run / self-stop | 106.745984 / 160.118976 |
| OpenRouter: observed credit / forecast / worst-case hold | 51.786984 / 23.489784 / 55.309941 |

**Remaining risk (accepted by the owner's amendment):** if OpenRouter credit actually runs out, the next OpenRouter reply (402) stops the run. The remaining units then cannot be collected under this go. Credit is about 2.2× the OpenRouter forecast.

## Paid-go conditions

1. **Balances.** The owner's yes/no:
   > "At the time of this paid go, are at least Google $595.51 and MiniMax $94.40 available for the entire Batch 3 run, with no competing spend, and do you confirm the sealed Batch 3 one-recovery rule for complete qualifying transient-error replies?"

   The OpenRouter figures above are information only.
2. **Building the go.** Build `OWNER_GO.json` once from `GO_BINDINGS_NOT_AUTHORITY.json`:
   - set exactly the five true fields;
   - put the entire paid-go message, verbatim, in the evidence field, with its actual time;
   - set `claude_evidence` to this file and its SHA-256;
   - include no personal contact details.
3. **Machine conditions.**
   - Launch once, within six hours of the go message.
   - AC power, lid open, at least 30% free memory, and no other writer to the run or the registry.
4. **Launch method.**
   - Use the documented detached method (double fork with `setsid`, `caffeinate -i`, stdin from `/dev/null`).
   - Record the wrapper, Python and `caffeinate` PIDs and the log path.
   - On `PREFLIGHT_FAILED`, stop and report.
5. **Monitoring.**
   - Use `monitor_copy` only, at intervals of at least 60 seconds. Never open the live book.
   - Report at the unit-3 checkpoint, at any other pause or stop, on process death, and on completion.
   - Never place a decision automatically.
   - Report OpenRouter credit warnings at each report; they do not need a decision.
6. **The unit-3 resume** requires my checkpoint review and the owner's decision, with `source_identity_accounting_ok: true`, `verified_prompt_rubric_defect: false` and `unresolved_flags: []`.

This check authorizes no launch by itself. The owner's paid go does.
