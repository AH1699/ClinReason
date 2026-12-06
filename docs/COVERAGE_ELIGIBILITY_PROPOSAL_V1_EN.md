# Proposed coverage rule for future beta scores

The owner approved the framework of limited technical recovery followed by coverage-based provisional reporting. **The exact threshold and arithmetic below are proposed, not active.** This is a future reporting contract, not a change to the completed Gemini primary v2 result. Its full 68/68 score, 96.65, remains a complete-case result under the original rules.

## Recommended decision

Adopt one bundle for future separately versioned runs: **90% complete valid conversations in every category and language, rounded upward; observed-conversation means within each language; equal English/Chinese weight within each category; existing equal category weights for the overall.** Preserve original intervals and restrict comparisons to common complete cases as specified below. Ninety percent is a practical proposal, not a statistically established cutoff. The choice follows the planned category sizes and language balance, not the observed model scores.

The owner decision is to adopt this bundle, revise it, or retain complete-case reporting. There is no separate proposed 95% overall requirement, routine-call approval gate, or authorization for new calls in this document.

## What counts as one unit

One unit is one family in one language, with both initial and update stages. The candidate answers, judge outputs, expected identities, packet/source bindings and existing local validation must all be valid. A good initial stage cannot substitute for a missing update. Preserve the existing S36 conversation score, including initial/update weights of 30%/70%, criterion treatment, critical-error deductions/caps and hard-fail flags.

For each category-language slice keep these separate counts:

- **Planned N:** every originally scheduled family-language unit, never reduced.
- **Valid V:** complete, validated two-stage units, including original interval-only results.
- **Point P** and **interval I:** distinguish usable point results from original interval-only results; V = P + I.
- **Missing M:** N − V, with exact family/stage/reason records. Known unsent, dependency-skipped, rejected, incomplete and uncertain delivery are distinct reasons, not zeros.

A valid unsafe/low score remains in V with its safety flags and unchanged caps. Do not exclude it to improve coverage or the mean. Coverage never overrides existing identity, privacy, exposure or release holds, and is not a claim of clinical safety.

## Exact ceiling counts

For a threshold t, require `V >= ceil(t × N)`. Integer arithmetic for 90% is `(9*N + 9) // 10`.

| Category | Planned per language | Proposed 90% minimum in each language | Minimum bilingual total with language floor | Pooled-only 90% minimum |
|---|---:|---:|---:|---:|
| Medication safety | 13 | 12/13 English AND 12/13 Chinese | 24/26 | 24/26 |
| Clinical reasoning | 14 | 13/14 English AND 13/14 Chinese | 26/28 | 26/28 |
| Triage | 7 | 7/7 English AND 7/7 Chinese | 14/14 | 13/14 |

Per-language 90% permits **no missing triage unit**. Pooled 90% permits one. Pooled medication coverage of 24/26 could be 13 English and 11 Chinese, which fails the recommended Chinese floor. Pooled reasoning could similarly be 14 plus 12 rather than 13 plus 13.

The recommended floors jointly imply at least 64/68 valid conversations. **64/68 is a consequence, not an alternative overall gate:** a run with 67/68 can still fail if its missing unit is triage. Overall eligibility requires every category to pass all its approved language and validity conditions. A 95% per-language floor happens to require all 13, 14 and 7 units in this panel; it is not an inferred owner instruction.

## Arithmetic and uneven missingness

Only if a category qualifies, let V(c,l) be its complete valid conversations in language l. Preserve each existing score as `[L_i, U_i]`; a genuine point has equal endpoints and an original non-null point value.

1. Within each category-language, compute `mean(c,l) = [sum(L_i)/|V(c,l)|, sum(U_i)/|V(c,l)|]` over **all** valid units.
2. The bilingual category is `(mean(c,en) + mean(c,zh))/2`.
3. Only when every category qualifies, overall is `(triage + medication + reasoning)/3`.
4. Use original exact values and rational arithmetic; round only the final display with the existing reporting convention. Do not average rounded display values for score calculations.

An aggregate is a point only if every included unit had an original point. If any included unit is interval-only/unclear under the existing scorer, propagate its bounds and keep an interval label—even if displayed endpoints happen to round to the same number. Never substitute a midpoint, discard that unit to manufacture a point, or relabel its interval as a statistical confidence interval. A valid interval can satisfy completeness but never counts as an available point.

Observed-count division is **proposed new provisional arithmetic**, not a replacement of the planned denominator. Show V/N, P/N, I/N and M for every language/category and overall, plus the exact observed family IDs and bilingual paired-family count. A category with 12 English and 13 Chinese units still gives each language one-half weight: an English unit gets 1/24 of category weight and a Chinese unit 1/26. A family with both languages represented contributes differently from one with only one; this is visible, not repaired through imputation. Two missing languages may also involve different families: 12/13 in each medication language can leave only 11/13 complete bilingual family pairs.

These means describe the observed subset, not an unbiased estimate of all planned cases. Different observed subsets are not complete comparable benchmark populations. Full planned membership remains listed even when a provisional aggregate is available.

## Reporting and comparisons

Use distinct future statuses: complete point/complete interval when all planned units are valid; provisional point/provisional interval when the approved floor passes but some units are missing; insufficient coverage otherwise. Categories can qualify separately; an overall remains unavailable if any category fails. Preserve original safety flags and relevant holds alongside coverage.

Model comparisons require identical case/anchor versions, scoring protocol, judge, settings and exposure interpretation. Use the intersection of complete family-language units across the compared models. Apply the same ceiling requirements to that common subset **against the original planned N**, not against a smaller intersection denominator. If it fails, withhold the comparison even when each model separately qualifies. Report matched V/N, point/interval counts, excluded IDs and reasons; never rank independently available scores from different subsets.

For English/Chinese comparisons, use common complete families in both languages and the same category floor against planned families. An unpaired difference between language means is not a matched language comparison. Interval-bearing comparisons remain intervals, not point rankings: for a matched difference A − B use `[L_A − U_B, U_A − L_B]`. This is descriptive scoring ambiguity, not significance testing. No such new comparison is calculated on v2 here.

## Finite technical recovery

This policy grants no calls and never reopens consumed identities. Existing owner-delegated routine-call authority can cover future calls within its scope; no new manual routine-approval gate is added. Valid authority and budget guards remain prerequisites, and tighter existing retry limits always win. The proposed ceiling is at most one linked attempt for a newly malformed judge slot, and **six across one frozen finite manifest/version**, shared across all runtime windows without reset. Recovery is eligible only after a confirmed-delivered complete response from the expected model with known usage and a definite schema/reference-format failure, under a protocol that expressly permits it. Preserve the raw failure and use a distinct linked physical-attempt ID with the same case, stage, model/settings and byte-identical payload. Accept the first valid result, not the best score.

The confirmed malformed new-judge recovery above is the sole exception; do not resend any valid result, completed candidate request or old consumed request. No low-score, disagreement or uncertain-delivery retry; no prompt rewrite, fallback model, silent replacement or refill. Duplicate-proof write-ahead claims and cost reservations precede any future dispatch; uncertain attempts retain both their claims and reserves, and window changes do not replenish the six-attempt allowance. Exhausted technical attempts leave a missing unit. Any remaining original work can proceed only within its already-authorized unit and stop rules; this proposal does not override systemic-failure stops or permit automatic resume/another window. Unknown costs retain reserves and stop sending when the budget is at risk.

## Alternatives and the remaining choice

| Choice | Benefit | Cost |
|---|---|---|
| Recommended per-language 90% bundle | Protects language balance; transparent limited tolerance | Triage still needs 14/14; unequal family subsets remain a limitation |
| Keep complete-case 100% | Same planned population and existing aggregation | One missing unit withholds its category and overall |
| Pooled 90% eligibility | More tolerant of technical gaps; triage can use 13/14 | Allows language imbalance; does not by itself define balanced arithmetic |

If pooled eligibility is chosen, retain equal-language arithmetic and require both language means to exist; disclose imbalance. A raw pooled-case mean is a different weighting choice and is not silently included in that alternative. Threshold and arithmetic must be decided together before a future run; none of these choices can be retroactively called preregistered for v2.

[Roadmap amendment](PARTNER_BETA_ROADMAP_AMENDMENT_V1_EN.md) · [中文方案](COVERAGE_ELIGIBILITY_PROPOSAL_V1_ZH.md) · [Exact approval provenance and count specification](proposals/coverage_eligibility_v1.json)
