# Bank v2 round 2 M2 review (Claude), 27 November 2026

Reviewed `work/bank-v2-pilot-round2-m2/` (proposal, criteria, budget, execution rules, re-measure plan) and `companions/bank_v2_round2_m2/`. I reran `test_offline`: 18/18 pass.

**Verdict: sign-off after one change to the re-measure gate (R1). R2 is recommended.**

## Verified

- **MiniMax reject analysis.** It is accurate and complete: 13/119 first rejects; 7 duplicate keys, 3 missing empty lists, 3 extra fields. No old grade is extracted. The positional array removes duplicate-key and extra-field failures by construction. It maps losslessly into the unchanged validator and accepts no lenient parsing. Google keeps the original contract.
- **Six-family criteria.** The rate, mean, gap and agreement thresholds are unchanged from plan 4.2. The family counts are scaled exactly: 8/12 → 4/6, 2/12 → 1/6 and 10/12 → 5/6. P6 is at most 3 of 60 per judge. Missingness rules are as sealed for Round 1. P4 has 26/36 complete baseline pairs, which is disclosed. There is no fitting to Round 1 scores.
- **Budget.** The pilot ceiling is $87.62 and the re-measure ceiling $4.16, $91.78 in total. That makes $286.21 committed under the $300 cap, leaving $13.79. All Google quotes use the post-1 December price ($4/$20), and the spend forecasts are reasonable.
- **Execution rules.** Separate books and gos per phase. The content-block and transport-UNKNOWN rules are carried forward exactly, with Google seeded at 1/1. One replacement. The no-dispatch guard is 31 December 18:48 EST.

## R1. Re-measure gate: choose a contract, do not block the pilot (required)

The gate requires 24/24 first attempts accepted, and failure returns everything to the owner. That is too fragile, and it ties the authoring test to a format experiment:
- Even a contract with a true 3% reject rate passes 24/24 only about 48% of the time. This panel is enriched with 13 inputs that failed before.
- Under the approved R3, a P6 failure alone does not block adopting the authoring rules. A format experiment should not be able to stall the last authoring round.

**Fix:**
- The re-measure decides only which MiniMax contract the pilot uses. If there is at most 1 first-attempt reject out of 24, no UNKNOWN or terminal event, and no new failure type, the pilot uses the positional contract. Otherwise it uses the original Batch 1 contract with E8 replacement, which round 1 measured at 10.9% first-attempt and 2 residual failures in 119.
- Seal both pilot request variants now. The pilot then proceeds after Claude's check and the owner's go either way.
- A failed contract goes to the M5 output-contract work, not to another paid loop now.

## R2. Descriptive grade-stability check on the 11 controls (recommended, owner decision)

A new output format could shift MiniMax's grades, which would confound P3 and P4 against the old protocol. For the 11 accepted-first controls, report how many re-measure levels equal the original accepted level. Report it descriptively only: no result is replaced, pooled or imported, and the original grades stay authoritative. If grades differ on 3 or more of 11 by at least one level, Claude flags it before the pilot go. This touches the no-regrading rule only in form: nothing is regraded in any result. If the owner prefers a strict reading, drop R2.

## Owner items at the re-measure go

- One balance observation per account, with time: Google at least **$69.50**, MiniMax at least **$14.57**. OpenRouter is checked automatically ($55.84 was observed, against $7.73 needed).
- After this, only $13.79 of the $300 cap remains uncommitted. M5 needs a plan to release proven-unsent historical capacity, or a higher cap, before Batches 2–3. This was already noted in the M2 review.

## Revision 1 check (Claude, 27 November 2026)

Reviewed `work/bank-v2-pilot-round2-m2-r1/` and `companions/bank_v2_round2_m2_r1/`. **Signed off for the owner's re-measure go.**

- **R1.** The re-measure now selects the contract only. Positional applies if all 24 first attempts complete with at most 1 reject, and no UNKNOWN, terminal event or new failure type. Otherwise the pilot uses the original contract. The failure taxonomy is declared before any call. Both pilot variants are sealed, and only one can run.
  - The 24 re-measure requests, the candidate requests and the criteria are byte-identical to the previous checkpoint.
  - Google requests are identical in the two variants.
  - The original variant's MiniMax system message and settings are identical to the round-1 requests.
- **R2.** The report gives agreement with the 11 accepted control levels, descriptively only, and flags 3 or more of 11 differing. It feeds neither the contract selector nor any P criterion.
- **Tests.** I reran `test_offline` and `test_selection`: both pass.

Owner items at the re-measure go: Google balance at least $69.50 and MiniMax at least $14.57, each with its observation time.

## Re-measure check (Claude, 27 November 2026)

**Signed off: the original contract is selected, and the pilot may proceed with a separate owner go.**

- **Authority:** the owner's go (`launch-remeasure/OWNER_GO.md`) was for the re-measure only, with balances of $100 each corrected to 20:00 EST (`OWNER_BALANCE_CONFIRMATION.json`). The pilot was not launched. Exit 0, verified, and the command is consumed.
- **Result:** the positional contract failed clearly, not narrowly:
  - 6 of 22 completed first attempts were rejected;
  - 1 of 6 replacements succeeded;
  - new failure types appeared (invalid JSON; level outside the five levels or null; entry count);
  - the run stopped at E7 with 5 residual failures among MiniMax's latest 50.

  There were no UNKNOWNs or terminal events. Under R1 this selects `original`, and I agree. A stop before all 24 first attempts does not change the outcome, because the rejects already exceeded 1.
- **R2 (descriptive only):** 8 of 8 comparable controls match exactly, and 3 are missing because of format failures. Since 3 are missing, this does not show grade stability for the whole set. No flag.
- **Pilot stop counters:** the sealed original-variant plan carries only the prior content-block and transport-UNKNOWN counts (Google 1/1). The residual-failure window starts fresh, so the re-measure's 5 residuals do not carry into the pilot.

  The round-1 original contract had 13/119 first rejects and 2 residuals. On that rate, an E7 stop in the pilot is unlikely but possible.
- **Budget:** the re-measure cost $0.59. The pilot retains the full $4.16 re-measure ceiling. The prospective aggregate is $286.21, leaving $13.79 margin.
- **M5:** the positional contract is not usable as built. Output-contract work stays in M5, and no paid repair loop runs now.
