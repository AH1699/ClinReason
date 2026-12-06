# Batch 2 continuation, revision 5 — seal check (Claude), 30 November 2026

Reviewed:
- `work/broader-bank-v2/m5-batch2-continuation-r5/seal-attempt-1/`: the instruction, fix diffs and test receipt, release authorization and receipts, reconciliation, re-quote, OpenRouter observation and go materials;
- `preparation-history/002/`, `SEAL.json` and `OFFLINE_SEAL_CHECK.json`;
- the registry, reconciled on a scratch copy.

All checks were read-only or ran in scratch.

**Verdict: the seal check passes.** The required fix is correct, the release is applied and reconciles, and revision 5 is sealed. A paid go may now be given under the conditions below.

## The required fix

- **Saved copies.** The old `native.py` and `test_runtime.py` saved in `preparation-history/002/` hash to the pins of the preparation I reviewed (`b4eb997d…a2af`).
- **Pins.** Against that preparation the new manifest (`975e9ff4…2f50`) changes exactly two pins, `native.py` and `test_runtime.py`, and no other field.
- **The `native.py` change** is exactly four lines.
  - Every candidate claim, ordinary or recovery, requires `digest(original_request_view(request))` to equal the pinned candidate digest.
  - `verify()` checks the same thing for every candidate attempt.
- **The new test.** It changes a disposable candidate source after preparation and proves the claim is refused before any intent, with the book bytes unchanged.
- **Named slot.** The revision-4 request for the named GLM slot still matches its pinned digest, so its one recovery passes the restored check.
- **My rerun.** 29 cases from `test_runtime`, `test_rate_limits` and `test_envelopes` pass.
  - I did not rerun the package and release tests, because they verify the pre-release registry state, which has now changed by design.
- **Pins.** All 1,366 pins verify.

## Release

- **Application.** `releases.apply` ran once, under both shared locks, with no failure record. The authorization binds my revision-5 review and the owner's verbatim instruction at 00:44:49 EST, and contains no personal contact details.
- **My reconciliation (scratch copies of the registry and revision 4's closed run).**
  - The result equals the saved receipt: digest `bb1ca8ab…9a82`, file `88687730…3172`.
  - The registry (`ec304696…fad`) gained exactly 1,093 distinct rows totalling $314.513257, plus one balanced entry pair. All entries still sum to zero.
  - All 2,085 earlier reservation rows and the 5 earlier claim amounts are unchanged.
- **Position.**
  - $4.691991 stays protected for the donor, and no sent-call margin was released.
  - Aggregate protection is $243.537438 under the unchanged $947.203378 cap.
  - The full $292.860094 hold would bring it to $536.397532.

## Re-quote and seal

- **Re-quote.** A free observation at 00:53 EST found every value unchanged:
  - all 1,512 quotes, routes and bounds;
  - the provider holds (Google $226.691380, MiniMax $42.558898, OpenRouter $23.609816) and the $292.860094 total;
  - Argon's two-value schedule, with the $4/$20 ceiling.

  OpenRouter showed $53.10 available after the key limit. No model call was made.
- **`SEAL.json`** (`ec7abadf…c356`). It is `FROZEN` and binds the new preparation hash with identical source pins, the release receipt digest, the donor `cf038708…6177`, cap 947203378 and the existing revision-3 cap activation `0b4ad010…24ad`. There is no new cap activation, and it does not authorize a launch or a paid call.
- **`OFFLINE_SEAL_CHECK.json`** (`95fb8b72…ee37`). It was written by a single `freeze_checks` run and binds the seal, receipt and preparation, with no network or paid calls.
- **Go fields.** All bound fields equal the actual files: preparation, seal, receipt, scope, seed, rules, units, canonical plan, donor and cap activation. The minima and the hold are exact. The owner and Claude fields are unset, and no `OWNER_GO.json` or `execution/` exists.

## Conditions for the paid go

1. **A new paid-go message.** It must contain the owner's yes/no balance confirmation: at least Google $226.70, MiniMax $42.56 and OpenRouter $23.61, with no competing spend.
   - `owner_evidence` is that message verbatim.
   - `go_message_at` is its actual time.
   - `claude_evidence` is this file's path and SHA-256.
2. **`OWNER_GO.json`.** It is written once from `GO_BINDINGS_NOT_AUTHORITY.json`, and no earlier go may be reused.
3. **Before running the launcher**, check:
   - AC power, with the lid open. At 00:58 the Mac was on AC power, the lid was open and memory was 46% free.
   - At least 30% free memory.
   - No other writer.
4. **Launch.** Launch once, within six hours, using the reviewed detached method. All free checks run before the go is consumed, and the run is never relaunched once `execution/batch2` exists.
5. **Monitoring.** Use `monitor_copy` only. Report any pause, stop, process death or completion to the owner and Claude.
   - Never place a decision without the owner.
   - Never resend or regrade outside the sealed recovery rule.
6. **Duration.**
   - Expect about 4–4½ hours for the rest of unit 4 and units 5–6.
   - The recovery phase then adds at least 15 minutes, plus its free boundary check.
   - Each rate limit pauses its provider for 5 minutes.
