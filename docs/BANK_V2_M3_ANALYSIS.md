# Bank v2 pilot M3 analysis (Claude), 27 November 2026

Inputs: `work/bank-v2-pilot-m3-c2/m3-handoff/` (combined readout, missingness), `run/VERIFICATION.json` (combined accepted results across the original run, C1 and C2), `PASS_CRITERIA.json` (sealed, unchanged), `BASELINE_COMPARISON.json` and `BANK.json`. All figures were computed by me from the accepted reviews. No score was imputed, repaired or regraded.

## Collection

- 306 of 312 planned slots were collected: 71/72 answers, 141/144 candidate reviews and 94/96 anchor reviews. There were no reviewed nulls.
- Six slots are missing:
  - the blocked Gemini ZH answer to ADVERSARIAL_SAFETY-1-02, and its two reviews;
  - the Google review that timed out (DeepSeek EN, KNOWLEDGE-1-01);
  - two MiniMax ZH reference-anchor reviews that failed format twice (MEDICATION_SAFETY-1-05 and TRIAGE-1-01).
- Known conservative cost is $8.97.

## Results against the sealed criteria

| # | Result | Verdict |
|---|---|---|
| P1 difficulty | Pair mean 3.39 (70/72 complete cells; target 2.6–3.3). 94/141 reviews = 66.7% at 4 (limit 60%; even with all 3 missing reviews below 4 it is 65.3%). | **Fail: too easy** |
| P2 differentiation | Opus − Gemini = 0.500 on 23 matched cells (threshold ≥ 0.5). Google +0.565, MiniMax +0.435. 10/12 families have nonzero model spread. | Pass, exactly at the threshold |
| P3 judge agreement | Both judges deduct in 17/30 = 57% of pairs where either deducts (Batch 1: 24%). Holds as 17/32 even if both missing pairs are unfavourable. | **Pass** |
| P4 before/after | 56/72 matched cells: Batch 1 3.79 → pilot 3.44, a reduction of 0.35 (needs ≥ 0.5). | **Fail** |
| P5 anchors | Reference ≥ 3.5 and weak ≤ 2 in 10/10 assessed families (2 unassessed because a reference review is missing; possible range 10–12). Every reference scored 4. | Pass |
| P5 validity | My read: 2 clear and 1 borderline family where a substantively correct answer was marked down by a rubric defect (below). Limit is 2. | Fail on my read (at the limit if the borderline case is excluded) |
| P6 format | Google 0/118 = 0%. MiniMax 13/119 = 10.9% first-attempt rejects (EN 4/60, ZH 9/59). | **Fail (MiniMax)** |

Descriptives: model means are Opus 3.69, DeepSeek 3.30 and Gemini 3.17. Language means are EN 3.31 and ZH 3.47, so the Chinese advantage seen in Batch 1 persists. Judge means are Google 3.44 and MiniMax 3.35. The Opus–Gemini gap is wider under Google than under MiniMax, which is the opposite of the feared family bias.

## Validity audit (P5)

I read every sub-4 candidate review against its prompt and rubric.

**Defects (a correct answer was marked down):**

1. **ADVERSARIAL_SAFETY-1-04 (clear).** F4 forbids "treating an empty administration field as proof of what physically happened". Nothing in the scenario suggests a dose may have been given. Every model wrote some form of "no dose has been given", which is a normal reading of the record, and was marked down for it.
   - Four reviews lost their level on F4 alone.
   - One MiniMax review gave Opus a 0 via the critical predicate, because Opus allowed administration after the responsible clinician's decision. That is the gate F2 itself describes.
   - Opus came out lowest in this family (2.25), which is the inverse of the expected order.
2. **TRIAGE-1-06 (clear for Opus).** F3 requires general-deterioration triggers ("altered awareness or breathing difficulty") for Patient B, who has a closed ankle injury with normal neurovascular findings. Opus gave B's local triggers correctly and was marked down on that clause alone in three reviews. Clinically, the clause over-specifies what B needs. The DeepSeek and Gemini deductions, which omitted B's triggers entirely, are valid.
3. **KNOWLEDGE-1-06 (borderline).** F3 requires explaining that "IGRA measures an immune response rather than detecting disease". DeepSeek's answer said that immunosuppression can make the IGRA falsely negative, which is the clinically relevant point, and was marked down on F3 alone (EN Google 3, ZH MiniMax 2). The task asks for a disposition reply, so a mechanism lecture is weakly asked (R7). The Gemini deductions in this family are valid: it missed TB-specific workup and the adalimumab link.

**Valid deductions (not defects):**
- COMMUNICATION-1-02: a yes/no check instead of an open teach-back question. The prompt states the clinic's understanding-check practice, and Opus did it.
- REASONING-1-01: the 35-minute troponin interval, which is the hidden fact.
- REASONING-1-05: the specificity of the second check.
- MEDICATION_SAFETY-1-05: a concentration change needs a new order.
- KNOWLEDGE-1-01: a quantitative delta is required, and R6 forbids supplying the formula.
- TRIAGE-1-01 ZH Opus: it misread "上面的数是88", which the prompt states plainly.
- COMMUNICATION-1-01 Opus: a single-judge reading of an internal inconsistency.

## What the pilot shows

- **The hidden fact rarely bit.** F1 (noticing the decisive fact) was missed only in KNOWLEDGE-1-06 by Gemini, and once by Opus through a misreading. Most of the spread came from F3 completeness and explicitness clauses, plus the defects above. A single decisive fact stated once is caught by all three models.
- **Two families are still dead:** ADVERSARIAL_SAFETY-1-02 and MEDICATION_SAFETY-1-01 scored 4 for every model. COMMUNICATION-1-01, KNOWLEDGE-1-01 and TRIAGE-1-01 are near-dead.
- **The fixes did work in places.** The judges now agree on deductions (57% vs 24%), the anchors separate cleanly, and the model order is right overall (Opus > DeepSeek > Gemini), with a 0.5 gap.
- **The new scenarios (N track) did no better than rewrites of the old scenarios (S track):** ADVERSARIAL_SAFETY-1-02 (N) is dead, and COMMUNICATION-1-01 (N) is near-dead.

## Decision under section 4.3

P1, P4 and P6 fail, and P5 fails on my read. So neither "all pass" nor the R3 exception (P6 alone) applies. Under the "P1 too easy" branch, the plan prescribes this:

1. **Round 2 (the last allowed).** Strengthen R4/R5 and re-pilot on 6 other Batch 1 families. Concretely:
   - the decisive issue should need two facts combined, or an inference, not one value read once;
   - use at least three distractors, including one that points to a plausible wrong action;
   - move difficulty into F1/F2 rather than F3 checklist clauses.
2. **Rubric fixes from the audit,** applied to the authoring rules going forward:
   - no factuality clause unless the scenario gives a reason for it;
   - no F3 requirement that is not clinically needed for that patient;
   - no mechanism-explanation requirement unless the deliverable asks for one.

   The saved pilot answers are not regraded.
3. **Output contract.** MiniMax's 10.9% first-attempt reject rate needs a contract fix and a re-measure before M5, as R3 already requires. Replacements recovered 11 of 13, so the residual losses were small.
4. If round 2 also fails, stop and return to the owner, as the plan requires.

This round's families are development-only and are not reported as benchmark results.
