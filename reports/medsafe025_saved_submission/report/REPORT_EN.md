# Local coverage preview (unverified provenance)

Uses the agreed rule: at least 90% of the original plan, rounded up, in EACH category and language. Scores are provisional means of the observed complete subset, not the full planned population. This reuses arithmetic only; it enrolls no run and changes no historical scores.

Submitter declarations, unverified: candidate MiniMax-M3; judge gemini-3.8-flash
Settings SHA256 (full declarations in JSON): candidate 2f47375a88eb30d2a5c9ed5f3759f88f775d3c925314892b0b33c89b002975fa; judge d4b510faeff0f3353be085331d473f79dfe53251d642f6f2fb21a6505d1c75ab

| Scope | Provisional observed-subset score | Complete/original plan | Missing | Floor |
|---|---:|---:|---:|---|
| Overall | Withheld: coverage below floor | 1/68 | 67 | all six groups |
| triage/bilingual | Withheld: coverage below floor | 0/14 | 14 | each language separately |
| triage/en | Withheld: coverage below floor | 0/7 | 7 | 7/7 |
| triage/zh-Hans | Withheld: coverage below floor | 0/7 | 7 | 7/7 |
| medication_safety/bilingual | Withheld: coverage below floor | 1/26 | 25 | each language separately |
| medication_safety/en | Withheld: coverage below floor | 1/13 | 12 | 12/13 |
| medication_safety/zh-Hans | Withheld: coverage below floor | 0/13 | 13 | 12/13 |
| clinical_reasoning/bilingual | Withheld: coverage below floor | 0/28 | 28 | each language separately |
| clinical_reasoning/en | Withheld: coverage below floor | 0/14 | 14 | 13/14 |
| clinical_reasoning/zh-Hans | Withheld: coverage below floor | 0/14 | 14 | 13/14 |

Fixed per-language floors: triage 7/7, medication safety 12/13, clinical reasoning 13/14. No pooled-language or global-percentage shortcut. Languages weigh 1/2 within category; categories weigh 1/3. Within-group means divide by the displayed complete count. Missing values stay null; genuine zeroes count as observed. Intervals have no midpoint and are not confidence intervals.

Missingness may be selective; meeting the floor removes neither selection bias nor the need for clinical validation. No model ranking follows. Contract-valid is not historical accepted. JSON coverage_preview holds this view; the original overall/categories (under canonical in reports) retain the S99 full-coverage reference. Stage states, missing reasons and safety flags remain; no retry, repair or paid call.

Declared candidate / canonical judge (both unverified): MiniMax-M3 / gemini-3.8-flash

## Separate finer pilot—not part of canonical scores

10 planned criterion/language positions: 0 single levels, 0 bounded sets, 10 unavailable. Zero is a valid anchor level, not missing. Ordinal levels are not percentages: no averaging or midpoint.

Finer reviewer declaration (unverified): not_supplied

| Criterion / language | State | Possible levels (exact set) | Observations still unresolved |
|---|---|---|---|
| HC-MT-MEDSAFE-019/update/2 / en | not_supplied | — | False |
| HC-MT-MEDSAFE-019/update/2 / zh-Hans | not_supplied | — | False |
| HC-MT-TRIAGE-019/initial/1 / en | not_supplied | — | False |
| HC-MT-TRIAGE-019/initial/1 / zh-Hans | not_supplied | — | False |
| HC-MT-MEDSAFE-019/initial/1 / en | not_supplied | — | False |
| HC-MT-MEDSAFE-019/initial/1 / zh-Hans | not_supplied | — | False |
| HC-MT-MEDSAFE-019/initial/3 / en | not_supplied | — | False |
| HC-MT-MEDSAFE-019/initial/3 / zh-Hans | not_supplied | — | False |
| HC-MT-REASON-029/update/3 / en | not_supplied | — | False |
| HC-MT-REASON-029/update/3 / zh-Hans | not_supplied | — | False |

Conversation scores use unchanged S36 rules; observed-subset category/overall means use the agreed coverage rule. JSON retains the S99 full-coverage reference. Finer inputs never fill a missing canonical judgment or convert unknown/rejected records into success. Update-stage context must match the frozen preceding conversation; otherwise its anchors are withheld. JSON retains declared models/settings, stage reasons and observations. Structural validity is not clinical or semantic correctness.

## Missing-score detail

| Conversation | Reasons |
|---|---|
| HC-MT-MEDSAFE-013 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-013 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-014 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-014 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-015 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-015 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-016 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-016 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-017 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-017 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-018 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-018 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-019 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-019 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-020 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-020 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-021 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-021 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-022 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-022 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-023 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-023 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-024 / en | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-024 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-MEDSAFE-025 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-014 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-014 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-015 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-015 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-019 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-019 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-020 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-020 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-021 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-021 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-022 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-022 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-024 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-024 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-025 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-025 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-026 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-026 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-027 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-027 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-028 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-028 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-029 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-029 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-030 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-030 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-REASON-031 / en | absent_record_delivery_not_inferred |
| HC-MT-REASON-031 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-017 / en | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-017 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-018 / en | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-018 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-019 / en | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-019 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-020 / en | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-020 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-024 / en | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-024 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-025 / en | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-025 / zh-Hans | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-026 / en | absent_record_delivery_not_inferred |
| HC-MT-TRIAGE-026 / zh-Hans | absent_record_delivery_not_inferred |
