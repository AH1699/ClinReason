# ClinReason beta — current entry

Start here; [workflow and rationale](docs/BETA_WORKFLOW.md) · [working rules](AGENTS.md).
Root README, BETA_START_HERE and numbered statuses are preserved history, not
competing current plans. Updated November 11, 2026.

## Use the beta

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta check
python3.11 -m scripts.beta example
python3.11 -m scripts.beta example --contrast ambiguous_faintness --language zh-Hans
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
| 1. Keep scoring moving | Submission/report views now reuse the agreed per-language/category 90% policy: floors 7/7, 12/13, 13/14. Missing cells stay null; provisional observed-subset means are separate from S99 references and finer grades. Authored contrasts remain design evidence only. |
| 2. Safe checkpoint | Allowlisted commits plus a verified 1,786-file local source archive. Raw run/audit data stays in place; no claim of a full or off-machine backup. |
| 3. Development workflow | Python 3.11.13 pinned; `check` passes **117 portable tests in a clean checkout**, including ten coverage-policy bridge tests and extracted-package use. Unsealed mechanical fixes proceed normally. |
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
- New cost/reservations: **$0**. Latest verified additional exposure:
  **$4.46 estimated/reserved; $45.54 remaining of $50**. The $0.229119 child
  stays inside its $0.23 outer hold. Prior $41.923258 liabilities, original $5
  and UNKNOWN A1 remain protected. This is not an invoice or fresh admission;
  use the status command to check the saved snapshot/local-ledger match.
- [Current offline ZIP](work/offline-beta-deliveries/2026-11-11-coverage/clinreason-offline-beta.zip)
  includes the completed coverage/report workflow, comparisons, diagnostics,
  examples and `check`. SHA256 `a9aec0ca…1efcd`; all **117 tests pass in the
  actual extracted package**, plus bilingual report/CLI smoke checks.
  [Delivery receipt](work/offline-beta-deliveries/2026-11-11-coverage/receipt.json).
  The [older ZIP](work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip)
  remains unchanged (`2eb93418…e2e5`). Nothing was published or sent externally.
  [Version distinction](docs/BETA_WORKFLOW.md#which-copy-are-you-using).

## Next / actual boundary

The missing-score integration gap is closed locally: the same pure policy
function used by the generic runner now feeds submission/category/overall and
bilingual reports. JSON `coverage_preview` holds eligible observed-subset means;
original S99 full-coverage fields remain unchanged. This is not run enrollment.

Next independent semantic proposal: four blinded, nonclinical text reviews
(two existing answers × two languages), not another authored loop or new
cohort. [Exact design and activation boundary](docs/BETA_WORKFLOW.md#smallest-independent-semantic-step-not-executed).
Exact inert requests are prepared for **Gemini 3.8 Flash**, low thinking, 8,192
output/thought tokens. Current official Standard prices and conservative fee
room give a proposed **$0.72 outer envelope**, leaving **$44.82** if later
admitted. **Six focused offline proposal tests pass in a clean checkout**; no reservation or review
has been sent. CC's separate historical-report work is not duplicated.

The exact task-history/coordinator binding is now implemented offline:
**7 native transaction tests pass** on an exact temporary copy of the closed
parent, preserving its nine requests and old identities/holds. All four planned
payloads, atomic allowance/claim/both-send checks, concurrent duplicate refusal,
new uncertainty/fee stops and commit interruption are covered. A JSON round-trip
defect in the new adapter was fixed without changing frozen request bytes.
[Verification record](work/text-review-binding-verification/tests-v1.json).

**No offline blocker.** Real held-risk activation remains explicitly refused;
the test copy is not a call-enabled production installation. All four independent
reviews remain missing. Partner API and clinical review remain later. No sealed
source, real ledger/hold, historical score or either delivered ZIP changed.

中文：六步计划不只做文档整理。测试入口、干净检出、中英文显示、病例诊断和
本地恢复点都已落实；旧文档与冻结证据不搬不改。新的病例筛选只影响显示，
不缩分母、不补缺分、不重算旧分。本轮无付费或新预留，离线工作没有阻塞。
现已增加本地提交报告：常规分类／总体成绩与细粒度观察分开显示；引用、
不确定解释和缺失逐项保留，更新阶段的旧上下文不匹配时拒绝套用锚点。
五种中英文作者示例已通过同一流程；它们不产生模型实测成绩。词义等价与
常规标签之间的边界仍需独立标注，不能用更多自编示例冒充校准证据。
缺分策略现已接到本地预览和报告：分别检查每类、每种语言的原计划门槛，
达标后只显示观察子集暂定均分，旧全覆盖参考与缺分记录均保留。
新增的离线交付包已包含这些功能，实际解压后117项测试全部通过；旧包未改。
四份独立文字评审请求也已准备并离线检查，拟预留0.72美元，但没有发送或
实际预留。现在已完成四个任务的原始记录核对和事务接入的离线验证，7项
原生事务测试全部通过。测试只写临时副本；真实启用仍被明确拒绝，不能把
离线验证当成付费准入或独立评分证据。
