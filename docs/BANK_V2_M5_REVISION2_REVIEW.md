# Keyed MiniMax revision 2 review (Claude), 28 November 2026

Reviewed:
- `companions/bank_v2_m5_r2/`: `keyed_contract.py`, `runtime.py`, `remeasure.py`, `measurement_runtime.py`, `prepare_measurement_execution.py` and the four test modules;
- `work/broader-bank-v2/m5-engineering/revision-2/`: the handoff, `OWNER_DECISION.md`, `BUDGET.md`, `OWNER_GO_REQUIREMENTS.md`, `CODE_DIFF.patch`, `PLAN.json`, `prepared/MANIFEST.json` and the validation receipts.

Independent checks I ran, all read-only:
- **Tests.** The four targeted modules (contract, measurement runtime, revision, preparation) give **41 tests, all OK**.
- **Pins.** `verify_preparation` verifies all **388 revision-2 source pins**, in state `PREPARED_NOT_AUTHORIZED` with a maximum of 4,160,544 micro. The revision-1 verifier still verifies its 236 pins.
- **Revision 1 is untouched.** Its `book.sqlite`, `READOUT.json`, `VERIFICATION.json` and `OWNER_GO.json` hashes are unchanged, and so are both of my earlier review documents.
- **Hashes.** Preparation `46298c7a…e5ec`; manifest `871ac9b4…34ac`.
- **Wire diff.** I decoded all 24 revision-1 and revision-2 wire bodies and diffed them. The only differences, across all 24, are five system-message edits:
  - the `"level":"<final integer or null, …>"` template field is removed;
  - the EN and ZH sentences that `support`/`opposition` are always present, as `[]` when empty;
  - the EN and ZH sentences that level is a bare integer 0–4 or null, never a JSON string, and is deliberately left out of the template.

  The user messages, wire settings, parents, payloads and output schemas are identical. The plan has the same 24 inputs in the same order (10 EN / 14 ZH, 7 controls), with 48 reserves totalling $4.160544.
- **Decoder.** `diff` against revision 1 shows only the version tag, the template field and the four sentences. `expand`, `validate`, the error codes and `MODEL_FORMAT_CODES` are unchanged. All seven revision-1 reject bytes still reject with their original codes.
- **No go yet.** There is no `OWNER_GO.json`, no execution directory and no `launch-preflight/` directory.

**Verdict: revision 2 is signed off for the paid re-measure.** This is the Claude check the revision-2 owner-go record must cite. The run still needs the owner's separate go and a yes/no MiniMax balance confirmation.

## Launcher

Every fix I asked for is in place:
- **Free checks first.** These all run under the shared capacity lease, before the run directory exists or the go is consumed:
  - source pins;
  - revision-1 protection;
  - the go, review, balance and protection bindings;
  - the go's age;
  - the credential's presence;
  - the public price fetch, exact bounds and unchanged quotes.

  The go and preparation are then checked a second time. A failure here leaves zero sends, an unconsumed go and no run directory, with the evidence kept under `launch-preflight/<ns>/`.
- **Price expiry before claim.** It is checked before `claim` and again inside the claim transaction, just before commit. An expiry rolls back, with no phantom UNKNOWN.
- **Capture binding.** The HTTP-capture hash, accounting, review bytes and outcome commit in one transaction on every path: accepted, model reject, missing final and wire-terminal. A host decoder fault still rolls back to UNKNOWN with its full reserve and no E8. `verify_saved` requires the committed capture hash.
- **Go age.** At most six hours, checked before and after the price fetch.
- **Identities.** The new first and E8 identities cannot collide with each other or with any revision-1 or earlier blocked identity.
- **Protection.** The base is taken from revision-1 `READOUT`/`VERIFICATION` at $279.803668. Admission would bring it to **$283.964212**, leaving **$16.035788** under the unchanged $300 cap.

The gate is unchanged. `level_type` and `conflict_variant` are not grandfathered in. E7 and E8 are unchanged.

## Points for the launch and readout

- **A. A new way to fail.** With level gone from the template, a reply that leaves out `level` entirely would be rejected as `top_fields`. That would count as a new failure type and fail the gate. This is the intended, measured trade-off; the sentence in each language exists to prevent it.
- **B. The credential is now read in preflight.** The free check reads the key only to confirm it is present. It is never printed or saved, only an exception class name is recorded, and it uses the same source as the sender. I accept this.
- **C. A failed preflight is a stop.** After a free-check failure, the go is technically still usable within its six hours. Even so, do not relaunch without the owner's explicit instruction and a look at the `PREFLIGHT_FAILED.json` record. Never edit or relabel the go.
- **D. Launch within six hours of the owner's go message,** or the launcher refuses.
- **E. The lifetime counters carry over correctly.** They come from revision 1's starting values, which is right only because `verify_protection` requires revision 1 to have had zero terminal events, and it did. No action is needed.

## Next

1. The owner's paid go for this measurement only, at no more than **$4.160544**, with a yes/no confirmation that MiniMax has at least **$4.17** and that nothing else spends from it during the run.
2. Codex writes `revision-2/OWNER_GO.json` per `OWNER_GO_REQUIREMENTS.md`, citing this review. It launches once and stops for Claude's readout review.
3. If the gate passes, the contract decision, then the Batch 2 unit pinning, freeze, final re-quote and owner go. If it fails, the owner chooses between Google-only judging and stopping or deferring Batch 2.
