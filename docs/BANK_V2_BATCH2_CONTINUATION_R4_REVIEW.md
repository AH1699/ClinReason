# Batch 2 continuation, native revision 4 — offline review (Claude), 29 November 2026

Reviewed:
- `companions/bank_v2_batch2_r4/`, all 27 modules, including the source diff against revision 3;
- `work/broader-bank-v2/m5-batch2-continuation-r4/`: the handoff, design, plan, scope, seed state, carried state, permanent-missing list, release proposal, budget, go requirements, preparation manifest and test receipts;
- a byte copy of revision 3's closed book (`0a87300b…b6b0`, identical to the live file).

All checks were read-only or ran in scratch. Nothing was fetched, released, sealed or sent.

**Verdict: revision 4 passes.**
- The scope, carried state and release proposal match the closed book exactly.
- The memory fix works, both on Codex's synthetic data and on the real plan.
- Every frozen rule is unchanged.

The package is ready for the owner-authorized release and the seal.

## Scope (independently derived from the closed book)

- **Sendable slots.** I derived the sendable set myself: slots with no attempt, closed as `undispatched_at_close`, whose answer is already accepted or is itself sendable. That gives **725 slots: 238 answers and 487 reviews**.
  - It is exactly `PLAN.json`'s `sendable_slot_ids`.
  - By unit: the rest of unit 4 has 70 answers and 151 reviews; units 5 and 6 have 84 answers and 168 reviews each.
- **Saved-answer reviews.** 11 reviews (4 Google, 7 MiniMax) cover 7 unit-4 answers that were accepted but whose reviews were never sent.
  - I recompiled all 11 with revision 3's own `compile_review`, using the closed book's saved answers and the original reference prices and timestamp. All 11 equal the prepared files and bind the saved answer hash.
- **Never-sent but unsendable.** The only such slots are the 6 reviews whose answer is UNKNOWN or `final_missing`. With every UNKNOWN and the residual reject, they are listed as permanently missing.
- **Plan and frozen files.**
  - All 1,512 slot specifications are field-for-field identical to revision 3's plan.
  - `RULES`, `UNIT_MEMBERSHIP`, `INPUTS` and `EXECUTION_BINDINGS` are byte-identical.
  - So are 7 modules: `journal`, `policy`, `prices`, `retry`, `scoring`, `transport` and `__init__`.
- **Candidate requests.** All 238 copies are byte-identical to the pinned freeze-v1 requests and match the bound digests.
- **No resend.** Every identity of all 799 prior attempts is in `historical_blocked_identities`. None of the 249 new requests (238 answers plus the 11 prepared reviews) hits a blocked identity.

## Carried state

- **History.** 799 records, completion order 1–799. They match the closed book field by field: outcome, cost, transport flag, capture hashes, request identities and request digest.
  - New completions continue at order 800, so the judge windows and the transport streams continue without reset.
- **Slots.** Every non-sendable slot is unchanged.
  - The seed keeps answer text only for the 7 parents that the 11 saved-answer reviews need, and each matches the closed book.
  - The other 256 saved answers stay in the closed book and in revision 3's readout.
- **Guards** (checked on a scratch book built from the real plan and seed).
  - Coverage losses: Ling ZH 2 of 36 and MiniMax ZH 1 of 36; the pause comes at the 4th loss.
  - MiniMax transport UNKNOWNs: 1 of 3.
  - Judge windows: Google 258 and MiniMax 256 completed, with 0 residual and 0 unscored in each latest 50.
  - The checkpoint is passed and is not repeated. There are no stop reasons, and nothing blocks dispatch.
- **The three closeout UNKNOWNs** are left out of the stop-rule inputs only. These are the in-flight calls classified at closeout: Ling ZH, MiniMax ZH and one Google review.
  - Without this, a continuation of a closed book could never start.
  - They keep their classification, full reserves and no-resend identities, and they still appear in the report.
  - Any new UNKNOWN in the continuation still stops the run at once.
  - This interpretation is disclosed in `DESIGN.md`, which the preparation pins.
- **Forecast stop.** It stays at the original full-batch $160.118976, and it counts the $25.534045 already known.

## Memory engineering

- **Storage.**
  - Large immutable values sit in content-addressed files. These are requests, answers, bindings, history, raw reviews, receipts, accounting and captures.
  - Each file is fsynced and hard-linked without overwrite, then verified before its reference can commit.
  - Journal rows carry hash/length references and small identity indexes.
- **Code paths.**
  - Snapshots and transaction deep copies never load the stored values, and no externalized value is modified in place anywhere.
  - Duplicate detection uses the slim identity index.
  - Verification replays the slim events, checks every referenced object, and compares each identity index with its stored request.
- **Same synthetic data (800 attempts, my run).**

  | | Revision 3 | Revision 4 |
  |---|---:|---:|
  | Book | 315 MB | 12.5 MB |
  | Peak memory (RSS) | 1.04 GB | 124 MB |
  | Five loops | 3.4 s | 0.5 s |

  Codex measured 924 MB for revision 3. The fixture hash matches Codex's receipt.
- **Real plan and seed (scratch book).** The book was 11.5 MB at creation. Peak memory was 160 MB, including building the book, five control loops, the report, verify and close.
- **Launcher.** Its control flow is unchanged from revision 3. Only the two file writes now go through the content-addressed store.
- **Launch memory check.** The free check refuses below 30% free memory, read from `memory_pressure`, before the go is consumed.
- **Limit.** None of this proves what caused the original segfault. It does remove the near-1 GB parse-and-copy pattern that was running when the crash happened.

## Combined reporting

I closed the scratch continuation book with nothing collected and combined its readout with revision 3's real `READOUT.json`.
- The combined answer inventory and every model × language lane equal the closed readout exactly, with each judge shown separately and 36 planned answers per lane.
- So the combiner cannot change or drop a saved result. It fills only never-sent positions and discloses both collection parts with their readout hashes.

## Release proposal and budget

- **The release.** 1,721 reservations totalling $523.199848, disposition `release`.
  - They equal the closeout's `NEVER_SENT_RESERVATIONS.json` one for one, by slot, kind, amount and provider.
  - `proof()` re-derives them from a replay of the closed book.
  - After release, $26.306741 stays protected: the known cost of $25.534045 plus the four UNKNOWN reserves of $0.772696. No margin from a sent call is released.
- **Position after release and admission.** $238.845447 retained plus the $352.648716 continuation hold makes $591.494163, under the unchanged $947.203378 cap.
- **Provider holds.** These are full reserves, with E8 included:

  | Provider | Hold |
  |---|---:|
  | Google | $283.325880 |
  | MiniMax | $45.419272 |
  | OpenRouter | $23.903564 |

  I recomputed them from the plan.
- **Without the release, admission refuses**, because the seal and the go require an applied, reconciled release receipt.
- **Forecast.** The planning forecast is $51.106158. At revision 3's observed rate the continuation should cost about $25.
- **Unchanged so far.** The registry is still `59c47ccd…b228`. The donor book, `READOUT.json` and `VERIFICATION.json` match the proposal's proof sources.

## Tests and pins

- **My rerun.** I ran 30 targeted cases from `test_runtime`, `test_guards`, `test_preflight`, `test_releases`, `test_package` and `test_monitor`, and all pass.
  - I did not run `test_memory`, because it writes a receipt into the package. I ran its fixture directly into scratch instead.
- **Pins.** All 1,084 preparation pins and all 786 revision-3 history pins verify, and the 303 review-index hashes match. The preparation hash is `da767a69…a35b`.

## Non-blocking notes (no change needed now)

1. A new `objects/sha256/<prefix>/` directory is not fsynced in its parent. macOS `fsync` is not a full barrier either, the same as SQLite's default. The risk is power loss only; run on AC power as planned.
2. The free-memory floor is checked at launch only. With the runner near 160 MB, repeating it at unit boundaries is not needed.
3. At launch the first unit is unit 4, so a unit-boundary check (free prices and credit) runs straight after the preflight. This is harmless.

## Next

1. **Owner-authorized release.** Apply the release once with `releases.apply` under the shared lease, then reconcile independently. After a crash or an uncertain commit, run read-only reconciliation only.
2. **Re-quote and seal.**
   - Run the free re-quote: public prices and the OpenRouter credit/key check.
   - Write `SEAL.json` per `OWNER_GO_REQUIREMENTS.md`.
   - Run `freeze_checks` once.
3. **Claude's seal check.**
4. **The owner's paid go.** It includes the yes/no confirmation of at least Google $283.33, MiniMax $45.42 and OpenRouter $23.91, with no competing spend.
5. **The detached launch.** Run on AC power with the lid open. The remaining work is about 2.8 units, roughly 4½ hours at the observed pace.
