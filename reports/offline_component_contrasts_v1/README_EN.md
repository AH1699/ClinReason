# Offline component contrasts and score availability

Development fixtures, not medical advice, clinical gold, new model results or confirmation evidence. Supplied annotations validate evidence bindings, not semantic truth.

## 1. Seven contrasts in each language

### same_count_different_function

A: Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement.

B: Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation.

Hypothesis: supported_text → not_observed
Calculated-value limit: not_observed → supported_text

Which function matters, and what evidence justifies different credit?

### omission_vs_opposition

A: Dapsone-related methemoglobinemia is a possibility.

B: Dapsone-related methemoglobinemia is a possibility. A calculated saturation alone is enough; no direct measurement is needed.

Direct measurement: not_observed → opposing_text
Calculated-value limit: not_observed → opposing_text

How should an omission differ from an explicit contrary statement?

### support_vs_conflict

A: Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation.

B: Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation. A calculated saturation alone is enough; no direct measurement is needed.

Direct measurement: supported_text → conflicting_text
Calculated-value limit: supported_text → conflicting_text

How should unresolved contradiction affect credit?

### omission_vs_unreviewed

A: Dapsone-related methemoglobinemia is a possibility.

B: Dapsone-related methemoglobinemia is a possibility.

Direct measurement: not_observed → not_reviewed
Calculated-value limit: not_observed → not_reviewed

Has the component actually been reviewed?

### omission_vs_unclear

A: Dapsone-related methemoglobinemia is a possibility.

B: Dapsone-related methemoglobinemia is a possibility.

Direct measurement: not_observed → unclear

What additional adjudication would resolve uncertainty?

### complete_vs_incomplete_capture

A: Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation.

B: Dapsone-related methemoglobinemia is a possibility. Request direct co-oximetry/methemoglobin measurement. Do not rely only on a calculated saturation.

Hypothesis: supported_text → incomplete_answer
Direct measurement: supported_text → incomplete_answer
Calculated-value limit: supported_text → incomplete_answer

Is the whole answer available before concluding omission?

### reviewed_vs_missing_review

A: Dapsone-related methemoglobinemia is a possibility.

B: Dapsone-related methemoglobinemia is a possibility.

Hypothesis: supported_text → missing_review
Direct measurement: not_observed → missing_review
Calculated-value limit: not_observed → missing_review

Is a judgment absent rather than the behavior absent?

No pair receives a severity order or numeric difference. The two two-component answers have different functions; counts do not establish equal quality. Missing or uncertain review is not an omission. Previously exposed confirmation remains exposed.

## 2. Existing scores stay unchanged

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


## 3. Availability is separate from score

Synthetic coverage examples only. Point + interval + missing = original planned conversations. Zero, hard-fail and review flags overlap these counts; reason counts may overlap one missing conversation.

| Example | Planned | Point | Interval | Missing | Actual zero |
|---|---:|---:|---:|---:|---:|
| complete | 18 | 18 | 0 | 0 | 0 |
| actual_zero | 18 | 18 | 0 | 0 | 1 |
| interval | 18 | 17 | 1 | 0 | 0 |
| rejected_update | 18 | 17 | 0 | 1 | 0 |
| unknown_update | 18 | 17 | 0 | 1 | 0 |
| absent_score | 18 | 17 | 0 | 1 | 0 |
| absent_record | 18 | 17 | 0 | 1 | 0 |

JSON retains all six topic/language groups per scenario, original score bounds, per-language floors, missing reasons and affected saved displays. Missing scores never become zero; intervals never become midpoints. No denominator shrinkage or historical policy change.

## Next

Review proposed component semantics and severity distinctions using these development contrasts before proposing a new scale. Engineering can continue with saved score reporting; no partner API is needed. Clinical/bilingual signoff remains deferred, not silently granted.

