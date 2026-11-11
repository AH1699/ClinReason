# ClinReason beta

- Target: offline partner-ready beta; live partner integration has not been performed.
- Start: `python3.11 -m scripts.beta` (tested runtime: Python 3.11.13; no API key required).
- Scores: `python3.11 -m scripts.beta scores`; missing scores stay withheld and incompatible conditions are not ranked.
- Handoff: `python3.11 -m scripts.beta report` combines the existing cards, all five models' saved category means, missingness and unresolved disagreements without merging cohorts. [English](reports/beta_handoff/REPORT_EN.md) · [中文](reports/beta_handoff/REPORT_ZH.md).
- Budget: the status command shows the latest verified closed snapshot and whether the local ledger still matches it—not fresh spending permission.
- Scoring evidence: `python3.11 -m scripts.beta trace` shows the exact TRIAGE-020 boundary and preserved judge disagreement in English or Chinese.
- Missingness: 293/320 complete broad-study conversations; 613/640 accepted stages. The 27 accepted stages in incomplete conversations are visible without filling missing scores. Category coverage stays separate by judge/language.
- Verified: clean checkout of `7a8747b` passes 20 portable tests, runs all six commands and exports both report languages without keys/run journals; the native combined suite passes 28 tests. The 60 original category means, missing denominators, historical sources and closed budget snapshot remain unchanged.
- Scoring investigation: the largest observed development gap (TRIAGE-018, 100 vs 76.67) comes from one certainty interpretation affecting two criteria, not an arithmetic defect. MEDSAFE-019's equal 77.5 totals contain compensating specialist-equivalence and causal-certainty judgments. [Exact decision boundaries](docs/BETA_WORKFLOW.md#what-prevents-a-claim-of-finished-calibration).
- Next: the offline beta can proceed with its existing provisional scores. Changing or declaring the semantic calibration settled requires the deferred methods/clinical decisions below; no judge majority, regrading, cutoff tuning or new paid study is adopted in their place. This is not a partner-API or software-admission blocker.

[Workflow and checks](docs/BETA_WORKFLOW.md) ·
[Original beta guide](BETA_START_HERE.md) ·
[Latest one-review closeout](reports/accepted_review_v1/REPORT_EN.md) ·
[中文结项](reports/accepted_review_v1/REPORT_ZH.md)

Historical status files remain at their original, hash-bound paths. The known
sealed witness-verifier syntax failure is retained as history, not advertised
as a passing test. The maintained beta smoke suite is separate and repeatable.
