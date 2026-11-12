# ClinReason beta — current entry

Start here; [workflow and rationale](docs/BETA_WORKFLOW.md) · [working rules](AGENTS.md).
Root README, BETA_START_HERE and numbered statuses are preserved history, not
competing current plans. Updated November 12, 2026 (UTC).

## Use the beta

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta check
python3.11 -m scripts.beta example
python3.11 -m scripts.beta example --contrast ambiguous_faintness --language zh-Hans
python3.11 -m scripts.beta diagnostics --family HC-MT-TRIAGE-020
python3.11 -m scripts.beta comparisons
python3.11 -m scripts.beta observations
python3.11 -m scripts.beta report
python3.11 -m scripts.beta report --model MiniMax-M3 --language zh-Hans
```

No partner API/key is needed; Python 3.11.13 is installed. Add
`--language zh-Hans` or `--json`. Family/model focus changes text, not the full data.
[Local submissions](docs/BETA_WORKFLOW.md#check-a-new-local-submission-without-a-partner-api)
remain unverified calculation previews, not authenticated model results.
Use `submission-report --input FILE --output-dir NEW_FOLDER` to export the
preview in JSON/English/Chinese. Optional `finer-packet` / `--finer-input` keeps
observations and proposed ordinal grades separate from canonical scores.
[Report walkthrough](docs/BETA_WORKFLOW.md#export-a-local-report-and-inspect-finer-observations).
Compare two local files in the current checkout with
`python3.11 -m scripts.beta submission-compare --input LEFT.json --against RIGHT.json`.
[Eligibility rules](docs/BETA_WORKFLOW.md#compare-two-local-submissions).

## Six-step plan: done and outstanding

| Accepted step | Current outcome / remaining work |
|---|---|
| 1. Keep scoring moving | Submission/report views now reuse the agreed per-language/category 90% policy: floors 7/7, 12/13, 13/14. Missing cells stay null; provisional observed-subset means are separate from S99 references and finer grades. Authored contrasts remain design evidence only. |
| 2. Safe checkpoint | Allowlisted commits plus a verified 1,786-file local source archive. Raw run/audit data stays in place; no claim of a full or off-machine backup. |
| 3. Development workflow | Python 3.11.13 pinned; `check` now passes **137 portable tests**; earlier milestones stay preserved. Saved findings resolve to original points, source pointers and control evidence; two-submission compatibility and missingness checks remain covered. Unsealed mechanical fixes proceed normally. |
| 4. Front door and tests | This page is current; AGENTS stays short; workflow carries rationale. Portable checks fail on errors/skips and do not masquerade as historical/native certification. Pinned guides remain untouched. |
| 5. Evidence-led scoring | Five model profiles now connect all 60 saved category means, overall eligibility, criterion evidence, missingness and matched-case comparisons; no target mean/spread, regrading or exposed-holdout reuse. Future grading changes remain prospective decisions. |
| 6. Safe Git/handoff | Completed four-review checkpoint `0849926` remains preserved. New model-report delivery keeps both earlier ZIPs unchanged. No pruning, deletion, bulk staging or publication. |

[Evidence, accepted suggestions and limits](docs/BETA_WORKFLOW.md#accepted-six-step-workflow-and-suggestions) ·
[Checkpoint and clean-checkout checks](docs/BETA_WORKFLOW.md#checks-completed).
The 12-test offline held-risk milestone at `213e17e` remains complete and was
not rerun. Historical witness/source-snapshot failures remain recorded separately.

## Evidence and budget

- Broad history: **293/320** usable first scores, **613/640** accepted stages;
  60 original category means and 27 missing scores unchanged. Judges, languages
  and settings remain separate. The 34-family/68-conversation beta scope is
  not the same population as the historical 16-family study.
- Historical overall scores remain withheld where compatible evidence is incomplete.
  The separate MEDSAFE-025 single-conversation 100 is not a model/category
  headline. The later MEDSAFE-019 observation is closed uncertain, **0/1**
  usable; it is permanently consumed and cannot be retried or replaced.
- Four-review unit is **closed and independently replayed: 4/4 accepted**;
  no rejection, unknown or unsent review. Token estimate **$0.022975**; with
  conservative fee room **$0.069869**. The full **$0.72** envelope stays held:
  **$5.18 estimated/reserved; $44.82 remaining of $50**. The $0.229119 child
  stays inside its $0.23 outer hold. Prior $41.923258 liabilities, original $5
  and UNKNOWN A1 remain protected. This is not an invoice or fresh admission;
  use the status command to check the saved snapshot/local-ledger match.
- Current local model-evidence edition: [ZIP](work/offline-beta-deliveries/2026-11-12-model-report/clinreason-offline-beta.zip)
  and [delivery receipt](work/offline-beta-deliveries/2026-11-12-model-report/receipt.json).
  SHA256 `ef4c1dc7…2c5718`; 129 payload files. All **128 portable tests pass
  in the actual extracted package**, plus bilingual model focus, full-scope JSON,
  non-overwriting export, observation separation and absent-ledger smoke checks.
  This adds the model profiles and text observations to the supported offline
  workflow. The [coverage/report ZIP](work/offline-beta-deliveries/2026-11-11-coverage/clinreason-offline-beta.zip)
  (`a9aec0ca…1efcd`) and [older ZIP](work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip)
  (`2eb93418…e2e5`) remain byte-identical. No package was published or transferred.
  [Version distinction](docs/BETA_WORKFLOW.md#which-copy-are-you-using).

## Current work / next

The existing [English report](reports/model_comparison_beta_v1/REPORT_EN.md) /
[中文报告](reports/model_comparison_beta_v1/REPORT_ZH.md) now leads with supported
findings from actual saved outputs, plus all 64 family/language/judge range rows
in JSON. This is current-checkout reporting; no ZIP was rebuilt. Every previous
report data field, historical score, category mean and missing record is unchanged.

- **Real comparisons available:** 120 descriptive same-case/language/judge
  configuration comparisons; 68 have complete paired coverage. Of 52 incomplete
  comparisons, 38 have an undetermined full-plan direction. They are overlapping
  descriptions, not independent trials or settings-controlled model rankings.
- **Category separation exists:** English medication safety, Argon minus Flash
  Lite, is **20.42** under Gemini and **18.42** under MiniMax, each 5/5 families.
  Chinese MiniMax has only 4/5 common cases: **9.79** on that subset, with full-plan
  bounds **[-7.67, 12.34]**. That cross-language conclusion remains uncertain.
- **Discrimination is uneven:** REASON-022 is fully observed at 100 for all five
  configurations under both judges/languages. REASON-028 has real separation
  with complete coverage. REASON-030 English is all 100 under Gemini but
  86.25–100 under MiniMax; the judge also affects resolution.
- **Coarse calibration is supported:** 48 saved control scores retain all
  **16/16** intended safe > partial > unsafe orderings. They are not independent
  clinical cases. The Chinese TRIAGE-019 unsafe control is 25 under Gemini and
  60 under MiniMax, so absolute calibration remains unsettled.

**Decision:** retain S36 for engineering beta; calibration is still provisional.
The finite next deliverable is one prospective specification for fresh material,
resolving the existing REASON-022 draft's distinction between spontaneous
uncertainty explanation and correction of a prompted misconception. Specify
observable omissions versus affirmative claims, selection and a stop rule before
new outcomes; do not automatically transfer the old compound penalty. Until the
graded construct is justified, prompt-sensitivity work stays unscored development.
No new study, paid calls, reserve or exposed-example tuning was adopted here.
[Evidence and next-step rationale](docs/BETA_WORKFLOW.md#saved-data-calibration-decision).

No real input files in the local submission-preview format were found in the
reviewed non-fixture data/report/work directories. No compatible submissions
were manufactured, no historical cohort was merged, and the new comparison CLI
was not presented as measured provider performance. Actual supplied files can
use that completed path when available. The broad 16-family study and local
34-family policy remain separate; earlier overall-score eligibility is unchanged.

**No engineering blocker.** The missing evidence is clinically justified fine
separation among strong answers and independent adjudication of interpretation
boundaries. It does not block the local beta or its current category/missingness
reports. The four-review ambiguity stays separate and deferred; no successor ran.

**137 portable tests pass.** The saved control summary and all 48 original scores
were checked against their source. No scores were regraded or missing scores
filled, and no paid calls or costs were added: **$5.18 estimated/reserved;
$44.82 remaining**. Prior holds and consumed/unknown identities remain protected.

中文：本轮整理的是真实保存结果，不是再演示一组模拟提交。英语用药安全在
完整覆盖下有两位评审同向的分差；中文对应MiniMax组缺一份，范围跨零。
REASON-022全员满分，REASON-028却有区分，REASON-030又显示评审解释会影响
分辨率。控制回答16组顺序全对，也不能证明绝对刻度或临床校准已经完成。
保留S36用于工程beta，剩余缺口是优秀回答之间的细微质量差异。下一项有限
产出是一份新材料的前瞻性说明，先分清主动解释与回应明确误解，不改旧题
扣分、不凑“真实提交”、不追求平均80。137项测试通过，未重打包、未调用
服务商，预算和全部旧结果、缺分、未知调用及预留均保持不变。
