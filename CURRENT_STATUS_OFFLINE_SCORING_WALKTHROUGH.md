# Beta scoring progress — November 9, 2026

The beta work can continue without the partner API. The offline walkthrough is
implemented and tested; no live integration, paid call or historical regrading
was performed. Earlier hash-bound status documents remain archival checkpoints,
including the file named `DEVELOPMENT_QUEUE_UNBOUND.md`, which is now included in
a later preservation receipt. This new page records progress without editing them.

## What changed

1. **Observable behavior:** one existing bilingual requirement is separated into
   hypothesis, direct measurement and calculated-value limitation. Fourteen
   self-authored examples distinguish support, opposition, conflict, omission,
   missing answer and missing review. The added direct-only example has the same
   supported-component count as hypothesis-only but a different function. Neither
   receives a new quality grade. This reuses the existing source-backed definition.
2. **Scoring explanation:** ten abstract scenarios call the unchanged S36 scorer
   for nine complete inputs and withhold the missing-stage result. They expose
   initial/update weights, partial credit, uncertainty intervals, critical-error
   deductions/caps, hard failure and review-only flags. They are arithmetic tests,
   not model scores or medical judgments. Component annotations do not feed them.
3. **Category and missing-score reporting:** the existing 20 saved aggregate cells
   remain exact. A new drilldown shows that the rejected Chinese TRIAGE-018 update
   makes one conversation incomplete and affects two displays—triage and overall.
   It is not counted as two failed conversations. Complete topic scores remain
   visible. Seven existing synthetic coverage scenarios remain separately labeled.

The broader saved Gemini scope remains 17/18 complete; overall and triage are
withheld, while medication safety is 88.89 and clinical-reasoning topic is 95.28.
The matching MiniMax scope is 18/18 with overall 95.83. These are unchanged
provisional historical results, not a new ranking or newly calibrated scores.

## Run locally

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_scoring_walkthrough
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_scoring_walkthrough --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_scoring_walkthrough --section arithmetic
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_scoring_walkthrough --section scores
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_scoring_walkthrough --language json
```

The command prints only. It needs no API key and cannot activate a provider or
write a score. JSON includes exact source-backed evidence spans, supplied fixture
judgments, unchanged scorecards, original missing reasons and coverage examples.

[English walkthrough](docs/OFFLINE_SCORING_WALKTHROUGH_EN.md) ·
[中文完整示例](docs/OFFLINE_SCORING_WALKTHROUGH_ZH.md) ·
[Verification evidence](data/audit/offline_scoring_walkthrough_verified.json) ·
[Test log](data/audit/offline_scoring_walkthrough_tests.txt)

## Verification and budget

81/81 scoped tests passed: 18 new and 63 retained scoring/coverage/missing-score
regressions. Zero errors, failures or skips; suite duration 18.465 seconds.
One actual JSON CLI execution also passed. This is not the full repository suite.
All nine blocked network, credential, database and model-call callbacks had zero
calls. Before/after checks preserved 2,399 protected files and all 24 ledger hashes.
All historical scores, exclusions, failed attempts and audit records are intact.

New calls/cost/reservations/releases: **zero**. Estimated plus reserved exposure
remains **$39.923258**; **$10.076742** remains within the same $50 allowance.
The original $5 and other holds remain; this estimate is not an invoice.

## Next work and actual blockers

No actual engineering blocker for offline scoring/reporting. Continue with a
small, explicitly development-only contrast set for unresolved criteria, then
check whether proposed severity distinctions have observable evidence. Keep
component identity, contrary statements, omissions and unavailable evidence
separate; do not infer a five-level scale from counts. Any future scoring change
needs a versioned, evidence-supported design, not target-fitting to 80 or 90.
The previously exposed confirmation panel must not become new untouched validation.

Professional clinical/bilingual review is still deferred. The old timing-rejected
score stays missing; it cannot be repaired by report formatting. Partner access
is a separate live-integration dependency, not a prerequisite for this work.

## 中文进度摘要

这轮已完成可直接运行的离线示例，并把“回答中看得到的行为”“既有算分机制”
和“保存的真实模型成绩”分开展示。三个观察组件不直接换算成新等级；只有人工
指定状态的抽象测试输入进入现有评分器。缺失不是0分，不确定区间不取中点。

新增的缺分说明指出：中文TRIAGE-018更新轮的原拒收记录，使同一段对话缺失，
因此分诊分和总分都暂不显示；不是发生了两次失败。用药安全和推理专题已完整的
分数继续显示，原始成绩、错误记录和计费预留全部不变。

81项测试全部通过，其中18项是本轮新增；没有付费调用，也没有新增预留。
当前估算与预留合计39.923258美元，同一50美元预算还余10.076742美元。
离线开发没有实际阻碍。接下来应补充少量具有对照差异的开发样例，检查严重程度
划分是否有证据支持，而不是为了让均分落在80分附近去调旧成绩。
