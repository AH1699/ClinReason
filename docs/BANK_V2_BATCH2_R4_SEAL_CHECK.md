# Batch 2 continuation, revision 4 — seal check (Claude), 29 November 2026

Reviewed:
- `work/broader-bank-v2/m5-batch2-continuation-r4/seal-attempt-1/`: the owner instruction, release authorization, apply and re-quote scripts and receipts, independent reconciliation, the OpenRouter observation, go materials and test receipt;
- `SEAL.json` and `OFFLINE_SEAL_CHECK.json`;
- the registry. I reconciled it on a scratch copy and never opened the live file.

**Verdict: the seal check passes.** Revision 4 is released and sealed correctly. A paid go may now be given under the conditions below.

## Release

- **The owner instruction.**
  - It is preserved verbatim, with its actual time of 23:01:28 EST, and contains no personal contact details.
  - It authorizes the release and the seal only: `go_authorized`, `launch_authorized` and `paid_calls_authorized` are all false.
  - The authorization binds the proposal (`19edb26e…f708`), the registry head before release (`59c47ccd…b228`), the actual shared lock paths, my revision-4 review and the instruction record.
- **Application.** `releases.apply` ran once, under the shared lease. There is no failure record, and there was no retry.
- **Independent reconciliation (mine).** I ran `releases.reconcile` on a scratch copy of the registry (`de04b0e9…db8e`), with the closed book and its readouts.
  - The result equals the saved receipt exactly: canonical digest `f9ed1531…f964`, file `2fbc42f2…b7de`.
  - Exactly 1,721 distinct reservation rows were added, totalling $523.199848.
  - The release appears as two balanced entries, `available_allowance` +$523.199848 and `donor_unused_capacity` −$523.199848. All registry entries still sum to zero.
  - The registry now has 5 claims: the 4 earlier claims with unchanged amounts, plus this one. All 364 earlier reservation rows are unchanged, and the pre-append row hash matches.
  - The closed donor keeps $26.306741 protected, with no margin released and no change to the donor.
- **Position.** Aggregate protection is now $238.845447 under the unchanged $947.203378 cap. Admitting the full $352.648716 continuation hold will bring it to $591.494163.

## Re-quote

- **Calls.** Seven unauthenticated public GETs and two OpenRouter account GETs (credits and key). No model call was made.
- **Quotes.** All 1,512 frozen slot quotes, routes, settings and bounds are unchanged.
- **Holds.** The recomputed provider holds equal the sealed minima: Google $283.325880, MiniMax $45.419272, OpenRouter $23.903564.
- **Argon.** The Standard page still shows the two-value schedule: input $2.00 or $4.00, output $10.00 or $20.00. The bound ceiling remains $4.00/$20.00.
- **OpenRouter.** After the key limit, $53.42 was available, above the $23.90 needed. This is a time-limited observation, so the launch checks it again.

## Seal

- **`SEAL.json`** (`bdf0a2db…8df1`). It is `FROZEN` and binds:
  - the exact preparation hash `da767a69…a35b`, with source pins equal to the preparation's;
  - the release receipt digest and the donor hash `0a87300b…b6b0`;
  - `cap_micro` 947203378 and the existing revision-3 `CAP_ACTIVATION.json` hash `0b4ad010…24ad`. There is no new cap activation.
  - It does not authorize a launch or a paid call.
- **`OFFLINE_SEAL_CHECK.json`** (`e08ccd17…f99e`). It was written by a single `freeze_checks` run and binds the seal, the receipt digest and the preparation.
- **Integrity.**
  - All 1,084 preparation pins verify.
  - The donor book is unchanged.
  - No `OWNER_GO.json` and no `execution/` directory exist.
- **Go materials.** I checked every fixed go field against the actual files. That includes the canonical plan `28405e9d…9090` and the file hashes of the scope (`66e84b2c…99d2`), seed state (`8e749119…e5ff`), rules and unit membership.

## Conditions for the paid go

1. **A new paid-go message.** It must contain the owner's yes/no balance confirmation: at least Google $283.33, MiniMax $45.42 and OpenRouter $23.91 available, with no competing spend.
   - `owner_evidence` is that message verbatim.
   - `go_message_at` is its actual time.
   - `claude_evidence` is this file's path and SHA-256.
2. **`OWNER_GO.json`.** It is written once with the fields from `GO_BINDINGS_NOT_AUTHORITY.json`, and no earlier go may be reused.
3. **Before running the launcher**, check:
   - AC power, with the lid open. At 23:20 the Mac was on AC power, the lid was open and memory was 44% free.
   - At least 30% free memory.
   - No other process writing to the run.
4. **Launch.** Launch once, within six hours of the go, using the reviewed detached method (double-fork/setsid, redirected streams, `caffeinate -i`, recorded PIDs).
   - All free checks run before the go is consumed.
   - Never relaunch after `execution/batch2` exists.
5. **Monitoring.** Use `monitor_copy` only: runner PID first, caffeinate PID second, scratch outside execution, intervals of at least 60 seconds. Never open the live book.
   - A pause, stop or process death goes to the owner and Claude.
   - Nothing is resent or regraded.
6. **Duration.** Expect about 4½ hours for the rest of unit 4 and units 5–6.
