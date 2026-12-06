# Batch 3 seal attempt 1 — Claude check, 3 December 2026

Checked: `work/broader-bank-v2/m8-batch3-freeze-v1/seal-attempt-1/` (`HANDOFF.md` `12b172ac…fe26`) and the adapter `companions/bank_v2_batch3_m8/`.

**Verdict:**
- The release, the cap activation, recovery enablement and the native adapter all pass.
- The seal correctly stopped at the free OpenRouter credit check: **$51.786984 was available, against a required $55.309941** (a $3.522957 shortfall).
- No hold was admitted, no model was called and nothing was launched.
- **The next step is the owner's:** add OpenRouter credit, then authorize one second free re-quote (below).

## What I verified

### Owner record
- `OWNER_INSTRUCTION.json` (`370a04e8…2546`) records "A, cap 1050, yes" verbatim and contains no contact details.
- It carries `paid_calls_authorized: false`.
- The cap activation, rules and plan all bind it.

### Release
- **Registry bytes.**
  - The live registry bytes hash to `d5ba2b67…95f6`, the same as `registry-after.sqlite`.
  - The before-copy hashes to `93cec72c…b1c4`, the registry I reconciled at the revision-6 seal check.
  - There is no `-wal` file.
- **Reconciliation on my own scratch byte copies:**
  - exactly one new claim, `batch2-r6-never-sent-d5c3d411…`;
  - 169 new reservation rows totalling **52,561,148** micro-dollars (23 first, 146 E8), all for donor `4ce1573f…`;
  - two new balancing entries (−/+ 52,561,148);
  - no existing claim, reservation or entry changed or removed.
- **Against the proposal.** Every new row matches `RELEASE_PROPOSAL.json` (`e55063a2…ff37`) by slot, kind, amount and key hash.
- **Donor book.** The revision-6 book is byte-unchanged at `4ce1573f…`.
- **Protected total.** 316,743,285 − 52,561,148 = **264,182,137**. Revision 6 retains **7,218,382**.

### Cap
- `CAP_ACTIVATION.json` (`7cd1f125…b323`) sets **$1,050.000000**.
- It binds the owner instruction, the release receipt and the previous activation (`m5-batch2-native-r3/CAP_ACTIVATION.json` `0b4ad010…b24ad`, still unchanged).
- It grants no paid authority.

### Plan, rules and holds
- **Plan.** All 1,512 slots are field-identical to the frozen package. Only the batch metadata changes: version, recovery enabled, maximum hold, the v2.1 family list and the post-ceiling disclosure.
- **Rules.** Only the cap, recovery enablement, the owner binding and the status change. Unit membership is byte-identical.
- **Holds.**
  - Each recovery pool is 9 × the provider's largest quote: Google 5,074,020; MiniMax 780,102; OpenRouter 4,690,629.
  - Provider totals: Google 595,507,140; MiniMax 94,392,342; OpenRouter 55,309,941. Their sum is 745,209,423.
  - Aggregate if admitted: 1,009,391,560, leaving 40,608,440 under the cap.

### Adapter against the revision-6 runtime
- **Byte-identical modules:** transport, prices, storage, scoring, the copy monitor and the freeze checks. The 5xx evidence function is identical.
- **Changes are limited to:**
  - batch identity and whole-batch plan validation;
  - a fresh seed with no history and no checkpoint bypass;
  - removal of the named exceptions, so historical requests are refused;
  - the Batch 3 recovery-ID namespace;
  - the reporting sensitivity view (29 families per lane, with v2.1 flags);
  - a new AC-power and open-lid check;
  - a unit-1 boundary check. That is one more free price and credit check than revision 6 ran.

  None of these weakens a protection.
- **Unit barrier.** Only the lowest incomplete unit is eligible to send.
- **Unit-3 checkpoint.**
  - Sending stops once units 1–3 are complete (final, waiting for recovery, or dependent).
  - Resuming requires a decision carrying:
    - a hash-verified Claude review file;
    - `source_identity_accounting_ok: true`;
    - `verified_prompt_rubric_defect: false`;
    - `unresolved_flags: []`.
- **Re-quote module.** The receipt-constructor fix only changes how a successful receipt hashes the observed profiles, from a file the observer never writes to the in-memory object. The earlier source is preserved. It is mechanical, and I accept it.

### Tests and preparation
- **Tests.** My rerun passes **53 of 53** with network calls blocked. The adapter, the M8 package, `docs/`, the live registry and the revision-6 book are byte-identical before and after.
- **Preparation.** `EXECUTION_PREPARATION.json` (`336c52f6…241a`) has all **1,070** source pins verifying. Its state is `PREPARED_NOT_AUTHORIZED`, with `seal: false` and the blocker recorded.
- **Re-quote outcome.** Public prices, routes and settings passed; only the OpenRouter credit failed. `PRICES_ONLY_AUDIT.json` is an offline read of the same evidence and confirms all 1,512 quotes unchanged. `REQUOTE_FAILED.json` is `4d0d265d…f7b0`.

## Notes

1. **How much OpenRouter credit is needed.**
   - At unit and recovery boundaries the guard requires only the *remaining* OpenRouter reserve. That reserve falls by the worst-case quote of each finished call, faster than real spend.
   - So $55.31 available at the start is enough for the whole run. A margin is still sensible, because the guard also runs at the re-quote and at launch.
   - The observation does not say whether account credit or the API key's limit is binding, so both need to allow at least $55.31.
2. **A retry needs a small reviewed change.** `requote.run` refuses by design when `REQUOTE_FAILED.json` exists. A second attempt therefore needs:
   - an owner instruction bound to that failure hash;
   - new evidence file names, so the first attempt's `OPENROUTER_OBSERVATION.json` and `prices/` are never overwritten.

## Next

1. **Owner:** make at least $55.31 available on OpenRouter, in both account credit and the key limit, and send a short confirmation.
2. **Codex:** one owner-authorized second free re-quote. If it passes, the seal files.
3. **Claude:** seal check.
4. **Owner:** paid go, with yes/no balance confirmation against Google $595.51, MiniMax $94.40 and OpenRouter $55.31.

No release reapplication, model call, seal, go or launch is authorized by this check.
