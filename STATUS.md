# ClinReason beta — current entry

Read this page first. Use [the workflow](docs/BETA_WORKFLOW.md) for commands and
decision rationale, and [AGENTS.md](AGENTS.md) for stable working rules.
Root README, BETA_START_HERE and numbered status files are preserved historical
records, not competing current plans. Updated November 11, 2026.

## Use the offline beta

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta example
python3.11 -m scripts.beta report
python3.11 -m scripts.beta comparisons
```

Python 3.11.13 is installed here. No partner API or key is needed.
Add `--language zh-Hans` for Chinese; `--json` exposes the saved structured data.
[Local submission workflow](docs/BETA_WORKFLOW.md#check-a-new-local-submission-without-a-partner-api)
checks supplied answers/judgments as unverified calculation previews.

## Current evidence and boundaries

- The readable component example separates observed support/omission/conflict
  from missing or unreviewed evidence. Its 24 authored examples and 14 contrasts
  are unchanged; no component score or new grading rule is adopted.
- Historical broad study: **293/320** complete score cells, **613/640** accepted
  stages. All 60 category means and 27 missing scores remain unchanged, with
  judge/language/settings kept separate. Of 160 planned same-answer judge
  pairs, 133 are comparable and 48 jointly score 100; 27 remain unpaired.
- Adopted beta scope is **34 families / 68 bilingual conversations**. Missing
  compatible evidence still withholds model-level overalls. Do not merge that
  scope with the historical 16-family study or later bounded diagnostics.
- The separate four-stage MiniMax M3/Gemini MEDSAFE-025 English test completed,
  provisionally scoring 100 on that one conversation—not a model/category
  headline, ranking or calibration claim. The later MEDSAFE-019 observation
  closed uncertain with **0/1 usable reviews** and no recoverable original
  exception. Its identity is permanently consumed; no retry or replacement.
- The named retained-risk policy is implemented **offline only** through the
  maintained coordinator guard. Real-project activation is explicitly refused;
  original uncertainty, closure and holds remain unchanged.
  [Implementation, tests and activation boundary](docs/BETA_WORKFLOW.md#request-specific-held-uncertainty-offline-implementation).

## Budget and delivery

New spending/reservations in this increment: **$0**. Current additional
estimated/reserved exposure: **$4.46; $45.54 remaining of $50**.
The unknown request's $0.229119 child is inside its retained $0.23 outer hold,
not added twice. Prior $41.923258 liabilities, original $5 and UNKNOWN A1 remain
separate and protected. Estimates are not invoices.

The [delivered offline ZIP](work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip)
is unchanged (SHA256 `2eb93418…e2e5`). Follow its bundled README; it lacks the
checkout's newer comparisons, paired ceilings and readable component/missing
views. [Exact version distinction](docs/BETA_WORKFLOW.md#which-copy-are-you-using).

## Verification and next work

**158 tests pass across two suites:** 12 request-specific policy/replay/
transaction checks (400.107s), plus 146 maintained offline scoring, component,
category, missing-score, CLI and packaging checks (11.934s). Earlier fixture/
assertion failures are recorded in the workflow, not recast as passing. Frozen
historical acceptance failures remain separate and unrerun. All 71 original
execution pins, real ledger, delivered ZIP and pinned guides remain unchanged.
After adding extracted-package EN/ZH example checks, all 14 affected packaging/
example tests pass again (5.284s); this is not 14 additional distinct tests.

Continue the source-verified prior-run analysis being coordinated by CC, without
duplicating it or filling gaps through paid reruns. Keep the beta's component,
category and missing-score views usable with fixed denominators and provenance.
Clinical/semantic validation remains deferred; no target-mean fitting or
post-exposure tuning.

**No blocker for offline beta work.** Real-project use of the new risk policy
still needs its separately verified integration and a genuinely distinct bounded
task. Offline approval is not paid activation or evidence of sender reliability.
The lost original exception cannot be reconstructed from saved records.

中文：本页是唯一当前入口。离线 beta 可继续使用，不依赖合作方 API。示例拆开
“看到了什么”和“材料是否缺失”，不重算旧分，也不把缺分补成零。本次没有
付费调用或新增预留；额外预算占用 $4.46，剩余 $45.54。已完成／未知请求不重发，
旧账和预留不释放。新风险策略只做离线实现与测试；真实接入是独立边界。
