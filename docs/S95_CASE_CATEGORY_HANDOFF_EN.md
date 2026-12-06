# S95 handoff — bounded case-category reporting complete

The approved saved-data-only reporting layer is complete. It adds **60 category/model/judge/language slices and 30 paired-bilingual slices**, using only the original canonical A first-conversation scores. It does not rebuild the scorer or create model-level overall scores.

Start with the [readable category report](S95_CASE_CATEGORY_REPORT_EN.md), [Chinese report](S95_CASE_CATEGORY_REPORT_ZH.md), or [JSON export](../data/audit/s95_case_category_report.json). The [scope record](../data/audit/s95_case_category_scope.json) records the relayed owner approval and its exclusions. The earlier category proposal remains a historical proposal; this work adopts only its case-category aggregation, not dimension mapping or supplemental assessment.

## Findings worth noticing

The panel has five triage, five medication-safety and six reasoning families. The following are coverage counts across all five candidates and both languages, **not category performance averages**:

| Category | Gemini usable/planned | MiniMax usable/planned |
|---|---:|---:|
| Triage | 50/50 | 41/50 |
| Medication safety | 49/50 | 42/50 |
| Clinical reasoning | 60/60 | 51/60 |

There are 293 usable first-score cells out of 320, with all 27 missing cells retained. Bilingual summaries use 79/80 family-candidate pairs under Gemini and 55/80 under MiniMax; each omitted family and unavailable language is listed. These paired summaries must not be mistaken for the mean of all available single-language rows.

Two examples explain the value and limits of this report:

- Under the Gemini judge, Gemini 3.5 Flash-Lite's medication-safety averages are **69.83 English and 77.92 Chinese**, each covering all five families. Its triage averages are **95.25 and 88.42**, also five of five. The selected category slices differ; this does not establish population-level difficulty or general clinical competence.
- Under the MiniMax judge, MiniMax M3's Chinese triage average is **95 from only one of five planned families**. Its bilingual triage summary likewise has one complete family. A high available-case average is not a complete category grade; the four omitted families stay visible.

## What stayed unchanged

All 320 original first-score records are copied without changing any field, including score intervals, pass flags, hard-fail status and stage outcomes. S36 weights and safety arithmetic are unchanged. B sensitivity, authored controls and repeats are separately hash-bound references and never enter these averages. Original470, rejected/skipped records, 348 historical hold instances, 56 language-review requirements and exposed-confirmation restrictions remain intact.

The report is deterministic, uses decimal arithmetic without intermediate rounding, and refuses to overwrite existing exports. Missing and interval-only scores are excluded from point means with explicit reasons; no zero or midpoint imputation. It does not calculate a cross-category total, model overall, ranking or new dimension score. It contains no clinical validation or publication permission.

## Validation and reproduction

**56 scoped tests passed:** 21 new category-report tests, 15 preserved W9 readout tests and 20 unchanged S36 tests, including the existing quotation, stage-weight, interval and safety-rule fixtures. An initial display-order reproducibility failure was fixed in the new renderer; the final suite has no remaining failures. Full repository tests, clinical/bilingual review, provider calls and deployment were not run.

The read-only export check passed: regenerated JSON and both language reports match their saved bytes. All 522 frozen files and nine S94 journal trees match before and after report generation; live-run/launch/approval/claim counts did not change. The historical closeout and verification receipt remain unchanged. See the [validation receipt](../data/audit/s95_case_category_verification.json).

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.case_category_report_s95 --check
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_case_category_report_s95 tests.test_broad_readout_s94_window9 tests.test_scoring_s36 -q
```

No further work is automatically started. The next owner decision can address beta subset/overall-aggregation rules or a separately specified dimension-reporting task. Neither is included in this completed category-only authorization. Clinical review remains deferred, not waived; visualization stays later.

[中文说明](S95_CASE_CATEGORY_HANDOFF_ZH.md)
