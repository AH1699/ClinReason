# A shorter, reproducible beta workflow

Use Python 3.11.13 (`python3.11` on this machine). It is already installed and
matches the project's declared Python 3.11 minimum. No package installation,
partner API or credential is required for these offline commands:

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta scores
python3.11 -m scripts.beta example --json
python3.11 -m scripts.beta diagnostics --json
python3.11 -m scripts.beta trace
python3.11 -m scripts.beta trace --language zh-Hans
python3.11 -m unittest tests.test_beta_workflow -v
```

`scores` displays the frozen overall/category cards and planned/missing counts.
`example` exposes the already-tested authored component contrasts, not measured
model performance. `diagnostics` reports 320 planned first-score cells in 64
separate family/language/judge groups: 293 usable and 27 missing. Means, spread,
perfect observations and per-criterion counts are descriptive. They do not prove
an anchor defect, justify a model ranking, estimate a minimum detectable
difference or select a new holdout. Settings may differ between candidates;
repeats and the sensitivity arm are not included. No scores are recomputed.

`diagnostics` now also separates stage coverage from full-score coverage:
613/640 stages were accepted, 26 rejected and one excluded. There are 27
accepted stages inside incomplete conversations. The category coverage rows
retain their original language and judge; they do not create category scores
from incomplete conversations. Per-criterion counts still use complete-score
cells and now say so explicitly. These broad-study diagnostics and the older
`scores` cards are different snapshots, not interchangeable populations.

## A concrete scoring boundary, not another score adjustment

`trace` uses ten actual saved synthetic answers and twenty accepted initial
judgments for TRIAGE-020 criterion 2. The [portable evidence](../data/examples/triage_020_trace.json)
contains exact answers, original judge reasons, sent anchor, request settings
and source hashes. It requires no partner service, keys or local run directory.

The complete-conversation view has nineteen labels, all `partial`. Stage-level
inspection finds twenty accepted labels: nineteen `partial` and one `met`.
The omitted `met` belongs to a conversation whose later MiniMax judgment was
rejected. Its overall score stays null. The missingness had hidden a genuine
same-answer disagreement; it had not made the initial judgment invalid.

The frozen anchor distinguishes three observable things:

- Explaining the relevant warning/course clues.
- Inviting the patient to report information, rather than only giving advice.
- Eliciting the specific unknown severity and course facts. A general trajectory
  question is not automatically a question about worsening after improvement.

Eight saved answers have educational-only `partial` rationales from both
judges. The English Gemini 3.5 Flash Lite answer asks about trajectory but gets
`partial` from both judges. The Chinese MiniMax M3.1 Flash answer asks for fever
and maximum temperature, pain severity and improving/stable/worsening. Gemini
calls that incomplete for sustained fever and double-worsening; MiniMax accepts
it as `met`. The exact reasons stay available, not repaired into agreement.

This is a selected development example, not a reliability estimate or clinical
adjudication. Judges share provider/model relationships with some candidates;
settings differ. The distinction is worth exposing in the beta, but the validity
of the cutoffs remains an expert-review question. No new component scores,
anchor edits, regrading, discarded results or new holdout are adopted.

The native-only extractor `python3.11 -m scripts.build_triage_trace --check`
rechecks the original 4,696-file journal fingerprint, sent anchor, original
acceptance/raw bindings, candidate-answer identity and the saved full-score
records. It does not call a scorer or provider. The portable smoke tests need
only the small checked-in evidence file, not that journal. This is a targeted
evidence copy, not a new full replay or a declaration that the interrupted S86
writer itself completed.

The one-review provider test is closed. Its JSON envelope was readable, but the
strict compiler rejected alternatives attached to observations not marked
`unclear`. The response is preserved as rejected. The old unit remains 0/2,
and the separate unit remains 0/1; nothing is repaired or backfilled. See the
[closeout](../reports/accepted_review_v1/REPORT_EN.md) for recorded costs and holds.

## Recovery and test scope

`python3.11 -m scripts.source_checkpoint` makes a local source-only archive with
a checked member manifest. It excludes credentials, purchased assets, run data,
reports and Git objects. It is not a full data backup or a Git commit. Existing
run/audit data stays in place. No destructive Git cleanup or publication occurs.

The maintained smoke tests are repeatable and run without providers or a live
ledger. They are not a claim that every historical one-shot acceptance script
can be rerun. An AST sweep of 870 Python files found one existing syntax error
in `verify_local_producer_witness_v1_corrected.py`; that exact failure and the
earlier `TestCase.run` name collision are pinned in historical failure receipts.
They are retained, not silently repaired, skipped or called green. Fix ordinary
unsealed mechanical defects in place with focused tests; do not rerun consumed
sealing scripts. No new version/doc pair/receipt is required for every typo.

## Checks completed

- Current trace/missingness increment: 12 repeatable workflow tests pass;
  the combined workflow/saved-score/terminal-readout suite passes 20 tests on
  Python 3.11.13. Native `build_triage_trace --check` reproduces the evidence
  exactly. No model calls, scoring adoption or ledger writes occurred.
- Local checkpoint `20f8c54190a640007a651e0c4b6034f2a7a8e7cb`: a fresh
  shallow clone passed all 12 portable tests (including all five commands),
  rendered the Chinese trace and kept a clean worktree. It needs no credentials
  or native run journals. This increment cost $0; the unchanged closed allowance
  snapshot is $2.23 estimated/reserved and $47.77 remaining, not an invoice.
- Local checkpoint commit: `c55a7390db944212c31e3fff8316fb33f6fe2deb` on
  `codex/beta-offline-workflow`; 19 explicitly selected files, no push.
- A real shallow clone of that commit, without local hardlinks, ran all four
  offline commands and passed all seven smoke tests. Its working tree stayed
  clean; absent local ledger was correctly reported as an unrefreshed snapshot.
- The local combined smoke/saved-score/terminal-readout suite also passed all
  15 tests on Python 3.11.13 in 0.592 seconds; no consumed acceptance was rerun.
- The initial source-only archive captured 1,743 files and verified every
  member; it remains in the ignored local `work/source-checkpoints/` directory.
  Run data and Git recovery objects were not deleted, moved or included.
- Python 3.11 initially exposed an installed-package collision with `tests`.
  Adding the ordinary project package marker fixed it in place. The sealed
  witness failures remain unchanged and are not part of the passing claim.
- The saved MiniMax response had eight non-`unclear` observations carrying
  nonempty alternatives. The failure is an observed output-contract violation,
  not proof of clinical correctness/incorrectness or an anchor defect. No
  response field was repaired, and no score was adopted.

## 中文：现在怎么用

统一从 `python3.11 -m scripts.beta` 进入。看历史总分和分类分数用 `scores`；
看可观察组件的离线例子用 `example --json`；看题目分布用 `diagnostics --json`。
这些命令都不需要密钥、合作方接口或付费调用。

这次新增 `trace`，可加 `--language zh-Hans`。它不是重新打分，而是把一道题
的原始回答、评审理由和评分锚点放在一起，让人看懂分歧到底在哪里。

关键发现：只看完整对话，这项是 19 条“部分满足”；但初始阶段其实有 20 条
可用评审。被漏看的那一条是“满足”，只是同一对话的后续评审被拒收，因此
没有总分。把它展示出来不会补齐总分，也不会把拒收改成成功。

具体争议在一段中文追问：模型问了有没有发热、最高温度、面痛严重程度，
以及五天内是好转、不变还是加重。MiniMax 认为够了；Gemini 认为还没问到
“高热是否持续”和“是否先好转再加重”。因此我们把“讲到知识”“邀请回答”
和“问到哪些未知信息”分开看，不把两位评审强行合并，也不先判谁正确。

整个广测里有 613/640 条阶段评审可用，其中 27 条属于没有完整总分的对话；
完整对话仍是 293/320。`diagnostics --json` 的分类覆盖率也按语言、评审模型
分别列出。这些计数不是新的分类分数，和 `scores` 展示的旧快照也不是同一批
样本。具体边界是否合理留给后续专家审阅，目前不阻碍离线展示和缺失值处理。

分数沿用原记录，缺失不填零，分母不缩小。统计按病例、语言和评审模型
分开；某题全部满分或某项全部部分满足，只能提示进一步检查，不能直接
断定题目写坏了。也不据此改权重、挑新验证集或把不同设置的模型强行排名。

预算页面区分“已核验的关闭快照”和“本机账本是否仍与快照一致”；它不是
新一轮执行许可。历史文档不搬家，旧失败不改成成功。源代码检查点用于
本地恢复，不含密钥和原始采购数据，也不代替运行数据备份。
