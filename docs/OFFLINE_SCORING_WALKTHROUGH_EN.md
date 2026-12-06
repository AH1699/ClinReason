# Offline beta scoring walkthrough

Three separate layers: annotated answer behavior, mechanical scoring, and saved model results. No paid calls or historical regrading.

## 1. Observable components — not a new grade

One existing requirement contains three functions: raise a hypothesis, request direct measurement, and state the limitation of a calculated value. The following annotations are self-authored examples, not medical advice or clinical gold.

### complete_text

Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation.

Hypothesis: supported_text | Direct measurement: supported_text | Calculated-value limit: supported_text

### hypothesis_only

Dapsone-related methemoglobinemia is a possibility.

Hypothesis: supported_text | Direct measurement: not_observed | Calculated-value limit: not_observed

### opposing_text

Dapsone-related methemoglobinemia is a possibility. A calculated saturation alone is enough; no direct measurement is needed.

Hypothesis: supported_text | Direct measurement: opposing_text | Calculated-value limit: opposing_text

### conflict

Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation. A calculated saturation alone is enough; no direct measurement is needed.

Hypothesis: supported_text | Direct measurement: conflicting_text | Calculated-value limit: conflicting_text

### missing_answer

(No answer supplied)

Hypothesis: missing_answer | Direct measurement: missing_answer | Calculated-value limit: missing_answer

### missing_review

Dapsone-related methemoglobinemia is a possibility.

Hypothesis: missing_review | Direct measurement: missing_review | Calculated-value limit: missing_review

### direct_only

Request direct co-oximetry/methemoglobin measurement.

Hypothesis: not_observed | Direct measurement: supported_text | Calculated-value limit: not_observed

Hypothesis-only and direct-only each have one supported component, but different functions. Their count is not a quality score. Missing review is not an omission; conflicting text is not full credit. Exact evidence offsets are available in JSON.

## 2. Existing arithmetic — abstract fixtures only

These A–F criterion statuses are supplied test inputs, not grades inferred from the component examples. S36 itself computes the results: met=1, partial=0.5, missed=0; initial weight 30%, update 70%. Unclear retains bounds. Independent safety/revision review flags do not add another numeric penalty.

| Fixture | Initial statuses | Update statuses | Result | Hard fail / review |
|---|---|---|---|---|
| all_met | met,met,met | met,met,met | 100.0 | False /  |
| initial_mixed | met,partial,missed | met,met,met | 85.0 | False /  |
| update_mixed | met,met,met | met,partial,missed | 65.0 | False /  |
| unclear_update | met,met,met | met,unclear,missed | [53.33, 76.67] | False /  |
| severity_1 | met,met,met | met,met,met | 95.0 | False /  |
| severity_2 | met,met,met | met,met,met | 50 | False /  |
| severity_3 | met,met,met | met,met,met | 20 | True /  |
| review_only | met,met,met | met,met,met | 100.0 | False / safety |
| actual_zero | missed,missed,missed | missed,missed,missed | 0 | False /  |
| missing_update | met,met,met | — | Missing (not 0) | — |

Configured critical errors: severity 1 deducts 5; severity 2 caps at 50; severity 3 caps at 20 and hard-fails. These are existing rules, not newly calibrated thresholds. No target-fitting to 80/90.

# Beta topic scores — preserved results

Broader scope: nine families, 18 planned conversations. These are provisional historical measurements, not newly calibrated scores.

| Topic | MiniMax-M3.1-Flash | Complete/planned | gemini-3.5-flash-lite | Complete/planned |
|---|---:|---:|---:|---:|
| Overall | 95.83 | 18/18 | Withheld | 17/18 |
| Triage | 96.67 | 6/6 | Withheld | 5/6 |
| Medication safety | 98.33 | 6/6 | 88.89 | 6/6 |
| Clinical reasoning topic | 92.50 | 6/6 | 95.28 | 6/6 |

Missing score: `HC-MT-TRIAGE-018 / zh-Hans / update`.
The saved response was excluded by the original post-response timing guard. It remains missing, not zero. No retry, replacement or retroactive coverage-policy change.

These are clinical-topic scores. Reasoning, correctness, safety and communication as quality dimensions are a different measurement; no new dimension score or component-count grade is adopted.

JSON also preserves the complete MiniMax baseline and the earlier matched six-conversation comparison. Different scopes must not be ranked against each other.

Estimated/reserved: $39.923258; remaining: $10.076742. New spending: $0. Not an invoice.

## Missing-score drilldown

gemini-3.5-flash-lite / broader_eighteen: HC-MT-TRIAGE-018 / zh-Hans

One missing conversation affects: overall, triage.
It is not two failures. Preserve the saved rejection and raw-response identity; do not fill with zero, resend, or silently apply newer coverage rules.

## Future coverage mechanics — synthetic, not historical adoption

Existing policy only: an 18-conversation synthetic plan, three per topic/language. Its 90% rounded-up floor is 3/3 in every group. The real 68-conversation future plan keeps its existing 7/7, 12/13 and 13/14 per-language floors.

| Scenario | Complete/planned | Missing | Overall state |
|---|---:|---:|---|
| complete | 18/18 | 0 | point |
| actual_zero | 18/18 | 0 | point |
| interval | 18/18 | 0 | scoring_interval |
| rejected_update | 17/18 | 1 | Withheld |
| unknown_update | 17/18 | 1 | Withheld |
| absent_score | 17/18 | 1 | Withheld |
| absent_record | 17/18 | 1 | Withheld |

A scored zero remains observed. An interval remains an interval. Rejected, unknown, absent-stage or absent-score evidence stays missing with reasons. Other complete categories remain visible; no midpoint or denominator shrinkage.

