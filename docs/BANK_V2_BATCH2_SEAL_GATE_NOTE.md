# Batch 2 seal test gate: correction (Claude), 29 November 2026

This note follows `work/broader-bank-v2/m5-batch2-native-r3/seal-attempt-1/`. Codex stopped correctly: my revision-3 review (`183f89f1…be97`) required **all twelve** modules to pass, and three groups cannot pass in the applied state.

**That gate was my error.** Codex's revision-3 handoff had already said that the copied revision-2 package and release tests assume the registry before the releases were applied. I did not run those two modules before writing "all twelve".

## What I verified

- **The fixture edit.** It changes only the two named `test_preflight` methods, through a new helper, and adds no assertion changes. Test files are not pinned, so the preparation hash stays `364af3a8…a5ee`.
- **The 9 modules that should pass do pass: 43 tests OK.** They are `test_observer_r3`, `test_freeze_r3`, `test_retry_r3`, `test_policy`, `test_native`, `test_boundaries`, `test_closeout`, `test_prices` and `test_preflight`, including both updated tests.
- **The three groups that fail, and why.**
  - **`test_releases`, 6 errors.** Each test copies the real, already-applied registry and tries a fresh application, and the adapter refuses with `Existing donor intent: reconcile only, never retry`. That is the safeguard working. The application path has been used once and will never run again. It was tested on disposable copies before the real application. The reconcile path is covered on real files by `test_package_r3` and the seal-step `freeze_checks`.
  - **The copied `test_package`, 1 error and 1 failure.** It expects revision 1's `ACCOUNT_MINIMA.json` and the pre-release registry hash `c66e04b0…`. `test_package_r3` replaces it.
  - **`test_package_r3`, 1 failure.** Its list of files allowed to differ from revision 2 does not yet include the authorized edit to `test_preflight.py`.

## Corrected gate

1. **Retire** the copied `test_releases` and `test_package` as historical pre-application tests. Leave their bytes unchanged and record the reason in the gate receipt. Do not skip or delete them.
2. **Update one expectation in `test_package_r3`:** add `test_preflight.py`, the authorized unpinned fixture edit, to its allowed-diff set. Every production-source preservation check stays as it is.
3. **The gate is the ten remaining modules:** the nine above plus `test_package_r3`. All must pass before any fetch.
