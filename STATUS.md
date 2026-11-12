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
| 3. Development workflow | Python 3.11.13 pinned; `check` now passes **136 portable tests**; earlier 117/121/128-test milestones stay preserved. Eight new tests cover two-submission compatibility, source/answer contracts, missing subsets, intervals and safety flags. Unsealed mechanical fixes proceed normally. |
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

The two-local-submission comparison is complete in the **current checkout**.
It reuses the unchanged source/answer contract checks, coverage policy and exact
point/interval subtraction. Candidate settings and judge identity/settings must
be explicit and match. Different observed case sets withhold the affected
difference even when both sides individually pass coverage. Each side's original
values, full-coverage reference, missing reasons, zeroes and safety flags stay
visible. JSON retains all 68 pairs; supplied provenance remains unverified.
No new measured model result is claimed from the mechanical behavior tests.
Delivered ZIPs were not rebuilt; the historical-report work remains separate.

The saved-data model report is implemented and checked: **five models, 60
unchanged category means, 293/320 usable scores, 27 missing**. Each profile
shows its overall eligibility, paired coverage, exact requirement text and
original labels. Both-judge gaps, label differences and one-judge gaps remain
separate; all source pointers and full inventories are included in JSON.
[English report](reports/model_comparison_beta_v1/REPORT_EN.md) ·
[中文报告](reports/model_comparison_beta_v1/REPORT_ZH.md) ·
[Workflow](docs/BETA_WORKFLOW.md#consolidated-partner-handoff).

`report --model MODEL_ID` also displays 48 model-minus-peer comparisons, keeping
category, language, judge, common/planned counts and missing-score bounds
explicit. Text focus never shrinks JSON or calculation scope. Earlier-cohort
MiniMax M3.1 Flash retains 95.83 at 18/18, Gemini 3.5 Flash Lite remains withheld
at 17/18, and the other three were not enrolled. The broad study has no overall
score under its frozen policy; the separate 34-family local preview continues
using the agreed 90% per-language/category rule. No cohort or settings are merged
into a controlled ranking, and finer grades stay separate.

**136 portable tests pass**, including eight focused comparison tests and
the existing source/score preservation checks. This increment made **zero paid calls**, changed no historical
scores, and added no budget exposure: **$5.18 estimated/reserved, $44.82 remaining**.
The local ledger still matches the saved closed snapshot; this is not an invoice.

The earlier four-review unit remains **closed, 4/4 accepted**. Its ambiguity
about unsteadiness versus faintness stays for later independent adjudication;
no successor panel or tuning of those exposed examples occurred.
[Four-review findings](reports/four_text_reviews_v1/REPORT_EN.md) ·
[Verified closeout](data/audit/four_text_reviews_closeout.json).

**No engineering blocker.** The beta can be used locally without a partner API.
Two supplied local submissions can now be checked in English, Chinese or JSON
without another provider test, enrollment, reservation or historical backfill.
The next use is to inspect actual supplied submission files when available;
the command does not generate or authenticate their answers and judgments.
Clinical/semantic calibration remains provisional and independent review remains
later work; this report does not settle it or authorize tuning exposed cases.

中文：本轮已接好两份本地提交的比较。沿用原来的固定病例、回答和评审格式
检查、覆盖门槛及精确差值运算；声明设置不同或实际有分病例不一致，就保留
两侧原值而不显示该行差值。零分、区间、安全标记和缺失原因均保留，来源仍
未认证，不把机械测试当成新模型成绩。136项离线测试通过，旧交付包未重制，
旧分数和细粒度观察未改。没有新增调用、费用或预留：仍估计／预留5.18美元，
剩余44.82美元。四份文字评审的解释边界仍留待后续独立复核。工程无阻塞，
可以直接用本地文件比较，不必等合作方接口，也不必为此另跑模型。
