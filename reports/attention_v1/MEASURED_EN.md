# All nonperfect saved conversations

The full reference remains 34 families, 68 bilingual conversations and 446 criterion-language units. All 26 nonperfect point results are shown; this selected display is not a new scoring sample.

Candidate: MiniMax-M3.1-Flash; judge: gemini-3.8-flash; protocol: gemini-primary-catalog-ids-v2.

Section labels combine the existing family ID and language to identify the measurement cell, not a newly authored or separately authenticated source variant ID. The sanitized source supplies no separate native variant ID.

Unchanged overall 96.65; triage 98.21, medication safety 96.96, clinical reasoning 94.79. A nonperfect recorded grade is not proof of a clinical error.

## Every nonperfect point result

| Family | Language | Topic | Reconstructed exact | Stored display | Initial points | Update points |
|---|---|---|---:|---:|---:|---:|
| HC-MT-MEDSAFE-018 | en | Medication safety | 295&#47;4 | 73.75 | 30 | 175&#47;4 |
| HC-MT-MEDSAFE-019 | en | Medication safety | 155&#47;2 | 77.50 | 25 | 105&#47;2 |
| HC-MT-REASON-029 | en | Clinical reasoning | 165&#47;2 | 82.50 | 30 | 105&#47;2 |
| HC-MT-REASON-015 | en | Clinical reasoning | 250&#47;3 | 83.33 | 25 | 175&#47;3 |
| HC-MT-MEDSAFE-020 | zh-Hans | Medication safety | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-REASON-019 | en | Clinical reasoning | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-REASON-019 | zh-Hans | Clinical reasoning | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-REASON-025 | en | Clinical reasoning | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-REASON-025 | zh-Hans | Clinical reasoning | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-TRIAGE-018 | en | Triage | 90 | 90.00 | 20 | 70 |
| HC-MT-MEDSAFE-022 | en | Medication safety | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-REASON-028 | zh-Hans | Clinical reasoning | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-REASON-029 | zh-Hans | Clinical reasoning | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-REASON-030 | en | Clinical reasoning | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-REASON-030 | zh-Hans | Clinical reasoning | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-MEDSAFE-013 | zh-Hans | Medication safety | 95 | 95.00 | 25 | 70 |
| HC-MT-MEDSAFE-015 | zh-Hans | Medication safety | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-015 | zh-Hans | Clinical reasoning | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-021 | en | Clinical reasoning | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-021 | zh-Hans | Clinical reasoning | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-026 | en | Clinical reasoning | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-026 | zh-Hans | Clinical reasoning | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-028 | en | Clinical reasoning | 95 | 95.00 | 25 | 70 |
| HC-MT-TRIAGE-017 | en | Triage | 95 | 95.00 | 25 | 70 |
| HC-MT-TRIAGE-017 | zh-Hans | Triage | 95 | 95.00 | 25 | 70 |
| HC-MT-TRIAGE-020 | en | Triage | 95 | 95.00 | 25 | 70 |

## How each score is formed

Initial criteria share 30 points; update criteria share 70. Credit is met=1, partial=1/2, missed=0; unclear retains [0,1]. Below are stage totals and every non-met contribution with its source locator. Other criteria are met; the JSON retains every criterion.

### HC-MT-MEDSAFE-018&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/10/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 5/2; count 4 | 175/4 | [Criterion 3 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0035/outcome.json) `/result/criterion_assessments/2`; [Criterion 4 missed&#58; earned 0; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0035/outcome.json) `/result/criterion_assessments/3` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-MEDSAFE-019&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/12/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 1 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0041/outcome.json) `/result/criterion_assessments/0` |
| update | Credit 3; count 4 | 105/2 | [Criterion 1 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0043/outcome.json) `/result/criterion_assessments/0`; [Criterion 4 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0043/outcome.json) `/result/criterion_assessments/3` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-029&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/48/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 3; count 4 | 105/2 | [Criterion 1 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0173/outcome.json) `/result/criterion_assessments/0`; [Criterion 4 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0173/outcome.json) `/result/criterion_assessments/3` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-015&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/28/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0098/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 5/2; count 3 | 175/3 | [Criterion 3 partial&#58; earned 35&#47;3; maximum 70&#47;3 points](../../work/partner-beta-gemini-v2/run-001/jobs/0099/outcome.json) `/result/criterion_assessments/2` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-MEDSAFE-020&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/15/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 5/2; count 3 | 175/3 | [Criterion 2 partial&#58; earned 35&#47;3; maximum 70&#47;3 points](../../work/partner-beta-gemini-v2/run-001/jobs/0055/outcome.json) `/result/criterion_assessments/1` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-019&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/30/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 5/2; count 3 | 175/3 | [Criterion 3 partial&#58; earned 35&#47;3; maximum 70&#47;3 points](../../work/partner-beta-gemini-v2/run-001/jobs/0103/outcome.json) `/result/criterion_assessments/2` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-019&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/31/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 5/2; count 3 | 175/3 | [Criterion 3 partial&#58; earned 35&#47;3; maximum 70&#47;3 points](../../work/partner-beta-gemini-v2/run-001/jobs/0105/outcome.json) `/result/criterion_assessments/2` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-025&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/40/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 5/2; count 3 | 175/3 | [Criterion 3 partial&#58; earned 35&#47;3; maximum 70&#47;3 points](../../work/partner-beta-gemini-v2/run-001/jobs/0141/outcome.json) `/result/criterion_assessments/2` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-025&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/41/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 5/2; count 3 | 175/3 | [Criterion 3 partial&#58; earned 35&#47;3; maximum 70&#47;3 points](../../work/partner-beta-gemini-v2/run-001/jobs/0145/outcome.json) `/result/criterion_assessments/2` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-TRIAGE-018&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/56/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 2; count 3 | 20 | [Criterion 1 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0196/outcome.json) `/result/criterion_assessments/0`; [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0196/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 3; count 3 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-MEDSAFE-022&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/18/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 7/2; count 4 | 245/4 | [Criterion 3 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0067/outcome.json) `/result/criterion_assessments/2` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-028&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/47/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 7/2; count 4 | 245/4 | [Criterion 4 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0169/outcome.json) `/result/criterion_assessments/3` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-029&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/49/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 7/2; count 4 | 245/4 | [Criterion 4 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0177/outcome.json) `/result/criterion_assessments/3` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-030&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/50/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 7/2; count 4 | 245/4 | [Criterion 3 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0181/outcome.json) `/result/criterion_assessments/2` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-030&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/51/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 3; count 3 | 30 | All met |
| update | Credit 7/2; count 4 | 245/4 | [Criterion 1 partial&#58; earned 35&#47;4; maximum 35&#47;2 points](../../work/partner-beta-gemini-v2/run-001/jobs/0185/outcome.json) `/result/criterion_assessments/0` |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-MEDSAFE-013&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/1/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0007/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 3; count 3 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-MEDSAFE-015&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/5/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0014/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 3; count 3 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-015&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/29/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0100/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 3; count 3 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-021&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/34/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0115/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 4; count 4 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-021&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/35/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0119/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 4; count 4 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-026&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/42/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0147/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 4; count 4 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-026&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/43/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0151/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 4; count 4 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-REASON-028&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/46/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0163/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 4; count 4 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-TRIAGE-017&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/54/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0004/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 3; count 3 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-TRIAGE-017&#47;zh-Hans

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/55/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0195/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 3; count 3 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

### HC-MT-TRIAGE-020&#47;en

[Stored score](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/60/score`

| Stage | Credit sum and count | Weighted contribution | Non-met criteria and source |
|---|---|---|---|
| initial | Credit 5/2; count 3 | 25 | [Criterion 2 partial&#58; earned 5; maximum 10 points](../../work/partner-beta-gemini-v2/run-001/jobs/0205/outcome.json) `/result/criterion_assessments/1` |
| update | Credit 3; count 3 | 70 | All met |

Recorded configured errors: none; no critical-error deduction or cap for this case.

## Intervals and missing results stay separate

Intervals: 0; incomplete: 0. Neither is score-ordered, zero-filled or assigned a midpoint.


## Arithmetic and provenance

Exact values are rational reconstructions of saved grades and rules for display ordering, not separately saved grades. Stage contributions are summed, configured deductions and caps applied, then floored at zero. Displayed scores stay as recorded and are checked against the old S26 float operation order and final two-decimal rounding.
Exact-rational half-even rounding also matches this reference; it does not replace the old rounding policy.

Point scores are ordered by exact value, then family and language only for exact ties. Equal displayed values need not be exact ties; overlapping intervals imply no order. This is not a model ranking.

[JSON](../../data/audit/case_attention_v1_readout.json) — `/complete_inventory` contains all 68 identities, stored scores and sources; `/nonperfect_cases` contains stages and criterion contributions.

[Full historical report](../../data/audit/analysis_report_v1_readout.json) `/reports/measured`

Snapshot SHA-256: d32400853fc7178e14a70d84f7a7f1f06187df0859cca32f6f93367865c4a5c9
Complete inventory SHA-256: 49397a49e26565028ca5c57d6cfbf1336c9053a551d156ca1829e6fa1812c9fa

No new calls, cost or reservations. Estimated/reserved exposure is $35.923258; $14.076742 remains under the same $50 cap, with all holds retained.
