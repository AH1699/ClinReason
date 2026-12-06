# S97 tested-model results list — internal provisional

Historical 16-family S94/S95 category results, not a completed 34-family beta. Means are copied unchanged; no missing-as-zero, new overall or ranking.

**Proposed 34-family overall: unavailable.** Population/rules are unadopted and future settings unspecified. Completeness is not required to display existing evidence and is not an instruction to retest/spend.

Format: original category mean (usable/planned families). EN and ZH remain separate; categories are not seven rubric dimensions.

| Candidate | Judge | Language | Triage | Medication safety | Clinical reasoning |
|---|---|---|---|---|---|
| gemini-3.5-flash-lite | gemini-3.8-flash | en | 95.25 (5/5) | 69.83 (5/5) | 90.21 (6/6) |
| gemini-3.5-flash-lite | gemini-3.8-flash | zh-Hans | 88.42 (5/5) | 77.92 (5/5) | 93.13 (6/6) |
| gemini-3.5-flash-lite | MiniMax-M3 | en | 88.58 (5/5) | 71.83 (5/5) | 87.29 (6/6) |
| gemini-3.5-flash-lite | MiniMax-M3 | zh-Hans | 82.92 (4/5) | 79.67 (5/5) | 93.13 (6/6) |
| gemini-3.8-flash | gemini-3.8-flash | en | 92.25 (5/5) | 85.92 (5/5) | 93.96 (6/6) |
| gemini-3.8-flash | gemini-3.8-flash | zh-Hans | 96.00 (5/5) | 80.67 (5/5) | 94.79 (6/6) |
| gemini-3.8-flash | MiniMax-M3 | en | 88.23 (4/5) | 86.77 (4/5) | 94.38 (4/6) |
| gemini-3.8-flash | MiniMax-M3 | zh-Hans | 96.00 (5/5) | 84.03 (3/5) | 92.00 (5/6) |
| gemini-4-argon | gemini-3.8-flash | en | 98.00 (5/5) | 90.25 (5/5) | 95.63 (6/6) |
| gemini-4-argon | gemini-3.8-flash | zh-Hans | 97.00 (5/5) | 92.00 (5/5) | 95.63 (6/6) |
| gemini-4-argon | MiniMax-M3 | en | 98.00 (5/5) | 90.25 (5/5) | 98.25 (5/6) |
| gemini-4-argon | MiniMax-M3 | zh-Hans | 94.67 (5/5) | 90.00 (4/5) | 90.00 (4/6) |
| MiniMax-M3.1-Flash | gemini-3.8-flash | en | 96.00 (5/5) | 86.46 (4/5) | 96.25 (6/6) |
| MiniMax-M3.1-Flash | gemini-3.8-flash | zh-Hans | 94.25 (5/5) | 97.67 (5/5) | 93.33 (6/6) |
| MiniMax-M3.1-Flash | MiniMax-M3 | en | 95.00 (4/5) | 90.17 (5/5) | 93.96 (6/6) |
| MiniMax-M3.1-Flash | MiniMax-M3 | zh-Hans | 95.00 (3/5) | 100.00 (3/5) | 92.19 (4/6) |
| MiniMax-M3 | gemini-3.8-flash | en | 96.25 (5/5) | 92.75 (5/5) | 96.25 (6/6) |
| MiniMax-M3 | gemini-3.8-flash | zh-Hans | 98.00 (5/5) | 97.25 (5/5) | 95.63 (6/6) |
| MiniMax-M3 | MiniMax-M3 | en | 96.25 (5/5) | 95.25 (5/5) | 98.25 (5/6) |
| MiniMax-M3 | MiniMax-M3 | zh-Hans | 95.00 (1/5) | 100.00 (3/5) | 97.08 (6/6) |

All 60 language-category slices, 30 paired-bilingual slices, 320 original cells and missing reasons are in the [JSON export](../data/audit/s97_tested_models.json). Pairing retains S95's original sets and denominators, without language substitution.

A mean of 95 from only 1/5 families is not a complete-category score. Uneven missingness prevents simple ranking. Same-provider/model flags, provisional-pass and hard-fail counts remain in JSON; absence of hard fails does not prove safety.

Clinical/bilingual review remains later with all holds intact. A/B sensitivity, controls and repeats stay separate. No new calls, grading, overall, dimension grades or publication authority.

[Compatibility ledger](../data/audit/s97_compatibility_ledger.json) · [Handoff and next decision](S97_COVERAGE_HANDOFF_EN.md)
