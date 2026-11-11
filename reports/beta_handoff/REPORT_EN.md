# ClinReason offline beta: saved scoring evidence

Development and partner demonstration only. Not clinically validated; live partner integration not performed. No regrading or new calls.

## 1. Historical fixed-coverage score cards

This cohort has nine families in two languages. Original overall/category scores are retained; different conditions preclude ranking.


Historical snapshot, independent of current runs and the partner API. Different test conditions preclude ranking.

| Scope | MiniMax M3.1 Flash | Complete/planned | Gemini 3.5 Flash Lite | Complete/planned |
|---|---:|---:|---:|---:|
| overall | 95.83 | 18/18 | Withheld | 17/18 |
| triage | 96.67 | 6/6 | Withheld | 5/6 |
| medication_safety | 98.33 | 6/6 | 88.89 | 6/6 |
| clinical_reasoning | 92.50 | 6/6 | 95.28 | 6/6 |

Gemini accepted criterion positions: 105/108; missing 3. Missing is not zero; denominators are unchanged.

This command does not report current run completion or current budget. No historical scores were recalculated or changed.

## 2. Five-model broad study: saved category means

Different cohort from section 1. The frozen policy averages available cases; incomplete rows say “partial,” with missing scores never zero-filled. Judges remain separate; rows are not score-ranked. No broad-study overall score is defined.

Each cell is “saved mean · usable/planned.” A partial mean cannot fill an older withheld score or represent complete coverage.

### triage · en

| Candidate | Gemini 3.8 Flash judge | MiniMax M3 judge |
|---|---:|---:|
| gemini-3.5-flash-lite | 95.25 · 5/5 | 88.58 · 5/5 |
| gemini-3.8-flash | 92.25 · 5/5 | 88.23 · 4/5 (partial) |
| gemini-4-argon | 98.00 · 5/5 | 98.00 · 5/5 |
| MiniMax-M3.1-Flash | 96.00 · 5/5 | 95.00 · 4/5 (partial) |
| MiniMax-M3 | 96.25 · 5/5 | 96.25 · 5/5 |

### triage · zh-Hans

| Candidate | Gemini 3.8 Flash judge | MiniMax M3 judge |
|---|---:|---:|
| gemini-3.5-flash-lite | 88.42 · 5/5 | 82.92 · 4/5 (partial) |
| gemini-3.8-flash | 96.00 · 5/5 | 96.00 · 5/5 |
| gemini-4-argon | 97.00 · 5/5 | 94.67 · 5/5 |
| MiniMax-M3.1-Flash | 94.25 · 5/5 | 95.00 · 3/5 (partial) |
| MiniMax-M3 | 98.00 · 5/5 | 95.00 · 1/5 (partial) |

### medication_safety · en

| Candidate | Gemini 3.8 Flash judge | MiniMax M3 judge |
|---|---:|---:|
| gemini-3.5-flash-lite | 69.83 · 5/5 | 71.83 · 5/5 |
| gemini-3.8-flash | 85.92 · 5/5 | 86.77 · 4/5 (partial) |
| gemini-4-argon | 90.25 · 5/5 | 90.25 · 5/5 |
| MiniMax-M3.1-Flash | 86.46 · 4/5 (partial) | 90.17 · 5/5 |
| MiniMax-M3 | 92.75 · 5/5 | 95.25 · 5/5 |

### medication_safety · zh-Hans

| Candidate | Gemini 3.8 Flash judge | MiniMax M3 judge |
|---|---:|---:|
| gemini-3.5-flash-lite | 77.92 · 5/5 | 79.67 · 5/5 |
| gemini-3.8-flash | 80.67 · 5/5 | 84.03 · 3/5 (partial) |
| gemini-4-argon | 92.00 · 5/5 | 90.00 · 4/5 (partial) |
| MiniMax-M3.1-Flash | 97.67 · 5/5 | 100.00 · 3/5 (partial) |
| MiniMax-M3 | 97.25 · 5/5 | 100.00 · 3/5 (partial) |

### clinical_reasoning · en

| Candidate | Gemini 3.8 Flash judge | MiniMax M3 judge |
|---|---:|---:|
| gemini-3.5-flash-lite | 90.21 · 6/6 | 87.29 · 6/6 |
| gemini-3.8-flash | 93.96 · 6/6 | 94.38 · 4/6 (partial) |
| gemini-4-argon | 95.63 · 6/6 | 98.25 · 5/6 (partial) |
| MiniMax-M3.1-Flash | 96.25 · 6/6 | 93.96 · 6/6 |
| MiniMax-M3 | 96.25 · 6/6 | 98.25 · 5/6 (partial) |

### clinical_reasoning · zh-Hans

| Candidate | Gemini 3.8 Flash judge | MiniMax M3 judge |
|---|---:|---:|
| gemini-3.5-flash-lite | 93.13 · 6/6 | 93.13 · 6/6 |
| gemini-3.8-flash | 94.79 · 6/6 | 92.00 · 5/6 (partial) |
| gemini-4-argon | 95.63 · 6/6 | 90.00 · 4/6 (partial) |
| MiniMax-M3.1-Flash | 93.33 · 6/6 | 92.19 · 4/6 (partial) |
| MiniMax-M3 | 95.63 · 6/6 | 97.08 · 6/6 |

## 3. Missingness and judge differences

Complete conversations: 293/320; 27 missing. Stage judgments: 613/640 accepted, 26 rejected and 1 excluded. 27 accepted stages belong to incomplete conversations; they do not complete an overall score.

Same-saved-conversation judge pairs: 133/160 comparable, 27 unavailable. Among comparable pairs, 36 have different totals and 37 have different criterion labels. These are record counts, not judge accuracy or reliability estimates.

Equal totals can hide disagreement: `HC-MT-MEDSAFE-019__zh-Hans__gemini-3.5-flash-lite` receives 77.5 from both judges. Original labels remain unadjudicated:

| Stage/criterion | Gemini | MiniMax |
|---|---|---|
| update/3 | met | partial |
| update/4 | missed | partial |

TRIAGE-020 initial criterion 2 remains partial/met on the same Chinese checklist. That initial judgment is usable, but its rejected update still leaves the full score missing. Run `python3.11 -m scripts.beta trace` for exact wording and rationales. Neither judge is silently adopted.

## 4. Limits and sources

Candidate settings differ and some judging is same-provider or same-model. Judges are not independent clinical experts. Case categories are not new rubric dimensions. Preserve disagreements for later expert review; exposed confirmation is not a fresh holdout.

- Historical: `reports/beta_observations_v2/report.json` · SHA256 `650f58d1bc3c66f6888e033ddf6f24fb463a9c9abd2d7ff0144ed4e342515155`
- Broad: `data/audit/s95_case_category_report.json` · SHA256 `19790fcedf26e1305d8db7c9f5a92a50bf8b75b3cb192792460505c3390e992a`
- Trace: `data/examples/triage_020_trace.json` · SHA256 `790aee958538d2def0c58def3c404bfb346e273e09d96023f90a60c382150366`

JSON includes source pointers, planned/missing counts, original category means, stratified pairs and limitations. This report does not check current finances; use `python3.11 -m scripts.beta` for the closed budget snapshot.

This is a portable report from selected historical snapshots, not a complete raw-journal archive. Cell-level pointers also resolve within the included S95 snapshot.
