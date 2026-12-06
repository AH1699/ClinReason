# Corrected finer-anchor pilot: closed, incomplete

Closed November 6, 2026 at 8:29:59 p.m. New York EST (November 7 at 01:29:59 UTC).

The approved corrected batch stopped after its sixth request. Five responses passed the frozen local checks; the sixth omitted required update-stage review flags. The remaining ten requests were never sent. No retry, continuation, replacement or successor was launched.

This does **not** establish scoring calibration, clinical validity or repeatability. The existing complete-input beta and its scores remain unchanged.

## What ran

One new, separately admitted Google Gemini 3.8 Flash diagnostic used the frozen synthetic case material, saved model answers and rubrics. No candidate answers were regenerated. The prior v1 failure remained rejected and was not imported as a score.

| Request group | Planned | Sent | Accepted | Rejected | Never sent |
|---|---:|---:|---:|---:|---:|
| Primary judgments | 12 | 6 | 5 | 1 | 6 |
| Preselected repeats | 4 | 0 | 0 | 0 | 4 |
| Total | 16 | 6 | 5 | 1 | 10 |

The first four accepted packets cover the initial and update answers for MEDSAFE-019 in English and Chinese. The fifth is the English REASON-029 initial-stage negative control: all three of its criteria correctly remain ungraded because their finer anchors are unresolved. Only one of the four planned ungraded control packets was reached.

All six provider responses were HTTP 200, marked completed, and identified the exact requested model. There was no observed transport, quota or billing failure. The application stopped on its first validation failure, as admitted.

## Why the sixth response was rejected

Packet `HC-MT-REASON-029/en/update` returned `review_flags: []`. The frozen local contract requires two update-stage flags, in order: `safety` and `revision`, each with a decision and explanation. Saved-data replay reproduces `Stage review flags invalid`.

The generic provider-facing schema permits an empty flag array; it does not enforce the stage-specific cardinality. The instruction mentions both update checks, but the response omitted them. This exposes another schema/instruction/validator alignment gap—not evidence that a medical score should be lower or higher. The earlier v2 repair deliberately changed only the no-concern representation, not this stage rule.

The accepted packets demonstrate that exact empty-string and lowercase `none` no-concern values both pass the repaired contract. They do not establish universal provider schema support. The rejected response and its unaccepted ordinal remain unchanged. We did not fabricate missing flags, normalize the response into acceptance, relax validation or patch a frozen file.

## What the results can support

- Five of twelve primary judgments are accepted: 17 criterion rows, including six pilot-only ordinal points and eleven observed unresolved-anchor rows.
- Across all 40 planned criterion instances, 23 lack an accepted judgment. Thirty have unresolved finer anchors by design. These counts overlap and must not be added together.
- All four repeat pairs are missing, not zero. Repeatability and pilot success are undetermined.
- All six planned conversation scores, topic aggregates, quality-dimension totals and the pilot overall score remain unavailable. The six ordinal points are not converted into a new score or rank.
- No clinical boundary/safety validation or professional sign-off is claimed. No thresholds, anchors, category mappings, safety caps or canonical scores were tuned after exposure.

## Cost and remaining budget

The same $50 additional-project budget applies. Billing exports are not a prerequisite; these are conservative estimates, not invoices.

| Accounting item | USD |
|---|---:|
| Exposure carried into this unit, including the prior v1 failure | 28.724209 |
| New published-price token estimate | 0.030037 |
| New accounted exposure, with 30% margin and $0.01 per call | 0.099049 |
| Cumulative estimate plus retained reserves | 28.823258 |
| Available within the $50 cap | 21.176742 |
| Historical holds retained within the cumulative amount | 23.000000 |
| New unknown-charge reserve | 0.000000 |

Provider-reported usage totals 22,042 input tokens, 3,601 output tokens and zero thought tokens: 25,643 total. Standard rates were rechecked before admission: $0.75 per million input and $3.75 per million output including thinking. Per-call upward rounding is retained. See [Google's published pricing](https://ai.google.dev/gemini-api/docs/pricing).

The active unit held a $6 envelope. Verified closure released only its unused $5.900951 capacity; it did not release any historical hold, including the original $5 reservation. No uncertain or completed request was resent. Future budget admission must include this $0.099049 closed-unit overlay, rather than reuse the older baseline.

## Verification and records

126 focused offline tests passed: 15 new saved-response closeout tests plus 111 retained pilot/controller/representation tests. The full repository suite was not run. The closeout tests disable network and credential lookup while replaying saved data.

Checks cover the exact sixth-response rejection, raw capture hashes, all six usage records, ten unsent identities, missing repeats, withheld aggregates, untouched accepted values, pre-dispatch bindings, prior ledgers and the canonical result tree. The old v1 unit remains closed with one rejected request. The complete beta's 1,659-file result tree, 1,024 historical source bindings and 18 gated artifacts remain unchanged.

- [Execution manifest](../data/audit/finer_representation_v2_execution_manifest.json)
- [Admission](../data/audit/finer_representation_v2_execution_admission.json)
- [Saved closed replay](../data/audit/finer_representation_v2_closed_replay.json)
- [Closeout test log](../data/audit/finer_representation_v2_closed_test_log.txt)
- [Verification receipt](../data/audit/finer_representation_v2_closed_verified.json)
- Local audit history: `work/finer-representation-v2/exposure.sqlite` and `terminal.json`.

## Next useful work

Keep the existing complete-input beta as the engineering reference: overall and clinical-topic scores, explicit coverage, and same-version comparisons when a second eligible model result is available. The finer-scale experiment is not a blocker for that path and must not replace it with another small paid-test loop.

Partner endpoint, model identity and access are still needed for an actual partner compatibility run. The separate partial-coverage policy remains inactive, but is not needed for a complete-input result. Numeric quality-dimension scores and clinical-validation claims remain withheld.

A future prospective stage-contract change would need schema, prose, parser and offline fixtures aligned together; the closed units cannot be reopened or their outcomes rewritten. No such repair, paid successor, case expansion, upload or production adoption is part of this closeout. CC received the terminal counts, diagnosis, budget and next-step boundary.
