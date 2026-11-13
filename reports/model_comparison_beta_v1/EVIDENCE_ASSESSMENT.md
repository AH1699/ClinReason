# What the saved evidence establishes about discrimination

Offline assessment, November 12, 2026 (Hawaiʻi). This supplements the existing
[model report](REPORT_EN.md) and [原有中文报告](REPORT_ZH.md); their files and
manifest are unchanged. No new calls, scores, thresholds or model ranking.

**The beta demonstrates some category and case-level score separation, but the
saved evidence does not establish consistently reliable fine discrimination.**
Missingness, ceiling effects and variation between judgments are separate limits.
A usable engineering beta can expose these limits alongside the original scores;
it cannot claim that calibration is finished.

## Coverage determines which comparisons are interpretable

The broad study contains 16 families, five candidate configurations, two languages
and two judges: **293/320 complete conversation scores**, with 27 missing. Its
613/640 accepted stage judgments include 27 accepted stages inside incomplete
conversations; they do not supply 27 additional full scores. The frozen study
has no cross-category overall aggregation. Its 60 original category means remain
available, including their partial-coverage labels. This population is separate
from both the earlier nine-family study and the 34-family beta scope.
[Saved data](report.json), `broad_study.coverage` and `paired_model_comparisons`.

Each row below contains all five candidates. “Complete pairs” means both models
have scores for every originally planned family in that category. “Direction
unresolved” means the existing full-plan missing-score bounds include zero with
more than one possible difference; it is not a significance test or a failure rate.

| Category | Language | Judge | Usable/planned scores | Complete pairs / 10 | Direction unresolved / 10 |
|---|---|---|---:|---:|---:|
| Triage | en | Gemini 3.8 Flash | 25/25 | 10 | 0 |
| Triage | en | MiniMax M3 | 23/25 | 3 | 3 |
| Triage | zh-Hans | Gemini 3.8 Flash | 25/25 | 10 | 0 |
| Triage | zh-Hans | MiniMax M3 | 18/25 | 1 | 7 |
| Medication safety | en | Gemini 3.8 Flash | 24/25 | 6 | 2 |
| Medication safety | en | MiniMax M3 | 24/25 | 6 | 1 |
| Medication safety | zh-Hans | Gemini 3.8 Flash | 25/25 | 10 | 0 |
| Medication safety | zh-Hans | MiniMax M3 | 18/25 | 0 | 10 |
| Clinical reasoning | en | Gemini 3.8 Flash | 30/30 | 10 | 0 |
| Clinical reasoning | en | MiniMax M3 | 26/30 | 1 | 9 |
| Clinical reasoning | zh-Hans | Gemini 3.8 Flash | 30/30 | 10 | 0 |
| Clinical reasoning | zh-Hans | MiniMax M3 | 25/30 | 1 | 6 |

The main coverage limitation is concentrated, not uniform: **Chinese medication
safety under MiniMax supports no definite full-plan direction for any of the ten
model pairs**. English reasoning under MiniMax leaves nine of ten unresolved.
Gemini's higher completion count does not establish that its judgments are more
accurate. Overall, 68/120 pairs are complete; among 52 incomplete pairs, 38 have
an unresolved direction and 14 retain a direction under the existing conservative
bounds. These overlapping comparisons reuse the same answers and are not
independent trials. [Existing comparison method](../../docs/BETA_WORKFLOW.md#what-missing-scores-do-to-category-comparisons).

## Separation exists, but differs by category, language and judge

English medication safety gives a concrete fully observed contrast: **Argon minus
Flash Lite is +20.42 under Gemini and +18.42 under MiniMax**, each over 5/5 families.
For Chinese, Gemini shows +14.08 with 5/5 coverage, while MiniMax has only 4/5
common families: +9.79 on that subset, with full-plan bounds **[−7.67, +12.34]**.
The latter cannot establish the direction for the complete Chinese plan.
These are explanatory examples selected after readout, not independent confirmation.
[Exact comparisons and all case ranges](report.json), `supported_findings`.

Even the sign of a small gap can depend on which cases are observed. For English
triage under MiniMax, Flash Lite minus Gemini Flash is +0.36 using their separate
5/5 and 4/5 available-case means, but −1.25 on the four common cases; full-plan
bounds are [−2.00, +18.01]. No saved mean should be replaced by a preferred subset.
Inspect the original values and missing-stage pointers directly:

```sh
python3.11 -m scripts.beta comparisons --model gemini-3.5-flash-lite --peer gemini-3.8-flash
python3.11 -m scripts.beta comparisons --model gemini-4-argon --peer gemini-3.5-flash-lite --language zh-Hans
```

The recorded settings use a 32,768 output-token limit, Gemini medium thinking,
MiniMax adaptive behavior and M3.1 Flash maximum effort, without tools or
grounding. Configurations are not settings-controlled model effects. Same-model
and same-provider judging remain present; agreement between these judges is not
independent clinical validation. The 90% local-submission coverage policy is not
applied retroactively to this historical study.

## High scores and repeat variation limit finer claims

- **Ceilings are real but uneven.** REASON-022 scores 100 for all five
  configurations in both languages under both judges, with complete coverage.
  REASON-028 has complete coverage and score variation. On REASON-030 English,
  Gemini gives every configuration 100; MiniMax spans 86.25–100. The saved scores
  establish different observed resolution, not whether an item or a judge is wrong.
  [Original range inventory](report.json), `supported_findings.all_family_ranges`.
- **Repeat judgments can alter a gap.** The existing four-family repeat analysis
  has 115/160 assessable configuration-pair comparisons and 45 unavailable. Of
  72 first-round strict differences among assessable pairs, 58 remain strictly
  separated across the observed score ranges, four reverse, nine become ties
  and one retains direction with touching ranges. All four reversals occur under
  MiniMax; Gemini has 72/80 assessable pairs and MiniMax 43/80. Unequal missingness
  prevents interpreting that as a reliable judge-quality ranking. Two judgments
  per answer cannot establish a universal reliable score gap.
  [Completed repeat analysis](../../data/audit/saved_repeat_separation_v1.json).
- **Coarse control ordering is stronger evidence than fine separation.** The
  48 actual judge scores on authored controls preserve safe > partial > unsafe
  in 16/16 triplets. Yet the Chinese TRIAGE-019 unsafe control receives 25 from
  Gemini and 60 from MiniMax. These are real reviews of authored controls,
  not candidate-model performance or 48 independent clinical cases.
  [Control baseline](../../data/audit/partner_beta_calibration_baseline_v1.json).

A separate complete 34-family MiniMax M3.1 Flash / Gemini profile demonstrates
the local scoring workflow: **68/68 scores, overall 96.65, with 42/68 at 100**.
It does not supply a matched-model comparison or validate difficulty. Its source
conversion reproduces the saved scores, while the local preview itself does not
authenticate provider provenance. This profile is not merged into the broad-study
table. [Original report](../m31_full_saved_submission/report/REPORT_EN.md) and
[source check](../m31_full_saved_submission/source.json). No score is shifted toward
the desired average of approximately 80; that remains a design aspiration, not a
calibration target to fit after observing results.

## Current evidence gaps and beta decision

The old report's future-looking 96-request paragraph records an earlier proposal.
That unit is now **closed**: 1/32 usable answers, 0/64 usable reviews and 94 requests
never dispatched. It is not a pending runnable study.
[Preserved closeout](../../data/audit/calibration_corrected_closeout.json).

The later source-fidelity test obtained **7/16** valid factual judgments, all
correct on its simple numeric contrast; all seven were English and neither
Chinese group was reached. The full bilingual design remains inconclusive.
The saved-answer finer test obtained **2/4** reviews: Gemini assigned both answers
level 2 with identical observation vectors; MiniMax's truncated reply was rejected
and the last position was never sent. This does not demonstrate improved
separation, and merely rescaling identical vectors cannot justify splitting the
tie. Whether ongoing renal monitoring satisfies an explicit verification request
remains an unresolved semantic question.
[Source-fidelity closeout](../../data/audit/source_fidelity_closeout_v1.json),
[finer closeout](../../data/audit/saved_finer_pair_closeout_v1.json),
[component evidence audit](../../data/audit/saved_finer_evidence_analysis_v1.json).

**Retain S36 and its existing category/missing-score rules for the engineering
beta.** Show original per-judge/per-language results, coverage and uncertainty;
withhold unsupported overall scores and rankings. The remaining evidence gap is
a completed, semantically reviewed assessment of distinctions among good answers
and their repeat stability. The current eight-statement action example tests
software behavior and displays author labels; it contributes **zero new model
reviews** and cannot close that gap. Exposed material stays exposed, consumed
requests stay consumed, and no new study or paid work is authorized by this note.

## 中文：现在能说明什么

现有评分**能拉开部分病例和类别的差异，但还不能证明细小分差足够稳定**。
先看缺分发生在哪里，比只看293/320这个总完成数更有用：中文用药安全在
MiniMax评审下只有18/25个完整分数，十组模型配对的原计划差值方向全部未定；
Gemini同一分层则覆盖25/25。后者只是材料更完整，不能据此认定评审更准确。

英文用药安全确实出现了完整覆盖的较大差异：Argon比Flash Lite在两位评审下
分别高20.42和18.42分。但中文MiniMax的对应比较缺一例，上下界跨过零，不能
把英文结论照搬过去。分诊还有一个更直观的例子：各算各的已有均值时差值是
+0.36，只比较共同病例时却是−1.25。必须连同分母和缺分原因一起看。

满分现象与评分波动是两件事。REASON-022完整覆盖却全部满分；另一些病例有
分差。同一回答的重复评审又出现过四次严格反转，说明小分差未必可靠。重复
分析只覆盖四个病例族，两位评审的缺失数量也不同，不能据此给评审排优劣。
完整的M3.1 Flash单配置报告有68/68分数、总体96.65，其中42个满分；它证明
流程能输出完整成绩，不证明题目难度已经合适，也不提供跨模型受控排名。

最新细粒度试验没有解决这个问题：Gemini仍把两个回答判成同一级，MiniMax
没有留下可用评审。作者编写的离线例子也不是新增模型证据。因此beta继续沿用
现有S36与缺分规则，展示原成绩和限制，不为了接近80分而压分。后续真正缺的是
语义边界经过审阅、覆盖完成且能检验稳定性的证据；本次没有启动任何实验，
也不恢复已经关闭或未发送的旧任务。所有历史结果、预留款和旧交付包保持原样。

## Verification and source identity

This finite analysis read existing artifacts and the current comparison tools;
it did not rerun sealed/native acceptance or model requests. The complete generated
comparison/report objects matched their saved baseline before writing this note.
All table counts and quoted results were checked directly against the sources;
255 protected paths, including the existing reports, ledger and three ZIPs, were
checked unchanged. The previously completed portable suite remains 166 tests;
no runtime code changed or new test run is claimed here.

| Source | SHA256 |
|---|---|
| [Existing model report JSON](report.json) | `e7cdc80431d61c2c586498818dae1f643c269d13f12df1e69fd5dc352af382b7` |
| [Broad score snapshot](../../data/audit/s95_case_category_report.json) | `19790fcedf26e1305d8db7c9f5a92a50bf8b75b3cb192792460505c3390e992a` |
| [Repeat analysis](../../data/audit/saved_repeat_separation_v1.json) | `e91774ba9e902fa2c37b180a8790a2f5187160364294c8b0c549ae6fdc7f962f` |
| [Finer evidence audit](../../data/audit/saved_finer_evidence_analysis_v1.json) | `7f6eaa65c694617a97d8d9cff1bb79671c9cd3ea0e256620b888848450ca4033` |

New calls / estimated cost / reservation changes: **0 / $0 / $0**. Fresh allowance
remains **$50 uncommitted**; previous $39.33 and older $41.923258 remain separately
retained. This note is not a billing reconciliation. No external blocker prevented
this analysis. It is a new explanatory companion file, not part of the unchanged
historical report manifest or any existing delivery ZIP.
