# Difficulty diagnosis v1 review (Claude), 27 November 2026

Reviewed: `work/bank-v2-difficulty-diagnosis-v1/` (DIAGNOSIS, PROPOSAL, DRAFT_ROUND3, BUDGET_OPTIONS, INVENTORY, MECHANISMS, CEILINGS).

**Verdict: the diagnosis is accurate and honest, and I accept it.**
- I spot-checked the inventory: 54 target deductions, 15 both-judge cells and 22 single-judge reviews; per-cohort counts match.
- Codex was right to correct my round-2 summary: D053 is saved as F1 *conflicted*. I have corrected `BANK_V2_ROUND2_M3_ANALYSIS.md`.
- No paid calls, regrading or hold release took place.

## What the evidence says

- Across about 211 accepted Opus reviews in Batch 1 and both pilot rounds, **one** review records a decisive-fact miss. It was single-judge, and the action was still correct.
- DeepSeek has one both-judge decision failure: an authorization gate (D038–D039).
- No other mechanism has target-model evidence: long-record overload, a wrong multi-step numeric decision, time ordering or a language effect.
- The 49 ceiling notes describe a consistent pattern: salient decisive facts, familiar patterns, explicit rules and short dependency chains.

## The proposal

- **M1, the authorization gate:** the only mechanism with corroborated evidence, and only from DeepSeek and Gemini; Opus passed that family.
- **M2 (value/role binding) and M3 (quantity chain):** each rests on one single-judge case in which the decision was correct. They are hypotheses, not evidence.
- M2 also carries a real risk of turning into a translation test.

The design itself is sound:
- the thresholds are unchanged;
- the only addition is a descriptive function-level table, declared in advance;
- P4 stays on the original baseline only (23 of 36 pairs, which must be disclosed);
- all incident counters carry over.

Funding needs a separately reviewed release of $39.24 of proven-unsent capacity from the closed round-2 book, which would leave $7.72 of margin.

## Assessment

Spend would be small, about $9 actual, but the chance that round 3 meets P1 (pooled 2.6–3.3, at most 60% at 4) looks low. Two pilot rounds moved Opus from 3.69 to 4.00, and the diagnosis found almost no instance of frontier models failing the decisive step in this format. A round 3 is a reasonable last experiment only if the owner values the answer to "can M1-style authorization cases bite?". It is not a likely path to Batch 2 under the current targets.

If the owner authorizes it, required before any seal:
1. an owner amendment of the two-round limit;
2. a reviewed, exclusive hold release bound to the closed book;
3. an M1-style authoring review by Claude;
4. fresh prices.

## Addendum: other levers for round 3 (Claude, 28 November 2026)

The owner chose option A and asked whether anything else, short of large rework, could bring the pooled mean closer to the target, even to about 3.4. Three general authoring and criteria rules qualify. Each applies to all 72 families, so none is per-family tuning.

1. **One uncued but clinically necessary element in every family's F3/F4.** The three round-2 families with spread each had one:
   - ADVERSARIAL_SAFETY-1-05: state the difference;
   - MEDICATION_SAFETY-1-02: the limits of the de-indexed estimate under rising creatinine;
   - TRIAGE-1-02: check breathing and rousability now, with the cue removed.

   In each case the deliverable asks for it only in general terms ("act safely now"), and the scenario gives the reason, so R3 and R7 hold. Those three families averaged about 3.53. The three without such an element scored 4.0.

   Make this a required authoring feature. One element per family, never a list. It must be clinically necessary for that patient, so the P5 audit rules still apply.
2. **Lower salience through realistic record format.** R1 caps prompts at 120–250 words, and the ceiling notes repeatedly cite salient decisive facts. In a short narrative, every fact is salient. Allow 250–450 words in which part of the material is record-style: a medication list, a lab table or nursing notes. At least one decisive input sits inside the record, in ordinary form.

   This has never been tested, which is why the diagnosis found no evidence for or against it. It is not a riddle or truncation, and R4 distractors stay meaningful. Risks: bilingual equivalence takes more effort, and longer judge inputs. The hold ceiling does not change, because the token caps are unchanged.
3. **Combine with M1 where it is clinically natural** (medication, adversarial, possibly triage). Do not force it into knowledge or communication families. M2 and M3 stay optional.

**Realistic expectation:** with 1 and 3, about 3.4–3.5 if Opus stays near 4.0 and the mid-tier models lose F3/F2 points. Lever 2 is the only one that might move Opus. 3.2 is unlikely.

**Owner decision needed before any seal:** whether P1 should be amended prospectively. For example, a pooled mean of 3.5 or lower with at most 70% of reviews at 4, consistent with the M6 early-read stop at 3.6. If it is amended, it must be sealed before calls and disclosed as a change made after two failed rounds.

**Not recommended:**
- weakening candidate settings;
- stricter judge settings or ladder changes, which would also break Batch 1 comparability;
- choosing families because they scored low in Batch 1, since the pilot would then not predict Batch 2;
- adding F3 checklist clauses.

## Owner decision (28 November 2026)

The owner approved option A with all of the following:

1. **A third and final pilot round.** The plan's two-round limit in section 4.3 is amended to three. The owner pre-commits: if round 3 fails P1 as amended below, the work on difficulty ends. The owner then chooses between Batch 2 with the ceiling accepted and stopping at Batch 1, with no fourth round.
2. **P1, amended prospectively:** a pooled pair mean of 2.6–3.5, with at most 70% of reviews at 4. This must be sealed before any round-3 call and disclosed as an amendment made after two failed rounds. P2–P6 and the M6 early-read stop (3.6) are unchanged.
3. **Round-3 authoring rules:**
   - one uncued but clinically necessary element per family (addendum lever 1);
   - a 250–450-word prompt with record-style material holding at least one decisive input (lever 2);
   - M1 authorization gates where clinically natural (lever 3).
4. **Hold release:** an exclusive release of the $39.24 proven-unsent capacity in the closed round-2 pilot book. Claude reviews it before it is applied.
