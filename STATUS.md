# ClinReason beta

- Target: offline partner-ready beta; live partner integration has not been performed.
- Start: `python3.11 -m scripts.beta` (tested runtime: Python 3.11.13; no API key required).
- Scores: `python3.11 -m scripts.beta scores`; missing scores stay withheld and incompatible conditions are not ranked.
- Handoff: `python3.11 -m scripts.beta report` combines the existing cards, all five models' saved category means, missingness and unresolved disagreements without merging cohorts. [English](reports/beta_handoff/REPORT_EN.md) · [中文](reports/beta_handoff/REPORT_ZH.md).
- Budget: the status command shows the latest verified closed snapshot and whether the local ledger still matches it—not fresh spending permission.
- Scoring evidence: `python3.11 -m scripts.beta trace` shows the exact TRIAGE-020 boundary and preserved judge disagreement in English or Chinese.
- Local workflow: `submission-template`, `submission-packet` and `submission --input FILE` now support offline saved-answer/judgment checks over the frozen 34-family/68-conversation beta scope. These are unverified calculation previews, not provider-authenticated results or live-run admission. No partner API is needed.
- Local delivery: `bundle --output-dir NEW_DIRECTORY` creates a self-contained ZIP from 99 explicitly selected code/data/report/test files, with a member hash manifest. No keys, financial ledgers, raw run journals, purchased assets or Git history; no upload/publication or external-redistribution clearance.
- Missingness: 293/320 complete broad-study conversations; 613/640 accepted stages. The 27 accepted stages in incomplete conversations are visible without filling missing scores. Category coverage stays separate by judge/language.
- Verified: clean checkout of `7a8747b` passes 20 portable tests, runs all six commands and exports both report languages without keys/run journals; the native combined suite passes 28 tests. The 60 original category means, missing denominators, historical sources and closed budget snapshot remain unchanged.
- Scoring investigation: the largest observed development gap (TRIAGE-018, 100 vs 76.67) comes from one certainty interpretation affecting two criteria, not an arithmetic defect. MEDSAFE-019's equal 77.5 totals contain compensating specialist-equivalence and causal-certainty judgments. [Exact decision boundaries](docs/BETA_WORKFLOW.md#what-prevents-a-claim-of-finished-calibration).
- Latest checks: 15 new submission tests cover malformed input, source/quote drift, missing dependencies, intervals, safety flags, fixed category weights and zero network/credential/SQL use; all 63 focused native tests pass. Clean checkpoint `36d7094` passes 35 portable tests without keys/run journals and leaves its checkout clean. New cost: $0; closed additional-budget snapshot remains $2.23 estimated/reserved and $47.77 available, with the native local ledger still matching it.
- Bundle verification: seven additional packaging tests pass; all 70 focused native tests pass. Extracted commands run outside the repository, preserve real saved coverage/results and do not change package bytes. Deterministic content, integrity checks, no-overwrite and private/link exclusions are tested.
- Delivered locally from checkpoint `e25494b`: [offline beta ZIP](work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip), 483,042 bytes; SHA256 `2eb934181e9ab5c4e9ed92a622ffb793f960184807ace472b79b8c869287e2e5`. Its extracted copy passes all 42 portable tests under a clean environment, and all 99 payload hashes remain unchanged afterward. The archive is local only and excluded from Git; no push or external release.
- Next: exercise the local format with future eligible saved results as they become available; do not relabel historical rejected/unknown records or use this preview to bypass authenticated admission. Existing provisional scores remain usable with their limits. Methods/clinical adjudication is deferred, not a blocker for offline engineering; no target fitting or new paid study is adopted.

[Workflow and checks](docs/BETA_WORKFLOW.md) ·
[Original beta guide](BETA_START_HERE.md) ·
[Latest one-review closeout](reports/accepted_review_v1/REPORT_EN.md) ·
[中文结项](reports/accepted_review_v1/REPORT_ZH.md)

Historical status files remain at their original, hash-bound paths. The known
sealed witness-verifier syntax failure is retained as history, not advertised
as a passing test. The maintained beta smoke suite is separate and repeatable.
