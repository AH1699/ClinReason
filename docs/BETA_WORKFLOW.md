# A shorter, reproducible beta workflow

Use Python 3.11.13 (`python3.11` on this machine). It is already installed and
matches the project's declared Python 3.11 minimum. No package installation,
partner API or credential is required for these offline commands:

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta scores
python3.11 -m scripts.beta example --json
python3.11 -m scripts.beta diagnostics --json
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

分数沿用原记录，缺失不填零，分母不缩小。统计按病例、语言和评审模型
分开；某题全部满分或某项全部部分满足，只能提示进一步检查，不能直接
断定题目写坏了。也不据此改权重、挑新验证集或把不同设置的模型强行排名。

预算页面区分“已核验的关闭快照”和“本机账本是否仍与快照一致”；它不是
新一轮执行许可。历史文档不搬家，旧失败不改成成功。源代码检查点用于
本地恢复，不含密钥和原始采购数据，也不代替运行数据备份。
