# Batch 2 seal check (Claude), 29 November 2026

Reviewed: `work/broader-bank-v2/m5-batch2-native-r3/SEAL.json`, `OFFLINE_SEAL_CHECK.json`, and `seal-attempt-2/` (the handoff, test gate, authorized test diff, re-quote verification, fresh price evidence and go materials).

Independent checks, all read-only:
- **Hashes.**

  | Artifact | SHA-256 |
  |---|---|
  | `SEAL.json` | `c072a1d8…6c6e` |
  | `OFFLINE_SEAL_CHECK.json` | `75533d8e…d705` |
  | `CAP_ACTIVATION.json` | `0b4ad010…24ad` |
  | `EXECUTION_PREPARATION.json` | `364af3a8…a5ee` |
  | Registry | `59c47ccd…b228` |

  All are unchanged from the reviewed state, apart from the two new seal files.
- **Preparation.** I re-ran `verify_preparation` on the real files, and all **786 source pins** verify.
- **Bindings.** I re-ran `check_frozen_bindings` on the real files. It returns `PASS`, and every field equals the saved `OFFLINE_SEAL_CHECK.json`. That covers the seal, the preparation, the cap record, the lineage to the revision-2 cap record, the three reconciled receipts and the protection sources.
- **Seal.** The state is `FROZEN`. Its `source_pins` equal the preparation's exactly, and its cap and receipt hashes match the cap record.
- **Fresh prices.**
  - I re-ran the fixed observer validation and `check_prices` on the fresh saved evidence, observed at 10:51 on 29 November. Both pass.
  - Every recomputed conservative quote equals the bound profile.
  - The Argon page still shows the two-value schedule ($2.00 through 30 November, $4.00 from 1 December).
- **Test gate.** Exactly the ten corrected-gate modules ran: **46 tests, all passed**, with none skipped. The only test edit is the authorized `test_preflight.py` entry added to `test_package_r3`'s allowed-diff set. The two retired modules are byte-unchanged and recorded with their reason.
- **No go yet.** There is no `OWNER_GO.json`, retry record, execution directory or launch-preflight directory. The seal files and go materials contain no personal contact details.

**Verdict: the freeze is complete and checked.** This is the Claude check that the Batch 2 paid go must cite.

## Position at the go

- Cap $947.203378, retained history $212.538706, and **$734.664672 uncommitted**, exactly the Batch 2 envelope: 504 answers, 1,008 reviews and 1,008 E8 reserves.
- The expected spend, from saved pilot usage, is about **$50–60**. The forecast stop triggers above $160.118976.
- **Account minima (yes/no):** Google ≥ **$590.44**, MiniMax ≥ **$93.62**, OpenRouter ≥ **$50.62**. OpenRouter is also checked automatically at admission and at each boundary.

## Conditions for the go and the run

1. **Launch.** It must be detached, within six hours of the paid-go message, on AC power with the lid open, under `caffeinate -i`, recording both PIDs and the log path.
2. **No competing spend and no pinned-file edits.**
   - Nothing else may spend from the three accounts until Batch 2 closes.
   - No session may edit any of the 786 pinned paths until then.
3. **Owner availability.**
   - The three-unit checkpoint needs a Claude review and an owner decision.
   - Coverage, judge-health or free-check pauses also wait for an owner decision, which must be at most six hours old when accepted.
4. **Duration.** Expect roughly 10–15 hours of sending, plus any pauses.
5. **Unchanged rules.** No resend of an UNKNOWN; all hard stops, the original flat contracts, E8 and the 7-in-50 guards are unchanged; no regrading.
