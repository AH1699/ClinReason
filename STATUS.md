# ClinReason beta — current entry

Start here; [workflow and rationale](docs/BETA_WORKFLOW.md) · [working rules](AGENTS.md).
Root README, BETA_START_HERE and numbered statuses are preserved history, not
competing current plans. Updated November 11, 2026.

## Use the beta

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta check
python3.11 -m scripts.beta example
python3.11 -m scripts.beta diagnostics --family HC-MT-TRIAGE-020
python3.11 -m scripts.beta comparisons
python3.11 -m scripts.beta report
```

No partner API/key is needed; Python 3.11.13 is installed. Add
`--language zh-Hans` or `--json`. Family focus changes text, not the full data.
[Local submissions](docs/BETA_WORKFLOW.md#check-a-new-local-submission-without-a-partner-api)
remain unverified calculation previews, not authenticated model results.
Use `submission-report --input FILE --output-dir NEW_FOLDER` to export the
preview in JSON/English/Chinese. Optional `finer-packet` / `--finer-input` keeps
observations and proposed ordinal grades separate from canonical scores.
[Report walkthrough](docs/BETA_WORKFLOW.md#export-a-local-report-and-inspect-finer-observations).

## Six-step plan: done and outstanding

| Accepted step | Current outcome / remaining work |
|---|---|
| 1. Keep scoring moving | Component examples, category comparisons and missing-score handling work offline. New local reports show canonical scores and the separate finer pilot, with exact evidence, uncertainty and missingness. Scientific calibration remains ongoing. |
| 2. Safe checkpoint | Allowlisted commits plus a verified 1,786-file local source archive. Raw run/audit data stays in place; no claim of a full or off-machine backup. |
| 3. Development workflow | Python 3.11.13 pinned; `check` passes **102 portable tests in a clean checkout**, including 16 new report tests and extracted-package use. Unsealed mechanical fixes proceed normally. |
| 4. Front door and tests | This page is current; AGENTS stays short; workflow carries rationale. Portable checks fail on errors/skips and do not masquerade as historical/native certification. Pinned guides remain untouched. |
| 5. Evidence-led scoring | Existing item/ceiling/coverage diagnostics plus family inspection; no target mean/spread, regrading or exposed-holdout reuse. Future grading changes remain prospective decisions. |
| 6. Safe Git/handoff | Earlier read-only Git investigation is complete. Latest tested code checkpoint `e1b3047` adds local reports and unchanged source dependencies; no pruning, deletion, bulk staging or publication. |

[Evidence, accepted suggestions and limits](docs/BETA_WORKFLOW.md#accepted-six-step-workflow-and-suggestions) ·
[Checkpoint and clean-checkout checks](docs/BETA_WORKFLOW.md#checks-completed).
The 12-test offline held-risk milestone at `213e17e` remains complete and was
not rerun. Historical witness/source-snapshot failures remain recorded separately.

## Evidence and budget

- Broad history: **293/320** usable first scores, **613/640** accepted stages;
  60 original category means and 27 missing scores unchanged. Judges, languages
  and settings remain separate. The 34-family/68-conversation beta scope is
  not the same population as the historical 16-family study.
- Overall scores remain withheld where compatible evidence is incomplete.
  The separate MEDSAFE-025 single-conversation 100 is not a model/category
  headline. The later MEDSAFE-019 observation is closed uncertain, **0/1**
  usable; it is permanently consumed and cannot be retried or replaced.
- New cost/reservations: **$0**. Latest verified additional exposure:
  **$4.46 estimated/reserved; $45.54 remaining of $50**. The $0.229119 child
  stays inside its $0.23 outer hold. Prior $41.923258 liabilities, original $5
  and UNKNOWN A1 remain protected. This is not an invoice or fresh admission;
  use the status command to check the saved snapshot/local-ledger match.
- [Delivered ZIP](work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip)
  remains unchanged (`2eb93418…e2e5`). Follow its own README; newer `check`,
  comparisons, family diagnostics and readable views are checkout features.
  [Version distinction](docs/BETA_WORKFLOW.md#which-copy-are-you-using).

## Next / actual boundary

Local submission → report is now available and tested. Next: exercise realistic
authored contrasts through this same observation/anchor/report path and identify
prospective rubric gaps without rewriting exposed/historical results. The five
existing finer definitions cover ten criterion/language positions, not the whole
benchmark; their update-stage context is fixed. CC's separate worker owns the
comprehensive prior-run report; do not duplicate it or pay to fill its gaps.

**No offline blocker.** The named retained-risk rule is implemented/tested
offline, with real activation explicitly refused. Live integration of that rule
and a genuinely distinct bounded task are a separate verified boundary; this
increment does not activate it. Partner API and clinical review remain later.
No sealed source, ledger, hold, historical score or delivered ZIP changed.

中文：六步计划不只做文档整理。测试入口、干净检出、中英文显示、病例诊断和
本地恢复点都已落实；旧文档与冻结证据不搬不改。新的病例筛选只影响显示，
不缩分母、不补缺分、不重算旧分。本轮无付费或新预留，离线工作没有阻塞。
现已增加本地提交报告：常规分类／总体成绩与细粒度观察分开显示；引用、
不确定解释和缺失逐项保留，更新阶段的旧上下文不匹配时拒绝套用锚点。
