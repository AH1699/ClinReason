# Experimental points and category coverage

Four planned experimental conversations are retained, with point availability and withholding reasons shown per row. They cover one exposed triage family, not a category benchmark. Category scores, overall scores and rankings remain unavailable. A missing score is not zero; an unplanned category is not a failed request.

| Conversation | Candidate | Language | Point or reason |
| --- | --- | --- | --- |
| conversation-01 | MiniMax-M3.1-Flash | en | 100.0 |
| conversation-02 | MiniMax-M3.1-Flash | zh-Hans | 95.0 |
| conversation-03 | gemini-3.5-flash-lite | en | 76.67 |
| conversation-04 | gemini-3.5-flash-lite | zh-Hans | 71.67 |

## Category coverage

| Candidate | Category | EN available/planned | ZH available/planned | Category score | Reason |
| --- | --- | --- | --- | --- | --- |
| candidate-a | triage | 1/1 | 1/1 | WITHHELD | single_exposed_family_not_category_benchmark |
| candidate-a | medication_safety | 0/0 | 0/0 | WITHHELD | not_planned_in_trial |
| candidate-a | clinical_reasoning | 0/0 | 0/0 | WITHHELD | not_planned_in_trial |
| candidate-b | triage | 1/1 | 1/1 | WITHHELD | single_exposed_family_not_category_benchmark |
| candidate-b | medication_safety | 0/0 | 0/0 | WITHHELD | not_planned_in_trial |
| candidate-b | clinical_reasoning | 0/0 | 0/0 | WITHHELD | not_planned_in_trial |

Each candidate retains two originally planned conversations; the trial has eight stages and 24 criteria. No 68-case panel or historical labels were filled in. The adopted 90% rule for explicitly bound future runs is unchanged and not applied here.

## Mechanical examples only

These are software fixtures, not model performance or new judgments. Legacy interval examples remain separate and are never pooled with trial points.

| Example | Domain | State | Display |
| --- | --- | --- | --- |
| mechanical_scored_zero | mechanical_fixture_not_measurement | scored_zero | 0.0 |
| criterion_review_reason | mechanical_fixture_not_measurement | semantic_review | WITHHELD: [{"index": 1, "kind": "criterion_review", "stage_slot_id": "stage-01"}] |
| configured_error_review_reason | mechanical_fixture_not_measurement | semantic_review | WITHHELD: [{"error_id": "CE-MT-TRIAGE-024-BORROW", "kind": "error_review", "stage_slot_id": "stage-01"}] |
| safety_review_reason | mechanical_fixture_not_measurement | semantic_review | WITHHELD: [{"dimension": "safety", "kind": "observation_review", "stage_slot_id": "stage-02"}] |
| revision_review_reason | mechanical_fixture_not_measurement | semantic_review | WITHHELD: [{"dimension": "revision", "kind": "observation_review", "stage_slot_id": "stage-02"}] |
| both_stage_absences_grouped:stage-01 | mechanical_fixture_not_measurement | unavailable | WITHHELD: [{"kind": "unavailable_or_unrun_stage", "stage_slot_id": "stage-01"}] |
| both_stage_absences_grouped:stage-02 | mechanical_fixture_not_measurement | unavailable | WITHHELD: [{"kind": "unavailable_or_unrun_stage", "stage_slot_id": "stage-02"}] |
| mechanical-clinical_reasoning:en | legacy_mechanical_fixture | point | 60.0 |
| mechanical-clinical_reasoning:zh-Hans | legacy_mechanical_fixture | absent_record | WITHHELD: ["absent_record_delivery_not_inferred"] |
| mechanical-medication_safety:en | legacy_mechanical_fixture | unknown_delivery | WITHHELD: ["update:judge:unknown"] |
| mechanical-medication_safety:zh-Hans | legacy_mechanical_fixture | point | 40.0 |
| mechanical-triage:en | legacy_mechanical_fixture | scored_zero | 0.0 |
| mechanical-triage:zh-Hans | legacy_mechanical_fixture | legacy_scoring_interval | [20.0, 100.0] (interval; no point) |

Exact sources, protocols, reasons and eligibility are in [the structured mapping](mapping.json); checks are in [verification.json](verification.json). Candidate generation settings differ. These results do not establish fair rankings, clinical calibration or production activation.
