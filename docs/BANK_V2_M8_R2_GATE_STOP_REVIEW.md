# Batch 3 revision 2 test-gate stop and blind-solve receipt — Claude review, 4 December 2026

Reviewed:
- `work/broader-bank-v2/m8-batch3-continuation-r2/review-fix-receipts/`:
  - `HANDOFF.md` `c939b51b…7541`;
  - `STOP_RECEIPT.json` `166d2145…f5e5`;
  - `PORTED_GATE_002.json` `a8696700…c56fc`.
- `TEST_PORT_CHANGES.md` `eb546e1f…cd67`, `PERMANENT_MISSING.json` `5f86df9a…94ba`, `AMENDMENT.md` `983bb3de…d1ed`, `OWNER_CONDITIONAL_FREEZE_AUTHORIZATION.json` `2e6f8497…7b78`.
- `~/ht-blind-solve/` (outside the repository) and the solver session's local Codex log.

All checks were read-only. The adapters, both Batch 3 packages, the hard track, `docs/`, the live registry and the revision-6 book are byte-identical before and after.

## Part A — the test-gate stop

**Verdict: the stop is correct.** It is the stop condition my package review set: a ported test exposed a runtime gap that needs code beyond change 1.

**I missed this in my package review.** I listed `requote` and `freeze_checks` among the changed modules but did not flag that both are now four-line placeholders that refuse to run. Revision 2 therefore has no code that can perform the free re-quote, the offline seal check or the seal. The owner's conditional authorization assumed that code existed.

**My rerun** (sockets blocked, the same 14 modules): 83 executions, 80 pass, 2 errors, 1 failure, 0 skips. This matches `PORTED_GATE_002.json`.
- **The 2 errors** are both `test_requote`. `requote.py` has no `WORK` or `run()`. `freeze_checks.py` is the same placeholder (`a1e115b6…7b3`).
- **The failure** (`test_classification_and_scores_unchanged`) is a defect in the new test, not in the code. `report()` adds per-judge `attempts` provenance on top of `scoring.report()` rows. M8 does the same (`bank_v2_batch3_m8/native.py:294`; r2 `native.py:353`). Scores and states are unaffected.

**Change 1 is implemented correctly.**
- `PERMANENT_MISSING.json`, `report()` (both views) and `AMENDMENT.md` carry the two historical labels and the exact disclosure sentence.
- **One refinement.** `missing_answer_cause` labels a recovery attempt that ends in `final_missing` as "provider failure". Under the rule in my package review, any prospective `final_missing` is "no final answer", including after a recovery. Only transient, unknown or content-block outcomes on a recovery, and the Ling transient limit, are provider failures. This changes labels only.

**Change 2 is implemented.** The eleven M8 modules are ported. `TEST_PORT_CHANGES.md` lists each fixture or expectation change with a reason, and the reasons follow the amendment.

**The optional cross-checks are restored.** They cover family bytes, compilation bindings, unit membership and candidate-request digests.

**Nothing irreversible happened.** No release, price fetch, re-quote, seal, go or execution directory exists. Protection is still $957.283674 under the $1,050 cap.

### Authorized next step (with the owner's instruction)

A bounded engineering step, modelled on the sealed M8 freeze path:
1. **`requote.run()`.** One free re-quote, with no retry:
   - gated on the owner's instructions and this review;
   - credentials, public prices, price freshness (hard), OpenRouter credit (advisory);
   - all 1,512 plan quotes unchanged, plus the actual candidate request size bounds;
   - hold $638.460280, fitting under the cap after the release;
   - `REQUOTED.json` on a pass, or `REQUOTE_FAILED.json` and stop.
2. **`freeze_checks.check()`.** Port the M8 offline real-file seal check.
3. **Preparation, seal and go bindings.** After a passing re-quote, produce the source-pinned preparation, `SEAL.json`, the offline seal check and `GO_BINDINGS_NOT_AUTHORITY.json`, as in M8:
   - Google and MiniMax minima only;
   - every owner and Claude go field null.
4. **Fixes:**
   - Correct `test_classification_and_scores_unchanged`. Remove only `judges[*]['attempts']`, compare the rest exactly, and assert the provenance is present.
   - Apply the label refinement above, with a test.
5. **Gate.** All ported, existing and new tests must pass with sockets blocked. Change no fixture beyond `TEST_PORT_CHANGES.md` unless the change is listed with a reason. **If anything fails, stop before the release.**

Only after the gate passes, under the owner's conditional authorization:
- apply the reviewed release once (2,322 rows, $685.469313);
- then run the one free re-quote;
- then seal.

Stop for my seal check. The seal check reviews the new code together with the seal.

## Part B — blind-solve receipt

**Verdict: the blind solve is valid. The authoring session may compare it with the keys.**
- **Output.** `~/ht-blind-solve/solver-output/DECISIONS.json` is `69f8e3e94a27b0388df747f6a62a3b8d97ca91eb525677a9db1938172c186bb3`, and `HASHES.json` is `f4a4452f…0dfd`.
  - All 27 hashes in `HASHES.json` verify.
  - There are 24 entries, `case-01` to `case-24` in order, each with exactly the seven requested fields.
- **Packet.** All 26 files are byte-identical to `hard-track/blind-packet-v1/`. The manifest is `c2b79f86…125f`.
- **Isolation**, from the solver's own Codex log, `rollout-2026-12-04T20-50-57-01a243e5…jsonl`:
  - It started in a new session at 20:50:59 EST and finished at 20:54:35 EST.
  - Its working folder was `~/ht-blind-solve`. The sandbox was workspace-write with network access off.
  - It loaded no `AGENTS.md`, and the log never mentions the project, the hard track or the map.
  - It made exactly six tool calls: list and read `packet/` (four calls), write `DECISIONS.json`, and hash the outputs. It read nothing outside `packet/`.
- **Confidence.** The solver reported high confidence on 23 cases and medium on 1. It listed other defensible actions on 6 cases and ambiguities on 18. Every one of those needs a recorded resolution.

### What the comparison must do (spec 5.2)
1. Copy the two output files into the repository unchanged, and verify their hashes against this review.
2. Unblind with `MAP.json` only after that.
3. For each family, compare the solver's decision, other defensible actions and ambiguities with the key: the decisive functions, accepted alternatives and applicability table.
4. Record one resolution per difference:
   - agree;
   - accept both;
   - fix the key;
   - rewrite the case;
   - keep the key.
5. Give the case row or pinned source behind each resolution. **"The solver chose it" is never a reason** (keys are never tuned to the solver's success).
6. Resolve every listed ambiguity: already stated (cite the row), immaterial (say why), or needs an edit.

This review authorizes no paid call, go or launch.
