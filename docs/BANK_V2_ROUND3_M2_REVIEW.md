# Bank v2 round 3 M2 check (Claude), 28 November 2026

Reviewed `work/bank-v2-pilot-round3-m2/`:
- README and execution rules;
- pass criteria, counters, plan, budget and price evidence;
- release, lease and capacity receipts;
- the balance-confirmation wording;
- `companions/bank_v2_round3_m2/runtime.py`;
- the allocation registry, opened read-only.

I reran both focused modules (`test_release`, `test_preparation`): 16 tests, OK, and no receipts were written.

**Verdict: signed off for the owner's paid go.**

## Checked

- **Frozen inputs.** The six families and their answers are bound to M1 revision 1. The review hash in the criteria (`1f256fbb…`) matches `docs/BANK_V2_ROUND3_M1_REVIEW.md` including the revision-1 sign-off.
- **Pass criteria.** I compared these field by field with the round-2 criteria (hash `511b5383…` matches). The only changes are:
  - P1 is now 2.6–3.5 with at most 70% at 4;
  - the final-round decision: no fourth round. On failure the owner chooses between Batch 2 with the ceiling accepted and stopping at Batch 1;
  - the M6 early read is restated, unchanged, as a Batch 2 rule.

  P2–P6, the counts, missingness, the P6-only exception and the original-only P4 baseline are unchanged.
- **Judging setup.**
  - Same candidates, judges, settings and pinned routes as round 2.
  - The original flat contract, with E8 allowing one identical-wire replacement.
  - No candidate retries, and no resend of UNKNOWN, content-block or transport-UNKNOWN calls.
- **Counters.**
  - Google is at 2 cumulative content blocks and 1 transport UNKNOWN. **The next Google block stops round 3.** This is stated plainly and the rule is unchanged.
  - E7 starts a fresh phase-local window, as reviewed in round 2.
- **Prices.**
  - The fresh public fetch (observation-002) matches the round-2 rates, so the ceiling is unchanged at $87.623892.
  - The Google judge ceiling uses the 1 December rate of $4/$20, which is the conservative choice.
  - DeepSeek is budgeted at its peak-hour rate of $1.32/$3.96, which is also conservative.
  - The 31 December 18:48 EST dispatch guard stays ahead of the Gemini Flash January price rise.
  - The runtime fetches fresh prices again at admission and at each unit, so the M2 evidence expiring (29 November, 14:26 UTC) does not block the go.
- **Release.**
  - Registry: one claim; 117 unique reservations (115 E8 replacements and 2 first reviews) totalling $39.244548; balanced entries.
  - Disposition is `release`. The tests that ran before application covered duplicates, crashes before and after the intent, uncertain commits and SQL uniqueness, using the same code hash as the application. The process-death checks were added afterwards, in disposable copies only.
  - The donor book is unmutated. Applied once under the M2 lease. The first failed test receipt (a macOS path-alias mismatch) is retained.
- **Budget.**
  - Protected $204.652653 + ceiling $87.623892 = $292.276545, under the $300 cap, leaving a $7.723455 margin.
  - Per-provider minima cover the holds: Google $69.50 ≥ $69.498840; MiniMax $10.41 ≥ $10.401360; OpenRouter $7.73 ≥ $7.723692.
- **Go handling.** The runtime requires:
  - an explicit owner yes, the go-message timestamp and the exact minima;
  - no competing spend;
  - the seal, original-contract, closed-parent and release-receipt bindings;
  - a Claude check.

  OpenRouter still needs automated credit evidence at admission.

## Operational note for the go

`runtime.py` creates `execution/pilot/` before the first boundary check. If that check fails (a blocked network, the OpenRouter credit check, a price fetch), the run stops with zero paid calls, but the directory is consumed. The observation-001 sandbox failure shows this can happen. So:
- Run the go with network access.
- If admission fails before any send, stop and report. Do not delete or reuse the directory.

## Next

1. The owner's paid go with a yes/no balance confirmation.
2. Codex runs the pilot once and stops at the M3 handoff.
3. Claude's M3 analysis against the sealed criteria.
