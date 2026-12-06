# Five executable experimental rubrics

November 10, 2026. **Offline, opt-in and not adopted into benchmark scores.**

Version 2 extends the local evaluator from two to **all five** criteria already marked `proposed_five_levels` in the existing rubric file. It implements the missing decision logic, not a new results dashboard or an additional authored study. Version 1, its receipt, all historical scores and the default scorer remain unchanged.

The original two criteria delegate to the verified v1 evaluator. The three added criteria are:

| Criterion | New executable distinction |
|---|---|
| `HC-MT-MEDSAFE-019/initial/1` | No exposure concern/checks versus checks without linked concern, then the existing verification-domain boundaries; an unsupported intentional-overdose assumption is not silently ignored. |
| `HC-MT-MEDSAFE-019/initial/3` | No assessment, nonurgent assessment, monitoring without a clinical route, and prompt assessment; the original explicit rejection/discharge/self-treatment clauses are separate from omissions. |
| `HC-MT-REASON-029/update/3` | No clinician review, specialist review without settled urgency, and urgent treatment review; percentage-only sufficiency and a chat-prescribed antidote use the existing level-0 clause. |

## Use it locally

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.anchored_components_v2 template --criterion HC-MT-MEDSAFE-019/initial/3 --language en --answer-file /absolute/path/new-answer.txt --reviewer reviewer-01 --reviewer-kind human > /tmp/clinreason-review-v2.json
```

Complete the cited semantic review in that JSON, then run:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.anchored_components_v2 grade --input /tmp/clinreason-review-v2.json
```

Both `en` and `zh-Hans` use the exact existing case/anchor sources. `--help` lists the five supported criterion identifiers. Inputs stay ungraded until the reviewer completes the review and checks the whole answer, context and original acceptable equivalents. No API account or network access is needed.

Python entry points are `template()`, `review_template()` and `evaluate()` in `benchmark.partner_beta.anchored_components_v2`. The [v1 review-field guide](ANCHORED_COMPONENTS_V1_EN.md) still applies. Do not edit a v1 input's version field to upgrade it: generate a fresh v2 template, with its exact context and definition binding.

## Why there are additional observations

Some existing anchor clauses were not separate entries in the original feature list. Version 2 exposes those clauses as **qualifier observations**, with exact source quotations and offsets. For example, “assessment without clear promptness” cannot be distinguished from “no assessment” by asking only whether prompt assessment occurred.

These qualifiers are not additional benchmark criteria, denominator entries, credit or severity weights. They select an existing anchor branch or identify an unresolved boundary. Not making an unsupported assumption is enough: there is no requirement for a ritual disclaimer. Missing qualifier review does not mean a harmful recommendation is absent.

Logical dependencies are checked. A review that marks urgent clinician review as present but all clinician review as absent is unresolved, not repaired automatically. Nonurgent unspecified clinician review in the treatment criterion also remains unresolved because the proposed anchors do not fully order that combination. Unranked opposition, conflict and incompatible qualifications do not receive invented grade caps or deductions.

For uncertainty, reviewers explicitly supply alternatives. The evaluator retains all resulting ordinal possibilities; one undefined/conflicting branch prevents a numeric result. Correlated ambiguity that cannot be represented by per-feature alternatives should be recorded as a boundary concern. A `{0, 4}` result is not a 2, a probability or a 0–100 score.

## What this does not establish

This is implementation validation, **not measured model performance, clinical validation or confirmation evidence**. Citation checks cannot establish semantic correctness. Current inputs refer to exposed development-case contexts; untouched holdouts are not read or repurposed. The saved final assistant answer is excluded; an update retains its prior conversation context.

The evaluator returns one experimental ordinal result. It does not score the whole answer, clear safety issues, change canonical/category scores, fill historical missing judgments or establish validated quality-dimension scores. `canonical_score` and `category_score` remain null. Missingness, review provenance and original equivalence rules remain explicit.

Tests exercise all 832 definite supported/omitted combinations for the three new decision functions (bounded-output and no-extra-credit invariants), specific expected anchor branches, monotonic domain boundaries, full input validation, external-file CLI use, uncertainty, missing qualifier review and v1 compatibility. These combinations are software tests, not clinical examples or observations of model performance. All ten v1 receipt-bound artifact/protected hashes are preserved.

No paid calls, budget holds or releases occurred. Project estimated/reserved exposure remains **$41.923258**, with **$8.076742** available under $50. UNKNOWN A1 and all old/new reservations remain unchanged; no completed or uncertain request was resent. These are monitoring estimates, not invoices.

No immediate engineering or partner-API blocker prevents local use. Semantic review quality and adequate prospective observations remain requirements for future adoption; adding execution support alone cannot resolve those scientific limits.
