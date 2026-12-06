# Batch 2 freeze check 1 (Claude), 29 November 2026

Reviewed: `work/broader-bank-v2/m5-batch2-native-r2/freeze/` (the handoff, release receipts and reconciliations, `RELEASE_CLOSEOUT.json`, `REQUOTE_FAILED.json`, `FAILURE_DIAGNOSIS.json`, `FREEZE_VERIFICATION.json` and `GO_MATERIALS.md`), together with `../CAP_ACTIVATION.json` and the allocation registry.

**Verdict:**
- **The releases and the cap are applied correctly.**
- **The freeze is incomplete:** the re-quote failed on a code defect, so no seal exists and Batch 2 cannot launch.
- **The defect is the only blocker.**
- **It must be fixed in a new revision; the releases must not be reapplied.**

## Releases and cap (verified)

I opened the registry `work/bank-v2-pilot-capacity-transfers-v1/allocation-authority.sqlite` read-only. Its sha256 is `59c47ccd…b228`, and before the freeze it was `c66e04b0…31a3`.
- **Claims.** There are 4 claims: the earlier round-2 release of $39.244548, plus the three new ones.
- **Reservations.** There are 364 in all, and every key is distinct. The new claims hold 211, 19 and 17, for $68.305098, $1.646882 and $1.473526. Nothing came from a sent call's margin.
- **Balance and integrity.** Each claim's entries sum to zero. Total available allowance is $110.670054 (= 39.244548 + 71.425506). `integrity_check` is ok.
- **`CAP_ACTIVATION.json`.** It records a cap of $947.203378, retained history of $212.538706 and the revision-2 preparation hash. It cites my revision-2 review, and the owner's message is the evidence. It contains no personal contact details.
- **The resulting position:** $212.538706 of retained history under a $947.203378 cap, leaving **$734.664672** uncommitted. That is exactly the Batch 2 ceiling, and no hold has been admitted.

## The re-quote failure

All seven public GETs succeeded. The observer then failed at `companions/bank_v2_batch2_r2/preflight.py:29` with `KeyError: 'supported_efforts'`.
- **What the data shows.** In both the earlier catalog and the fresh one, Ling's catalog `reasoning` is `{mandatory: false, default_enabled: true}`, with no `supported_efforts` field. Ling's pinned profile stores that field as `null`.
- **Why the code fails.** It indexes the absent key directly. The other three OpenRouter models match exactly.
- **This was there in revision 1, and I missed it in both reviews.**
  - The tests replace the observer with a synthetic one, so the real code had never run on a real catalog.
  - The freeze re-quote caught the defect as designed: it cost nothing, happened before any go, and nothing was sealed. Had it surfaced at launch instead, `PREFLIGHT_FAILED.json` would have blocked the launcher.
- **Nothing else fails.** I re-ran the rest offline on the saved fresh evidence, comparing "missing" as equal to null. `bind` and `check_prices` both pass:
  - Argon $4.00 / $20.00;
  - MiniMax $0.30 / $1.20;
  - every quote, route, setting and bound unchanged.

## Fix: native revision 3

Revision 3 is revision 2 plus the following. Every other file stays byte-identical, and revision 2 and its freeze record are preserved as history.

1. **The observer check.**
   - If the pinned profile value is `null`, the catalog must have no `supported_efforts` field, or a null one. Otherwise the two must be exactly equal.
   - Move the post-fetch validation into a function, and test it on both real saved catalogs (`m5-batch2-freeze-v1/prices/observation-001` and `m5-batch2-native-r2/freeze/prices`), plus synthetic mismatches.
2. **A dry run of the free checks on real files at the seal step.** After `SEAL.json` is written:
   - run `verify_preparation`;
   - reconcile the real applied receipts;
   - run every seal, cap and receipt binding check that does not need a go.

   All of it runs offline against the real files, and the receipt is saved. That way the launch is not the first time this code runs on real data.
3. **A launch retry record (recommended).**
   - After a `PREFLIGHT_FAILED.json` with the go unconsumed and no run directory, allow one new launch attempt.
   - It needs an owner-authorized retry record bound to that failure receipt's hash.
   - This turns "blocked until a new revision" into one owner decision.
4. **Bindings, with no reapplication.**
   - Revision 3 reconciles the three existing receipts.
   - A new revision-3 `CAP_ACTIVATION.json` binds the same $947.203378 cap and the same receipts to the revision-3 preparation hash. It cites the revision-2 activation record (`4b3da83d…9b36`) and uses the owner's message as evidence.
   - No new release and no cap change.

## Next

1. Codex builds revision 3 offline, with targeted tests only, and stops. Claude reviews.
2. The owner authorizes the re-quote and seal. Claude checks the seal.
3. The owner's paid go, with yes/no confirmation that Google has at least $590.44, MiniMax at least $93.62 and OpenRouter at least $50.62, with no competing spend.
