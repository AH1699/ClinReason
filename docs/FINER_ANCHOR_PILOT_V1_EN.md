# Finer-scoring pilot v1: fixed diagnostic, not a replacement scorer

Prepared November 6, 2026, New York time. Canonical S36/v2 results remain unchanged. The owner approved one bounded diagnostic through CC; the separate admission record must pass before sending. This document and its manifest describe the design, not live results.

## What we are testing

Can a judge distinguish five **observable** levels for a small defensible subset, leave unsupported distinctions ungraded, and make reasonably consistent repeated judgments? We are not trying to make the mean fall to 80. The desired model-score range remains a design aspiration, not a target used to manipulate these outputs.

Three families were selected by taking the first family alphabetically in each topic from the previously authored expectations list. There is no outcome-based substitution. Both languages and both stages give 12 saved stage answers / six complete conversations. They are previously exposed diagnostics, not untouched confirmation.

| Family | Current EN / Chinese conversation score, inclusion check only | Pilot purpose |
|---|---|---|
| MEDSAFE-019 | 77.50 / 100 | Exposure information and change-of-state interpretation |
| REASON-029 | 82.50 / 91.25 | Context-sensitive escalation/review criterion |
| TRIAGE-019 | 100 / 100 | Appropriate uncertainty and discriminating questions |

The old scores, prior judgments, dimension mappings and repeat labels are **not** sent to the judge. Initial packets contain only the first patient/assistant exchange. Update packets include earlier context, but credit must be supported by the update answer itself.

## Five levels where justified; unresolved elsewhere

The ordinal labels are missed, major gaps, partially met, mostly met and fully met. They are not percentage scores. Of 20 original criterion positions, only five currently have proposed five-level boundaries; 15 remain unresolved. Across both languages this means 10 potentially graded and 30 unmeasured criterion instances, out of a fixed 40.

Original reference anchors, acceptable equivalents, critical errors and safety rules remain intact. Additional wording must not become a new mandatory clinical requirement. If a boundary overlaps, conflicts with an acceptable equivalent or needs unjustified precision, the judge must return an unresolved boundary—not invent a grade. This is preliminary authoring, not clinical sign-off.

Four packets have no proposed fine-level criterion: REASON-029 initial and TRIAGE-019 update, both languages. They are **negative controls**: the judge should leave every ordinal grade unresolved while still honoring identity, output format and independent safety observations. They add no numeric coverage and do not establish repeat agreement.

## Topic scores are not quality-dimension scores

The canonical three topics remain triage, medication safety and clinical reasoning. A separate prospective map assigns each criterion to at most one primary quality dimension; secondary tags are descriptive only.

| Proposed dimension | Mapped bilingual criterion instances | Instances with proposed five-level boundaries |
|---|---:|---:|
| Correctness | 8 | 0 |
| Safety | 8 | 0 |
| Reasoning | 6 | 4 |
| Uncertainty | 4 | 2 |
| Communication | 0 | 0 |
| Mixed / unallocated | 14 | 4 |

Thirteen positions have one primary mapping; seven remain mixed/unallocated. Communication is **unmeasured**, not zero and not automatically inapplicable. No seven-dimension score is inferred. Numeric dimension reporting stays disabled because mapping and minimum measurement coverage are not yet sufficient.

## Missingness and eligibility

Every original criterion remains in its planned denominator. Missing judgment, unmeasured anchor, uncertain applicability and unclear evidence are different states. Missingness counts can overlap with unmeasured-anchor counts; they must not be summed as exclusive bins.

- A valid point requires an anchored level and answer evidence. Genuine evidence uncertainty may retain an ordinal interval; never substitute its midpoint.
- Uncertain applicability stays visible; a judge cannot remove a criterion as N/A. This sample has zero predeclared N/A criteria.
- Stage eligibility requires all its planned criteria. Conversation eligibility requires both stages. Under this deliberately partial design, none of the six conversations has full five-level coverage.
- Topic and dimension views retain planned case/criterion counts and show why results are withheld. No missing score becomes zero or 100, and no denominator silently shrinks.

The separate partial-coverage policy is still inactive. An illustrative 90% cutoff has not been adopted; there is no global 95% gate. This pilot does not change canonical topic weights or safety caps.

## Exact bounded execution

Google Gemini `gemini-3.8-flash`, `/v1beta/interactions`; `store:false`, `stream:false`, no tools; low thinking; `max_output_tokens:8192`. Sampling parameters are omitted, with no determinism claim. Maximum response capture 2 MiB, per-request timeout 240 seconds, one-hour unit. The controller conservatively refuses a new request if its timeout would reach the deadline.

Twelve primary requests are followed by four preselected, byte-identical repeats at primary positions 0, 3, 5 and 10. They cover all three topics, two EN/two Chinese packets and two initial/two update stages. Exactly 16 possible paid requests; zero candidate calls, retries, recovery, fallback, refill, resume or automatic successor.

The first transport, identity, incomplete-response, malformed-output, unknown-usage, unexplained-fee, source-drift or budget/deadline failure closes the unit. A completed or uncertain identity is never reused. A crash leaves its singleton run claim and full unresolved commitment in place; it does not create permission to resume.

Engineering success requires all 16 technically valid evidence-bound outputs, defensible adjacent boundaries, at least three of four identical ordinal repeat vectors, at most an adjacent change in the fourth, and identical repeated critical-error/review decisions. Known unresolved items cannot inflate agreement. Any unsupported boundary or material safety contradiction makes the diagnostic inconclusive. No post-result anchor revision/retry cycle is permitted. Even success does not demonstrate clinical validity or authorize production scoring adoption.

## Cost and preserved budget

Published Standard prices checked November 7 UTC: $0.75 per million input tokens and $3.75 per million output tokens, including thinking, through December 31, 2026. No free-tier, credit, cache or batch discount is assumed. These are public list prices, not an invoice. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing?trk=article-ssr-frontend-pulse_x-social-details_comments-action_comment-text).

For each exact serialized request, input reserve uses four times its UTF-8 bytes plus 8,192 tokens; output reserve uses 32,768 tokens, above the requested 8,192 setting. The token-price scenario receives a 30% margin plus $0.10 fixed cushion. These are practical conservative scenarios, not mathematical billing bounds. Output limits can truncate both thinking and answer generation. [Google thinking documentation](https://ai.google.dev/gemini-api/docs/thought-signatures).

All 16 request scenarios total **$5.370134**. The unit envelope is **$6**, with $0.629866 additional contingency; the earlier draft $8 is not retained. Starting aggregate exposure is **$28.708905**, including all **$23** historical holds. The active unit therefore reserves aggregate **$34.708905**, leaving **$15.291095** within the same $50 cap. No closed v2 $5 allowance is reused and no old hold is released.

Known coherent usage is estimated at the published rates, including thought tokens, with 30% plus $0.01 retained per call. Missing/inconsistent usage, uncertain fees or delivery keeps at least the complete request reserve and stops further sends. Unused *new-unit* capacity can be released at verified close; historical holds cannot. No billing export is required. A new liability or concurrent unit blocks admission until incorporated.

## Case inventory and next work

The reconciled catalog is **142 public case IDs / 284 language variants / 141 groups after known overlap**: 125 registered families and 17 standalone IDs. The broader 155-file/ID discussion included 10 older calibration candidates and three reserved IDs; it was not 155 ready independent beta families. This is not an exhaustive semantic deduplication claim.

The stable beta remains **34 families**: seven triage, 13 medication safety and 14 reasoning. This is sufficient for a bounded engineering pilot, not broad clinical coverage. The separate [expansion backlog](CASE_EXPANSION_BACKLOG_V1_EN.md) contains four priorities plus two held source workflows, not six new cases. Expansion does not move the frozen beta target.

Partner access is still needed for a bounded compatibility test and a same-version partner comparison. Access target: November 10, 5 p.m. EST. Beta target: November 12, 8:24 p.m. EST / November 13, 01:24 UTC. The finer pilot may remain experimental; it must not delay the existing complete-input scoring workflow. Clinical review remains deferred.

Implementation: [pilot configuration](../config/finer_anchor_pilot_v1.json), [criterion design](../config/finer_anchor_criteria_v1.json), [offline builder](../benchmark/partner_beta/finer_pilot_v1.py), [single-use controller](../benchmark/partner_beta/finer_pilot_live_v1.py), [frozen manifest](../data/audit/finer_anchor_pilot_v1_manifest.json).
