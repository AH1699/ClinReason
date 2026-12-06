# Batch 2 continuation, revision 6 — seal check (Claude), 30 November 2026

Reviewed:
- `work/broader-bank-v2/m5-batch2-continuation-r6/seal-attempt-1/`: the instruction, fix diffs and receipts, test receipt, release authorization and receipts, reconciliation, re-quote, OpenRouter observation and go materials;
- `preparation-history/003/`, `EXECUTION_PREPARATION.json`, `SEAL.json` and `OFFLINE_SEAL_CHECK.json`;
- the registry, reconciled on a scratch copy.

All checks were read-only or ran in scratch.

**Verdict: the seal check passes.**
- The required fix is correct.
- The release is applied and reconciles.
- Revision 6 is sealed.

A paid go may now be given under the conditions below.

## The required fix

- **Saved copies.** The old `rate_limits.py` and `test_unavailable.py` in `preparation-history/003/` hash to the pins of the preparation I reviewed (`20b62067…97f1`). That preparation is also saved there unchanged.
- **Pins.** The new preparation (`e68c298d…59df`) changes exactly two pins, `rate_limits.py` and `test_unavailable.py`, and no other field. All 1,523 pins verify against the files on disk.
- **The production change** is exactly two lines in the 5xx branch of `rate_limits.evidence`. The recursive `model` comparison is gone.
  - The top-level model rule, shared with 429, still applies.
  - The top-level answer-key check, the any-depth usage/token exclusion and the any-depth content-key exclusion are unchanged.
  - The 429 path is unchanged.
- **The new tests** use revision 5's real OpenRouter Ling 429 capture, after checking its pinned hashes:
  - with only its status changed to 502 and to 503, it qualifies as `provider_unavailable`;
  - a conflicting top-level model, or a nested `content` key, still returns `None`.
- **My own check.** I ran all four named real captures through the fixed predicate:
  - at their real status, they give `rate_limited` three times and `provider_unavailable` once (the Google 503);
  - re-statused to 500, 502, 503 or 504, every one is `provider_unavailable`. That includes both OpenRouter-routed bodies, the Ling and the GLM/Z.AI ones.
- **Tests.**
  - Codex's receipt: 49 cases pass across `test_runtime`, `test_rate_limits`, `test_unavailable`, `test_envelopes` and `test_package`, run before the release.
  - My rerun, with sockets blocked: 53 cases pass across `test_runtime`, `test_rate_limits`, `test_unavailable`, `test_envelopes`, `test_guards`, `test_preflight` and `test_monitor`.
  - The package and work tree are byte-identical before and after my run, and the registry is unchanged.
  - I did not rerun `test_package` or `test_releases`, because they assert the pre-release registry state.

## Release

- **Application.** `releases.apply` ran once at 11:05 EST under both shared locks. There was no failure, crash or retry.
  - The authorization binds the owner's verbatim instruction (message time 11:01 EST), my review, the proposal `f0ff7028…175ece` and registry head `ec304696…fad`.
  - It contains no personal contact details.
- **My reconciliation** used a scratch byte copy of the registry (`93cec72c…b1c4`) and my copy of revision 5's closed run.
  - `releases.reconcile` returns exactly the saved receipt: digest `a6ff3117…1cffb`, file `95046ebe…8148`.
  - The registry gained exactly 638 distinct reservation rows totalling $189.018811 under one new claim, plus one balanced entry pair. All entries still sum to zero, and there are no duplicate keys.
  - All 3,178 earlier reservation rows, 12 entries and 6 claims are unchanged.
- **Position.**
  - $13.426317 stays protected for the donor: known cost $12.791417 plus UNKNOWN and rate-limit reserves of $0.634900. No sent-call margin was released.
  - Aggregate protection is $256.963755 under the unchanged $947.203378 cap.
  - The full $106.523997 hold would bring it to $363.487752.

## Re-quote and seal

- **Re-quote.** A free observation at 11:06 EST found every value unchanged:
  - all 1,512 quotes equal the plan's;
  - routes, settings, bounds and the recovery budget are unchanged;
  - the provider holds are Google $81.953300, MiniMax $15.688718 and OpenRouter $8.881979;
  - Argon's two-value schedule is unchanged, with the $4/$20 ceiling.

  The observation made 7 public GETs and the 2 OpenRouter account GETs. OpenRouter showed $52.27 available after the key limit. No model call was made.
- **`SEAL.json`** (`e98c90e3…0bba`). It is `FROZEN`. Every hash it binds equals the actual file:
  - the preparation and its 1,523 source pins;
  - the release receipt digest and the reconciliation;
  - the fix, test, re-quote and OpenRouter receipts;
  - the owner instruction and my review;
  - the donor `a63404ad…0624`, cap 947203378 and the existing revision-3 cap activation `0b4ad010…24ad`.

  There is no new cap activation, and the seal does not authorize a launch or a paid call.
- **`OFFLINE_SEAL_CHECK.json`** (`7694e1c0…fd8a`). A single `freeze_checks` run at 11:07 EST wrote it, with exit 0. It binds the seal, receipt, preparation and cap activation, with no network or paid calls.
- **Go fields.** Every fixed field in `GO_BINDINGS_NOT_AUTHORITY.json` equals the actual files: the preparation, seal, receipt digest, canonical plan, rules, unit membership, scope, seed, donor and cap activation. The minima and the hold are exact. The owner and Claude fields are unset.
- **Clean state.** No `OWNER_GO.json` and no `execution/` exist. No new file contains personal contact details.

## Conditions for the paid go

1. **A new paid-go message.** It must contain the owner's yes/no balance confirmation: at least Google $81.96, MiniMax $15.69 and OpenRouter $8.89, with no competing spend.
   - `owner_evidence` is that message verbatim.
   - `go_message_at` is its actual time.
   - `claude_evidence` is this file's path and SHA-256.
2. **`OWNER_GO.json`.** It is written once from `GO_BINDINGS_NOT_AUTHORITY.json`, and no earlier go may be reused.
3. **Before running the launcher**, check:
   - AC power, with the lid open. At 18:59 EST the Mac was on AC power and memory was 50% free.
   - At least 30% free memory.
   - No other writer.
4. **Launch.** Launch once, within six hours of the go, using the reviewed detached method.
   - The fresh public price and OpenRouter account checks run before the go is consumed.
   - The run is never relaunched once `execution/batch2` exists.
5. **Monitoring.** Use `monitor_copy` only. Report any pause, stop, process death or completion to the owner and Claude.
   - Never place a decision without the owner.
   - Never resend or regrade outside the sealed recovery rule.
6. **Duration.**
   - Expect about 1¾–2 hours for unit 6.
   - The recovery phase then adds at least 15 minutes after the last transient reply, plus its free boundary check.
   - Each qualifying 429 or 5xx pauses its provider for 5 minutes.
