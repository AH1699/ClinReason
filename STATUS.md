# ClinReason beta

- Target: offline partner-ready beta; live partner integration has not been performed.
- Start: `python3.11 -m scripts.beta` (tested runtime: Python 3.11.13; no API key required).
- Scores: `python3.11 -m scripts.beta scores`; missing scores stay withheld and incompatible conditions are not ranked.
- Budget: the status command shows the latest verified closed snapshot and whether the local ledger still matches it—not fresh spending permission.
- Scoring evidence: `python3.11 -m scripts.beta trace` shows the exact TRIAGE-020 boundary and preserved judge disagreement in English or Chinese.
- Missingness: 293/320 complete broad-study conversations; 613/640 accepted stages. The 27 accepted stages in incomplete conversations are visible without filling missing scores. Category coverage stays separate by judge/language.
- Verified: clean checkout of `20f8c54` runs all five commands and passes 12 portable tests without keys or run directories; the native combined suite passes 20 tests. Historical sources and the closed budget snapshot still match.
- Next: carry stage-aware missingness into the partner handoff; retain the identified elicitation boundary for later expert adjudication. No regrading, cutoff tuning or new paid study is adopted.

[Workflow and checks](docs/BETA_WORKFLOW.md) ·
[Original beta guide](BETA_START_HERE.md) ·
[Latest one-review closeout](reports/accepted_review_v1/REPORT_EN.md) ·
[中文结项](reports/accepted_review_v1/REPORT_ZH.md)

Historical status files remain at their original, hash-bound paths. The known
sealed witness-verifier syntax failure is retained as history, not advertised
as a passing test. The maintained beta smoke suite is separate and repeatable.
