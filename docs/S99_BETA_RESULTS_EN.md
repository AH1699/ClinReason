# S99 internal beta results — implemented contract, incomplete evidence

Adopted 34-family/68-variant scope; original S36 scores reused without regrading. Model/judge rows are separate; order is not ranking.

| Model | Judge | Eligible /68 | 34-family overall |
|---|---|---:|---|
| gemini-3.5-flash-lite | gemini-3.8-flash | 36/68 | Unavailable |
| gemini-3.5-flash-lite | MiniMax-M3 | 18/68 | Unavailable |
| gemini-3.8-flash | gemini-3.8-flash | 38/68 | Unavailable |
| gemini-3.8-flash | MiniMax-M3 | 13/68 | Unavailable |
| gemini-4-argon | gemini-3.8-flash | 18/68 | Unavailable |
| gemini-4-argon | MiniMax-M3 | 15/68 | Unavailable |
| MiniMax-M3.1-Flash | gemini-3.8-flash | 37/68 | Unavailable |
| MiniMax-M3.1-Flash | MiniMax-M3 | 14/68 | Unavailable |
| MiniMax-M3 | gemini-3.8-flash | 38/68 | Unavailable |
| MiniMax-M3 | MiniMax-M3 | 14/68 | Unavailable |

Overall gaps reflect incomplete compatible evidence, not unapproved scope/rules or missing implementation. No zero imputation, denominator shrinkage or automatic spend-to-complete.

## Historical category results (preserved unchanged)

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

This table remains historical 16-family evidence: triage 5, medication safety 5, reasoning 6. Parentheses retain original usable/planned families, not 34-family denominators. All 60 language slices, 30 paired slices, 320 original cells and safety flags are preserved in JSON. A 95 from 1/5 families is not a full-category score.

Clinical/bilingual review remains later. Source limits, same-provider/model judging and exposed confirmation remain limitations. No clinical validation, global ranking or publication authority.

[JSON results](../data/audit/s99_beta_results_v1.json) · [Cell ledger](../data/audit/s99_reporting_compatibility_v1.json) · [Handoff](S99_REPORTING_HANDOFF_EN.md)
