# Local coverage preview (unverified provenance)

Uses the agreed rule: at least 90% of the original plan, rounded up, in EACH category and language. Scores are provisional means of the observed complete subset, not the full planned population. This reuses arithmetic only; it enrolls no run and changes no historical scores.

Submitter declarations, unverified: candidate MiniMax-M3.1-Flash; judge gemini-3.8-flash
Settings SHA256 (full declarations in JSON): candidate 0f1277e1657e88d080d9b5cc2c5b1aa65ae6ec5f0f36f3352e7b4b5c4b7f98d8; judge b665d4015212dd16d0b167151181f5d77c84b26f859992db946d55666a91576b

| Scope | Provisional observed-subset score | Complete/original plan | Missing | Floor |
|---|---:|---:|---:|---|
| Overall | 96.65 | 68/68 | 0 | all six groups |
| triage/bilingual | 98.21 | 14/14 | 0 | each language separately |
| triage/en | 97.14 | 7/7 | 0 | 7/7 |
| triage/zh-Hans | 99.29 | 7/7 | 0 | 7/7 |
| medication_safety/bilingual | 96.96 | 26/26 | 0 | each language separately |
| medication_safety/en | 95.58 | 13/13 | 0 | 12/13 |
| medication_safety/zh-Hans | 98.33 | 13/13 | 0 | 12/13 |
| clinical_reasoning/bilingual | 94.79 | 28/28 | 0 | each language separately |
| clinical_reasoning/en | 94.20 | 14/14 | 0 | 13/14 |
| clinical_reasoning/zh-Hans | 95.39 | 14/14 | 0 | 13/14 |

Fixed per-language floors: triage 7/7, medication safety 12/13, clinical reasoning 13/14. No pooled-language or global-percentage shortcut. Languages weigh 1/2 within category; categories weigh 1/3. Within-group means divide by the displayed complete count. Missing values stay null; genuine zeroes count as observed. Intervals have no midpoint and are not confidence intervals.

Missingness may be selective; meeting the floor removes neither selection bias nor the need for clinical validation. No model ranking follows. Contract-valid is not historical accepted. JSON coverage_preview holds this view; the original overall/categories (under canonical in reports) retain the S99 full-coverage reference. Stage states, missing reasons and safety flags remain; no retry, repair or paid call.

Declared candidate / canonical judge (both unverified): MiniMax-M3.1-Flash / gemini-3.8-flash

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
