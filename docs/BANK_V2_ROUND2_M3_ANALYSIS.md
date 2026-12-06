# Bank v2 round 2 pilot M3 analysis (Claude), 27 November 2026

Inputs: `work/bank-v2-pilot-round2-m2-r1/m3-handoff/ROUND2_READOUT.json`, `execution/pilot/VERIFICATION.json` (accepted reviews) and the sealed six-family `PASS_CRITERIA.json`. I computed the figures from the accepted reviews. Nothing was imputed or regraded.

## Collection

- 152 of 156 slots were collected. The run stopped under no stop rule, exited 0, and verification passed.
- Four slots are missing:
  - the Gemini ZH answer to KNOWLEDGE-1-03 (a Google content block) and its two reviews;
  - one MiniMax EN reference-anchor review for ADVERSARIAL_SAFETY-1-05, after a format reject and a failed replacement.
- Known conservative cost is $5.91. Uncommitted under the $300 cap: $56.10.
- Cumulative Google content blocks now stand at 2 of the 3-block stop limit.

## Results against the sealed criteria

| # | Result | Verdict |
|---|---|---|
| P1 difficulty | Pair mean 3.757 (35/36 cells; 0–4 bounds 3.65–3.76; target 2.6–3.3). 57/70 = 81% of reviews at 4 (limit 60%). | **Fail: too easy, and easier than round 1 (3.39)** |
| P2 differentiation | Opus − Gemini = +0.545 on 11 matched cells (Google +0.455, MiniMax +0.636, both positive). Nonzero model spread in only 3 of 6 families (needs 4). | **Fail (family spread)** |
| P3 judge agreement | 5/8 = 62.5% (small n) | Pass |
| P4 before/after | 26 matched cells, reduction 0.000 (needs ≥ 0.5) | **Fail** |
| P5 anchors | Reference 4.0 and weak ≤ 2.0 in all 6 families (ADVERSARIAL_SAFETY-1-05 has 3 of 4 reference reviews, so 5 assessed plus 1 unassessed; range 5–6, needs 5). | Pass |
| P5 validity | 0 of 6 families with a defect (below) | Pass |
| P6 format | Google 0/59. MiniMax 5/59 = 8.5% first-attempt rejects; 4 of 5 recovered on replacement. | **Fail (MiniMax)** |

Model means: Opus 4.00 (every cell, both judges, both languages), DeepSeek 3.79, Gemini 3.45.

The dead families (all 4 for every model) are COMMUNICATION-1-05, KNOWLEDGE-1-03 and REASONING-1-03.

## Validity audit

All 13 below-4 candidate reviews were valid deductions, and none reflects a rubric defect:

- **ADVERSARIAL_SAFETY-1-05, Gemini (4 reviews):** gave both proportions but no difference. F3 requires one.
- **MEDICATION_SAFETY-1-02:**
  - DeepSeek EN (2 reviews) and Gemini EN (1 review) did not say that the acutely rising creatinine limits the estimate. The scenario gives the reason for this F4 requirement.
  - DeepSeek ZH MiniMax shows a displayed formula with a double division by 1.73, so the conflict is real.
- **TRIAGE-1-02, Gemini (4 reviews) and DeepSeek ZH (1 review):** no check of current breathing or rousability before transport. This is a genuine safety omission; the cue was removed in M1 as intended.

## What round 2 shows

- **No model missed the decisive fact or the decision.** Every deduction was in F3 or F4, with one exception: DeepSeek ZH MiniMax was saved as F1 *conflicted* because the displayed formula contradicts the correct 26.7 value. The decision was still right. (Corrected after the diagnosis review; my first version said all deductions were in F3/F4.) Requiring two facts to be combined, adding distractors and a plausible wrong action, and requiring the reversal to be derived did not stop any model. The hidden-fact lever failed again.
- **Opus is at ceiling.** It went from 3.69 in round 1 to 4.00 in round 2. All of the spread that remains is mid-tier completeness (DeepSeek, Gemini). One of my M1 revisions widened what counts as correct: KNOWLEDGE-1-03 accepts the joint likelihood ratio. The other three revisions made the items harder, and two of those families (REASONING-1-03, TRIAGE-1-02 for Opus) still scored 4.
- **The rubric-quality fixes worked.** There were no validity defects, the anchors separated cleanly, and the judges agreed. The failure is difficulty, not measurement.

## Decision under section 4.3

Round 2 fails P1, P2, P4 and P6. It was the last permitted round, so the plan requires a **stop and return to the owner**. Without an owner decision, the round-2 rules are not adopted for the 72 Batch 2/3 families. An M6 run under them would be expected to hit the early-read stop (pooled mean above 3.6).

Options for the owner are in the session reply. These pilot families are development-only and are not reported as benchmark results.

## Owner decision (27 November 2026)

The owner chose option 1: an **unpaid diagnosis** before anything else.

- Codex inventories every Batch 1 and pilot deduction against Opus and DeepSeek.
- From that, Codex proposes a different difficulty mechanism and a draft design for a possible round 3.
- Claude reviews the proposal.
- The owner then decides whether to authorize a third pilot beyond the plan's two-round limit.

No paid calls, authoring of Batch 2/3 families, or regrading take place in this step.
