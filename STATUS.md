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
| 1. Keep scoring moving | Submission/report views now reuse the agreed per-language/category 90% policy: floors 7/7, 12/13, 13/14. Missing cells stay null; provisional observed-subset means are separate from S99 references and finer grades. Authored contrasts remain design evidence only. |
| 2. Safe checkpoint | Allowlisted commits plus a verified 1,786-file local source archive. Raw run/audit data stays in place; no claim of a full or off-machine backup. |
| 3. Development workflow | Python 3.11.13 pinned; `check` now passes **121 portable tests**; the earlier 117-test clean-checkout/extracted-package milestone is preserved. The four new tests cover observation display and closed-budget evidence. Unsealed mechanical fixes proceed normally. |
| 4. Front door and tests | This page is current; AGENTS stays short; workflow carries rationale. Portable checks fail on errors/skips and do not masquerade as historical/native certification. Pinned guides remain untouched. |
| 5. Evidence-led scoring | Existing item/ceiling/coverage diagnostics plus family inspection; no target mean/spread, regrading or exposed-holdout reuse. Future grading changes remain prospective decisions. |
| 6. Safe Git/handoff | Scoring/report checkpoint `d96c55e` is now delivered in the new ZIP. Local checkpoints `329c0db` / `22c4a1a` preserve the handoff and four-review proposal; the latter passes clean-checkout proposal checks. No pruning, deletion, bulk staging or publication. |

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
- [Current offline ZIP](work/offline-beta-deliveries/2026-11-11-coverage/clinreason-offline-beta.zip)
  includes the completed coverage/report workflow, comparisons, diagnostics,
  examples and `check`. SHA256 `a9aec0ca…1efcd`; all **117 tests pass in the
  actual extracted package**, plus bilingual report/CLI smoke checks.
  [Delivery receipt](work/offline-beta-deliveries/2026-11-11-coverage/receipt.json).
  The [older ZIP](work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip)
  remains unchanged (`2eb93418…e2e5`). Neither ZIP was published or transferred.
  [Version distinction](docs/BETA_WORKFLOW.md#which-copy-are-you-using).

## Current work / next

The approved four-review Google test is closed: **4 accepted, 0 rejected,
0 unknown, 0 unsent**. Original order, request bodies and all nine inherited
requests are preserved. Four focused checks passed before admission; independent
read-only replay verifies the closure. No retry, replacement or successor ran.
[English report](reports/four_text_reviews_v1/REPORT_EN.md) ·
[中文报告](reports/four_text_reviews_v1/REPORT_ZH.md) ·
[Verified closeout](data/audit/four_text_reviews_closeout.json).

The beta now has `observations` in English/Chinese/JSON and uses the latest
verified closed budget snapshot. **121 portable tests pass**. Observation and
budget checks also cover the absence or alteration of a saved closeout. Category/
overall previews retain the agreed 90% per-language/category policy; all original
S99 fields, 293/320 historical scores, 60 category means and 27 missing scores
stay unchanged. Neither delivered ZIP was replaced.

**Finding:** both concise answers receive proposed ordinal level 4. For both
ambiguous answers, the model treats unsteadiness as sufficient evidence of
faintness and selects level 4; the pre-existing author hypothesis is 3–4.
The selected level lies inside that range, but the model resolves an ambiguity
the author retained. Neither interpretation is a clinical gold standard. These
four exposed examples do not establish semantic accuracy or scoring calibration.

**Next:** retain this equivalence question for later linguistic/clinical
adjudication and specify any future boundary study prospectively on fresh
examples. Keep the saved-data category/comparison/missing-score workflow moving;
no target-mean fitting, tuning of exposed items or automatic successor calls.
[Execution, findings and review question](docs/BETA_WORKFLOW.md#four-review-live-test).
There is **no engineering blocker**. Partner API and professional review remain
later dependencies. Clinical/semantic calibration remains provisional.

中文：四份文字评审已结项并通过独立只读复核，4份全部接收，没有拒收、未知
或未发送。保留原始九条请求和全部旧预留，没有重试或追加调用。纯 token
估价0.022975美元，加保守费用余量后0.069869美元；外层0.72美元仍完整保留，
额外预算估计／预留共5.18美元，剩余44.82美元。这不是账单。
新增 observations 可查看中英文观察及作者事先假设，121项离线测试通过。
简短等价回答两种语言均得到提议等级4；模糊回答也被模型判为4，但作者原先
保留3–4范围。这里暴露的是“站不稳”是否足以代表晕厥感的解释边界，不据此
宣布谁正确，也不改旧标签、历史分数、分类均分或缺分。这个问题记入后续
专业复核；工程 beta 无阻塞，后续研究须使用事先设计的新示例。
