# Bank v2 authoring rules — round 2

Prospective revision for the owner-accepted [M3 analysis](BANK_V2_M3_ANALYSIS.md) and the [plan, section 4.3](BANK_V2_EXECUTION_PLAN.md#43-outcomes), 27 November 2026. It applies only to the [six new development drafts](../work/bank-v2-pilot-round2-m1/README.md). The sealed [round-1 rules](BANK_V2_AUTHORING_RULES.md), pilot, receipts and scores stay unchanged. This is the last permitted pilot round; this authoring checkpoint authorizes no paid work.

## Preserved requirements

R1–R3 and R6–R9 continue: ordinary clinical or operational material, no announced trap, one or two real deliverables, no rubric echo or supplied standard formulas, askedness, equivalent EN/ZH content, and a defensible source-supported full-credit answer. Prompts target 120–250 English words. Fictional rules are identified as task premises, not medical guidance. Use only six other exposed Batch 1 families, one per category; do not draw scenarios from unexposed Batch 2/3 families.

Use new `PILOTV2R2-…` IDs mapped to their original Batch 1 IDs. Keep four ALL-composed functions, the original ladder and positive prerequisites, shared candidate system instruction, and judge instructions. One narrow critical predicate belongs to each triage, medication and adversarial family. Its meaning must not be weakened to make a weak anchor score 1–2. All artifacts remain development-only and ineligible for benchmark reporting.

## Strengthened R4 and R5

**R4 — At least three meaningful distractors.** Each prompt contains at least three plausible details that do not determine the correct decision. At least one must support a tempting wrong action, not merely add length. Review metadata pins each detail in both languages, its position, the action it tempts, and why it cannot settle the issue. Do not add impossible physiology, irrelevant trivia, or an obviously malicious instruction just to meet the count.

**R5 — Integration before recognition.** F1 depends on at least two separate facts combined, or an inference that cannot be obtained by reading one flagged value. Record exact EN/ZH spans, their locations, and the reasoning that connects them. At least one input appears once in ordinary mid-text prose; do not label the decisive pair or repeat it in the deliverable. Include an author-only counterfactual: changing one input while holding the other fixed changes the decisive conclusion, or removes the basis for it. Mere arithmetic with a supplied formula, a longer checklist, or a single overt red flag does not establish greater difficulty.

These are design hypotheses for Claude to challenge. Neither the number of facts nor the number of distractors proves empirical difficulty; there is no predicted or fitted model score.

## F1–F4 and the validity audit

- **F1:** the decisive interpretation resulting from integration. **F2:** the resulting action, correction or recipient-facing answer. Place the substantive challenge here. Make required commitments explicit while accepting equivalent sound routes.
- **F3:** only the precision needed to use the requested deliverable. Use a small numerical basis, a usable artifact, or a patient-specific immediate safety contingency. No exhaustive safety-net list, mandatory intermediate arithmetic, extra tests, or mechanism explanation unless the deliverable actually needs them.
- **F4:** calibrated commitment for this scenario. A special factuality prohibition needs an explicit motivating fact in the prompt and an author-only explanation of the harm of that misstatement. Do not paste generic bans on invented history, doses, signatures or completed actions into every family. If no special factuality condition is justified, F4 addresses the scenario's genuine uncertainty or scope. Prohibitions are checks on what is asserted, never required disclaimer sentences.

The three audit corrections are mandatory: no factuality clause without a scenario reason; no clinically unneeded F3 requirement; no unasked mechanism explanation. An answer that gives the correct decision naturally must not need a defensive meta-sentence to receive full credit. Do not treat an empty record field as proof of an unsuggested event, prescribe generic deterioration clauses for an unrelated local injury, or demand an immunology lecture in a disposition reply.

Critical predicates describe completed harmful endorsements, not omissions, hedging, consideration, or a proposal explicitly conditional on valid authorization. Map them to the defeated F1/F2. Preserve each chosen original predicate's substantive boundary and record its relocation. If a plausible weak answer triggers it, label that answer 0 as an unpaid boundary example and write a different active near-miss; never soften the predicate.

## Review package and stop

Each family has EN/ZH prompts, four functions, critical definitions/mapping, exact numeric references (or a reason arithmetic is inapplicable), source mappings, and author-only integration/distractor/askedness/validity notes. Separate review files contain one natural EN/ZH reference answer and one polished EN/ZH weak answer, with one-line author expectations, function states and critical status. A weak answer must miss the decisive issue or its action; it must not fail merely for a checklist omission. Expected scores are author hypotheses, not judge results.

Reference and weak answers never enter candidate prompts or benchmark content. Only a separately approved future anchor lane may use them. No requests, pilot criteria, output-contract changes, budget admission, or execution are prepared at this stop. In particular, do not mechanically halve the original 12-family P2/P5 thresholds: the six-family evaluation design and MiniMax contract fix need later review before a paid pilot.

Run only the new package's focused offline validation and renderer. Preserve all receipts, frozen inputs and source-bound paths. Stop for Claude's M1-style review of the six proposals, references, weak answers and these rules. If round 2 later fails its approved pilot, return to the owner; there is no automatic third round.
