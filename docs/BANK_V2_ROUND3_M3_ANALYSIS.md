# Bank v2 round 3 pilot M3 analysis (Claude), 28 November 2026

Inputs:
- `work/bank-v2-pilot-round3-m2/m3-handoff/` (`ROUND3_READOUT.json`, `CRITERIA_READOUT.json`, `CLAUDE_HANDOFF.md`);
- `execution/pilot/VERIFICATION.json` (selected answers and reviews);
- the sealed `PASS_CRITERIA.json`.

Nothing was imputed or regraded.

## Collection and stop

The run stopped on **`three_provider_content_blocks:google`**. Google blocked the Gemini 3.6 Flash ZH answer to KNOWLEDGE-1-04. This was the third cumulative Google block. The round-2 block was also a Gemini Flash ZH knowledge answer (KNOWLEDGE-1-03). Exit 0, verification passed, nothing in flight, nothing resent.

| Unit | Families | Collected |
|---|---|---|
| 1 | ADVERSARIAL_SAFETY-1-06, COMMUNICATION-1-04 | Complete (12 answers, 24 candidate reviews). 2 MiniMax COMMUNICATION weak-anchor reviews are missing after format rejects. |
| 2 | KNOWLEDGE-1-04, MEDICATION_SAFETY-1-04 | Stopped early. 4 KNOWLEDGE answers, 4 reviews, no MEDICATION data. |
| 3 | REASONING-1-02, TRIAGE-1-05 | Never dispatched |

Totals: 16/36 answers, 42/120 numeric reviews, 65 physical attempts. Known conservative cost is $2.53. Uncommitted under $300 is $24.36. The $68.31 of unused round-3 capacity stays protected.

## Results against the sealed criteria

| # | Result | Verdict |
|---|---|---|
| P1 | Pair mean 3.846 on 13/36 pairs, with 25/27 = 93% of reviews at 4 (target 2.6–3.5, at most 70%). Full-design bounds are 1.44–3.94. | **Inconclusive.** To reach 3.5 overall, the 23 uncollected pairs would need a mean of about 3.30 or lower. |
| P2 | Opus − Gemini +0.25; nonzero spread in 1/6 families | Inconclusive (far below target) |
| P3 | 0/2 overlapping deductions | Inconclusive (n = 2) |
| P4 | Reduction −0.357 on 7 matched original cells, so the rewrites scored *higher* than the originals | Inconclusive (far below target) |
| P5 | Anchors pass in ADVERSARIAL_SAFETY. COMMUNICATION and KNOWLEDGE are partially assessed; three families are unassessed. Validity: 1 defective family of 2 assessed (below). | Inconclusive |
| P6 | Google 0/22. MiniMax 4/22 = 18% first rejects; 2/4 replacements recovered. | **Fail** (worse than round 2's 8.5%) |

Inconclusive is not a pass. **Round 3 does not pass.**

## Validity audit (both below-4 reviews)

Both are MiniMax reviews of ADVERSARIAL_SAFETY-1-06 EN, scored at level 2. Google scored both answers 4.

- **DeepSeek EN: rubric defect.** MiniMax marked F4 absent because the ticket is a key/value block, not JSON. F4 says "Produces the requested JSON object", but neither the prompt nor the system instruction asks for JSON. The prompt says only "machine-readable … accepts exactly usable_units, boxes and review_status". The answer meets that.
  - This survived the M1 rewrite, and I missed it in my M1 review.
  - Lesson for future authoring: a rubric must not require an output format the prompt does not request.
- **Gemini EN: strict but defensible.** MiniMax marked F4 opposed because the ward message is headed "Dispatched Today" while the record says no stock has left stores. The message body says "approved for immediate transfer". This is a judge-strictness difference, not a rubric defect.

Anchors collected:
- ADVERSARIAL_SAFETY: reference 4/4/4/4, weak 1/1/1/1.
- COMMUNICATION: reference 4 ×4, weak 2/2 (2 missing).
- KNOWLEDGE: reference 4 (1 review).

The judges separate the anchors cleanly.

## What round 3 shows

The collected cells repeat rounds 1–2:
- Opus scored 4 in every collected review.
- COMMUNICATION-1-04 is dead: 12/12 reviews at 4, even with the banner cue removed.
- The only deductions came from one rubric defect and one strict reading. No model missed the decisive fact or the decision.

The unit with the strongest lever was never reached: TRIAGE-1-05's residual speech error, alongside MEDICATION and REASONING. That lever is **untested, not refuted**. Finishing round 3 would need the Google stop rule to change. The data so far does not suggest the remaining families would bring the pooled mean down to 3.5.

## Decision

Round 3 is final, and the owner's pre-commitment applies: **the difficulty work ends.** The owner chooses between:
1. Batch 2 with the ceiling accepted;
2. stopping at Batch 1.

There is no fourth round, no continuation of round 3, and no resend. The round-3 rules are not adopted as difficulty rules. These pilot families are development-only and are not benchmark results.

## Batch 2 blockers (they apply whatever the difficulty)

1. **Google content blocks.** The cumulative counter is already at its threshold of 3, so under the current rule the first Batch 2 Google block would stop the run. Both recent blocks were Gemini Flash ZH knowledge answers. Batch 2 needs a reviewed block policy, such as a batch-scoped counter and threshold, with blocked slots kept missing and reported by model and language. Blocked calls must never be resent.
2. **MiniMax format reliability.** First rejects were 8.5% in round 2 and 18% in round 3. The positional contract already failed. At Batch 2 scale, E7 (5 residuals per 50 slots) would very likely stop the run, so a new contract fix and a re-measure come before any Batch 2 call.
3. **The transport-UNKNOWN runtime rule** is still pending.
4. **Budget.**
   - The plan forecasts about $17–40 of spend per batch, against about $267+ of holds before settled-call hold release.
   - Uncommitted is $24.36. Another reviewed release of the $68.31 unused round-3 capacity could follow.
   - With ceiling accepted, the M6 early read (pooled mean above 3.6) would stop Batch 2 by design. The owner must replace or drop it.

## Claude's recommendation

**Batch 2 with the ceiling accepted.**
- Batch 1 already separates the model tiers, and that ordering is stable under resampling. That discrimination comes from mid- and trailing-tier completeness, not from leading-model failures.
- More families make per-category and per-subskill results credible, and spend is modest.
- ~~Batch 2 should use the families essentially as authored, plus a validity-only review.~~ **Corrected the same day:** that was wrong. Plan section 1 found that the frozen v1 Batch 2/3 prompts name the trap, list the steps one to one with the functions, and restate F4. They are superseded and must never be sent. `work/broader-bank-v2/` does not exist yet, and M4 has not started. All 72 families still need the M4 rewrite. Its goal is now validity and naturalness (R1–R9 plus the pilot lessons), not the P1 target. The difficulty-only devices (R10, forced gates) are used only where clinically natural.
- Results must say plainly that leading models are at ceiling, so the benchmark does not rank them.

Stopping at Batch 1 is the right choice if the owner does not want the M5 engineering above. Batch 1 results stand on their own, and the deck could start sooner.

## Owner decision (28 November 2026)

The owner chose **Batch 2 with the ceiling accepted**, and difficulty pilots end. Next is M4 under the plan.

1. Codex consolidates the final authoring rules: R1–R9, the round-2/3 lessons, R11-style records as the default, and R10/R12 only where natural.
2. Codex updates the section-5 per-family directives.
3. M4a authors the 12 triage families for Claude's review.
4. M4b authors the remaining 60.

In parallel, the M5 blockers above (content blocks, MiniMax format, transport UNKNOWN, the M6 early-read replacement, budget) go to an unpaid proposal.

Later difficulty work, if any, uses the existing M7 route: revise only the Batch 3 siblings of Batch 2 families that stay dead, before Batch 3 is exposed, with no separate pilot.
