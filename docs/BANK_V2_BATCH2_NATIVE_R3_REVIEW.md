# Batch 2 native revision 3 review (Claude), 29 November 2026

Reviewed:
- `work/broader-bank-v2/m5-batch2-native-r3/`: the handoff, `CAP_ACTIVATION.json`, `PRESEAL_OFFLINE_CHECKS.json`, `EXECUTION_PREPARATION.json` and `OWNER_GO_REQUIREMENTS.md`;
- `companions/bank_v2_batch2_r3/`: a diff against revision 2, plus the new `retry.py`, `freeze_checks.py` and their tests.

Independent checks, all read-only:
- **Code changes.** Only `common.py`, `preflight.py`, `launcher.py` and `prepare.py` differ from revision 2, plus the new modules. The runtime, journal, policy, scoring, prices, transport, closeout and release code are byte-identical.
- **Data files.** All 19 data and reference files are byte-identical to revision 2: plan, rules, units, inputs, requests, templates, prices, profiles, settings, bounds, bindings, release route and proposals, minima and reconciliation.
- **Hashes.**
  - Registry: still `59c47ccd…b228`. Nothing was reapplied.
  - Revision-2 cap record: still `4b3da83d…9b36`.
  - Revision-3 cap record: `0b4ad010…24ad`. It holds the same cap ($947.203378), the same retained history ($212.538706) and the same three receipt hashes. It records no new release, no cap change and no paid authority, and it contains no personal contact details.
- **No go yet.** There is no seal, go, execution directory or retry record.
- **Tests.**
  - The revision-3 acceptance lane passes: **15 tests OK**.
  - The copied behavior modules (policy, native, boundaries, closeout, prices) all pass.
  - The copied `test_preflight` has **2 errors** (`test_all_free_checks_before_return_without_consumption` and `test_go_exact_minima_bindings_and_six_hour_age`). Their fixtures still build a revision-2 cap record without the new lineage fields. The code they test is intact, and I read the go age and minima checks in `authorize`. But those two tests guard the launch ordering, so their fixtures must be updated. Test files are not in the source pins, so the fix does not change the preparation hash.

**Verdict: signed off for the re-quote and seal**, provided the two copied tests are fixed and pass first.

## The changes

1. **Observer.**
   - When the pinned value is null, the catalog must leave `supported_efforts` out or set it to null. Otherwise the two must match exactly, in order.
   - The check is now a function shared by the live observer and the tests.
   - It is tested on both real saved catalogs, plus synthetic mismatches.
2. **Offline seal check.**
   - `check_cap_receipts` checks the revision-3 cap record, its lineage to the revision-2 record (hash-pinned) and the three reconciled receipts, which must equal both records. `check_frozen_bindings` adds the seal.
   - Launch authorization uses the same functions and refuses unless `OFFLINE_SEAL_CHECK.json` matches.
   - The pre-seal part already passed on the real files.
3. **Retry.**
   - Exactly one retry is allowed. The prior failure must have sent nothing and left the go unconsumed, with no run directory.
   - The owner record must bind the failure receipt, the preparation and the go hash, and be at most six hours old.
   - The retry is consumed, write-once and under the lease, before its free checks run.
   - It does not extend the go's age. A retry therefore has to happen within six hours of the go; after that, the package needs a new revision.

## Operational note: pinned files

The preparation pins 786 files, including 60 in `benchmark/partner_beta/` and many shared `companions/` modules. None are currently modified in the working tree. The concurrent Codex session must not edit any pinned path **from the seal until Batch 2 closes**. A change before launch fails the free checks. A change mid-run pauses the batch at the next unit boundary.

## Next

1. **The seal, once the owner authorizes it.** It makes no paid call.
   - Fix the two copied test fixtures, and run all twelve revision-3 test modules.
   - Fetch fresh public prices through the fixed observer. Stop on any change.
   - Write `SEAL.json`, then run `freeze_checks` on the real files.

   Claude checks the seal.
2. **The owner's paid go,** with yes/no confirmation that Google has at least $590.44, MiniMax at least $93.62 and OpenRouter at least $50.62, with no competing spend. The detached launch follows within six hours.
