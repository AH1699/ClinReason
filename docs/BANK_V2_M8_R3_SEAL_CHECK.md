# Batch 3 revision 3 seal — Claude check, 5 December 2026

Checked: `work/broader-bank-v2/m8-batch3-continuation-r3/` (`HANDOFF.md`) and the adapter `companions/bank_v2_batch3_r3/`.

**Verdict: the seal passes. The owner may send a paid go.**

All checks were read-only. Registry queries ran on byte copies. The adapters, the three Batch 3 packages, the hard track, `docs/`, `benchmark/partner_beta`, the live registry and the revision-6 book are byte-identical before and after my checks.

## What I verified

### Authority
- `OWNER_INSTRUCTION.json` holds the revision-3 instruction. `OWNER_GATE_FIX_INSTRUCTION.json` holds the gate-fix instruction.
- Both are verbatim and bind my reviews (`6994b7e1…5800` and `5f9d82d6…bb5`).
- Neither authorizes a paid call, go or launch.

### Code, against revision 2
- **Unchanged:** transport, storage, scoring, prices, credit, journal, rate limits, `seal`, `freeze_checks`, the copy monitor, and four test modules.
- **New:** `content_blocks.py` and `test_safety_blocks.py`.
- **Changed, exactly as reviewed:**
  - **`content_blocks.google_safety_evidence`** accepts only Google, a complete HTTP 400, strict JSON with `error.code == "safety"`, and no usage, answer, content or candidate fields.
    - `settle_http` checks it before transient and UNKNOWN handling, settling a terminal `provider_content_block` with cost `None`, so the full reserve is kept.
    - Verification re-derives the evidence from the saved capture.
  - **`policy.content_block_pauses`** blocks new claims once a route reaches 3 distinct families above the owner's watermark. The historical attempt counts as one family on the Google route.
  - **The UNKNOWN stop** now fires only for current-part attempts, so the carried revision-2 UNKNOWN cannot stop the new run. The transient counters count parts ≥ 2.
  - **Reporting.** Content-blocked slots, and the historical slot with its two reviews, are labelled "blocked by provider safety filter", with evidence.
  - **Paths, constants, the release adapter and the re-quote authority** were retargeted to revision 3.
- **The gate fix** changed only `test_safety_blocks.py`. Production sources are identical between the failed gate and the passing gate, and the current files equal the passing gate's hashes.

### Carry-forward, against the closed revision-2 book
- **History:** the 301 attempts (225 part 1, 76 part 2) equal the closed book's records on every core field.
- **Slots:**
  - the 287 accepted results equal the closed book's, with the same levels;
  - 1,186 ordinary slots are pending;
  - the 10 named recoveries and their 20 reviews are unchanged;
  - lost: the 2 `final_missing` slots with 4 dependents, and the 1 UNKNOWN with 2 dependents.
- **Plan:** every one of the 1,512 slots keeps its revision-2 core fields. The safety slot is not sendable.

### Release
- **Registry before** is `29a6ee69…7ad5`, which is revision 2's after state. **The live registry after** is `dc08bc27…8d3e`, equal to the saved after-copy. There is no `-wal` file.
- **Every earlier row is preserved.** The release added:
  - 1 claim;
  - 2 entries: ±$616.933088;
  - **2,136 reservations matching the proposal exactly** (1,188 first, 844 E8, 54 pool, and 10 + 20 + 20 named).
  - No key collides with an earlier claim.
- **No attempted slot's position was released**, including the UNKNOWN slot.
- **Budget schema:** `protected_before` $891.271369 and `protected_after` $274.338281.

### Re-quote (`REQUOTED.json` `27e384bb…a9705`)
- `PASS`: 1,512 of 1,512 rows equal the plan quotes, and the actual candidate request bounds hold. No model calls.
- Every rate is identical to revision 2's re-quote, apart from the page source hash.
- **Holds:**

  | Provider | USD |
  |---|---:|
  | Google | 479.778080 |
  | MiniMax | 78.096878 |
  | OpenRouter | 43.403426 |
  | **Total** | **601.278384** |

- **OpenRouter credit:** $50.994886 observed, with no warning. It is advisory.

### Seal
- **`EXECUTION_PREPARATION.json`** (`0ac01052…2fbe`): all **4,188** pins verify.
  - That includes all 2,816 revision-2 pins with unchanged hashes, all 40 revision-3 code files and both of my revision-3 reviews.
  - Its plan digest recomputes.
- **`SEAL.json`** (`bc90120d…c4f0`): `FROZEN`. It binds the preparation, the release-receipt digest, the re-quote and the cap. All authority flags are false.
- **`OFFLINE_SEAL_CHECK.json`** (`82f4b217…ec3b`): `PASS`, with 0 network and 0 paid calls.
- **`GO_BINDINGS_NOT_AUTHORITY.json`** (`9a186a77…49fb`):
  - every authority field is null;
  - it holds the Google and MiniMax minima only;
  - its preparation, plan and seal hashes match.
- **No go exists yet.** There is no `OWNER_GO.json` and no `execution/` directory.

### Tests
- **Gate:** 105 of 105 passed before the freeze (`TEST_GATE.json` `325ae9a8…e202`).
- **My rerun after the seal:** 103 of 105. The same two `test_package` tests that assert "nothing sealed yet" now fail by design, as in revision 2.

## Budget at the go

| Item | USD |
|---|---:|
| Cap | 1,050.000000 |
| Protected now | 274.338281 |
| New maximum hold | 601.278384 |
| Aggregate after admission | 875.616665 |
| Headroom after admission | 174.383335 |
| Forecast, with conservative recovery reserves | 108.195058 |

## Paid-go conditions

These are the same as revision 2's (`docs/BANK_V2_M8_R2_SEAL_CHECK.md`), with these values:

1. **Balances.** The owner's yes/no:
   > "At the time of this paid go, are at least Google $479.78 and MiniMax $78.10 available for the entire revision-3 continuation, with no competing spend, and do you confirm the sealed Batch 3 recovery rule and main-then-Ling order?"

   OpenRouter figures are information only.
2. **Build `OWNER_GO.json` once** from `GO_BINDINGS_NOT_AUTHORITY.json`:
   - set exactly the five true fields;
   - include the entire go message verbatim, with its actual time;
   - set `claude_evidence` to this file and its SHA-256;
   - include no contact details.
3. **Launch once, within six hours.**
   - AC power, lid open, at least 30% free memory, no other writer.
   - Use the detached double-fork method, record the PIDs and the log path, and stop on `PREFLIGHT_FAILED` with no retry.
4. **No edits to pinned files while the run is live.** That includes any commit or checkout that changes working files. A push from an existing commit is read-only and allowed, but none is planned.
5. **Monitor** with `companions.bank_v2_batch3_r3.monitor_copy` only, at intervals of at least 60 seconds. Report at the unit-3 checkpoint, any pause or stop, the main-to-Ling handover, process death and completion. Never place a decision.
6. **Expected pauses, not failures:**
   - the unit-3 checkpoint;
   - a 4th lost Ling EN answer;
   - content blocks on one route across 3 distinct families (the Google route starts at 1);
   - a judge pause.

   Ling's 10th transient reply ends Ling answers and drains reviews.
7. **The unit-3 resume** needs my checkpoint review and the owner's decision, with `source_identity_accounting_ok: true`, `verified_prompt_rubric_defect: false` and `unresolved_flags: []`.

This check authorizes no launch by itself. The owner's paid go does.
