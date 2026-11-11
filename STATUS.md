# ClinReason beta

- Target: offline partner-ready beta; live partner integration has not been performed.
- Start: `python3.11 -m scripts.beta` (tested runtime: Python 3.11.13; no API key required).
- Scores: `python3.11 -m scripts.beta scores`; missing scores stay withheld and incompatible conditions are not ranked.
- Budget: the status command shows the latest verified closed snapshot and whether the local ledger still matches it—not fresh spending permission.
- Verified: clean shallow checkout of local commit `c55a739` runs all four offline commands and passes seven smoke tests without credentials or a work directory.
- Next: review the saved structured-observation failure; no new paid study, historical regrading or anchor tuning.

[Workflow and checks](docs/BETA_WORKFLOW.md) ·
[Original beta guide](BETA_START_HERE.md) ·
[Latest one-review closeout](reports/accepted_review_v1/REPORT_EN.md) ·
[中文结项](reports/accepted_review_v1/REPORT_ZH.md)

Historical status files remain at their original, hash-bound paths. The known
sealed witness-verifier syntax failure is retained as history, not advertised
as a passing test. The maintained beta smoke suite is separate and repeatable.
