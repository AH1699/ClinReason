# Batch 3 revision 2 seal — Claude check, 5 December 2026

Checked: `work/broader-bank-v2/m8-batch3-continuation-r2/` (`freeze-path-receipts/HANDOFF.md`) and the adapter `companions/bank_v2_batch3_r2/`.

**Verdict: the seal passes. The owner may send a paid go.**
- The missing freeze path is built as authorized.
- The reviewed release was applied exactly once.
- The single free re-quote passed with every quote unchanged.
- The seal binds the reviewed sources.

All checks were read-only. Registry queries ran on byte copies. The adapters, both Batch 3 packages, the hard track, `docs/`, the live registry and the revision-6 book are byte-identical before and after my checks.

## What I verified

### Authority
- `OWNER_FREEZE_PATH_INSTRUCTION.json` (`f74066b5…20ab`):
  - carries the owner's instruction verbatim;
  - binds my gate-stop review (`4f20ecfe…ed73`) and the conditional authorization (`2e6f8497…7b78`);
  - allows exactly one free re-quote and requires the test gate;
  - authorizes no paid call, go or launch.
- `requote.verify_authority` checks all of this. It also checks that the sources equal the hashes recorded by the passing gate, so the code cannot change after the gate.

### Code
Against `preparation-history/before-freeze-path/`, only these files changed:
- `requote.py`: one attempt, written once.
  - It refuses if `REQUOTED.json`, `REQUOTE_FAILED.json`, `requote-01/`, a seal, a go or `execution/` exists.
  - It requires the applied release to reconcile with `RELEASE_RECEIPT.json`.
  - Price freshness is hard; OpenRouter credit is advisory.
  - All 1,512 quotes and the actual candidate request bounds must be unchanged, and the hold must equal $638.460280 and fit under the cap.
- `freeze_checks.py`: the M8 offline check, now write-once.
- `seal.py` (new): writes `SEAL.json`, runs the offline check and writes `GO_BINDINGS_NOT_AUTHORITY.json`, with every authority field null.
- `finalize_preparation.py`: supersedes only the preserved prior preparation (`99e9eeb3…4263`).
- `native.py`: the label refinement only. A recovery that ends in `final_missing` is now "no final answer". Classification and scoring are unchanged.
- Tests:
  - `test_reporting_causes` now drops only the M8 judge `attempts` provenance and asserts that it is present.
  - `test_requote` was adapted to the new authority.
  - `test_freeze_path.py` adds eight offline tests.

### Release
- **Registry before** is `d5ba2b67…95f6`, the registry I reviewed. **The live registry after** is `29a6ee69…7ad5`, equal to the saved after-copy. There is no `-wal` file.
- **Every earlier row is preserved.** The release added:
  - 1 claim;
  - 2 entries: +$685.469313 available allowance and −$685.469313 donor unused capacity;
  - **2,322 reservations matching the reviewed proposal exactly** by slot, kind, amount and key: 1,288 first, 1,007 E8 and 27 pool.
  - No reservation key collides with an earlier claim.
- **Protection is now $271.814361.** That is $264.182137 from earlier batches plus $7.632224 retained from stop 1, under the $1,050 cap.

### Re-quote (`REQUOTED.json` `6423654a…63be`)
- `PASS`: 1,512 of 1,512 rows equal the plan quotes, and the actual candidate request bounds hold.
- It made 7 public GETs and 2 OpenRouter account GETs, and no model calls.
- **Prices.** Every rate is identical to M8's passed re-quote. Only the observation times and the MiniMax page's source hash differ.
- **Holds:**

  | Provider | USD |
  |---|---:|
  | Google | 508.377220 |
  | MiniMax | 81.217286 |
  | OpenRouter | 48.865774 |
  | **Total** | **638.460280** |

  - Aggregate after admission is $910.274641, leaving $139.725359 under the cap.
- **OpenRouter credit:** $51.240804 observed against the $48.865774 hold, with no warning. It is advisory and will be observed again at admission.

### Seal
- **`EXECUTION_PREPARATION.json`** (`807a45d0…d633`): all **2,816** pins verify.
  - That includes all 1,130 M8 pins with unchanged hashes and all 2,666 earlier r2 pin paths. The 8 that changed are the review-fix and freeze-path edits.
  - It pins all 38 r2 code files, my three r2 reviews and the release and re-quote evidence.
  - Its plan digest recomputes, and the confirmed minima are Google and MiniMax only.
- **`SEAL.json`** (`e8449ad6…fc35`): `FROZEN`.
  - Its pins equal the preparation's.
  - It binds the preparation file hash, the release-receipt digest (`92e13db0…1c51`), the cap activation and the re-quote.
  - All three authority flags are false.
- **`OFFLINE_SEAL_CHECK.json`** (`5374e549…c652`): `PASS`, with 0 network and 0 paid calls. Its hashes match the files.
- **`GO_BINDINGS_NOT_AUTHORITY.json`** (`63b04584…b77b`):
  - all eight owner/Claude fields are null;
  - it holds the Google and MiniMax minima only;
  - its plan digest and preparation, seal and rules hashes match.
- **No go exists yet.** There is no `OWNER_GO.json` and no `execution/` directory.

### Tests
- **Codex's gate:** 91 of 91 pass with sockets blocked (`TEST_GATE.json` `249bd953…900f`).
- **My rerun after the seal:** 89 of 91. The two `test_package` tests assert that no seal or release exists yet, so they now fail by design, as the handoff disclosed. All other 89 pass.
- **Future reruns** should expect those two, or exclude them. They are not runtime defects.

## Budget at the go

| Item | USD |
|---|---:|
| Cap | 1,050.000000 |
| Protected now | 271.814361 |
| New maximum hold (main + Ling, including all recovery reserves) | 638.460280 |
| Aggregate after admission | 910.274641 |
| Headroom after admission | 139.725359 |
| Forecast: ordinary / with conservative recovery reserves | 89.015780 / 114.562076 |

## Paid-go conditions

1. **Balances.** The owner's yes/no, with this wording (it replaces the older text in `OWNER_GO_REQUIREMENTS.md`):
   > "At the time of this paid go, are at least Google $508.38 and MiniMax $81.22 available for the entire revision-2 continuation, with no competing spend, and do you confirm the sealed Batch 3 recovery rule and main-then-Ling order?"

   OpenRouter figures are information only.
2. **Building the go.** Build `OWNER_GO.json` once from `GO_BINDINGS_NOT_AUTHORITY.json`:
   - set exactly the five true fields;
   - put the entire paid-go message, verbatim, in the evidence field, with its actual time;
   - set `claude_evidence` to this file and its SHA-256;
   - include no personal contact details.
3. **Machine conditions.**
   - Launch once, within six hours of the go message.
   - AC power, lid open, at least 30% free memory, and no other writer to the run or the registry.
4. **Launch.**
   - Use the documented detached method (double fork with `setsid`, `caffeinate -i`, stdin from `/dev/null`).
   - Record the wrapper, Python and `caffeinate` PIDs and the log path.
   - On `PREFLIGHT_FAILED`, stop and report. There is no automatic retry.
5. **No source edits while the run is live.** The run re-verifies all 2,816 pins at every boundary. These include the shared `benchmark/partner_beta` modules. Any edit to a pinned file stops the run, so no other work may touch the repository's pinned code until the run closes.
6. **Monitoring.**
   - Use `companions.bank_v2_batch3_r2.monitor_copy` only, at intervals of at least 60 seconds. Never open the live book.
   - Report at the unit-3 checkpoint, at any other pause or stop, at the main-to-Ling handover, on process death, and on completion.
   - Never place a decision automatically.
7. **The unit-3 resume** requires my checkpoint review and the owner's decision, with `source_identity_accounting_ok: true`, `verified_prompt_rubric_defect: false` and `unresolved_flags: []`.
8. **Expected pauses.**
   - **Ling EN coverage.** Ling EN already has 2 lost answers. A 4th lost Ling EN answer pauses the run for an owner decision. That is a pause, not a stop.
   - **Ling's 10th transient reply** in the Ling phase ends Ling answers and drains reviews. That is designed behaviour, not a failure.

This check authorizes no launch by itself. The owner's paid go does.
