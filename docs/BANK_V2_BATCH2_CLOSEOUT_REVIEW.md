# Batch 2 offline closeout review (Claude), 29 November 2026

Reviewed:
- `work/broader-bank-v2/m5-batch2-native-r3/checkpoint-3-units/resume-1/closeout/`: the handoff, the instruction, the helper-process records, `NEVER_SENT_RESERVATIONS.json` and `UNKNOWN_INVENTORY.json`;
- `execution/batch2/` files: `CLOSEOUT_OWNER.json`, `VERIFICATION.json` and `READOUT.json`;
- a byte copy of the closed book.

All checks were read-only.

**Verdict: the closeout is correct and complete.** Batch 2's first run is closed. The never-sent work can go to a continuation package.

## Checks

- **The instruction.**
  - `CLOSEOUT_OWNER.json` is the owner's instruction, quoted verbatim, with message time 18:20:57 EST (digest `bd002835…30b4`).
  - It binds the plan `963bc40c…8b6a`, the consumed go `240e08aa…a7b`, and the pre-closeout book `23018c1a…c5b8`, which is the hash I recorded at process death.
  - It contains no personal contact details.
- **The process side.** The launcher and caffeinate were absent. The four idle helpers had no network connections or file handles and exited on SIGTERM; no SIGKILL was needed. The 299-byte line now in the launcher log is the multiprocessing resource tracker's leaked-semaphore warning, printed when the helpers shut down.
- **The closed book** (`0a87300b…b6b0`; my copy is identical).
  - Native `verify` passes: 1,603 events replay into equal tables, and reserve conservation holds.
  - `READOUT.json` equals a fresh `report()` on the copy.
  - The book is closed, with stop reasons `UNKNOWN_delivery_or_accounting` and `owner_instructed_offline_closeout`.
  - `VERIFICATION.json` reports zero network calls and zero claims.
  - There are still exactly 799 attempts, and no request had to be rebuilt.
- **The three unfinished intents** are now `unknown`, with no cost, full reserves and the closeout instruction digest. They are:
  - the Ling ZH candidate, with its saved capture hash-bound and not decoded;
  - the MiniMax-M3 ZH candidate;
  - the Google review of GLM EN, ADVERSARIAL_SAFETY-2-04.

  The four reviews that depended on the two unknown candidates are lost. The MiniMax review of the GLM EN answer was never sent, so the continuation can send it.
- **Accounting.**
  - Known cost $25.534045 plus UNKNOWN reserves $0.772696 plus never-sent reserves $523.199848 equals the book's $549.506589 exactly.
  - Adding retained history of $212.538706 gives aggregate protection of $762.045295 under the $947.203378 cap.
  - The registry is unchanged at `59c47ccd…b228`, and all 786 pins verify.
- **The never-sent inventory.** It has 1,721 unique keys, which match the closed book's slot states.
  - 238 candidate slots, $37.306976.
  - 493 first-review slots, $159.622244.
  - 990 unused E8 reserves, $326.270628.

  By provider: Google $432.727580, MiniMax $66.568704, OpenRouter $23.903564. It is correctly labelled inventory only, not a release.
- **Results collected.** 263 of 504 answers and 512 of 1,008 reviews were accepted, and 258 answers are scored. Units 1–3 are complete, and 12 unit-4 answers are accepted. No saved score changed.

## What a continuation can and cannot send

- **Sendable:**
  - the 238 never-sent answers and their 476 reviews;
  - the 11 unit-4 reviews whose answer is accepted but whose second review was never sent, including the MiniMax review of the GLM EN answer whose Google review is UNKNOWN.
- **Never sendable:**
  - the six reviews that depend on a `final_missing` or UNKNOWN candidate;
  - every UNKNOWN and every residual reject.

  These stay missing in the final Batch 2 report.
- **Carried forward.**
  - Coverage losses per model × language count toward the 4-loss pause, with no reset.
  - The batch-scoped transport-UNKNOWN counters stay as they are; MiniMax is at 1 of 3.
  - The judge windows continue.
  - The three-unit checkpoint is already passed.

## Next

A native revision-4 continuation package, built offline by Codex and reviewed by Claude before any release, seal or paid go. Its one engineering change is to cut the runner's memory use. The rest stays frozen: families, prompts, judges, contracts, scoring rules and guards.
