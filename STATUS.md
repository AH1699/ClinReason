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

## Six-step plan: done and outstanding

| Accepted step | Current outcome / remaining work |
|---|---|
| 1. Keep scoring moving | Submission/report views now reuse the agreed per-language/category 90% policy: floors 7/7, 12/13, 13/14. Missing cells stay null; provisional observed-subset means are separate from S99 references and finer grades. Authored contrasts remain design evidence only. |
| 2. Safe checkpoint | Allowlisted commits plus a verified 1,786-file local source archive. Raw run/audit data stays in place; no claim of a full or off-machine backup. |
| 3. Development workflow | Python 3.11.13 pinned; `check` now passes **128 portable tests**; earlier 117/121-test milestones stay preserved. Seven new tests cover model evidence, exact source bindings, missingness and comparison orientation. Unsealed mechanical fixes proceed normally. |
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

**128 portable tests pass**, including source/score preservation and offline
export checks. This increment made **zero paid calls**, changed no historical
scores, and added no budget exposure: **$5.18 estimated/reserved, $44.82 remaining**.
The local ledger still matches the saved closed snapshot; this is not an invoice.

The earlier four-review unit remains **closed, 4/4 accepted**. Its ambiguity
about unsteadiness versus faintness stays for later independent adjudication;
no successor panel or tuning of those exposed examples occurred.
[Four-review findings](reports/four_text_reviews_v1/REPORT_EN.md) ·
[Verified closeout](data/audit/four_text_reviews_closeout.json).

**No engineering blocker.** The beta can be used locally without a partner API.
The next useful product increment is comparison of two supplied local submissions
under explicit common-scope/settings eligibility, reusing the existing overall,
category and missing-score policy. This does not require another provider test.
Clinical/semantic calibration remains provisional and independent review remains
later work; this report does not settle it or authorize tuning exposed cases.

中文：本轮把五款已测模型的总分资格、60个原分类均值、具体要求标签和缺分
连成一个可读报告。293/320份分数可用，27份缺分仍为空；按模型查看时还可看
与另外四款模型在同病例、同语言、同评审下的分差及缺分范围。双方缺口、
标签分歧和只剩一位评审的记录分别呈现，不能据此宣布临床优劣。128项离线
测试通过，没有新增调用、费用或预留，也没改旧分数。预算仍估计／预留
5.18美元，剩余44.82美元；四份文字评审已结项，解释边界留待后续独立复核。
本地 beta 无工程阻塞；下一步可接两份本地提交的同范围比较，无须等合作方
接口，也无须为此另跑模型。
