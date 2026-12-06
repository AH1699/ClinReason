# Batch 2 native preparation revision 2 review (Claude), 29 November 2026

Reviewed:
- `work/broader-bank-v2/m5-batch2-native-r2/`: the handoff, `VERIFICATION.json`, `ACCOUNT_MINIMA.json`, `PROVIDER_RECONCILIATION.json` and `OWNER_GO_REQUIREMENTS.md`;
- `companions/bank_v2_batch2_r2/`: a line-by-line diff against revision 1, plus the new `prices.py`, `closeout.py` and their tests.

Independent checks, all read-only:
- **Tests.** I ran all eight targeted modules: **39 tests, all OK**.
- **Unchanged files.**
  - Against revision 1, `policy.py`, `scoring.py`, `releases.py` and `transport.py` are byte-identical.
  - The plan, rules, units, inputs, requests, templates, prices, profiles, bounds and release route are unchanged.
- **Revision 1 preserved.** Its `EXECUTION_PREPARATION.json` is still `7af41c7f…454f`. My revision-1 review is still `84735858…1eaf`.
- **Nothing applied.** The registry head is still `c66e04b0…31a3`. There is no seal, cap record, go or execution directory.

**Verdict: signed off.** This is the native-engineering Claude check that the future Batch 2 go must cite. All four fixes are correct.

## The four fixes

1. **A failed free check pauses instead of closing the batch.**
   - A failed unit-boundary check, resume check or claim-time price expiry writes `CHECK_FAILED.json` with partial evidence. It latches a no-send pause and drains in-flight calls. The book stays open.
   - Hard stops and a closed book still take precedence over the pause.
   - A failed resume consumes its decision and presents a new pause. The coverage and judge watermarks stay as they were, so those items have to be acknowledged again.
   - A resume is accepted only if the boundary record from its own checks carries that exact pause hash.
   - After a price failure, the retry request must equal the saved `REQUEST.json`. An expiry inside the commit rolls back with no intent.
   - An owner stop needs no network call. A genuine price change can therefore only end in a stop.
2. **Argon page.** The page must show exactly `[2.00, 4.00]`/`[10.00, 20.00]` or exactly `[4.00]`/`[20.00]`, with the same shape on both rows. Anything else refuses. The quote is unchanged.
3. **Minima.**
   - The account minima are now the incremental full hold only: **Google $590.44, MiniMax $93.62, OpenRouter $50.62**.
   - The boundary OpenRouter check uses the remaining Batch 2 reserve.
   - The reconciliation file is labelled audit-only.
4. **Closeout and detached launch.**
   - Closeout takes both leases without blocking, so it refuses while a launcher is still alive, even a paused one.
   - It binds the plan, go and book hashes. It turns unsettled intents into UNKNOWN with their full reserve, never resent and never decoded, then closes the book and writes its outputs once.
   - The launcher needs `--log-path` and redirected streams, and it records its PID. The go requirements specify AC power, `nohup`, `caffeinate -i` and an open lid.

## Notes for the freeze and launch (not blockers)

- **A. A failed launch preflight still blocks this launcher.** As before, `PREFLIGHT_FAILED.json` blocks any further launch. A retry would need a small reviewed retry record. No money is at risk.
- **B. Write-once files are flushed to disk but not renamed atomically.** If the process died while writing a capture file, closeout would refuse and need review. The window is very small.
- **C. Pause decisions.** Each pause needs an owner decision file bound to that pause's hash, at most six hours old when accepted. The three-unit checkpoint also needs my review.
- **D. Timing.** With fixes 1 and 2 in place, crossing 1 December is safe.

## Next

1. **The freeze, once the owner authorizes it.** It makes no paid call.
   - Apply the three releases in order, $71.425506 in total. Retained history becomes $212.538706.
   - Record the $947.203378 cap activation.
   - Re-quote from fresh public prices; any change stops and returns.
   - Write `SEAL.json`.

   Claude then checks the freeze.
2. **The owner's paid Batch 2 go,** citing that freeze check, with yes/no confirmation of Google ≥ $590.44, MiniMax ≥ $93.62 and OpenRouter ≥ $50.62 (OpenRouter is also checked automatically), and no competing spend.
3. **The detached launch, within six hours of the go.**
