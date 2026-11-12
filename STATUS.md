# ClinReason beta — current entry

Start here; [workflow and rationale](docs/BETA_WORKFLOW.md) · [working rules](AGENTS.md).
Root README, BETA_START_HERE and numbered statuses are preserved history, not
competing current plans. Updated November 12, 2026 (UTC).

**Current blocker:** the authorized calibration activation stopped before
admission because its guard checked the preparation store instead of the live
writer's transaction. **0/96 sent, no new reservation or charge.** The ledger is
byte-identical; exposure remains **$5.18**, available **$44.82**. The failed
registration and interruption are preserved; no retry or replacement occurred.
[Verified stop audit](data/audit/fresh_calibration_activation_stop.json).

## Use the beta

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta check
python3.11 -m scripts.beta example
python3.11 -m scripts.beta example --contrast ambiguous_faintness --language zh-Hans
python3.11 -m scripts.beta diagnostics --family HC-MT-TRIAGE-020
python3.11 -m scripts.beta comparisons
python3.11 -m scripts.beta observations
python3.11 -m scripts.beta calibration
python3.11 -m scripts.beta calibration-template --json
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
| 3. Development workflow | Python 3.11.13 pinned; `check` now passes **150 portable tests**; earlier milestones stay preserved. New status tests distinguish a pre-admission failure from a closed model result and reject a modified audit. Saved scoring and submission behavior remain covered. |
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
The [fresh-material packet](data/proposals/fresh_interpretation_calibration.json)
and offline interpreter remain intact. Its native integration passed the
preparation checks but **failed actual activation before admission**.
They measure correct interpretation,
case-linked explanation and an appropriate next step. Responding to a voiced
misconception is a separate observation, without extra credit or penalty;
omission is distinct from an affirmative false claim. The proposed 0–4 ordinal
levels never enter historical, category or overall scores.

- Two new synthetic testing scenarios, EN/ZH, neutral/misconception conditions,
  two candidate configurations and two judges: **16 dialogues, 32 answer stages,
  64 reviews; one future cycle, at most 96 requests**. No cases were registered
  in the production bank; no old answer/call is reused or replaced.
- **Preserved preparation:** fixed stage/quote contracts, original-history
  checks and proposed native integration. The finite scan
  joined 2,939 original payloads, with no match to eight normalized fact blocks;
  opaque/consumed exclusions remain blocked. This is not global semantic novelty.
  The evidence basis is CDC guidance; clinical/bilingual signoff is pending.
- **Still missing:** actual **32/32 answers and 64/64 reviews**. Authored unit-test
  fixtures establish mechanics only. No measured finer discrimination or clinical
  validation is claimed; a complete cycle can also yield no added resolution.
- **Actual attempt:** registered at November 12, **12:25 a.m. HST**, then exited
  at admission. All **96 requests were never dispatched**: 0/32 answers and
  0/64 reviews. The exchange journal is empty, no unit/claim was committed, and
  no credentials or provider requests were reached. This is an audited failed
  activation, not a verified closed scoring run or unknown delivery.
- **Budget:** the proposed **$30.87** was never reserved. Exposure remains
  **$5.18**, available **$44.82**; all old holds remain. The earlier
  [readiness receipt](data/audit/fresh_calibration_native_readiness.json) is
  historical preparation evidence, not current permission to retry.
- **Smallest next action:** correct the actual writer-store transaction binding
  offline and test the real operator construction path. The temporary-copy test
  used the preparation store directly and missed this distinction. Preserve this
  failed attempt and its frozen code; no retries, resume, replacements or successor
  are authorized by the stop audit. No fine-grade outcome was produced.

[Concrete commands and finite exits](docs/BETA_WORKFLOW.md#fresh-material-calibration-packet-offline-only).

No real input files in the local submission-preview format were found in the
reviewed non-fixture data/report/work directories. No compatible submissions
were manufactured, no historical cohort was merged, and the new comparison CLI
was not presented as measured provider performance. Actual supplied files can
use that completed path when available. The broad 16-family study and local
34-family policy remain separate; earlier overall-score eligibility is unchanged.

**Actual engineering blocker:** the new calibration adapter's transaction-store
binding. Independent read-only verification confirms rollback before admission;
the real ledger, 13 inherited requests and 127 source pins are unchanged. Do not
rerun `activate`, the consumed preparation acceptance tests, or treat the absent
closure as an uncertain model call. Partner access is not involved. The
four-review ambiguity stays separate and deferred.

**Preparation evidence:** 148 portable tests, plus 7 codec/command and 3 native
tests passed before activation. These did not establish actual launch readiness.
Native transactions used a complete temporary ledger copy with network/keys
disabled; duplicate consumption and a new unknown stopped as required. The real
ledger and all historical/report fields remain unchanged. No scores were regraded
or missing scores filled, and no calls or reserves were added: **$5.18
estimated/reserved; $44.82 remaining**. Prior holds and consumed/unknown identities
remain protected. Tests do not establish clinical calibration or live availability.

The subsequent stop-report change passes **150 portable tests** (20.006 seconds,
no failures/errors/skips). It makes the failure visible in bilingual status and
JSON; it does not fix or reactivate the frozen execution adapter. No delivered
ZIP was rebuilt, and no historical score or runtime source was changed.

中文：本轮整理的是真实保存结果，不是再演示一组模拟提交。英语用药安全在
完整覆盖下有两位评审同向的分差；中文对应MiniMax组缺一份，范围跨零。
REASON-022全员满分，REASON-028却有区分，REASON-030又显示评审解释会影响
分辨率。控制回答16组顺序全对，也不能证明绝对刻度或临床校准已经完成。
保留S36用于工程beta，剩余缺口是优秀回答之间的细微质量差异。本轮已把
下一项做成可检查的离线材料：两例新合成场景、两轮问题、独立观察项、空白
输入模板以及固定的结束条件。程序可以核对原文引用和上下文，不能替代
真实回答或临床判断。未来单周期最多96次请求，本次一次也没发；下一步
改为离线修正这次实际暴露的执行器问题：守卫检查了准备阶段的账本对象，
而实际执行器另建了交易对象，因此在预算准入之前停止。此前测试直接使用
准备对象，没有覆盖这条真实启动路径。96次全部未发送，30.87美元没有被
预留；账本、13条旧请求、源文件和旧预留保持原样。当前仍是5.18美元已估算／
预留、44.82美元可用。失败记录保留，不重试、不替换，也没有新的评分证据；
合作方API和供应商余额都不是这次停止的原因。
