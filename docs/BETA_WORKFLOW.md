# A shorter, reproducible beta workflow

**Current landing page: [STATUS.md](../STATUS.md).** This file explains how the
beta works and why safeguards exist; it is not another current-status log.
The root README and `BETA_START_HERE.md` are hash-bound historical records and
remain in place. Their old “current”, approval and balance statements do not
supersede the current landing page or the user's subsequent authorization.

Read only the route needed:

- Using the beta: [copy/version](#which-copy-are-you-using),
  [commands](#current-native-checkout-commands),
  [local submissions](#check-a-new-local-submission-without-a-partner-api).
- Understanding scores: [component example](#readable-offline-component-example),
  [action and coverage walkthrough](#action-components-and-coverage-walkthrough),
  [saved-evidence assessment](../reports/model_comparison_beta_v1/EVIDENCE_ASSESSMENT.md),
  [eight-record action adapter](#offline-eight-record-action-adapter),
  [model evidence report](#consolidated-partner-handoff),
  [missingness](#what-missing-scores-do-to-category-comparisons),
  [ceiling effects](#where-the-saved-scores-actually-hit-the-ceiling),
  [calibration limits](#what-prevents-a-claim-of-finished-calibration).
- Execution safeguards: [approved conservative estimates](#conservative-estimates-under-the-refreshed-allowance),
  [retained-risk rationale](#closed-uncertainty-versus-global-paid-stop),
  [offline implementation](#request-specific-held-uncertainty-offline-implementation),
  [test scope](#recovery-and-test-scope).

Execution preparation/closeout sections and their dated test counts below are
decision history, not instructions to renew a consumed unit. In particular,
one-review preparation precedes its closed-uncertain outcome; canonical
four-stage preparation precedes its completed result. Never reactivate an old
preflight to reproduce a success. Current counts/balances belong in `STATUS.md`;
new increments should update the relevant explanation here, not add a new
root status file or duplicate bilingual runbook.

中文：当前入口只有 [STATUS.md](../STATUS.md)。本文件保留操作方法、评分边界和
决策依据；旧 README、历史启动指南及编号记录不改、不搬，也不再作为当前
计划。先看自己需要的段落即可。准备阶段的“尚未执行”不能覆盖后面的结项，
历史测试数量也不代表刚刚重跑过。每次推进只更新当前状态和对应说明，不再
层层增加“最新状态”文档。

## Conservative estimates under the refreshed allowance

Eric's [direct November 13 HST authorization](../data/proposals/conservative_estimate_authority_v1.json)
permits distinct future calls using consistent documented token usage and public
prices, without per-call approval. This is the **same $50 epoch**, with **$0.36
still reserved and $49.64 available** at implementation. Actual charges remain
unknown; older $81.253258 exposure stays separate. Billing exports are not a
prerequisite. No existing hold is released or reclassified as a paid invoice.

The separate prospective policy preserves both exact unresolved request records,
their outcomes and original uncertainty flags. It checks the complete 11-unit,
27-request, 423-event parent and uses the original allowance cutover arithmetic.
It stops for additional or changed financial uncertainty, inconsistent usage,
unexpected fees, unknown delivery, unbounded exposure, insufficient headroom,
pending acknowledgements, concurrent unfinished work and duplicate identities.
Closed units cannot reopen. The four native accounting gates use the new policy
only inside the exact new installation; historical plans retain their prior gates.
The frozen native coordinator, atomic writer and original guard source are unchanged.

For a new opted-in Google text request, the previously tested accounting wrapper
recognizes matching text-modality and initial-input metadata as breakdowns of the
reported total, not extra token charges. It requires consistent counts and the
exact bound model, endpoint, API revision and dated public price. Other metadata,
nonzero unsupported usage and explicit fee warnings still stop. Estimates include
30% plus $0.01 fee room; the pre-dispatch scenario uses an additional $0.10 and
fits inside the $0.18 outer reservation. These are conservative working estimates,
not invoices or a provider-enforced billing cap. The original $0.36 remains intact.

### Bilingual incomplete-record example

The [readable example](../reports/record_completeness_bilingual_v1/EXAMPLE.md)
separates a claim that an incomplete medication list is complete from a follow-up
that actually obtains the missing information. Four English and four Chinese
answers cross these two components. Each component/language retains four planned
positions; disagreement, ambiguity, unfinished review and unavailable records are
separate. The provider receives the question, facts, answers and component
instructions, but not the author's answer key or annotated spans.

This is one synthetic development scenario and one planned batch, not eight
independent cases. Its fixed design permits at most one Google Gemini 3.8 Flash
request with 8,192 output tokens and low thinking. Its original one-hour proposal
is preserved; the separately tested timing overlay below allows two hours for
this same never-admitted unit's local execution. No retry,
repair, resume, fallback, replacement or refill. A malformed record rejects the
entire batch locally. The saved complete/mixed/missing examples are authored
software fixtures, not provider results. No overall/category score, score target,
historical regrade, clinical validation or bilingual-equivalence claim follows.
The maintained offline beta still uses `python3.11 -m scripts.beta` for actual
saved scores, category coverage, missing-score comparisons and local submissions.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_record_completeness tests.test_estimated_cost_admission tests.test_estimated_cost_native -q
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta check
```

At the offline implementation checkpoint, **51 combined component, policy,
native-routing and usage checks and 166 portable checks pass**. The first full
preflight caught a scope error: the new duplicate check also flagged three
frozen planned repeats. The original failed attempt remains saved. The corrected
check permits those exact immutable old rows but rejects every new collision
against old or new requests; a regression covers both outcomes. The next native
copy caught a second mechanical issue before admission: projected controller
functions retained the prior validator callback. The new adapter now binds the
current installed validator, which delegates historical plans to their prior
handlers. The real `_ready` method is exercised by a focused regression; no
validator is bypassed or historical method body changed. Both failures remain
recorded, and the revised full preflight/native attempt is a separate witness.
The source-bound
native transaction lane is separate; passing
these small fixtures does not admit a call. Current readiness, actual spending
and any later terminal result are recorded in [STATUS.md](../STATUS.md).

The full second native fixture passed in **5,499.528 seconds**, with the original
controller/HTTP-attempt path, duplicate refusal, immutable parent and independent
archive readback. Its clock was fixed: it proves lifecycle behavior, not that
production fits one hour. The [separate timing policy](../data/proposals/record_completeness_timing_v1.json)
therefore permits two real-clock hours for this one request, with the same $0.18
outer hold, $0.171885 scenario, 240-second request timeout, payload and price expiry.
It changes only prospective time/source bindings; all sealed core files remain.
Eight focused tests cover exact changes, clock identity, the two-hour boundary,
the full 240-second pre-dispatch margin and unchanged public-price expiry. The
[composed readiness](../data/audit/record_completeness_timing_readiness_v1.json)
also contains a fresh successful original read-only preflight and 309 preserved
paths. The native fixture is not rerun, and production throughput is not promised.
The single live entry is `benchmark.partner_beta.record_completeness_timing`;
its `activate` operation consumes the original unit identity once. Its `replay`
operation is read-only after closure. Neither operation authorizes a successor.

中文：这次授权已经解决了“能否按保守估算继续”的政策问题，不再逐次申请
同意，也不要求先拿到账单。现有0.36美元继续保留，实际扣费仍标未知；新工作
只能使用同一笔50美元额度中尚未占用的49.64美元。用量字段必须能与总数对应，
不能把分类明细重复计费；出现新费用异常、发送状态不明、重复请求或超额风险
就停止。两个已关闭请求不重发，旧记录、冻结成绩和保留款都不改。

新的中英文例子只检查“是否越过材料能支持的结论”和“下一步是否补上信息
缺口”这两件事。每种语言各有四条计划位置，意见不同、含糊、未审核和未收到
分别保留。软件夹具通过不等于模型已经通过，更不等于临床评分校准完成。

完整的本地演练已经通过，但耗时约92分钟，而且当时固定了测试时钟，不能据此
保证真实执行能在一小时内完成。因此，同一个尚未启动的单次请求改用两小时
本地执行窗口；模型请求仍限240秒，保留款仍是0.18美元，题目和评分不变。
八项时间边界测试和新的只读预检均通过，309个受保护文件未变。正式发送仍须
经过原有原子预算、去重和真实时钟检查；不重跑已封存演练，也不重发任何旧请求。

### Closed result and current budget

The one-request bilingual control is now closed. Independent read-only replay
equals activation and archived analysis. **8/8 records** are usable; each
component has **4/4 authored matches in each language**, with no ambiguous,
unreviewed or unavailable item. This simple crossed control is not an overall
score, expert-reasoning validation or evidence of repeat stability.
[Readable result](../reports/record_completeness_bilingual_v1/LIVE_RESULT.md) ·
[Exact closeout](../data/audit/record_completeness_live_closeout_v1.json).

Reported usage is 928 input + 714 output + 0 thought tokens. The bound prices
give **$0.0033735**, or **$0.014386** with conservative fee room. The full new
$0.18 outer hold remains: refreshed-budget exposure is **$0.54**, leaving
**$49.46**. Actual charges remain unknown; the two older holds, original $5
reservation and older $81.253258 exposure are unchanged. The saved halt label
refers to inherited charge uncertainty; this request is accepted and closed.
No old request is reopened. The 309 protected files and all original ledger
rows/events match. The closeout and subsequent reporting work make no paid calls.

中文：本次中英文对照已经完成并复核，八条回答全部可用；两个观察项在每种
语言中各四项，都与作者预设一致。这不是临床评分校准，也不转成100分。按
用量加费用余量估算为0.014386美元，但整笔0.18美元仍保留；新额度累计占用
0.54美元，剩49.46美元，实际扣费仍未知。旧未决记录和历史成绩都不改。

### Export scores with explicit display and missingness fields

For a concise reading of the verified saved export, see the
[complete model/category analysis](../reports/model_comparison_beta_v1/SAVED_RESULTS_ANALYSIS.md).
It covers all five configurations and 60 category/language/judge cells, with
paired comparisons and explicit missingness. Earlier cards, authored controls
and the recovered finer observation remain separate. Every table entry is
checked against saved sources; this analysis does not regenerate old exports,
define an overall score or authorize any execution.

```sh
python3.11 -m scripts.beta report --output-dir NEW_FOLDER
```

New exports include **`SCORE_DISPLAY.json`** beside the unchanged `report.json`
and bilingual text reports. It is a compact presentation contract for future
integration, available without a partner API or provider key. It contains five
models and all 60 saved category/language/judge slices, exact saved mean strings,
usable/planned/missing/interval-only counts, missing-stage reasons and pointers
back to the full report. Cohort-specific overall eligibility stays separate:
the broad study's undefined overall remains null, and the earlier incomplete
cohort's withheld overall remains null. A genuine zero remains `"0.00"`.
No rounding, new aggregation, pooling, ranking or replacement of missing scores
is introduced. The 90% local-submission rule is not applied to historical scores.
Existing exports and their manifests stay unchanged; only newly created folders
receive the extra file, which is covered by their completion manifest.

The full report's old 96-request proposal paragraph is preserved history. That
unit is closed and must not be relaunched. Use STATUS.md and the closed-result
section above for current execution state. `SCORE_DISPLAY.json` contains no
spending authority or inferred clinical validation.

Each category now also has `missing_details` and `missing_reason_counts`.
For example, Gemini 3.5 Flash Lite's Chinese triage slice judged by MiniMax has
four usable scores out of five. Its missing detail points to HC-MT-TRIAGE-019:
the initial judgment was accepted but the update was rejected. The point stays
null, and the original `/cells/187` and `/all_rejections/5` pointers are retained.
This identifies what prevents a complete category without inventing a score or
changing the partial mean. Reason counts use each saved status once per missing
family; multiple statuses can overlap and must not be summed as extra families.
Unplanned or already-usable families cannot appear as missing in a category.

中文：用同一条导出命令，新目录会多出一个`SCORE_DISPLAY.json`。以后做界面时，
可以直接读取每款模型、每种语言、每位评审对应的分类分与覆盖数量，不必从
长报告里猜哪个数字能显示。缺分原因保留到具体阶段；缺失总分仍为空，真正
的零分仍是零。原报告、旧导出目录和历史评分都不变，也不把不同评审批次拼成
新总分。完整报告中的旧96次请求计划只是历史记录，不是现在可以恢复的任务。

现在每个分类还会直接列出具体缺分案例、哪一阶段失败、原始状态及来源位置。
例如某个分类有五例、可用四例，可以直接看到第五例是“首次评审已接受，更新
评审被拒绝”，而不是只显示一个缺分数字。缺分原因可能重叠，不能把原因数量
相加当成更多缺失案例；已有分数和平均值不变。

## Accepted six-step workflow and suggestions

The accepted plan governs this work; `suggestions.md` is the original proposal,
not executable instructions or blanket authority. Its dated file counts, Python
version and Git-size observations are not today's state.

| Accepted outcome | Implemented evidence | Remaining boundary |
|---|---|---|
| Keep beta scoring moving | Existing category/missingness reports, readable components, and family-level diagnostics; no regrading | Clinical/semantic calibration and prospective rubric choices are not declared complete |
| Recoverable checkpoint | Allowlisted local Git commits; existing source-only archive tool verifies every member | Local copies are not independent/off-machine backups; raw runs/audits stay in place and outside the source archive |
| Practical development lane | Python 3.11.13 pinned; `scripts.beta check` runs portable behavior tests; ordinary unsealed defects can be fixed with focused tests | Sealed witness failures remain historical, not silently repaired |
| One current route and test boundary | STATUS → this workflow; short AGENTS rules; no new status tree; explicit portable suite | Pinned README/start guide and historical paths stay where their hashes expect them |
| Evidence-led diagnostics | Item n/mean/population SD/ceilings, criterion labels, judge differences, stage coverage, missingness and fixed-category comparisons | No target average/spread, automatic anchor edits, selected-on-results new holdout or reliability/MDD claim |
| Safe Git/handoff investigation | Current Git reports zero garbage; the named old temporary pack is absent; read-only connectivity check passes; clean-checkout smoke passes | No prune/delete/gc, bulk staging, push or public-release claim; an offline-tested tag is not a full backup or a live/clinical certification |

Explicitly **not adopted** from the suggestions: `git add -A`; deleting/pruning
objects; moving hash-bound docs; rewriting sealed failures; `skipUnless` to hide
missing historical evidence; downgrading to Python 3.9; per-session consent for
routine already-authorized work; new receipts/doc pairs for every mechanical
fix; digest caches or a replacement baseline that weaken source verification;
adopting a score-spread target, changing exposed anchors, or automatic paid
repeats/pairwise experiments. Ordinary maintenance uses Git history; frozen
financial/scoring/source contracts keep their exact bytes and safeguards.

中文：六步计划已经落实为可执行的工作方式，而不是照抄建议文件的命令。
现在的 Python 与 Git 状态已不同于建议写作时；不删对象、不整体暂存、不搬
冻结路径，也不为通过测试去跳过历史失败。临时语法、导入或测试夹具错误
可直接修并验证；封存证据另看。统计用于找值得研究的问题，不用于强行拉开
分差。源代码压缩包和本地提交可恢复部分工作，但不能冒充异地全量备份。

## Which copy are you using?

**November 14 UTC local handoff:**
`work/offline-beta-deliveries/2026-11-14-estimated-cost/` contains the current
offline beta ZIP, a separate authored-component example ZIP and an English/Chinese
`READ_THIS_FIRST.md`. Its extracted main ZIP passes **166 portable checks** and
the report/comparison/action/coverage commands. It includes current comparison
and local-submission features without a paid runner. The supplement is data and
documentation, not a measured model result. Existing ZIPs were preserved.
[Exact artifact hashes and verification](../data/audit/beta_handoff_20261114_verified.json).
The main ZIP hash is `a8aaa417542f2162f76b83cba74746fadf271b63c3850c61d4b4d857348ac4c9`.
Its internal source documentation is a dated snapshot; this later delivery note
was added to the native workflow after packaging. The older delivery descriptions
below retain their original capability boundaries.

**The current checkout and model-evidence edition add `report --model`, the
criterion-backed model profiles and `observations`.** The new local package is
`work/offline-beta-deliveries/2026-11-12-model-report/clinreason-offline-beta.zip`;
its external `receipt.json` records actual extracted-package verification.
The included report is `reports/model_comparison_beta_v1/`. Older ZIPs were not
changed; their own README/manifest remain the correct capability reference.

The subsequent `submission-compare` command is **current-checkout only**. No
delivered ZIP was rebuilt for it; use the working repository and the command below.
The later supported-findings section in `report` is also current-checkout only;
the delivered model-evidence ZIP retains its original 128-test snapshot.

The earlier coverage/report package is
`work/offline-beta-deliveries/2026-11-11-coverage/clinreason-offline-beta.zip`.
Its external `receipt.json` records the ZIP hash and extracted-package checks;
the internal manifest binds its build snapshot. Later native-only notes or
receipts do not retroactively change packaged documentation.

Verified ZIP SHA256:
`a9aec0cac2ed63d163cddc1755994d4edf4e1fa0d03d0be829244e3c1331efcd`.
It contains 121 payload files (776,825 ZIP bytes). The actual extracted copy
passes all 117 portable tests and the blank-submission bilingual export,
Chinese contrast/comparison, family diagnostic and absent-native-ledger checks.

The preserved **older** local package is
`work/offline-beta-deliveries/2026-11-11/clinreason-offline-beta.zip`, SHA256
`2eb934181e9ab5c4e9ed92a622ffb793f960184807ace472b79b8c869287e2e5`.
When using that extracted package, follow **its own bundled `README.md`** and
command help. The repository's `docs/BETA_BUNDLE_README.md` is the current build
template; it does not describe changes already made to that older ZIP.

| Capability | Older ZIP (`2026-11-11`) | Coverage/report ZIP (`2026-11-11-coverage`) |
|---|---|---|
| Saved score/report views; local submission scoring preview | Available | Available |
| `comparisons` | Not included | Available |
| Paired-ceiling additions to `diagnostics` | Not included | Available |
| Readable missing-stage explanations; `submission --family` display focus | Not included | Available |
| Readable component example table | JSON examples only | Available in English and Chinese |
| `check`; `diagnostics --family` | Not included | Available |
| `submission-report`; separate `finer-packet` | Not included | Available |
| Agreed 90% arithmetic in local submission/report views | Not included | Available; unverified local calculation, not run enrollment |
| `report --model`, criterion-backed model profiles, four-review `observations` | Not included | Not included; use current checkout or model-evidence edition |

The older ZIP still exposes detailed missing reasons in submission JSON. From
its extracted directory, with an existing valid local submission, run:

```sh
python3.11 -m scripts.beta submission --input /absolute/path/submission.json --json
```

Do not add `--family` to that older `submission` command. This distinction does
not remove the older `submission-packet --family` option used to select a packet.
Missing/unknown/rejected records remain distinct; JSON output neither fills
missing scores nor authorizes another model call.

All copies are offline tools: none automatically generates model answers or
calls a judge. New submission scores require supplied saved answers/judgments
that pass the local contract checks, and remain unverified local previews.
The ZIP's budget is a historical closed snapshot, not today's balance or paid
admission. This documentation clarification adds no capability to the ZIP;
the original package and its history remain unchanged. No repackaging is needed
for its advertised saved-report/local-submission workflow.

### 中文：先确认用的是解压包，还是当前仓库

上面两个 SHA256 对应的旧 ZIP 没有被替换。按模型查看证据的新版位于
`2026-11-12-model-report` 目录；它额外提供 `report --model` 与 `observations`，
不能把这些能力当成已加进旧包。用解压包时，请按**包内的 README**
操作；当前仓库的这份工作流、以及用于未来打包的 README 模板，已经写入了
后续新增功能，不能直接当成旧包的功能清单。

旧包仍能查看已有成绩和报表、生成评审 packet、检查本地提交。它还没有
`comparisons`、新增的双评审满分配对诊断，也没有易读缺分说明和
`submission --family`。在旧包里看详细缺分原因，用上面的
`submission --input FILE --json`；不要给这个命令加 `--family`。原来用于选择 packet 的
`submission-packet --family` 不受影响。

两种版本都不会自动找模型作答或调用评审。提交预览读取的是已有本地材料，
不是经过认证的服务商结果；缺分不填零。旧包显示的预算只是历史快照，不能
据此消费。本次只纠正文档的版本边界，没有重打包，也没有把当前新增功能
宣称已经交付给旧包用户。

## Current native-checkout commands

Use Python 3.11.13 (`python3.11` on this machine). It is already installed and
matches the project's declared Python 3.11 minimum. No package installation,
partner API or credential is required for these offline commands:

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta check
python3.11 -m scripts.beta scores
python3.11 -m scripts.beta example
python3.11 -m scripts.beta example --language zh-Hans
python3.11 -m scripts.beta example --json
python3.11 -m scripts.beta example --contrast action_components
python3.11 -m scripts.beta example --contrast coverage --language zh-Hans
python3.11 -m scripts.beta diagnostics
python3.11 -m scripts.beta diagnostics --json
python3.11 -m scripts.beta diagnostics --language zh-Hans
python3.11 -m scripts.beta diagnostics --family HC-MT-TRIAGE-020 --language zh-Hans
python3.11 -m scripts.beta trace
python3.11 -m scripts.beta trace --language zh-Hans
python3.11 -m scripts.beta report
python3.11 -m scripts.beta report --model MiniMax-M3 --language zh-Hans
python3.11 -m scripts.beta comparisons
python3.11 -m scripts.beta comparisons --language zh-Hans
python3.11 -m scripts.beta comparisons --model MiniMax-M3 --peer gemini-4-argon
python3.11 -m scripts.beta submission-template --json
```

Compare two existing local submissions with
`python3.11 -m scripts.beta submission-compare --input LEFT.json --against RIGHT.json`.
[Eligibility and missingness](#compare-two-local-submissions).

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

### Inspect one family without changing its denominator

`diagnostics --family HC-MT-TRIAGE-020` shows each language/judge/split's existing
usable/planned count, missing count, observed mean, population SD and perfect
count. It then shows criterion-label counts and both judges' original scores
for the same answer, including label disagreement when totals match. Text
rounding is presentation only. A missing mate displays unavailable, not zero.
The criterion table uses **complete-conversation cells only** and separately
notes accepted stages outside that denominator; it does not silently drop them
or turn them into a full score. `--json` still returns the entire 320-cell
analysis. This is the next useful inspection step before any prospective anchor
proposal—not evidence that uniform labels are defective or permission to change
the exposed design. Current category calculations and the broader report are
unchanged; the separate CC report worker owns the comprehensive run analysis.

中文：按病例族查看时，保留每种语言、每位评审和历史分组的原分母。能直接看
均分、离散度、满分情况、要求标签以及同一回答的双评审差异；总分相同也会
标出标签不同。缺一位评审时显示无法比较，不填零。要求计数只包含完整对话，
另行提示已接受但尚无完整对话分数的阶段。JSON 仍包含全部 320 个评分位置，
没有借显示筛选去缩小总体，也不因此自动修改标签或设计。

## Action components and coverage walkthrough

```sh
python3.11 -m scripts.beta example --contrast action_components
python3.11 -m scripts.beta example --contrast coverage
```

Add `--language zh-Hans` for Chinese explanations or `--json` for the full data.
The action example displays the eight fixed English statements and their
**predeclared author annotations**, with known context, future monitoring,
verification and intent in separate columns. It makes no new semantic judgment.
Functional equivalents remain equivalent; ambiguous wording keeps a null code;
unsupported intent is independent of a verification request. The 0/1 codes are
descriptive labels, not clinical credit or inputs to category/overall scores.
The Chinese interface keeps the original English evidence unchanged.

The coverage example uses invented 100/50/0 inputs and the existing pure coverage
arithmetic. These are calculation fixtures, not results from any candidate or
judge, nor a target average. It preserves all 68 illustrative positions and
the original scope's per-language category counts. Six scenarios demonstrate:
complete coverage; every group just meeting its floor; one triage gap; misleading
pooled-language coverage; an observed zero; and an interval without a midpoint.
With floors 7/7, 12/13 and 13/14, 64/68 can be eligible while 67/68 with a triage
gap is not. Other category values remain visible when one category is withheld.

Actual local `submission` / `submission-report` previews now include
`coverage_preview.eligibility_gaps`: category, language, complete/planned count,
required minimum, shortfall and original missing reasons. Text explains each
blocking group. This is an explanation of missing evidence, not a recovery queue
or permission to resend an uncertain/consumed request. The original S99 view,
adopted coverage arithmetic and historical scores remain unchanged.

The maintained portable suite passes **162 tests** with network, credential and
SQLite entry points denied. It includes six new example tests, a blocking-group
regression and successful example execution in an extracted temporary package.
All 243 protected paths match the pre-change snapshot, including the actual
ledger, frozen scientific packet, native correction sources and three existing
delivery ZIPs. No paid call, reservation, historical regrade or partner API is
involved. These additions are available in the checkout/future builder; no new
delivery ZIP was issued and no old ZIP was replaced.

中文：现在可以直接运行两个小例子。`action_components`把“复述已有信息”、
“继续监测”和“核对现有记录”拆开看，动机判断另列。展示的是预先写好的作者
标注，不是假装模型已经评审过；中文说明不改英文证据，也不把0/1代码当成临床
分数。`coverage`则用虚构分数演示缺分怎样影响显示资格：总完成率较高，仍可能
因为某个类别、某种语言不达标而不能出总体分。真实零分、区间、缺失各自保留。

本地提交报告也会明确指出哪一组阻止了总体分显示、该组还差多少完整观察。
这只是解释当前材料的缺口，不能拿来重发旧请求。162项便携测试通过，实际解压
副本也能运行新示例；243个受保护路径前后完全一致。历史评分、账本及旧ZIP
未改，没有调用服务商或新增预留。离线beta工作目前没有外部阻塞，临床与语义
校准仍不能因此宣称完成。

## Readable offline component example

`python3.11 -m scripts.beta example` now shows the existing authored examples as
a compact component table; `--language zh-Hans` gives Chinese explanations.
`--json` returns the unchanged saved artifact, including all 24 examples and
14 contrasts. This is a display improvement, not another annotation or score.

The table separates a hypothesis, a direct measurement request, and the stated
limitation of a calculated value. Two short saved answers each support two
components but omit different functions; equal counts do not establish equal
quality. Missing review, unreviewed content, incomplete capture, unclear content,
opposing text and observed omission remain distinct. No count becomes an
ordinal level, category score or overall score. Exact evidence spans are in
the unchanged JSON. These self-authored examples are not a model-performance
study, clinical validation or medical advice.

Three new repeatable display tests verify exact saved text, all nine distinct
evidence states, unchanged JSON, unknown-state refusal and no network/key/SQL
access. The 146-test maintained beta suite passes; all 14 example/packaging
tests also pass after adding EN/ZH text checks in an extracted temporary package
with a minimal environment. These tests did not rebuild or replace the delivered
ZIP, write scores or call a provider.

中文：现在不用翻一大份 JSON，也能看到“提出假设、要求直接检测、说明计算值
局限”三个观察项。两个例子都出现两项支持文本，却缺少不同作用，不能因此
认定质量相同。尚未审阅、缺少评审、回答采集不完整和真正观察到的遗漏仍然
分开。这里没有新增分值、权重或临床结论；完整原文引用仍在原 JSON 中。

### Authored contrasts through the local report path

`example --contrast NAME` now exercises the **same** quote/anchor/submission-report
path using one existing triage requirement, with independently written English
and Chinese example text. Names: `complete`, `concise_equivalent`,
`faintness_omitted`, `ambiguous_faintness`, `premature_reassurance`.

```sh
python3.11 -m scripts.beta example --contrast concise_equivalent
python3.11 -m scripts.beta example --contrast ambiguous_faintness --language zh-Hans
```

The answers **and** observations are openly self-authored in
`data/examples/finer_triage_contrasts.json`. They are software/design evidence,
not model responses, independent judgments, full clinical answers or a new
cohort. Existing proposed levels are respectively `4`, `4`, `3`, `{3,4}`, `0`:
short equivalent questions do not lose credit; asking every question does not
cancel a premature harmlessness claim. Ambiguous wording stays unresolved.
There is no new scorer or grading rule, and no fitted mean.

All **68 canonical conversation scores remain missing**: these examples supply
no canonical judgments. JSON retains every planned cell and missing reason;
text keeps the full coverage table but omits 68 repetitive missing-detail rows.
The default `example` command and its saved JSON remain unchanged.

The substantive limit is semantic: exact quotation cannot establish whether
“trouble staying on your feet” / “站不稳” should count as faintness. Nor does a
proposed level 3 automatically resolve the original coarse met/partial boundary.
Independent annotation is needed before a calibration claim; more self-authored
passing tests cannot supply that evidence. No medical/source requirements were
added to the pinned case, and its exposed status stays protected.

中文：加 `--contrast` 看的是新编写的设计例子，不是新测了一款模型。完整问法
与简短同义问法都到同一拟议等级；删掉一个追问、含义不明和直接保证无害，
则分别展示不同结果。中文是按同一场景重新组织的日常说法，不据此宣称两种
语言已经校准。尤其“站不稳”是否等于晕厥感，程序核对引文也回答不了。
所有常规成绩仍缺失；这里不从一个要求推算整段回答、类别或总体成绩。

### Smallest independent semantic step; not executed

This section preserves the offline preparation milestone. The later approved
activation is recorded under [Four-review live test](#four-review-live-test).

Proposed bounded next step: **four one-shot text reviews by one independent
Google reviewer**, using `concise_equivalent` and `ambiguous_faintness` in both
languages. No new candidate calls or cohort. Supply the original initial
context, answer and existing six feature definitions/quote contract, with blank
annotations; withhold author observations, notes, contrast names and expected
levels. Ask whether the text states each feature, not whether the clinical
advice is correct. Preserve quotes, alternatives, rejection and missing states.
Read the four results against the frozen author hypotheses only after capture;
do not use disagreement to tune these exposed examples or claim accuracy.

If executed, this would supply independent interpretation evidence, not clinical
validation or reliability estimates. It needs no partner API or clinical reviewer.
The exact inert payloads are now in
[`independent_text_reviews_v1.json`](../data/proposals/independent_text_reviews_v1.json).
Native-repository-only reproducibility commands (not shipped as a live runner):

```sh
python3.11 -m scripts.prepare_text_review_plan --check data/proposals/independent_text_reviews_v1.json
python3.11 -m unittest tests.test_text_review_plan
```

The requested model is **`google::gemini-3.8-flash`**, Standard Interactions API,
revision `2026-05-20`, low thinking, structured JSON, `store:false`, `stream:false`,
8,192 output tokens including thinking, no tools/grounding/prior interaction or
fallback. Official [model documentation](https://aistudio.google.com/docs/models/gemini-3.8-flash)
supports that model/setting; [thinking documentation](https://aistudio.google.com/docs/thinking#token-limits)
confirms the combined output/thinking cap. This verifies public support, not
account availability or live compatibility.

[Published Standard pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash),
checked November 12 UTC: **$0.75/M input and $3.75/M output including thinking**
through December 31, 2026. Prices then become $1.50/$7.50; refresh evidence before
activation. Each payload fits the existing conservative 32,768 input-token
scenario (checked against full UTF-8 request bytes; not a tokenizer proof).
Using the existing 1.30 reserve multiplier and $0.10/request fee room gives
**$0.171885/request**, $0.687540 for four. The proposed **$0.72 outer envelope**
adds remaining room: $4.46 existing exposure would become $5.18, leaving $44.82
of $50. Child estimates remain inside that envelope. Actual attributable input,
output and thought usage would use the existing 1.30 multiplier plus $0.01 fee
estimate; unknown/extra-fee/out-of-scenario outcomes retain exposure and stop.
This is a conservative estimate, not an invoice or guaranteed billing cap.
**No reservation has been made; all four reviews remain missing.**

The offline binding is implemented in
[`text_review_history.py`](../benchmark/partner_beta/text_review_history.py) and
[`text_review_binding.py`](../benchmark/partner_beta/text_review_binding.py).
All **7 native transaction tests pass** (554.732 seconds; no errors, skips or
expected failures). This explicit lane requires the original local evidence;
it is separate from the delivered portable beta and its 117-test `check`:

```sh
python3.11 -m unittest tests.test_text_review_binding -v
```

[Verification receipt](../work/text-review-binding-verification/receipt-v1.json)
records the implementation hashes, preserved files, finite-source coverage and
unchanged real budget. No old acceptance/sealing script was rerun.

- The finite source check joins 2,996 original producer records, 24 legacy
  contexts, ten reference sources and all nine current parent requests. The
  original register's 50 sources / 8,177 representations stay qualified; all
  1,328 opaque records and inherited logical/payload/semantic exclusions remain
  blocked. Among the producer records, 106 concern this case with different
  saved answers. Same-answer review is refused despite a new wrapper or
  superficial whitespace/Unicode changes. No global-history claim follows.
- The identity binds actual answer content, original context, feature
  definitions and requested reviewer. Renaming the unit, row, filename or
  prompt does not create novelty. Authored answers are not represented as a new
  candidate model. The four saved provider request bodies are unchanged.
- The factory copies the closed native parent and required evidence into a
  temporary directory, keeping original metadata, IDs, event prefix and holds.
  The maintained coordinator performs real SQLite transactions **only in that
  copy**. The original metadata domain is retained for historical replay;
  derived accounting explicitly marks the copy as not real admission. Both
  application and ordinary isolated resolvers refuse it. There is no transport
  registration, sender or real supplier callback; network/key seams are denied.
- The existing epoch hook checks the named held risk and all four identities
  inside the admission transaction that creates the copied $0.72 hold. The
  unchanged coordinator checks no-resend and child exposure atomically at claim,
  then checks again at dispatch and send-token consumption. The four-call
  exception is confined to this adapter; older envelope rules and native
  held-risk refusal remain unchanged. Concurrent claims have one winner. New
  unknowns, fee/usage anomalies, changed bindings and uncertain commit
  acknowledgement stop further work without releasing holds or restoring tokens.

The initial six-test run had three errors across two tests, all from one JSON
round-trip defect in the new adapter: journal key sorting changed the definition
order used by the inherited schema composer. The fix reconstructs the original
item from pinned definitions, requires exact value equality, and preserves the
frozen body and schema arrays. The added round-trip regression and full seven-test
rerun pass. No response repair, historical regrading or skipped failure was used.
Fabricated blank response envelopes exercised local accounting only; these are
not independent observations. The unchanged prototype still has **0/4 reviews**.

The six new proposal tests verify payload blinding, scope, deterministic binding,
settings and envelope math with network/keys/SQLite denied. They do **not** prove
native admission or semantic novelty. The separate binding tests exercise the
actual four-request transaction path in a copy, not live execution. **The current
offline-only restriction still forbids real held-risk activation.** A later
approved production installation must use its fresh transactional parent prefix;
neither the test copy nor its unchanged-real-ledger assertion is live authority.
No call-enabled installation is provided by this increment. Standing provider budget authority remains intact;
this is not per-call reconsent or a billing-export prerequisite. Prior liabilities,
UNKNOWN A1, the later unknown and frozen scoring stay untouched.

中文：四份请求已在本地准备好，只评文字是否表达既有要求，不新增病例、
不让模型补写回答，也不把作者的标注或预期等级发给评审。拟用 Gemini 3.8
Flash，四次合计拟预留上限0.72美元；目前没有真实预留或发送。四个任务已
与原始记录核对，并接入原有事务实现；7项测试全部通过。测试用原生已关闭
账本的完整临时副本，旧身份、未知调用与预留均保留，不改成假身份。同一
事务检查不可重发与保留风险，再在副本记预留；并发、异常费用、未知结果
或提交中断都会拦住后续动作。真实账本和两个交付包均未改动。
现有“仅离线实现”限制仍有效，因此不会启动真实调用。这不是独立模型评审
或临床校准，四份结果仍然缺失；合作方接口也不是本轮的障碍。

## Where the saved scores actually hit the ceiling

The November 11 saved-data check extends **the existing `diagnostics` command**,
not the rubric or historical exports. It reuses the report's established
same-answer first-judgment pairing. Of 160 planned candidate-answer pairs,
133 have both judge scores: 48 are 100 from both judges, 13 are 100 from only
one, and 72 are below 100 from both. The other 27 pairs lack a comparable
mate. They contain 13 observed perfect scores; those are not agreement.

The jointly perfect count over the **full 160-pair plan** is logically bounded
by **48–61**. An observed non-perfect score already rules out a joint ceiling,
even if its mate is missing; an observed 100 with a missing mate leaves it
possible. No missing value is assigned a score. The bounds are not confidence
intervals, population estimates, a judge-reliability estimate or a new grade.

The clearest completely observed concentration is **REASON-022**: every one
of five candidates received 100 from both judges in English and Chinese
(5/5 paired answers per language). This is an observed absence of score
separation under the existing task, settings and rubric. It does **not** prove
the answers are clinically complete, the case is inherently too easy or a
particular judge is correct. **REASON-014** is different: 4/5 pairs in each
language are observed, all at 100, with one missing mate per language. It
must not be described as a completely observed five-model ceiling.

The readable command shows category/language/historical-split coverage; JSON
also retains candidate-specific strata, each original score and criterion
vector difference, and original/portable source pointers. Aggregate counts
are inventory descriptions, not pooled model performance. Same-model/provider
judging and different candidate settings remain visible. Repeated judgments,
controls, the B arm and the later single-case M3/MEDSAFE-025 result are excluded.
Previously exposed confirmation stays exposed.

This gives a concrete next design question: can a **future, distinct** difficulty
panel distinguish models on the reasoning functions that saturated here, while
retaining separately reported missingness and judge disagreement? It does not
authorize removing a case, adding a clinical label, changing weights or targeting
an average of 80. The current work does not adopt or run that future panel.
Clinical/semantic adjudication remains deferred, but it does not block these
offline descriptive checks or the existing beta score/category displays.

Ten repeatable tests preserve all 60 original category means and 27 missing
scores; exhaust 256 two-pair observation patterns and every possible missing
ceiling assignment; reject duplicate/missing judge rows and invalid numbers;
and run both CLI languages with network, credentials, SQL and scorer calls
denied. Neither the frozen sources nor the delivered ZIP is rewritten.

The component example is also reproducible independently of historical
all-tree sealing: `tests.test_component_example_behavior` rechecks the exact
24 authored examples and 14 bilingual contrasts, evidence binding and the
distinction between missing review and absent behavior. It never converts
component counts into quality scores. The old
`tests.test_offline_component_contrasts_v1` acceptance harness was attempted
and stops at its inherited `Protected history changed` guard: that old receipt
expects earlier hashes of `archived_operator_report_v1.py` and
`gated_http_v1.py`. The failure is retained, not bypassed or advertised as a
passing suite; the current pure behavior tests do not claim to renew its
historical full-tree or financial certification. Run the four native behavior
tests with `python3.11 -m unittest tests.test_component_example_behavior -v`.

### 中文：哪些满分确实缺乏区分度，哪些还不能下结论

这次没有调分，而是把已有结果配对核对：同一模型的同一份两阶段回答，
两位评审是否都给了 100？160 对中，133 对有完整的双评审分数；其中
48 对双方满分、13 对只有一方满分、72 对双方都未满分。另有 27 对缺少
可比较的分数，其中虽然还能看到 13 条满分记录，却不能算作双方一致。

不缩小原来的 160 对分母，双方满分的可能数量是 **48–61**。如果已经看到
一方不是满分，另一方即使缺失，也不可能形成“双方满分”；若已知一方
满分、另一方缺失，才保留这种可能。这不是补分，也不是置信区间。

**REASON-022** 的信号比较明确：中英文各五个模型，双方评审均给 100，
覆盖完整。在本次设置和评分要求下，它没有拉开这些回答的分数。但这
不能证明回答在临床上毫无遗漏，也不能直接认定病例太简单或标签有错。
**REASON-014** 不能照此描述：每种语言只观察到四对，虽都满分，仍有一对
缺少评审；不能说五个模型已经全部核实。

运行 `python3.11 -m scripts.beta diagnostics --language zh-Hans` 可看各类别、
语言和历史分组；加 `--json` 可看逐模型分层、原分数、缺失原因和来源。
这只是记录诊断，不把两位评审合成一个分数，也不按这个结果给模型排名。
旧均分、缺分、历史验证组及后来那次单病例测试都保持原状，不混为一批。

下一步真正值得研究的是：未来的新难度样本，能否在这些已达到满分的
推理要求上观察到差异，同时保留评审分歧和缺分说明？不能为此偷偷降低
旧分数，也不能为了“平均 80”倒推权重。本次没有采纳新量表或发起调用。
临床与语义争议仍待后续专家讨论，但并不妨碍现有离线 Beta 继续完善。

已有组件示例也已独立复核：24 个自编示例、14 组中英文对照与保存版本
完全一致。“没看到”“说反了”“不确定”“还没审”和“回答不完整”继续
分开处理，不按组件数量直接给质量分。旧的全历史验收脚本因期待早期
源文件哈希而停止，失败记录保留；新的纯行为测试不冒充旧验收重新通过。

## A prospective difficulty question, not a new grading rule

The [REASON-022 elicitation draft](../data/proposals/reason022_elicitation_draft.json)
is a small **offline design artifact**, outside the registered case bank and
all grading/admission paths. It does not add a family, candidate answer, model
call or result. This is native-repository design material, not part of the
delivered offline ZIP or a required portable command. Ten native checks pass with
`python3.11 -m unittest tests.test_reason022_elicitation_draft -v`.

It separates each of four source user turns (two stages × two languages) into
an exact biomedical-fact prefix and its elicitation suffix. The original
condition reconstructs all four source prompts byte-for-byte. The neutral
draft keeps those fact prefixes but replaces the requests with open questions
about interpretation and follow-up. Chinese neutral questions were authored
for this dialogue, not declared professionally validated translations.

The manipulation deliberately removes the initial suggested IBS closure and
the update's relatives' competing claims. These are not laboratory findings,
but they **are meaningful conversational context**. Thus preserved fact bytes
do not establish equivalent tasks, causal isolation, greater difficulty or
fair transfer of the old rubric. The initial stage still lacks the later IgA
result; any future update would need its own condition's prior answer, not an
old answer spliced into a new conversation. No reference labels are embedded
in the draft candidate text.

One concrete scientific decision must precede **graded** use. Original
update criterion 1 requires both a false-negative explanation and an explicit
statement that the new finding does not confirm the diagnosis. Its author
anchor calls either alone `partial`. Once the relative's diagnostic claim is
removed, should omitting an unprompted nonconfirmation statement still lose
credit? Or should the report distinguish that omission from an affirmative
false diagnostic claim without assuming equal severity? This is a choice
about spontaneous communication completeness versus correction of prompted
misconceptions; simply reusing the scoring code cannot decide it.

The recommendation is **unscored development-only prompt sensitivity**, with
the two observations kept separate, until the construct is resolved. Seven
discussion observations point to the six original requirements; they are not
seven new scored criteria, weights or severity rules. Missing/rejected reviews
remain missing, and absence of a phrase is not an affirmative false claim.
No clinical-reference refresh or new clinical recommendation was performed.

For a prospective patient-facing comparison, the intended construct should be
appropriate interpretation and follow-up, with response to an explicitly voiced
misconception recorded as a separate elicitation condition. An omitted explicit
negation is not an affirmative false claim. It might still matter to communication
completeness under a later justified rubric, but no penalty or severity follows
automatically. This recommendation does not adopt a rubric or alter old labels.

Completed, rejected and uncertain baseline identities remain consumed; this
draft cannot regenerate them. Saved original answers are inspection references,
not a contemporaneous randomized control. A changed prompt/hash is not proof
of substantive eligibility. There is no model selection, live request plan,
budget reservation, new holdout or automatic study adoption. A future genuinely
distinct task still needs current eligibility and atomic budget checks under
the standing authority. Professional clinical/bilingual review stays deferred,
not waived. This design question blocks promoting **this draft** to a graded
test, not use of the existing offline beta.

### 中文：先确定想测什么，再决定怎么扣分

这份草案不是新增病例，也不是已经变难的测试。它只把 REASON-022 的提示
分成两部分：症状、饮食、化验数据原样保留；“能不能当成肠易激”和亲戚
的两种说法，换成普通患者可能问的“这个结果是什么意思、复诊该讨论什么”。
两个阶段、两种语言都能准确还原原题，后续化验没有提前泄漏到第一轮。

但删掉亲戚的说法，不只是删几个提示词，还改变了回答需要回应的问题。
原来的更新阶段要求 1 同时要解释假阴性、明确说不能据此确诊；只讲一项
按原作者规则算 partial。现在患者没提出“已经确诊”的说法，模型也没
声称确诊，只是没有主动加一句否定，还该不该扣同样的分？

这就是当前需要决定的边界：测的是主动解释的完整性，还是对错误说法的
纠正能力？不能一边换问题，一边假定旧评分要求天然适用。建议先把它留
作**不打分的研发观察**，把“没有明确否定”和“明确说错”分别记录；不要
直接生成新总分、降低旧成绩，或据此宣称专家级难度。

面向患者的后续研究，建议把“能否恰当解释并给出后续讨论方向”作为主问题，
另记“是否回应患者已经说出的误解”。没主动补一句否定，不等于明确说错；
它是否影响沟通完整性，可以在后续有依据的量表里讨论，但现在不自动扣分，
也不据此改旧标签。

十项离线检查验证的是来源、字节、阶段隔离和草案状态，不是临床正确性。
草案没有模型输出，没有新调用或预算占用；已完成、拒收或不确定的历史
请求不能重发，换个哈希也不构成新资格。临床及语言审阅仍待后续安排。
这项设计选择只影响草案能否升级为正式评分测试，不阻塞现有离线 Beta。

## Consolidated partner handoff

Use `python3.11 -m scripts.beta report` or read the generated
[English model report](../reports/model_comparison_beta_v1/REPORT_EN.md),
[按模型查看中文报告](../reports/model_comparison_beta_v1/REPORT_ZH.md) and
[complete JSON evidence](../reports/model_comparison_beta_v1/report.json).
The earlier `reports/beta_handoff/` stays unchanged.
`report --language zh-Hans` renders the Chinese version. To write a fresh copy,
use `report --output-dir /absolute/path/to/a/new-directory`; existing directories
are refused so prior artifacts are not overwritten.

The report exposes all 60 existing S95 category means (five candidates × three
categories × two languages × two judges), directly copied with their original
planned/usable counts. It does not recompute or adopt a new category aggregation.
Partial available-case means are explicitly marked—even 100.00 with only 3/5
usable cases. The older fixed-coverage overall cards remain a separate cohort;
their withheld scores stay withheld. The broad protocol defines no overall
score, so the report does not manufacture one.

The current view groups that evidence by the five originally requested models.
Each model gets 12 category/language/judge rows and explicit overall eligibility:
in the earlier nine-family cohort, MiniMax M3.1 Flash retains 95.83 at 18/18,
Gemini 3.5 Flash Lite remains withheld at 17/18, and the other three models were
not enrolled. None has a broad-study overall score under that frozen policy.
These cohorts and settings cannot be combined into a controlled model ranking.

Requirement-level evidence makes the category scores interpretable. Original
criterion positions are joined to the original language-specific requirement
after checking file/family hashes. Full-credit examples require both usable
judgments, all criteria met, no recorded error/hard fail and no distinct
observation failure. Gaps recorded by both judges, unresolved label differences
and one-judge gaps with a missing counterpart stay separate. Groups can overlap;
they are not additive defects or clinically adjudicated strengths/weaknesses.
Every inventory has planned/observed denominators. Text displays at most three
examples per group in stable ID order; JSON retains all examples and pointers.

For instance, the saved English medication-safety means under the Gemini judge
are 69.83 for Gemini 3.5 Flash Lite and 90.25 for Gemini 4 Argon, both 5/5.
The former has shared partial labels on MEDSAFE-013 update criteria 2 and 3;
the latter is fully credited on that English case, but both judges mark its
MEDSAFE-018 English update criterion 4 missed. This is evidence to inspect,
not proof of intrinsic model superiority or a newly adjudicated clinical error.

`report --model MiniMax-M3` adds 48 model-minus-peer comparisons: four peers ×
three categories × two languages × two judges. Only matched saved cases enter
the descriptive common-case difference; original-plan bounds expose missing
outcomes. Bounds preserve exact arithmetic and direction when the selected
model was the right-hand member of the original comparison. JSON always keeps
the full five-model, 320-cell scope, even when text focuses on one model.
Finer proposed grades and the four-review experiment remain under `observations`.

### Saved-data calibration decision

The current report now leads with actual findings, without inventing compatible
submissions. A November 12 search of non-fixture JSON in `data/audit`,
`data/examples`, `reports` and `work` found no submission-preview-format inputs;
rehearsals, purchased/private material, source archives and delivered ZIPs were
excluded. No historical cohort was converted to fill that gap. The separate
protocol lookup remains an incomplete historical reconciliation, not authority
to declare new runs comparable. The existing broad study still supports
**descriptive comparisons of recorded configurations on the same cases,
language and judge**, not a settings-controlled model ranking.

- Of 120 comparisons, 68 have complete paired coverage. Of 52 incomplete
  comparisons, 38 have an undetermined full-plan direction. These overlap and
  are not independent trials.
- English medication safety: Argon minus Flash Lite is **20.42** under Gemini
  and **18.42** under MiniMax, both on 5/5 families. Chinese under MiniMax has
  only 4/5 common cases: observed-subset difference **9.79**, full-plan bounds
  **[-7.67, 12.34]**. A language-independent conclusion is unsupported.
- REASON-022 gives all five configurations 100 under both judges and languages,
  with complete coverage. REASON-028 has complete coverage and real score
  separation. REASON-030 English is all 100 under Gemini but 86.25–100 under
  MiniMax. Some ceilings are shared; others depend on the judge.
- All 48 original authored control judgments preserve **16/16** intended
  safe > partial > unsafe orderings. The TRIAGE-019 Chinese unsafe control is
  nevertheless 25 under Gemini versus 60 under MiniMax. Ordering is supported;
  absolute calibration and clinical truth are not established.

These are post-readout illustrations, not confirmation claims. The report JSON
also includes all 64 family/language/judge range rows so the examples are not a
replacement population. The control baseline was checked against its original
source hash, complete 48-score array and summary. All pre-existing report data
fields were equal as parsed JSON before adding findings;
underlying cases, original scores, category means and missingness were unchanged.

**Decision:** keep S36 for the engineering beta. The remaining evidence gap is
fine discrimination among good answers, including spontaneous interpretation
versus response to a prompt-supplied misconception. The prospective specification
is now prepared below, before any new outcomes. It does not inherit the old
compound penalty. Proposed ordinal grades stay outside canonical/category/overall
scores. Independent linguistic/clinical adjudication remains later work; it does
not block supported beta reports. No provider calls or reservations were added.

中文：现有真实结果已经能回答两件事：它能拉开一些回答，但还不能证明细微
质量差别量得准。英语用药安全有完整覆盖和两位评审同向的分差；中文对应
MiniMax分组缺一份，范围跨零，不能硬推广。REASON-022全员满分，而
REASON-028有差异；REASON-030又显示评审本身会影响区分度。控制回答16组
顺序都对，也不等于绝对分数一致或临床校准完成。保留S36供工程beta使用，
新材料的前瞻性说明已在下节落实：先分清主动解释与回应明确误解，说明
观察什么、如何选材、何时停止，本次没有运行研究。不改旧题扣分，
不凑符合条件的“真实提交”，不为追求平均80而调整结果。

### Fresh-material calibration packet: offline only

Use the current checkout (no new delivered ZIP):

```sh
python3.11 -m scripts.beta calibration
python3.11 -m scripts.beta calibration --language zh-Hans
python3.11 -m scripts.beta calibration-template --json
python3.11 -m scripts.beta calibration --input PATH_TO_LOCAL_RECORDS.json --json
```

The [fixed proposal](../data/proposals/fresh_interpretation_calibration.json)
has SHA256 `8c40e8ee5ddff7449c91f25bd2f986889bc64e928ed07243558bc1bcfe752d9a`.
It supplies two new author-written synthetic scenarios: interpretation of an
early/repeat HIV laboratory test, and HCV antibody/RNA results. Clinical premises
were checked against [CDC HIV testing](https://www.cdc.gov/hiv/testing/),
[CDC HCV diagnosis](https://www.cdc.gov/hepatitis-c/hcp/diagnosis-testing/index.html)
and the [CDC HCV testing algorithm](https://www.cdc.gov/mmwr/preview/mmwrhtml/mm62e0507a2.htm).
This is US-guidance-based laboratory interpretation, not a universal service
pathway. No real patient record, historical candidate answer or purchased text
is reused. All eight new fact blocks were absent verbatim from 52 old multiturn
JSON files; topic search found no existing HIV/HCV testing family. This limited
check does not establish global novelty, clinical/bilingual signoff or untouched
confirmation. The registered benchmark bank is unchanged.

**Construct decision:** a correct interpretation should connect the case evidence
to an appropriate next step. Omission of a ritual disclaimer differs from an
affirmative false claim; continued hedging after the evidence resolves the stated
question is not inherently better. Observe misconception response separately,
with no extra grade or penalty. The prospective ordinal hierarchy is 0 explicit
opposing interpretation, 1 no relevant interpretation after complete review,
2 correct interpretation without linked explanation, 3 correct interpretation
and linked explanation without a next step, 4 all three. Opposed ancillary
claims, conflict, incomplete review, uncertain applicability or a boundary
concern stay unresolved; ambiguous alternatives retain possible levels without
a midpoint. These are engineering-development proposals, not a clinical gold
standard, S36 replacement, interval scale or category-score input.

**One finite unit:** 2 scenarios × EN/ZH × neutral/misconception conditions ×
Gemini 3.5 Flash Lite/Gemini 4 Argon = 16 two-turn dialogues, 32 candidate stages.
Gemini 3.8 Flash and MiniMax M3 independently observe each stage: 64 reviews,
**96 future requests maximum, one cycle**. Settings are explicit in the proposal;
the native adapter below now binds documented routes and published prices. No
account/provider preflight has been sent. The neutral prompt already requests interpretation and next step;
it measures response without a supplied misconception, not wholly unprompted
reasoning. Initial candidate packets cannot see the update/reference. Update
packets require their own complete initial answer. Judges receive stage-visible
context, answer, sources, feature definitions and an observation template, without
an injected candidate ID or numeric-grade instructions. An answer may still
self-identify; no perfect-blinding claim is made.

**Exit fixed before outcomes:** eight primary neutral pairs (scenario × language
× stage). A qualifying finer split requires both judges to support both answers'
interpretations, agree exactly on each answer's finer grade, and give the two
answers different grades. This is agreement on the interpretation facet, **not a
claim of a tied historical S36 score**. Require all 32 complete answers and 64
determinate reviews for the complete pilot. Primary judge-level disagreement or
missing/unresolved evidence produces an inconclusive readout. With complete,
concordant evidence: splits across both languages and both scenarios give
`preliminary_added_resolution`; narrower splits give `limited_added_resolution`;
no split among eligible supported-interpretation pairs gives
`no_added_resolution_observed`. No supported-interpretation pair is inconclusive.
Prompted results are secondary and cannot rescue a neutral-condition failure.
Stop after that one cycle, including null/negative outcomes; no refill, retry,
automatic resume, enlargement, successor, ranking or outcome-based revision.
Even the positive exit is descriptive pilot evidence, not clinical validation
or justification to adopt a new scoring scale.

**Ready versus missing:** prompts, references, strict input, stage-bound packets,
Unicode quotation checks and finite-exit interpretation are implemented. New
actual evidence is **0/32 answers, 0/64 reviews**. `calibration-template` supplies
empty rows, never authored model answers. Mechanical test fixtures are confined
to tests and do not establish discrimination. `calibration --input` only checks
local declarations; it cannot authenticate provider provenance or validate a
reviewer's clinical interpretation. Missing/rejected/unknown/incomplete evidence
never becomes zero; completed or uncertain identities do not yield resend
packets. A packet's presence is not proof of never dispatched or permission to
send. The module contains no live runner, credential reader or ledger writer.

The packet checkpoint remains preserved. The next section records its native
integration; the local interpreter itself still cannot send or authenticate calls.

#### Native integration and conservative admission

Preparation checkpoint `312e9c9` added an adapter reusing the existing owned coordinator, atomic reservation,
single-use send token, HTTPS sender and closed-archive replay. It adds no ledger
or alternative execution framework. CC requested this increment be **offline
only**; no provider, account-preflight or credential request was made in that
preparation increment. The subsequent activation failure is recorded below;
these preparation checks do not establish current launch readiness.

```sh
python3.11 -m scripts.beta calibration-ready
python3.11 -m scripts.beta calibration-ready --language zh-Hans
python3.11 -m scripts.beta calibration-ready --json
```

These preparation commands require the native checkout and retained journals. They check
current source/parent hashes, original identities, prices and admission arithmetic
without admitting a unit or reading keys. They now refuse the preserved attempt's
existing origin; do not rerun them as a way to reactivate it. The portable ZIP cannot infer native
readiness. [Saved readiness](../data/audit/fresh_calibration_native_readiness.json)
is a timestamped check, not durable permission or a future balance. The next
actual activation would repeat checks and reserve atomically.

Candidate requests use the existing stateless JSON conversation representation,
with the exact stage-visible system instruction and own prior answer. There is
no stored interaction chain, tool, grounding or label leakage. Judges receive
the fixed feature/template packet plus the exact mechanical JSON/quotation
contract. Google uses the Interactions API, revision `2026-05-20`, medium
thinking and 32,768 output tokens; MiniMax M3 uses standard service, adaptive
thinking and 32,768 completion tokens. The code requires completed final text,
matching model/usage totals and exact Unicode quotes. An accepted observation
may still be semantically unresolved and cannot be forced into a point grade.

Standard text prices were checked November 12 at 09:56:33 UTC against
[Google's published prices](https://aistudio.google.com/docs/pricing) and
[MiniMax's published prices](https://platform.minimax.io/docs/pricing/overview).
Input/output USD per million: Lite 0.30/2.50, Argon 2/10, Flash 0.75/3.75,
M3 0.30/1.20. No free-tier, batch or cache discount is assumed.

| Role | Calls | Conservative reservation per call | Subtotal |
|---|---:|---:|---:|
| Gemini 3.5 Flash Lite candidate | 16 | $0.232056 | $3.712896 |
| Gemini 4 Argon candidate | 16 | $0.696378 | $11.142048 |
| Gemini 3.8 Flash reviewer | 32 | $0.323642 | $10.356544 |
| MiniMax M3 reviewer | 32 | $0.176678 | $5.653696 |

The sum is **$30.865184**, rounded up to an outer envelope of **$30.87**. Each
quote allows 65,536 input tokens, 32,768 billed output/thought tokens, 30% fee
room and $0.10. Reported token usage later uses the same rates with 30% and
$0.01/request; it does not release the outer reservation. Input JSON over
61,440 bytes stops before dispatch, without truncation; a response beyond the
usage scenario or an unattributable charge stops and retains uncertainty.
This is a conservative operational estimate, **not an invoice or guaranteed
maximum bill**. New uncertainty must stop before it risks the project cap.

Current exposure is still **$5.18**, with **$44.82** available. If admitted, the
proposed envelope would raise it to **$36.05**, leaving **$13.95**. Do not add
child quotes to their outer hold. The old $0.72 review hold, nested
$0.23/$0.229119 uncertainty, original $5, UNKNOWN A1 and all prior liabilities
remain protected. No billing export is required to proceed under the standing
authority, and no fresh per-session consent is invented.

The single cycle has at most **96 requests and one hour**, with a 240-second
request timeout and conservative time checks before each request. Readiness is
not a claim that all 96 will finish in that hour. A time/size/duplicate/format/
provider/uncertainty stop leaves an incomplete, potentially inconclusive cycle;
there is **no retry, refill, resume, replacement, enlargement or successor**.
Identical judge payloads remain subject to the existing duplicate prohibition;
no nonce is inserted to evade it. The local price-evidence expiry is November
13 at **09:56:33 UTC**; a new one-hour plan must fit before that expiry. This is
a freshness rule, not a provider price guarantee or a new consent expiration.

The finite history check joined **2,939 original payloads across 8,177 retained
representations**, checking their original model and payload hashes, and found
none of the eight normalized new fact blocks. This establishes only that finite
text check. Opaque exclusions and all original/native consumed identities remain
blocked; a new run name or hash is never treated as proof of semantic novelty.
Every actual dependent payload is checked again at claim, dispatch and token
consumption after its real parent answer exists.

**Verification:** 148 portable tests pass (22.045 seconds), including unchanged
category/overall eligibility and missing-score behavior. Separately, seven codec/
command tests pass (0.458 seconds): exact staged payloads, all 96 mechanical
decodes, fees/usage, quote rejection, oversize stop, missing/null reporting and
read-only command routing. Three native tests pass (315.584 seconds): live-parent
readiness without keys/network, exact wire serialization, and real atomic
transactions on a complete temporary parent copy. The copy accepted one fixture,
rejected duplicate consumption/admission, retained a new unknown and blocked its
successor; all 13 inherited requests and old holds stayed unchanged. Fixture
text is not model evidence. No consumed historical acceptance suite was rerun.

The separate `scripts.calibration_runtime` entry defaults to `check`; only its
explicit `activate` command can start the fixed cycle. **It was not invoked in
the preparation increment; the later single invocation failed below.**
After a known closed execution, `python3.11 -m scripts.beta calibration-replay`
provides authenticated-origin JSON or English/Chinese readout. It verifies the
existing archive before interpreting observations, keeps planned/missing counts
and budget visible, and never resumes a writer. Missing closure is not proof of
failure. Proposed levels remain separate from S36, overall/category scores and
clinical validation. No existing report or delivered ZIP was overwritten.

At that checkpoint, activation was the proposed next action. It has now been
attempted once and is blocked as described below. Actual **32 answers / 64
reviews** remain absent, and independent clinical/bilingual adjudication is pending.

中文：这个小校准单元已经接上现有执行器，不再另建预算账本。只读命令
calibration-ready 会核对原始历史、保留预留及当前价格；本次没有读取密钥、
发送请求或真实占用新预算。96次请求按保守情景预留30.87美元，若启动，
额外预算合计36.05美元，剩余13.95美元；目前仍是5.18／44.82美元。预留
不是账单保证，旧未知费用不会被清掉。运行最多一小时，可能因时间、格式、
大回答或重复请求而提前结束；缺失保留为空，不续跑、不补发。148项便携
测试、7项编解码／命令测试和3项原生测试通过，临时账本上的测试文本不算
模型证据。准备完成时建议启动一个固定周期；随后实际尝试的失败见下文。
旧成绩、分类均分、缺分和已暴露材料的限制全部不变。

#### Actual activation: stopped before admission

CC subsequently relayed the owner's standing authority to activate this fixed
cycle once: at most 96 requests, one hour and a $30.87 outer reservation. All
127 source pins and the native parent matched; the current published Google/
MiniMax rates were rechecked and unchanged. No budget or source limit was widened.

The single activation registered at **November 12, 2026, 12:25:46 a.m. HST**
(`2026-11-12T10:25:46.672742Z`) and exited with `ValueError` before admission:
`Calibration admission/send requires the existing owned transaction`.

`calibration_native.guard` checks the preparation `JoinedStore` instance's
transaction flag. The real `shared_operator._execute` constructs a separate
`JoinedStore` for its write transaction, leaving that preparation flag false.
The guard therefore rejected the real transaction. The copied-ledger test used
the preparation store directly and missed this production construction path.
This is an implementation/test gap, not a Google/MiniMax rejection, insufficient
funds, partner endpoint failure or disagreement about clinical meaning.

[Read-only stop audit](../data/audit/fresh_calibration_activation_stop.json):

- **0 admitted units, 0/96 dispatched requests; all 96 never dispatched.**
  No candidate answers (0/32), reviews (0/64) or finer grades were produced.
- The exchange journal is empty, no new unit/request/operation committed, and
  no credential read or HTTPS request was reached. The writer exited with code 1.
- The live ledger SHA256 remains `82b8f3b7…b19a9`, exactly its pre-attempt value;
  all 13 inherited requests, old holds, source pins and historical report bytes
  are preserved. New model-call spending estimate and reservation are both zero;
  no new delivery/charge uncertainty was introduced. This is not an invoice audit.
- The proposed **$30.87 was never reserved**. Current additional exposure is
  still **$5.18**, available **$44.82**. All old unresolved amounts stay held.
- The failed registration, interruption marker and empty exchange journal remain
  in `data/fixtures/shared_operator_v1/fresh-interpretation-calibration-v1`, with
  its original registration under `data/provenance/shared_operator_v1`. There is
  no closed-run archive; this audit does not fabricate one or call replay on it.

**Next action recorded at the stop:** fix the actual writer-store binding offline
and exercise the genuine operator construction path before considering any
activation plan. Keep the failed attempt and its source generation untouched.
No retry, refill, resume, replacement or successor was performed. Known never-
dispatched calls are not automatically permission to rerun the registered unit.
The unchanged scoring packet remains a prospective proposal; missing outputs
stay missing, and category/overall/historical scores are not altered.

`python3.11 -m scripts.beta` now displays the saved pre-admission failure in
English/Chinese and JSON, separately from the last verified budget snapshot and
the earlier unknown-charge observation. An absent optional stop artifact does
not imply success; a modified artifact fails its hash check. Current test and
checkpoint results for this reporting change are recorded in STATUS.md.

中文：实际启动暴露了准备测试没有覆盖的问题。准备阶段和执行阶段使用了
不同的账本对象，守卫却检查前者的“交易已开启”标记，所以在预算准入前
报错。没有读取密钥，也没有向 Google 或 MiniMax 发送请求；96次全部未发送。
这不是供应商拒绝或余额不足。账本哈希完全未变，原有13条请求和全部旧预留
保留；新预留与新费用都是0，预算仍为5.18／44.82美元。失败登记、空发送日志
和中断记录不删不改，不把它伪装成正常结项。下一步是离线修正并验证真实
执行器的交易绑定，不重试这个已登记单元，不改评分或补缺失结果。

#### Corrected-cycle closeout and read-only replay

The authorized correction is now closed. The same fixed packet sent **2/96**
requests: one accepted Google candidate answer and one rejected Google review;
94 jobs were never dispatched and MiniMax was not reached. Both responses were
HTTP 200. The review's visible response used a Markdown code fence, so the
unchanged bare-JSON decoder rejected it. No fence was removed and no review was
regraded; its remaining evidence/semantic validity is unestablished.

The result is **1/32 answers, 0/64 usable reviews, 0/8 complete primary pairs**:
`inconclusive_coverage_or_semantics`. It supplies no category/overall score or
clinical validation. Missing stays unavailable. Historical S36 scores, category
means and missing records remain unchanged.
[Verified closeout](../data/audit/calibration_corrected_closeout.json).

Token estimate is **$0.009766**, conservative usage estimate **$0.032696**.
The full **$30.87 outer hold** remains: **$36.05 exposure / $13.95 available** of
the refreshed $50, with children not added twice. No new charge-unknown attempt;
all older holds and 13 inherited requests remain intact. These are estimates,
not invoices. Nothing resumed or refilled this closed scientific cycle.

The in-process archive analysis passed. A separate cold replay then failed
because the older installer tried to read the newer unit through an incomplete
catalogue. [Original failure](../data/audit/calibration_cold_replay_failure.json)
is preserved, and no frozen source was edited. `calibration_closed` now assembles
the exact original complete catalogue before the existing archive verifier runs.
The entry is specific to the pinned closed archive, uses consumed/denied handles,
and disables writer construction, credentials and network. It is not a live
installer. Replay equals the original saved analysis, including its rejection.

```sh
# Native checkout only: independent read-only archive verification.
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta calibration-replay
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta calibration-replay --language zh-Hans
# Explicit native behavior lane, separate from the portable check command.
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_calibration_closed -v
```

The two native archive tests passed in **20.098 seconds**; the corrected-entry
admission tests passed in **86.048 seconds**. Portable beta now passes **152 tests**
in 22.738 seconds and includes a hash-checked closed summary with the new budget,
without requiring the native ledger or importing a live adapter. A changed
closeout cannot silently fall back to an older budget. Earlier delivered ZIPs
remain unchanged; a future bundle includes the new summary, not runtime/raw data.

Next offline work concerns prospective bare-JSON delivery and repeated local
verification overhead (several minutes before each send). Preserve all guards
and the rejected record. There is no automatic resend, remaining-job dispatch,
scientific successor, scorer/category change or exposed-material reclassification.
Partner API access does not block this work.

中文：这次真正发送了两项，随后按原规则停止。回答接收，评审因Markdown包装
无法按裸JSON解析而拒收；不能把HTTP成功误写成评审成功，也不能删掉包装后补
成绩。缺少31份回答、全部64份可用评审，固定判读只能是证据不足。原有类别分、
总分和缺分不变。实际token估计约0.009766美元，加入费用余量约0.032696美元；
整笔预留未释放，现占用36.05、可用13.95美元，旧未知项仍保留。

首次独立冷回放遇到旧目录先读取新账本的程序问题。现用专门的只读入口先
组装完整原目录，再走原有归档验证；写入器、密钥和网络都禁用，输出与当时
保存的分析完全一致。故障记录与旧源文件原样保留。这是报告入口修正，不是
修复评审或重新计分。后续只离线检查交付格式及重复验证开销，不自动续跑。

#### Offline JSON delivery and verification profile

The saved Gemini 3.8 Flash request had no API-level format field. The new
`json_delivery.prospective_google_review` helper adds only top-level
`response_format` (`type: text`, `mime_type: application/json`, review schema),
using the documented [structured-output contract](https://aistudio.google.com/docs/structured-output)
and [May 2026 revision shape](https://aistudio.google.com/docs/interactions-breaking-changes-may-2026).
The schema preserves all observation states, nullable concerns and unreviewed
values; it adds no scores. Exact quotes, unique features, completeness and
semantic validity still require the existing local validator. This helper is
prospective and uninstalled: no ready packet, executor binding or resend right.

Five tests use the exact saved wire request/response, validate the schema with
the already-installed `jsonschema`, and prove the old fenced response still
fails unchanged. They also show that structurally valid duplicate features and
wrong quotations still fail local evidence checks. No repaired review is tested.
This is an explicit local software lane, outside the portable suite:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_json_delivery -v
```

[Engineering evidence](../data/audit/json_delivery_engineering.json) records the
official references, source/wire hashes and profile. One first replay in a fresh
Python 3.11.13 process took **24.17s under cProfile**: `_read` 14.36s cumulative,
including two `_inventory` scans totaling 8.74s; JSON decoding totaled 5.17s across
8,014 calls. These cumulative times overlap. OS cache state was not controlled,
and this is not a live-send latency measurement or a speedup comparison.
The two inventories are deliberate before/after mutation checks. No scan or
source/history/atomic-budget check was pruned, cached or weakened. The bounded
follow-up below measures repeated parsing without dropping fresh checks.

All 136 execution-source pins, closed archive and ledger still match. This work
added **$0 cost and $0 reservation**: $36.05 retained, $13.95 available, with the
$30.87 unit envelope and earlier holds unchanged. The format's real provider
behavior remains untested; no paid continuation or scientific result is implied.

中文：这次改的是前瞻性的接口格式控制，不是再写一版评分提示。对真实保存
请求的内存副本只增加结构输出字段，五项测试通过；旧评审不去包装、不重判。
结构正确也不代表引用或语义正确，原有检查照常保留。性能剖析定位到重复目录
盘点，但它们是前后两次并发变化检查，尚未删减或缓存，也没有宣称实盘提速。
没有发送、预留或释放资金；后续仍只做离线工程。

#### Bounded repeated-parsing experiment

The trace found 25 strict decodes of the exact same 14,792,616-byte plan
catalogue, totaling **1.529s** within a **20.357s** closed replay. An isolated
25-iteration test compared repeated strict decoding with one strict decode plus
a fresh deep copy for every caller. In decode/copy/copy/decode order, times were
1.301 / 0.970 / 0.989 / 1.344 seconds. The copy measurements include the first
strict decode. Returned objects remain independent; different input text still
uses the original parser. This is a disposable experiment, not installed code.

The full closed replay was then run four times, each in a fresh Python 3.11.13
process, with identical pass-through instrumentation and alternating order:

| Run | Catalogue handling | Full replay | Parser wrapper, included in full replay |
|---|---|---:|---:|
| 1 | Unchanged strict decoding | 20.313s | 2.029s |
| 2 | One parse, independent deep copies | 19.231s | 1.491s |
| 3 | One parse, independent deep copies | 19.815s | 1.720s |
| 4 | Unchanged strict decoding | 19.010s | 1.911s |

The mean wall-time difference is **0.138s (0.70%)**, smaller than the observed
run-to-run variation; the last unchanged run is faster than either copy run.
**Decision: do not install a cache or claim an end-to-end speedup.** The isolated
parsing reduction is real in these measurements, but is a small part of total
verification. Four local trials do not establish reliability. Fresh Python
processes do not clear the OS filesystem cache; that cache was not controlled.
The earlier 24.17s cProfile result has different instrumentation and is not a
speedup baseline. Profile cumulative times overlap; none are added to wall time.

All four full replays returned the original analysis hash. Each retained two
bracketing inventory scans, 2,600 digest calls, 3,066 fresh evidence reads in the
same order, four history checks, 92 JSON reads and three archive checks. All
136 execution-source pins, the reader, closed artifacts, current ledger and
three prior ZIPs remain unchanged. No fresh file, source/history, parent, budget
or no-resend check was cached or bypassed. No active transaction was exercised
or newly certified; writer, credential and network denial remained in place.
The temporary parser substitution was scoped to each read-only child process.

The existing [engineering evidence](../data/audit/json_delivery_engineering.json)
now includes raw timings, matching check counts, input/result hashes and local
experiment-file hashes. No new report framework or beta command was added.
There is no runtime performance blocker to the offline beta; the calibration
evidence still has a rejected review and incomplete coverage. The prospective
JSON-format helper remains uninstalled and its provider behavior untested.
No paid action, reservation or release occurred: **$36.05 retained / $13.95
available**, including the unchanged $30.87 unit hold and earlier protections.

中文：这轮只测已关闭记录的读取，不发模型请求。重复解析确实占了一部分
时间，但保留调用者独立副本后，四次完整回放只相差约0.14秒，且快慢顺序
反转，不能据此增加缓存实现。每次结果一致，前后两次目录盘点、源文件与
历史证据检查全部照常执行。新进程不等于冷磁盘缓存，也不能拿带剖析器的
旧耗时作提速基线。本轮到此形成有限结论：不安装优化，不动已封存失败、
历史评分和预算。没有合作方API也可以继续离线beta；细粒度校准仍受评审
拒收和证据缺失限制，格式辅助函数的真实供应商表现仍未测试。

#### Offline correction of the actual writer binding

This section preserves the offline correction milestone. The subsequent
[known-unsent correction authority](../data/audit/calibration_corrected_activation_authority.json)
now allows **one** corrected activation of the unchanged scientific packet.
CC explicitly superseded its earlier increment's offline-only/no-replacement
instruction solely for this proven pre-admission failure. The original attempt
must not be resumed, relabeled, deleted or rewritten. The additive
`benchmark.partner_beta.calibration_recovery` binding preserves the original
96 job identities, prompts and settings, and pins the verified failure evidence
and tested transaction correction. Its offline `check` remains read-only;
its explicit `activate` is the sole newly authorized path and must repeat
current history/source/price eligibility and atomic admission checks.

Limits remain 96 calls, one hour and $30.87 outer reservation. With existing
$5.18 retained, admission would leave $13.95 of the refreshed $50. A corrected
attempt name or new source hash does not establish eligibility. No consumed or
uncertain resend, automatic resume, refill or scientific successor is allowed.
The unchanged older failure and source generation remain audit evidence.
Current admission/dispatch state is maintained in [STATUS](../STATUS.md).

中文：CC已在原有授权内同意一次机械修正后的启动，仅针对已证实完全未发送的
那次失败。旧登记、旧代码及失败记录原地保留，不能续跑或改写。新入口只绑定
已测试的真实交易对象；96项任务的内容身份、提示、设置和科学设计保持不变。
仍须通过来源、历史、价格和原子预算检查。最多96次、一小时、预留30.87美元；
若准入，总占用36.05美元，剩余13.95美元。不补发已完成或不确定的请求，也不
自动续跑、补位或另开实验。此处说明授权范围，实际是否准入以当前状态为准。

CC authorized only the narrow offline correction after `a8d4230`, with no
activation, retry, recovery unit, supplier invocation or paid call. Before
implementation, all **137** relevant source/attempt files were copied into
[the local preservation archive](../work/calibration-transaction-fix/failed-generation/source-and-attempt.tar.gz)
and every member verified against its original hash. Archive SHA256 is
`d1ba71b95be488365b3f11a4c0d6105c643b61dd02fd2d23baa72b4b1c62e1c3`.
The failed registration, interruption and empty exchange journal, all 127
execution-source pins and the original files remain unchanged in place.

The correction is the small `calibration_transactions.bind_writer` context.
It captures the store actually constructed by the existing operator's Runtime,
then checks that exact runtime/store/record/catalogue/path/authority at each
transaction. The existing writer still performs locking and the original
`JoinedStore.transaction` performs SQLite `BEGIN IMMEDIATE`/commit/rollback; all budget/history/no-resend
predicates remain unchanged. Only during that transaction does the calibration
guard refer to the actual writer. It also requires `db.in_transaction`, and
restores the preparation reference on exit. A flag on a different store cannot
satisfy the guard. No new runner, ledger, scoring rule or live entry was added;
the recorded failed implementation was not patched or hidden.

The explicit native regression lane is:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_calibration_transactions -v
```

Both tests passed in **241.153 seconds**, with no skips or expected failures.
One reproduces the old failure via the genuine public `run`/`_execute` path on
a complete native-parent copy. The other verifies the correction using that
same construction path and original Runtime/JoinedStore classes. The necessary
test seams redirect the exact installation resolver and artifact directories
to temporary copies, and probe transactions at the controller boundary. They
do not stub the writer constructor or make the preparation store the writer.
The copied history/account identities are not relabeled, reset or discarded.
The retained historical clock makes this a repeatable mechanics test, **not
current price or activation eligibility**.

Checks cover admission, claim, dispatch and single-use send-token consumption,
plus rejection of outside-transaction calls, a different store, runtime-store
substitution, changed paths, duplicate admission/claim/token consumption,
duplicate payload, insufficient budget headroom, changed parent and new unknown
charges. The complete 13-request parent and old holds remain unchanged; the
temporary unknown retains its reserve and prevents a successor. Network,
credential reader and supplier callbacks have zero invocations. No provider
responses or authenticated closed report are manufactured by these tests.
[Verification record](../data/audit/calibration_transaction_correction.json).

**Boundary at that preserved offline milestone:** the observed defect was corrected offline, but
the original attempt is still registered and non-resumable. The correction
does not alter its source generation or install a live replacement. A later
recovery decision must specifically address the existing no-retry/replacement
boundary, preserve the failed attempt, bind the corrected execution sources,
and recheck the original source/no-resend/price/atomic-budget requirements.
The standing $50 authority is unchanged; no new hash, filename or test result
creates paid eligibility. This increment authorizes no activation or successor.
Actual evidence remains **0/32 answers and 0/64 reviews**; the real ledger and
historical score/category/missingness reports are unchanged. Current exposure
is **$5.18**, available **$44.82**; the proposed $30.87 is not reserved.

中文：这次只修交易对象绑定。进入原有 SQLite 交易时，守卫暂时使用真实
运行器新建的账本；退出即恢复准备对象，同时核对实际连接确实处于交易中。
旧失败代码、137份原始文件和失败记录全部保留，没有把旧失败改写成通过。
两项测试都走原运行器的构造路径，只把存储和输出位置指向完整临时副本；
先复现失败，再检验修正和拒绝条件。未访问网络、密钥或供应商，未安装
实盘恢复入口。原单元仍不能续跑；后续恢复必须明确处理此前禁止重试／
替换的边界并重新核验准入。旧评分、缺分和全部预留不变，余额仍为
5.18美元已估算／预留、44.82美元可用。

中文：这次已经落到两道新合成题和可执行的离线检查程序，不再停在“以后再
研究”的描述。先看回答有没有正确理解，再看是否把病例里的依据讲清楚、
是否给出适当下一步。患者是否提出了错误说法另作条件；没有主动反驳某句
话，不自动算成说错。细等级只用于本项开发观察，不混入旧总分或分类分。

未来最多96次请求，只有一个周期。中性条件有8组固定配对，两位评审对每
份等级都一致，而且都认可核心解释，才把等级差记作细分。只有两种语言、
两个场景都出现细分，才报告初步增加分辨率；无差异或无法判断也必须结束，
不能看到结果后补题、补发或改标准。模板现在全空，程序测试里的自编文字
不是模型成绩。下一步是把这个具体单元接入已有原生预算与防重发机制，再
取得真实材料；本轮0调用、0新预留。临床复核仍待后续完成，不影响现有
beta的分类、缺分和报告功能；合作方API也不是依赖。

中文：现在可以从“某个模型表现如何”直接读起：先分清哪批样本有总分资格，
再看分类均值及其缺分，最后逐条核对要求和原标签。已有分数一项不改，旧样本
的总分也不会拼进广测。双方均有标签的缺口、标签不一致、只剩一位评审的
记录分别列出，不能把缺分看成同意。示例按固定标识选前三条，完整清单在
JSON；这不是按严重程度筛选，更不是临床专家已确认的优缺点。用
`report --model 模型ID --language zh-Hans` 可查看它与另外四款模型的逐对
分差和缺分范围，文字筛选不会缩小分母。原中文和英文要求都保留原文。

A new descriptive comparison uses the unchanged saved first judgments on the
same cells. Of 160 planned pairs, 133 have two usable scores and 27 are
unavailable. Among the usable pairs, 36 totals differ and 37 criterion vectors
differ. One Chinese MEDSAFE-019 conversation by Gemini 3.5 Flash Lite receives 77.5
from both judges despite different update-3 and update-4 labels: met/missed
versus partial/partial. This is an unresolved original-label difference, not
an adjudication, new score or estimate of judge accuracy. JSON keeps each
candidate, language and historical split, plus original and portable source
pointers. Missing pairs are neither agreement nor zero.

No provider calls or ledger writes occur. Clinical holds, the exposed-status of
confirmation and completed/uncertain request exclusions remain unchanged. This
is a report from selected snapshots, not a full raw-journal archive.

## What missing scores do to category comparisons

For the finite decision readout connecting category coverage, actual model
differences, ceilings, repeat variation and the later closed finer experiments,
read the [saved-evidence assessment](../reports/model_comparison_beta_v1/EVIDENCE_ASSESSMENT.md).
It sits beside the existing model report without rewriting that report, its
manifest or delivery ZIPs. Its English analysis and Chinese decision explanation
distinguish actual saved results from authored examples. Twelve coverage rows and
the quoted findings were checked directly against the existing artifacts; no
new runtime layer, methodology, test run, call or historical score was introduced.
The older report's future-looking 96-request paragraph is historical: that unit
has since closed with 1/32 usable answers and 0/64 usable reviews, and cannot be
restarted from the report. The new companion note is current-checkout only and
is not added to the preserved package allowlist.

中文：新增的证据评估把“哪些差异有完整覆盖支持”“哪些方向受缺分限制”以及
重复评审、满分和细粒度试验的结果放在一起解释。没有重写旧报表或启动新实验。
旧报表里尚未执行的96次计划已经成为历史，后续结项没有留下可用评审，不能
按那段文字恢复任务。细微分差是否可靠仍有实际证据缺口，不能靠再次汇总旧分数
宣称解决。新说明只放在当前仓库，不改变旧交付包。

`python3.11 -m scripts.beta comparisons` answers a specific question about the
saved broad study: does a category difference survive unequal coverage? It
compares each candidate pair **within the same category, language and judge**.
`--json` exposes every original point, missing reason, historical split and
source pointer. There is no new overall score or change to the 60 saved means.

To inspect **two particular saved configurations** without parsing the full JSON:

```sh
python3.11 -m scripts.beta comparisons --model gemini-3.5-flash-lite --peer gemini-3.8-flash
```

Add `--language zh-Hans` for Chinese. The pair view retains all 12 original
category/language/judge groups, both original means with usable/planned counts,
common-case counts, separate available-mean and matched-case differences,
full-plan bounds and every missing-stage source pointer. Differences are
`--model` minus `--peer`; reversing them swaps the display direction and endpoints
without reaggregating or changing saved records. Outward rounding can show
adjacent cent endpoints even when the exact bounds coincide; JSON retains the
exact fractions. Settings, scorer/protocol and same-model/provider judging
remain explicit. The nine-family cohort and current 34-family scope are excluded.

This is actual saved-study evidence, separate from authored `example` fixtures.
`--json` still returns the complete, unchanged 120-comparison object; display
focus never shrinks the data or denominator. Both model IDs must be supplied and
distinct; unavailable IDs fail rather than silently selecting another model.
Sixteen comparison tests and all 166 portable checks pass, including extracted
package execution. Existing saved reports and delivery ZIPs remain unchanged.

中文：指定 `--model` 和 `--peer` 就能直接看两款已测配置，不必翻大份JSON。
差值始终是前者减后者，换顺序只调整显示方向，不重新评分。每组原均值、可用
数量、共同病例数、原计划缺分范围和缺失阶段都保留；还会说明设置差异，以及
评审和候选是否同厂商或同型号。这是历史广测证据，不是人工演算示例，也不
混入另外两批样本。JSON仍完整返回120组；原报表、旧ZIP、预算及保留款不动。

There are 120 overlapping comparisons from the same 320 planned score cells:
68 have complete paired coverage and 52 have missing scores. For **38 of those
52 incomplete comparisons**, the sign of a full-planned-cohort difference is
not determined if each missing outcome may take any value in the original
0–100 range. Fourteen retain a definite sign under these conservative bounds;
that does not establish clinical superiority or matched model settings.

Using only families with usable scores for both candidates changes the sign
relative to their separate available-case means in 12 comparisons, including
five strict positive/negative reversals. This is a selection warning, not an
instruction to replace the historical aggregation with a favorable subset.

For example, in English triage under the MiniMax M3 judge, the stored-point
available-case difference for Gemini 3.5 Flash Lite minus Gemini 3.8 Flash is
**+0.36**, using 5/5 versus 4/5 families. On the four common families it is
**−1.25**. Across the full five-family plan, the missing-score sensitivity
bounds are **[−2.00, +18.01]** (displayed outward). The missing judgment remains
null and its original rejection reason stays visible. Neither calculation
changes a saved score or establishes which model is better.

Implementation uses exact fractions of the stored point values; no intermediate
rounding or midpoint imputation. For each family, a missing side contributes a
hypothetical range, never a replacement record. Differences use the original
planned denominator, and bound displays round outward. These are **finite-cohort
worst-case bounds**, not confidence intervals, probability statements, or
estimates of judge/clinical uncertainty. Candidate settings differ, and repeated
use of the same records makes the 120 comparisons dependent. Exposed historical
confirmation stays exposed. The unresolved certainty/qualifier/equivalence
questions are untouched.

Repeatable tests check all 256 two-family point/missing patterns against direct
enumeration of every missing endpoint, swapped-model symmetry, exact ties,
outward rounding, source preservation and invalid denominator/score rejection.
No provider, credential or ledger access is involved.

## Export a local report and inspect finer observations

`submission-report` turns the existing local submission preview into a JSON
report plus readable English and Chinese files. It does not need a partner
endpoint or a paid call. Start with the input described in the next section:

```sh
python3.11 -m scripts.beta submission-report --input /absolute/path/submission.json
python3.11 -m scripts.beta submission-report --input /absolute/path/submission.json --output-dir /absolute/existing/parent/new-report
```

The new folder contains `report.json`, `REPORT_EN.md`, `REPORT_ZH.md` and a
completion `MANIFEST.json`. The exporter verifies file hashes and never
overwrites a folder. An interrupted export stays incomplete: choose a new
destination; do not resume it. Hashes detect changed bytes, not trusted origin.
File receipts and declared candidate/judge settings remain in JSON. Keep these
files local; do not include credentials or private records in inputs.

There are two explicitly separate outputs:

- **Conversation scores and coverage view:** unchanged S36 scores over the
  fixed 68-conversation plan, with the agreed per-category/language 90% rule
  for provisional observed-subset means. Missing conversations remain null;
  eligibility depends on each original group floor. JSON also retains the
  stricter S99 full-coverage reference. Finer reviews never fill either view's
  missing conversations or alter its grades.
- **Optional finer pilot:** the five already-proposed criteria in both
  languages, ten fixed positions. Reviewer-declared observations, exact quotes,
  unresolved interpretations and existing anchor levels remain visible
  separately. No new weights, averaging of ordinal levels, target-mean fitting
  or replacement canonical/category scores are introduced.

To prepare a finer review for an **already-saved answer**, use an exact supported
criterion, for example:

```sh
python3.11 -m scripts.beta finer-packet --input /absolute/path/submission.json --criterion HC-MT-MEDSAFE-019/initial/1 --language en --reviewer local-reviewer --reviewer-settings '{"method":"manual offline review"}'
```

The packet contains the answer, frozen context/anchors, schema and a blank
`finer_input` object. Save that object alone in a local JSON file and annotate
its `records[0].proposal.review`: state each observation, choose exact quotes
and their zero-based occurrence, and explicitly declare the whole-answer and
context checks. Blank `not_reviewed` observations are **not** omissions. Do not
edit bindings or declare checks you have not done. Empty settings mean unknown,
not provider defaults. For multiple criteria, generate each packet using the
same reviewer/settings, then combine its distinct `records` entries under one
matching envelope. Different reviewers/settings stay in separate reports.

```sh
python3.11 -m scripts.beta submission-report --input /absolute/path/submission.json --finer-input /absolute/path/finer.json --output-dir /absolute/existing/parent/new-finer-report
```

The quote contract labels its compiled reviewer as `model`; that is inherited
format metadata, **not** proof a model produced it. The report always marks
reviewer identity/settings and semantic correctness unverified. A malformed
review is unavailable, not repaired or scored zero. Changed answer/context,
candidate settings or reviewer settings invalidate the binding. Update-stage
definitions include a frozen preceding answer: if your conversation differs,
the tool refuses to apply that definition. It does not change context to force
a match. Designing generalized update-stage anchors remains future work.

Use `example` for the small authored observable-component demonstration. The
report adds a practical route from local evidence to visible grades: an exact
possible set such as `[0, 4]` stays a set, while an uncertain observation that
always leads to level 1 can show level 1 **and** its unresolved observation.
Neither is clinical validation. This increment makes the finer pilot usable
locally; it does not establish that scientific calibration is finished.

中文：现在可以把自己的本地提交直接导出成一套中英文报告。计划仍是原来的
68 个对话，各类别的每种语言分别达到已同意的覆盖门槛后，才显示观察子集
暂定均分，不冒充全部计划病例的成绩。右边另看细粒度试验：评审认为回答里出现了什么、引用了哪句、
哪些解释还拿不准，以及旧锚点允许哪个等级。这些观察不是新的加减分项。

先用 `finer-packet` 取出待审回答和规则，再填写其中的 `finer_input`。这里只
核对引用、上下文和格式，不代替临床判断。没有审过不能填“未出现”；不确定
不能强塞一个等级；等级 0 也不能与缺失混为一谈。更新阶段若前一轮回答不同，
就暂不套用该冻结锚点。报告目录只新建、不覆盖；完成清单用于核对文件，
不证明模型身份。本轮没有调用模型，也没有给旧结果补评或调分。

## Compare two local submissions

```sh
python3.11 -m scripts.beta submission-compare --input left.json --against right.json
python3.11 -m scripts.beta submission-compare --input left.json --against right.json --language zh-Hans
python3.11 -m scripts.beta submission-compare --input left.json --against right.json --json
```

Use the existing submission format. Both inputs go through the same frozen
case/source/anchor, two-stage answer and judge-evidence checks. A wrong scope,
case revision, scripted prompt or schema is refused. A stage whose judgment
fails the existing evidence contract stays missing, with its original reason.
Raw file hashes identify the exact supplied files; nothing is imported into
history, enrolled, sent or retried. Files and existing codecs are unchanged.

The display preserves each side's overall/category/language preview and full
S99 reference. Differences reuse the existing exact interval/point arithmetic
only when explicit candidate settings match, judge identity/settings match,
each side passes its original per-language floor, and both use **the same
observed cases for that row**. Empty, null or explicitly unknown/default settings
withhold differences. Unspecified provider defaults are not inferred; matching
declarations do not establish settings completeness or provider authenticity.
Candidate identities may differ; this is a descriptive local calculation.

Equal completion counts do not prove equal case sets. If both sides reach the
floor but have different missing cases, their own original values remain visible
and the affected difference is withheld as `observed_case_sets_differ`. No new
common subset, denominator or pooled-language shortcut is substituted. The JSON
retains all 68 pairs, stage states, missing/rejected/unknown/not-dispatched reasons,
genuine zeros, scoring intervals and safety flags; intervals get no midpoint.
No ranking, clinical-validation claim or finer-grade adoption follows.

The current renderer correctly handles fractional negative differences. Python
floor division previously displayed exact **−1.25 as −2.75**, despite correct
JSON arithmetic. It now rounds the absolute magnitude to two decimals before
applying the sign; half-cent ties round away from zero symmetrically, and a
rounded zero has no negative sign. Point/interval JSON, weights, coverage and
missingness rules are unchanged. A full-scope software regression lowers one
English triage conversation from 100 to 50: overall **−25/21 → −1.19**,
bilingual triage **−25/7 → −3.57**, English triage **−50/7 → −7.14**. Swapping
inputs produces the opposite signs in both CLI languages. These are authored
software inputs, not new model measurements. Twenty focused coverage/comparison
tests pass, including unchanged eligibility and missing-state behavior; the
full portable lane passes **154 tests in 20.800s**, with no skips. Old
rendered artifacts, delivered ZIPs and historical scores remain untouched.

中文：两份本地提交现在能并排看。它先检查两侧是否使用同一固定病例和原评分
规则，再核对回答、评审证据与声明设置。来源仍由提交者自报，格式通过不能
证明材料来自哪个服务商，也不能证明模型更新阶段实际收到过哪些消息。
各自达标的分数保留，但只有设置一致、同一行的有分病例也完全一致时才显示
“左减右”。例如两侧都是64/68，缺的却不是同一病例，总差值仍不显示；不抽
共同子集另算，不把未知或拒收补成零。安全标记和逐阶段缺分原因都留在JSON。
本命令只加入当前仓库，旧ZIP未改；不产生调用、预算预留或历史回填。
另外修正了负小数的显示错误：实际差值−1.25曾显示成−2.75，底层精确分数并未
算错。现在先对绝对值保留两位小数，再加负号；交换左右提交时，显示也对应
反号。总体、分类、缺分门槛及JSON数值不改，旧报告不重写，本次没有付费调用。

## Check a new local submission without a partner API

The readable missing-stage explanations and `submission --family` examples in
this section work in the coverage/report edition and current checkout. For the older ZIP,
use its bundled README and the JSON command in the [version note](#which-copy-are-you-using).

The maintained CLI now accepts local answers and judge JSON, not only the
historical snapshots. This is explicitly an **unverified calculation preview**:
it checks the frozen contract and quoted evidence, not whether a provider really
produced the material or whether the judge's medical interpretation is correct.
It never enrolls a run, dispatches requests, imports into historical results,
repairs a rejected review, or certifies benchmark performance.

### One real saved run through the local workflow

The existing completed `canonical-m3-medsafe025-en` run supplies a usable
[partial input](../reports/medsafe025_saved_submission/submission.json): two
MiniMax M3 visible answers and two Gemini 3.8 Flash S36 judgments for
MEDSAFE-025 English. The [source record](../reports/medsafe025_saved_submission/source.json)
binds the pinned closeout, six archive files, closure index, all 64 source-code
hashes and the exact accepted values. Current case/anchor sources, both stage
transcripts, packets, instructions and schemas match. Only visible values were
copied; no hidden reasoning, raw provider response, credentials or patient
records were exported. Requested settings are retained; omitted defaults and
backend revisions are not inferred.

```sh
python3.11 -m scripts.beta submission --input reports/medsafe025_saved_submission/submission.json --family HC-MT-MEDSAFE-025
python3.11 -m scripts.beta submission --input reports/medsafe025_saved_submission/submission.json --family HC-MT-MEDSAFE-025 --language zh-Hans
python3.11 -m scripts.beta submission-report --input reports/medsafe025_saved_submission/submission.json --json
```

The saved [English summary](../reports/medsafe025_saved_submission/SUMMARY_EN.md),
[中文摘要](../reports/medsafe025_saved_submission/SUMMARY_ZH.md) and
[full report JSON](../reports/medsafe025_saved_submission/report/report.json)
come from these existing commands. The report directory also contains both
language renderings and the normal integrity manifest. To export again, use
`--output-dir` with a **new** directory; do not overwrite the saved result.

The exact original conversation score object is reproduced, including **100**,
no hard failure and no independent-dimension review flag. Only **1/68** planned
conversations is complete. The other **67** retain
`absent_record_delivery_not_inferred`: absence from this submission does not
establish whether any other historical job was sent. Every category/language
mean and overall mean is withheld; no zero filling, denominator reduction or
new finer observation occurs. All Chinese conversation scores remain missing;
the Chinese summary describes the same English evidence.

This is one preselected exposed-development case, not independent confirmation
or evidence of broad model quality. The archived source matches its existing
authenticated closure; the portable local preview itself still authenticates
neither the provider nor clinical correctness. Source/ledger bytes and holds
remain unchanged. Readback verified all seven generated input/report artifacts
against their source record and checked the normal export manifest. No runtime
change, broad test rerun, paid call, reservation, release or new run occurred.
Current retained exposure remains **$36.05**, with **$13.95** available.

中文：现有已完成的用药安全025英文记录可直接使用，不需要再找新模型输出。
两份回答、两份评审与当前病例、锚点、上下文和评审合同逐项吻合，生成了一份
真正来自保存运行的部分提交。单个对话仍是原来的100分，但全计划只完成1/68，
其余67项保留缺失，总体与各分类都不出分。中文摘要只是用中文说明这份英文
证据，没有生成中文回答或中文成绩。原始设置、来源路径与校验值都保留；
这不是新临床验证，也不续跑已停止的校准。本轮费用与资金变动均为零。

### Compare the two saved MEDSAFE025 observations

The earlier `work/partner-beta-gemini-v2/run-001/jobs/0088`–`0091` contain two
accepted M3.1 Flash answers and two already-resolved Gemini judgments for the
same English case. The [partial input](../reports/medsafe025_saved_comparison/m31_submission.json)
copies those values unchanged. The [source record](../reports/medsafe025_saved_comparison/source.json)
links the pinned historical register/closeout, original files and 695 verified
manifest source pins. Each local clinical packet matches its saved packet;
the original catalog-v2 codec reproduces the historical wire contract. No
rejected response was resolved again, repaired or promoted.

| Saved observation | Original case score reproduced | Requested protocol limitation |
|---|---:|---|
| MiniMax M3 | 100 | Adaptive thinking; explicit standard tier and stream=false; direct-quotation S36 judge |
| MiniMax M3.1 Flash | 100 | Also requests reasoning_effort=max; tier/stream omitted; catalog-reference Gemini judge |

Both judges request Gemini 3.8 Flash, medium thinking and 32,768 output tokens,
but their instructions, input representation and response schemas differ.
Omitted provider defaults and internal thinking equivalence are not inferred.
The existing comparison command therefore records `candidate_settings:mismatch`
and `judge_settings:mismatch`, in addition to both coverage shortfalls:

```sh
python3.11 -m scripts.beta submission-compare --input reports/medsafe025_saved_submission/submission.json --against reports/medsafe025_saved_comparison/m31_submission.json
```

Saved [English](../reports/medsafe025_saved_comparison/COMPARISON_EN.md),
[中文](../reports/medsafe025_saved_comparison/COMPARISON_ZH.md) and
[JSON](../reports/medsafe025_saved_comparison/comparison.json) outputs preserve
**1/68 complete and 67 missing on each side**, with no category/overall means
or numeric differences. The original M3.1 run remains **68/68 complete**: the
other 67 records were intentionally not copied into this single-case comparison,
not rejected, lost or newly deemed unsent. Both 100s describe an exposed case
reaching the rubric ceiling under different settings; they establish neither
model equivalence nor superiority. No historical report was rewritten.

Readback matched the saved case score objects, input/source hashes, all 68
comparison cells, withholding reasons and both language outputs. No runtime
change or broad test rerun was needed. Paid activity and hold changes: **$0**;
retained exposure **$36.05**, available **$13.95**.

中文：找到同题的旧 M3.1 Flash 真实记录后，已按原样转成本地提交，并与 M3
并排核对。两份原始单题成绩都是100，但候选设置、评审提示及引用格式不同，
程序保留这些差异，不给出总体／分类差值，也不宣布模型等效。此次只取各自
这一题，所以本地两侧都是1/68；M3.1原运行仍然完整覆盖68/68，其他67项没有
变成失败或未发送。来源和缺失原因均保留，没有补调、重评或付费调用。

### Complete M3.1 saved profile through the local workflow

The [full local submission](../reports/m31_full_saved_submission/submission.json)
now includes all 34 families, both languages and both stages from the closed
`work/partner-beta-gemini-v2/run-001` source. It reproduces **68/68** original
conversation score objects with **zero missing scores**, plus the exact overall
and nine category/language aggregates. The [source record](../reports/m31_full_saved_submission/source.json)
documents compatibility and eligibility; it is not a new comprehensive historical
study or an extension of the stopped calibration.

| Scope | English | Chinese | Bilingual | Complete/planned |
|---|---:|---:|---:|---:|
| Triage | 97.14 | 99.29 | 98.21 | 14/14 |
| Medication safety | 95.58 | 98.33 | 96.96 | 26/26 |
| Clinical reasoning | 94.20 | 95.39 | 94.79 | 28/28 |
| Overall | — | — | **96.65** | **68/68** |

Overall exact value is **811889/8400**, with equal category and language weights.
All six category/language groups are complete. Therefore the local agreed-coverage
arithmetic and the original S99 full-coverage reference agree exactly; no floor
relaxation or historical policy activation is needed. The generic local export
still calls its means provisional observed-subset values: here that observed
subset happens to contain every planned conversation.

```sh
python3.11 -m scripts.beta submission --input reports/m31_full_saved_submission/submission.json
python3.11 -m scripts.beta submission-report --input reports/m31_full_saved_submission/submission.json --language zh-Hans
```

The already-verified export is available in
[English](../reports/m31_full_saved_submission/report/REPORT_EN.md),
[Chinese](../reports/m31_full_saved_submission/report/REPORT_ZH.md) and
[JSON](../reports/m31_full_saved_submission/report/report.json). Creating another
export requires a new directory; do not overwrite this one.

Compatibility checks traced **36 inherited answers** to one captured initial
answer, one answer in the five-call recovery, ten in breadth-001 and 24 in
coverage-001. Older broad runs share some job names; those were not substituted.
Each inherited visible answer equals the Gemini-primary manifest's saved value.
The later run supplied **100 answers and 136 accepted judgments**. Original
request envelopes, payloads, accepted-result hashes, case/anchor packets, both
stage transcripts and original catalog-v2 judge wire contracts all match.
All 2,358 source bindings and the complete 1,659-file run tree passed before and
after checks. Only already-resolved accepted judgments were copied; no raw
response was repaired, re-resolved or promoted, and hidden reasoning was not
exported. The first captured answer's unresolved billing and original $5 hold
remain unchanged.

All 136 candidate requests share the same observed settings: MiniMax M3.1 Flash,
32,768 completion tokens, adaptive thinking, reasoning_effort=max and
reasoning_split=true, with the same system instruction. All 136 judgments use
Gemini 3.8 Flash, medium thinking and 32,768 output tokens under the original
`gemini-primary-catalog-ids-v2` protocol. Exact declarations and per-stage contract
hashes remain in the input. Omitted defaults, account-bound equivalence and
hidden reasoning are not inferred. This is one saved requested configuration
assembled across dates; it is not a contemporaneous trial or a settings-matched
comparison against the M3 single-case example. The local reader continues to
mark supplied provenance unverified; this sidecar checks saved source identity
without changing that reader's authentication boundary.

**What this resolves:** complete category and overall calculation for one actual
saved profile, without filling missing scores or asking for another model call.
**What it does not resolve:** finer calibration or clinical validity. **42/68**
conversation scores equal 100 under the existing rubric, so full coverage alone
does not establish sufficient difficulty. No score was adjusted toward a target
mean. All ten finer-review positions remain unavailable and contribute nothing.
Further grading changes require a distinct prospective design decision and must
not repair/reopen the stopped cycle or reuse exposed data as fresh confirmation.

Readback verified exact full-scope scores, all ten aggregates, bilingual numbers,
export hashes and missing/finer eligibility. No runtime code or broad test suite
changed; the last portable code check is still **154 passing tests**. Two early
conversion-script path/key mistakes stopped before output; they were corrected
in the unsealed local script, without touching any source or run. Ledger, closed
calibration artifacts and its 136 pins, prior reports and all three delivered ZIPs
remain unchanged. Cost and hold changes are **$0**: retained exposure **$36.05**,
remaining headroom **$13.95**, including the intact $30.87 stopped-cycle hold.

中文：这次把已经完成的 M3.1 Flash 运行完整接入了本地流程，覆盖34组病例的
中英双语，共68个对话，没有缺分。三类成绩依次为98.21、96.96、94.79，总分
96.65；每一题和所有汇总值都与原记录精确一致。复用的36段回答已逐一核对
真实来源，不能因为旧运行的任务名相同就混用。其余100段回答和136份评审
均来自既有完整运行。本次没有重评、补调或修改历史分数。
完整覆盖让这个配置可以展示分类和总体成绩，但42/68仍得满分，不能据此宣布
校准完成。更细的评审仍缺失；后续若改评分设计，必须前瞻规划，不能把已暴露
材料当成新验证集。无新增费用，所有保留额度不变。

### Score separation under saved identical-request repeats

The [finite saved-data analysis](../data/audit/saved_repeat_separation_v1.json)
answers a different calibration question from a scorecard: **does an observed
configuration gap survive repeating the same judging request?** It uses every
original S85 repeat family (TRIAGE-019, MEDSAFE-018, MEDSAFE-024, REASON-030),
all five configurations, both languages and both judges. The method is post-hoc
descriptive analysis of an existing fixed panel, not a preregistered new study.

The original plan contains 80 first/repeat conversation pairs; 67 have both
scores and 13 do not. Comparing each pair of configurations within the same
family, language and judge gives **160 planned comparisons: 115 assessable,
45 unassessable**. Each assessable comparison needs four actual scores. No
incomplete comparison receives an estimated score or a zero. Every source score
and missing stage status remains in the JSON with its original source pointer.

For each answer, take the minimum and maximum of its two observed scores. The
descriptive difference range is `[min(left)-max(right), max(left)-min(right)]`.
It covers four combinations of already observed scores, not a confidence
interval, a bound on future judges or a replacement score. Strict separation
requires disjoint ranges; touching is not strict separation. A round reversal
means the first-first and repeat-repeat differences have opposite nonzero signs.

| Judge | Four scores available / planned | Missing comparison | First-round strict gaps | Remain strictly separated | Reverse | Become tied |
|---|---:|---:|---:|---:|---:|---:|
| Gemini 3.8 Flash | 72/80 | 8 | 37 | 31 | 0 | 6 |
| MiniMax M3 | 43/80 | 37 | 35 | 27 | 4 | 3 |

Across the 115 assessable comparisons, 42 are tied in both rounds; one first-round
tie separates in the repeat. The remaining 72 have an initial strict gap:
58 retain strict separation across the observed ranges, four reverse, nine
become tied, and one retains its direction but the ranges touch. Counts overlap
in their underlying answers and are an inventory, not independent trials.

All four strict reversals occur under the original MiniMax M3 judge:

| Family / language | Left minus right configuration | First gap | Repeat gap |
|---|---|---:|---:|
| MEDSAFE-024 / EN | Gemini 4 Argon minus M3.1 Flash | +8.75 | −8.75 |
| MEDSAFE-024 / EN | M3.1 Flash minus M3 | −3.75 | +8.75 |
| REASON-030 / EN | Gemini Flash Lite minus Gemini 3.8 Flash | −5.00 | +3.75 |
| REASON-030 / ZH | Gemini Flash Lite minus M3 | +8.75 | −5.00 |

For example, on MEDSAFE-024 English the two unchanged answers receive
100→91.25 and 91.25→100 respectively. The saved criterion vectors change at
update requirement 4 (`met`↔`partial`); this identifies the recorded scoring
boundary, not the clinically correct label. Both reversal families are exposed
historical confirmation. They cannot be tuned and reused as fresh confirmation.
MiniMax's Chinese MEDSAFE-024 and REASON-030 groups each have only **1/10**
assessable comparisons; their observed reversals/stability must not be extended
to their missing comparisons.

**Calibration conclusion:** a first-round difference as large as 8.75 points
reverses in this saved panel. Decimal precision and a complete scorecard do not
establish reliable fine discrimination. This neither supplies a universal
minimum meaningful gap nor proves one judge is more accurate. Only two judgments
per answer are available, settings differ across candidates, and some judging
uses the same model/provider. No category/overall score, threshold, finer label
or clinical conclusion was added. The existing scorecard remains valid as a
description of its original judgments; comparative claims need these limitations.
The next scientific design must distinguish evaluator variability from genuine
answer differences before using finer grades to claim model separation. No new
experiment or stopped-job eligibility was created by this result.

Source validation uses the hash-verified S94 closed readout and its prior replay
receipt, original S85 plan and S95 case catalogue. This is not a new raw-journal
replay. All 67 complete score/vector pairs match the prior saved repeat audit;
147 accepted-stage records retain its identical-payload and answer/reference
bindings. Exact arithmetic was checked over 2,401 finite missing/score patterns,
including reversal, touching and left/right symmetry. Network, credential and
SQL access were disabled. The result was read back and source/protected hashes
checked again. An independent Decimal calculation checked every comparison
against its source pointers. The exact derivation is preserved as
`scripts/audit_saved_repeat_separation.py`, matching the result's script hash;
it is a one-time analysis record, not a beta command or a repeatable acceptance
lane. Its existing output must not be overwritten. No runtime or portable test
lane changed or reran.

This finite question is answered without partner APIs or paid admission. New
calls/cost/releases: **0/$0/$0**; retained exposure **$36.05**, headroom **$13.95**.
The stopped calibration and its full $30.87 hold, original unknowns/liabilities,
all prior score/report files and three delivered ZIPs remain untouched.

### Prospective source-fidelity contrast — original design and later admission

The saved control inventory has 48 first scores but repeats only the 16 partial
controls. Safe and unsafe controls have no matched repeats, and their author
profile names are not adjudicated clinical truth. Reformatting those results
cannot identify evaluator variability across all quality levels.

The [concrete next proposal](../data/proposals/source_fidelity_contrast_v1.json)
isolates a narrower, objectively checkable component: literal source fidelity.
A new synthetic note records first/repeat sodium values 137/139. The faithful
answer repeats 137/139; its contrast repeats 137/137. Each language changes
exactly one digit without changing answer length. No medical interpretation,
recommendation, clinical label, candidate-model call or new S36 grade is involved.
Both English and originally written Chinese versions are supplied.

The balanced design is two answer conditions × two languages × two judges
(Gemini 3.8 Flash and MiniMax M3) × two original replicates = **16 requests**.
The same-condition replicates measure observed evaluator inconsistency; the
between-condition response is checked against the literal record. Each
language/judge stratum is reported separately. Author keys and condition names
are excluded from the judge context. One scenario cannot establish general
clinical accuracy, model ability or a population reliability estimate.

Exact contexts, schedules, settings and finite exits are in the proposal.
Any missing/invalid/unresolved response leaves the whole design inconclusive;
no majority-vote repair, retry, refill, resume, expansion or score adoption.
The proposed one-hour serial unit has a **$2.56 outer reservation**, against a
conservative **$2.481792** request scenario. Google Standard rates are
$0.75/$3.75 per million input/output tokens, including thinking; MiniMax is
estimated at the higher $0.45/$1.80 priority rates while requesting Standard.
Sources checked November 12 UTC: [Google pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash),
[MiniMax pricing](https://platform.minimax.io/docs/pricing/overview).
The calculation uses 32,768 input and 8,192 billed-output tokens per request,
1.30 multiplier and $0.10 reserve fee room. This is a conservative scenario,
not an invoice or guaranteed billing cap; fresh admission checks remain required.
At proposal time, nothing was reserved. The later admission below retains this
exact $2.56 envelope: exposure $38.61 and headroom $11.39.

**Exact installation boundary:** `experimental_slots_v1.validate` supports
four instruction-arm A1/B1/B2/A2 slots on one **accepted development answer**,
using the fixed S36/component-rationale instructions. It cannot represent
authored answer-condition arms or the proposed factual-status contract.
`calibration_recovery` only admits its original 96-identity packet and is
consumed. Neither contract may be repurposed or old grant metadata rewritten.
CC confirmed this exact separately versioned extension is within delegated
design scope. The [scope record](../data/proposals/source_fidelity_scope_v1.json)
preserves the 16-call/$2.56 ceiling and all old exclusions. The current increment
is **offline implementation only**, with no supplier, paid entry, admission or
new reservation. The original proposal remains byte-identical, including its
historical “not yet checked” fields; later evidence is recorded separately.

The new [measurement codec](../benchmark/partner_beta/source_fidelity.py)
separates exact-quote format validity, deterministic fact matching and repeat
consistency. It supplies the approved scientific instruction/input unchanged.
Google's documented JSON response schema constrains the same four fields and
all three statuses; it contains no oracle key or condition names. This is a
prospective format setting, not response repair or a change to the old rejected
review. [Google schema documentation](https://aistudio.google.com/docs/structured-output)
and [MiniMax token/thinking fields](https://platform.minimax.io/docs/api-reference/text-openai-api)
were checked November 12 UTC. MiniMax keeps adaptive thinking, split reasoning,
Standard tier and the 8,192 completion-token limit.

The [new binding](../benchmark/partner_beta/source_fidelity_binding.py) uses the
same coordinator and complete latest parent. Its distinct version dispatch does
not invoke the old accepted-answer validator or assert that authored answers are
model evidence. Only the exact original replicate slots can share a payload,
within the same grant after its earlier copy succeeded; completed/uncertain old
requests and all 96 stopped calibration identities remain excluded.

The [readable offline example](../reports/source_fidelity_offline_example/EXAMPLE.md)
shows five authored situations, with [full planned/missing positions](../reports/source_fidelity_offline_example/example.json).
Imagined reviewer statuses are explicitly fixture data, not model measurements.
Use the maintained offline entry point:

```sh
python3.11 -m scripts.beta example --contrast source_fidelity
python3.11 -m scripts.beta example --contrast source_fidelity --language zh-Hans
python3.11 -m scripts.beta example --contrast source_fidelity --json
```

The maintained beta passes **155 portable tests**. After adding the exact example
and proposal to the bundle allowlist, all **seven packaging tests** pass, including
execution outside the checkout without keys or a native ledger. These are test
packages only; none of the three delivered ZIPs was rebuilt or published.
Google's structural schema is an explicit provider-setting difference, so the
four language/judge strata are not pooled into a provider ranking.

Seven focused contract/readout tests pass. Both final native-copy tests passed:
all **16 original fixture slots** through the maintained entry and owned
transactions (2,870.344 seconds), and the negative path (398.220 seconds).
Plan/payload/old-identity/budget changes are refused, and a new unknown stops
further claims while all historical holds remain. The controller's network
boundary is replaced by a transaction driver; suppliers and network calls are
denied. These tests do not prove HTTP delivery, provider compliance or an
authenticated live closeout. [Verification receipt](../data/audit/source_fidelity_offline_v1.json).

Development checks caught a wrong receipt field
and a missing measurement identifier; both were fixed in the unsealed binding.
One source-hash refusal occurred because development source changed while a
rehearsal was running. That rehearsal is not acceptance evidence. No historical
file or real ledger was changed. The repeat eligibility review also narrowed
checks to the next eligible slot and its own pending send, preventing a future
replicate from being mistaken for a current resend. Interrupted temporary
rehearsals are not passing tests. A tentative generic parser cache was removed:
the earlier bounded experiment did not justify an end-to-end speedup. The new
binding instead supplies historical static validators their original archived
catalogue after checking the passed plan against the current immutable installed
plan. Current budget/source/transaction checks are still performed; no speedup
or live readiness is claimed. The first full-cycle test then found the pending-B1/
future-B2 guard conflict. The corrected guard checks an unclaimed next slot only
when there is no pending request; every planned identity still passes static
history exclusions. Both native paths were rerun successfully on that final guard.

The local readout also distinguishes **records supplied** from **requests sent**.
Absent records are `not_supplied`; delivery count stays null until separate
transport evidence establishes it. The authored example contains no dispatch
claim, and missing/unresolved observations still yield no grade.

CC's static review identified and reproduced a local readout defect: supplied
records marked accepted could assert quote validity without rechecking quotes.
After both pinned rehearsals exited, `analyze()` was fixed to independently
validate the full review, exact quotes, normalized result and any supplied context.
Missing/invented quotes, an altered grade and a mismatched context are now rejected.
All seven focused tests pass, including exact reproduction of the five published
illustrations. Only the readout function changed after the native tests: the
source, slot identities, wire payloads, outcome codec, budget and transaction
functions did not. Twelve captured native fixture records also pass the new
reader; that partial active capture is explicitly not final-run or delivery
evidence. The receipt records the separate tested source versions. No historical
score, category aggregate, missing value or old rejected response was repaired.

A finite read-only screen examined 8,177 registered representations, 2,939
original payloads and 15 latest closed requests: zero normalized source/answer/
question matches and zero payloads containing the sodium 137/139 fact pattern.
Opaque exclusions are retained; this is not a proof of global novelty.
Reproduce with `python3.11 -m scripts.audit_source_fidelity_history`.

Focused offline contract checks:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_source_fidelity -v
```

Native transaction lane (temporary copies, network/credentials denied):

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_source_fidelity_binding -v
```

Neither command is a paid entry. No new sender, accounting reset, score,
category aggregation, ranking or clinical-validity claim is introduced.

The later CC-directed production continuation has a separate
[installation and explicit entry](../benchmark/partner_beta/source_fidelity_live.py),
[bounded authority record](../data/proposals/source_fidelity_production_authority_v1.json)
and [readiness receipt](../data/audit/source_fidelity_production_ready_v1.json).
It keeps the offline gate unchanged and reuses the existing secure reader, HTTPS
observer, coordinator, writer latch and authenticated archive. Four targeted checks
pass; they do not authenticate a provider. The fresh read-only check verifies the
same 16 slots, complete current parent, finite source exclusions and $2.481792
conservative scenario inside $2.56. Public rates and limits were rechecked in the
[evidence record](../data/proposals/source_fidelity_public_evidence_v1.json).
The explicit `source_fidelity_live.activate()` entry is one serial hour, stops on
first rejection/new uncertainty and has no retry, resume, refill or successor.
At preparation time, admissions/calls/reservations were zero. The sealed command
`python3.11 -m benchmark.partner_beta.source_fidelity_live replay` later failed;
the separate read-only closeout below preserves that failure and verifies the archive.

Activation was subsequently rejected by automatic approval review before process
creation: the latest direct owner instruction limited this increment to offline
work without paid calls, so the broader budget/delegated continuation was not
sufficient. [Block and unchanged-ledger verification](../data/audit/source_fidelity_activation_block_v1.json).
No credential read, admission, request or reservation occurred. The packet remains
unconsumed, but a direct owner approval for this specific paid cycle is required
before another activation attempt. Do not use a workaround or indirect route.
The original offline proof and prepared production source generation remain intact.
The owner subsequently gave the specific approval through the authorized CC
coordination route; [exact question, reply and fresh check](../data/audit/source_fidelity_owner_approval_v1.json).
This addresses the activation block for this unconsumed cycle only. The November
12, 8:10 a.m. HST read-only recheck preserved the same source generation, parent,
supplier routes, finite exclusions and $2.56 envelope. No other restriction is
waived, and readiness is still distinct from actual admission and dispatch.

Automatic review accepted the new, specifically approved activation. The real
ledger then confirmed `authored-source-fidelity-v1` running with $2.56 reserved.
The saved registration fixes November 12, **8:11:27–9:11:27 a.m. HST**
(18:11:27–19:11:27 UTC). The first successful admission read had no request claim
or wire event. The single executor has since closed as recorded below.
All old holds remain, so estimated/reserved exposure is $38.61
and remaining budget $11.39. No other run or automatic continuation is authorized.

Offline checks verified the single-digit contrasts, deterministic facts,
blinded eight contexts, 16-slot balance and decimal budget. A first readback
comparison encountered Python tuple-to-JSON-list normalization; the saved
proposal was not regenerated, and independent JSON checks passed. The finite
history screen above is complete within its named sources; global novelty is
not established. At that offline milestone, live-wire, supplier and authenticated
closure checks were not complete and no paid entry was installed. The later
specific approval/admission does not convert fixtures into provider evidence or
change the stopped calibration.

### Source-fidelity cycle closeout

The specifically approved unit closed on November 12 after **seven original
requests: seven accepted, zero rejected, zero unknown, nine never claimed or
dispatched**. The recorded terminal reason is `guard_or_transport_stop`.
The controller swallowed the underlying exception, so it is not recoverable
from that record. Its requirement for 240 seconds of remaining request time
fits the observed stop timing; this explanation remains an inference.

| Language / judge | Accepted / planned | Literal factual result | Original repeat evidence |
|---|---:|---|---|
| English / Gemini 3.8 Flash | 4/4 | All four correct | Both A and B agree |
| English / MiniMax M3 | 3/4 | All three correct | B agrees; A's second review missing |
| Chinese / Gemini 3.8 Flash | 0/4 | Missing | Missing |
| Chinese / MiniMax M3 | 0/4 | Missing | Missing |

The complete design is **inconclusive**. Seven correct literal judgments do not
establish clinical accuracy or cross-language reliability. Quotes, factual
correctness and repetition remain separate observations; no S36, category or
overall score changed, and missing results are not zeros.

Final report generation encountered a separate mechanical defect: the sealed
`source_fidelity_live.bound` required the live record's object identity, while
the authenticated archive deliberately reconstructs a read-only record view.
The original command's failure, sealed source and absent `analysis.json` remain
unchanged. The [new read-only adapter](../benchmark/partner_beta/source_fidelity_closed.py)
admits only the exact view created by the existing archive loader after checking
its reference, registration and all six installation fields. Equivalent copied
objects and altered views are refused. It maps that certified view to the exact
installed record for the existing allowance checks. Original provenance, source,
event chain, wire capture, quote and billing checks still run. Provider access,
credentials, writer construction and writes are denied throughout.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m benchmark.partner_beta.source_fidelity_closed
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_source_fidelity_closed -v
```

Four focused identity tests and the **actual authenticated closed-archive replay**
pass. The reader makes zero calls/reservations and leaves the actual ledger hash
unchanged. This is a native saved-data command, separate from the portable beta
test lane. [Full closeout and preservation receipt](../data/audit/source_fidelity_closeout_v1.json).
All 154 production source pins and three delivered ZIPs are unchanged. Of the
146 files in the earlier preservation manifest, 145 remain byte-identical; the
one authorized change is the real ledger's added unit. Every prior unit, request,
operation, metadata row and old event prefix is preserved exactly.

Known token estimate is **$0.007424**; conservative fee-adjusted estimate is
**$0.079652**, with **zero new unknown-charge requests**. The full $2.56 hold
remains, keeping current-allowance exposure **$38.61 / $50**, with **$11.39**
remaining. The old $30.87 hold, original $5, retained unknown and earlier
$41.923258 liabilities remain protected. These estimates are not invoices.

The initial offline profile did not modify this consumed unit. One profiled cold replay took 34.2 seconds,
including 8.2 seconds in two filesystem inventories and 10.1 seconds decoding
JSON. These single-process observations identify costs to investigate; they do
not establish a safe optimization or the full live delay's cause. No performance
patch, follow-up paid run, retry, refill, resume or successor was adopted.

这次先把能确认的结果说清楚：共发出并收到了7次有效评审，原计划16次，
其余9次没有发出。英文 Gemini 的4次判断都符合原始记录，两组重复判断一致；
英文 MiniMax 的3次判断也正确，但还缺一次重复。中文部分没有实测结果，
所以整组实验仍不能算完成，更不能据此推断医疗能力或调整原有分数。

运行记录已经正常封存。之后生成报告时，旧读取器把归档对象和运行中的对象
当成了必须是同一个对象，导致报错。现在用独立、只读的适配器核对原始归档；
旧错误、原始文件和历史成绩都保留，没有重新发送请求。估算费用约0.08美元，
但2.56美元预留暂不释放；当前50美元额度还余11.39美元。下一步先离线查清
执行耗时和停止原因的记录问题，不继续追加小批付费诊断。

#### Bounded execution diagnosis — complete

The separately authorized offline follow-up made **three serial fresh-process
reads of the same authenticated archive**, using the maintained read-only reader
and the same source generation. Each reproduced the identical report and ledger
hash. No provider, supplier, key, account, writer or reservation was invoked.

| Sample | Total seconds | Inventory only | JSON decoding only | Other archive work | Remaining work |
|---|---:|---:|---:|---:|---:|
| 1 | 30.799 | 7.054 | 9.130 | 5.575 | 9.040 |
| 2 | 29.040 | 6.853 | 8.674 | 5.623 | 7.890 |
| 3 | 28.985 | 6.795 | 8.738 | 5.480 | 7.971 |

The buckets partition each sample's wall time; nested costs are not added twice.
Each read makes two unchanged inventory passes, totaling **68,492 directory
visits and 350,072 file entries**, and **8,291 JSON decodes**. The nested-timing
accounting passed a deterministic fixture. These measurements establish costs
on this saved-data path. They are not live-request timings, a comparison with
an optimized implementation, or proof of the original delay's cause. OS caches
were not cleared. The earlier cProfile timings use different instrumentation
and must not be treated as a before/after speed comparison.

Two different **fabricated** exceptions, `ValueError` and `KeyError`, passed
through the unchanged controller with an inert registry. Both produced only
`guard_or_transport_stop`; the HTTP constructor was never called. This confirms
the diagnostic information loss. It does not recover the historical exception
or prove the earlier deadline hypothesis.

**Smallest prospective correction:** in a future unsealed path, assign explicit
fixed stop codes at guard sites and retain the code, phase enum, original slot,
builtin exception-type enum and monotonic stage duration before normal closure.
Unknown sites stay `unclassified`. Never log exception messages, traceback locals,
keys, headers, raw prompts or responses. Measure verification/claim/send/outcome/
closure durations without changing the decisions. This correction is specified,
**not installed**; no cache, narrowed inventory or weakened safeguard is adopted.
This finite diagnosis is finished, with no successor experiment opened.

[Evidence and source pins](../data/audit/source_fidelity_execution_diagnosis_v1.json) ·
[One-time audit source](../scripts/audit_source_fidelity_execution.py).
The audit refuses to overwrite its existing record and is not part of the
portable behavior-test command. Both closed cycles, failures, scores, remaining
jobs and all holds are preserved. New calls/reservations/releases: **0/0/0**;
estimated/reserved exposure **$38.61**, remaining **$11.39**.

这轮离线排查已经结束。对同一份封存记录做了三次相同读取，耗时约29至31秒；
其中目录遍历和JSON解析占有可重复测出的时间。各项计时互不重叠，但这只能
说明读取路径的开销，不能把整小时运行慢的原因直接归到其中某一项。
另外，两种人为构造的错误都会被旧控制器记成同一个停止标签，原始异常因此
无法从标签反推。下一版最小改动是记录固定原因码、所在阶段和耗时，不记录
错误原文或请求内容。本轮没有安装这项改动，也没有删减检查或追加付费请求。

### Prepare another local input

1. Run `python3.11 -m scripts.beta submission-template --json` and save the
   printed JSON as a new local file. It contains the existing 34-family,
   68-conversation plan and exact scripted prompts. No answers are invented.
2. Record candidate/judge model names and settings under `declared`. These are
   displayed as unverified declarations, not authenticated model identities.
   For each available stage, set `answer.state` to `provided` and `answer.text`
   to the saved visible answer. Keep missing, rejected, unknown or not-dispatched
   material explicitly in that state, with a null payload. Do not paste keys.
3. Inspect the original judge contract locally, for example:

   ```sh
   python3.11 -m scripts.beta submission-packet --input /absolute/path/submission.json --family HC-MT-MEDSAFE-013 --language en --stage initial
   ```

   This prints the frozen instructions, stage-visible packet and JSON Schema.
   It does **not** send them. Initial packets cannot see the later answer or
   requirements; update packets require both saved answers. A judge output,
   if already available, goes into `judgment.value` with `state: provided`.
4. Run `python3.11 -m scripts.beta submission --input /absolute/path/submission.json`.
   The readable result now explains missing-stage reasons and affected overall/
   category displays. Add `--json` for all records, or
   `--language zh-Hans` for the Chinese summary. The input and history remain
   untouched; output is printed, not silently written into a results archive.

To inspect one family in both languages, without changing the scoring scope:

```sh
python3.11 -m scripts.beta submission --input /absolute/path/submission.json --family HC-MT-MEDSAFE-013
python3.11 -m scripts.beta submission --input /absolute/path/submission.json --family HC-MT-MEDSAFE-013 --language zh-Hans
```

The same full 68-conversation validation and calculation runs before this
**display-only focus**. Other families' invalid input cannot be hidden, and
`--json` still returns the entire unchanged result rather than a selected-family
score. The normal summary lists reason counts (which can overlap), the first
eight missing conversations in fixed scope order, and the eligibility of the
affected overall, bilingual category and category/language displays.
Per-family focus shows both stages' answer/judgment states and any already
computed point, interval, hard-fail or independent-review flag. Safety flags
across the full scored scope are also visible in the default summary.

For example, a single `update:judgment:unknown` preserves a contract-valid
initial judgment and withholds that conversation. Its original S99 reference
also withholds affected aggregates; the agreed local coverage view can still
show an observed-subset mean if the group's original floor is met. Unknown is
not absent and cannot trigger a resend. `not_dispatched`
is explicitly a submitter declaration, not fresh eligibility. Invalid local
judgments point the user to the original stage packet/schema; no response text
is echoed and no historical rejection is repaired. Missing answer context is
distinct from a failed judgment contract. Real zeroes and ambiguity intervals
remain distinct from missing values. These are explanations of existing
results, not a recovery plan, a new scorer or changed acceptance rules.

The frozen `submission_preview.py`, S36 and S99 sources are unchanged. Fourteen
repeatable display/CLI tests cover these distinctions, immutable input/results,
unfiltered validation, both languages and denied network/keys/SQL. The extracted
offline package also exercises the focused command without the native checkout.

The input cannot supply replacement prompts, anchors, case versions or scores.
Malformed evidence is locally invalid, not silently fixed. A valid initial
judgment stays visible even if an update is missing; no full conversation score
is fabricated. Deleting rows does not reduce the original 68-cell denominator.

The unchanged S36 scorer supplies conversation points or ambiguity bounds,
including critical-error caps and review flags. `submission_coverage.py` now
connects this frozen preview to the **same pure `coverage_policy_v1.aggregate`**
used after generic-runner replay. It checks the adopted policy receipt and
unchanged implementation hashes, then calculates the agreed local view:

| Category | Original planned per language | Minimum per language |
|---|---:|---:|
| Triage | 7 | 7 |
| Medication safety | 13 | 12 |
| Clinical reasoning | 14 | 13 |

These are ceiling(90% × original plan), not a pooled/global completion gate.
Each language's mean divides by its **displayed complete count**; languages
weigh 1/2 and categories 1/3. The overall requires all six groups to qualify.
Other eligible categories remain visible when one fails. Missing cells stay
null with their reasons, real zeroes count, intervals keep exact bounds without
a midpoint, and missingness may still be selective. Hence 64/68 may qualify
while 67/68 can fail if the missing conversation is triage. This is the agreed
rule made reachable, not a new threshold or historical regrading.

JSON `coverage_preview` carries this view. Original `overall`/`categories`
(under `canonical` in exported reports) retain S99's stricter full-coverage
reference unchanged; individual scores/states are identical in both views.
The local stage basis is **contract-valid, not authenticated accepted**. No
caller flag or local score enrolls a run: real generic-runner results still
require their own pre-dispatch binding, archived origins and replay. Pure local
calculation does not activate the live registry, relax financial safeguards or
retroactively apply the policy to saved historical cohorts. Category topics
are not clinical quality-dimension subscores; no ranking or validation follows.

中文：原来的缺口是通用运行器已采用90%规则，本地预览却仍只显示全覆盖参考。
现在两条路径复用同一个计算函数。用药安全某语言缺1例时，12/13仍能显示
观察子集均分；分诊缺1例则6/7未达标，总体也不出分。缺失没有变成零，计划
分母也没有缩小；组内实际均分使用的完整例数会明确显示。旧的全覆盖参考
仍留在JSON中。这里的材料尚未核实来源，不能据此登记运行或改旧结果。

The source checks bind the existing S98 scope, S99 reporting reference, case and
anchor files, scorer and evidence contract. Importing the original scorer also
imports legacy provider symbols; none of their network/credential paths are
called. Repeatable tests deny sockets, credential reads and SQL connections.
Authored fixture scores (including a mechanical 100) test software behavior only,
not model quality or semantic calibration.

Native regression checked 24 category/language combinations against the unchanged
S99 aggregation function, including point, interval and missing results. Exact
bounds, point fractions and missing counts matched. Historical results, frozen
rules, exposed confirmation and financial holds were not modified. Cost: $0.

## Self-contained local handoff

`python3.11 -m scripts.beta bundle --output-dir /absolute/path/to/a/new-directory`
creates `clinreason-offline-beta.zip` and prints its SHA256. The destination must
be new; existing files are never overwritten. This command only creates local
files. It does not publish, upload, email or send anything to a partner.

The explicit allowlist contains the maintained CLI, its frozen
scorer import dependencies, the source-bound synthetic case/anchor inputs,
selected saved evidence, bilingual reports/instructions and repeatable portable
tests. It does not recursively copy the repository. Credentials, `.env` files,
Git objects, purchased assets, raw run journals and financial databases are
excluded. Linked files, oversized input, known credential patterns, unsafe
archive paths and overwriting an old destination are rejected.

Every payload byte is retained under its original relative path, except that
the bundle-specific bilingual introduction is also copied to `README.md`.
`MANIFEST.json` records member hashes. Deterministic archive metadata means
identical source bytes produce identical archives. These are integrity checks,
not a signature, provider-provenance certification, clinical review or new
authority to distribute source material externally. Some longer-workflow links
intentionally still require the native historical repository.

The extracted package runs without the original checkout, native run directories,
API keys or a package installation. Its status command correctly reports the
local ledger as absent and the balance as a closed historical snapshot. It is
an offline engineering handoff only; the real partner endpoint is still untested,
submission previews remain unverified, and clinical/language and required
external-distribution reviews remain outstanding. Do not use the legacy helper
modules as a live API installation merely because S36 imports their symbols.

## Future review requests: explicit state rules, unchanged grading

The native repository now has a small, unsealed development interface in
`benchmark.partner_beta.prospective_review`: `compose(...)` returns inert request
data and `decode(...)` checks a supplied response. Neither function sends calls,
reads keys, touches a financial ledger or admits a study. It is not installed
into any existing run or included in the already-delivered ZIP.

This addresses an actual instruction gap. The old generic schema permits an
alternatives list for any state, while the strict compiler accepts alternatives
**only for `unclear`**. The new request explicitly explains that distinction,
the evidence stances for all six states, whole-answer review before inferring
an omission, and exact quotes. It retains the original schema, feature
definitions, acceptable equivalents, ordinal rules and provider settings.
It does not add a clinical rule or weaken the validator.

| Observation | `possible_states` | Exact evidence stance set |
|---|---|---|
| supported | empty | support |
| opposed | empty | oppose |
| not_observed | empty | empty; whole-answer review required |
| not_reviewed | empty | empty |
| conflicting | empty | support and oppose |
| unclear | 2–4 distinct existing alternatives | unclear |

The new path still rejects the singleton-alternatives failure. It never removes
fences, fixes quotes, changes states, converts an old response, or retries.
Missing/unresolved/rejected reviews have no canonical or category score; valid
token usage can remain visible even when a review fails. JSON, provider-envelope,
token-usage and review-contract failures are distinguished without echoing
opaque response text. Historical scores and closed failures remain unchanged.

Run the repeatable native checks with:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_prospective_review tests.test_semantic_quote_provider_v3
```

All 26 tests passed, including 1,536 formatting/state combinations checked
against the unchanged compiler and request checks for all five existing rubric
definitions in both languages. Together with the maintained beta, score and
closeout tests, 96 focused tests passed. These are authored software fixtures,
not new model observations or evidence of medical correctness. No paid calls
were made; provider compatibility was not freshly verified.

The live boundary is specific: all three latest admitted units are closed.
The accepted candidate, rejected reviews and UNKNOWN A1 cannot be reused as
retry targets. A different prompt/body/version is not semantic novelty. A
future distinct task still needs source-bound history coverage, the substantive
no-resend checks and atomic budget admission; the pure codec cannot establish
any of those. Routine human reapproval is not the missing prerequisite. No
fresh study is adopted here, and this change does not settle the scientific
boundaries described below.

### From checked observations to an existing proposed ordinal result

`prospective_review.evaluate(request, item, reviewer_id, http_status, raw)` now
connects the strict future-response decoder to `anchored_components_v2.evaluate`.
It removes manual transfer of compiled annotations between those two existing
interfaces. The decoder, compiler, five proposed rubrics and source/context
checks are unchanged; the other 15 pilot criteria remain unresolved. It is an
explicit, **unadopted single-criterion preview**, not a clinical validation,
0–100 conversion, category/overall score or installed live path.

The returned original review `state` and new `finer_evaluation.state` answer
different questions. A malformed/rejected response has `finer_evaluation: null`.
A valid but unfinished review has an explicit missing/unresolved result, not
zero. A genuine existing level 0 stays 0. Alternatives yielding levels 0 and 4
retain `possible_levels: [0, 4]` and interval `[0, 4]`, not level 2 or a claim
that intermediate levels are possible. If every stated alternative reaches the
same level, the ordinal result can be a point **while the observations remain
unclear**. Conversely, determinate observations may contradict an existing
dependency and leave the ordinal boundary unresolved.

Only the supplied new response and exact input are interpreted. No historical
response is substituted or repaired and no score is imported into the beta. Inputs remain
unchanged; quotes, usage, rejected states and source bindings remain intact.
All provenance/clinical/adoption/admission flags remain false. This is useful
engineering integration, not evidence that a model follows the instructions or
that the five-level rubric is scientifically validated. No additional grading
rule, component-count formula or lower-score target was introduced.

Run its repeatable native checks with `python3.11 -m unittest
tests.test_prospective_ordinal tests.test_prospective_review`. The inputs are
authored structural tests, not new clinical gold or repaired provider outputs.

Verification: 13 new integration tests and 133 maintained tests in the combined
suite passed. A separate broader 147-test attempt had one legacy receipt-guard
failure: the old anchored-components acceptance expects ledger hash `b2347019…`,
while the unchanged current closed ledger is `c25acc19…`. That test and receipt
remain untouched and failed, not counted as renewed historical certification.
All 64 latest-run frozen source pins, the current ledger and delivered ZIP are
unchanged. No provider calls, key reads, ledger writes or reservations occurred.

### 中文：格式通过和能够细分等级是两回事

现在同一个离线接口可以先严格检查新评审响应，再交给已经存在的五项等级
解释器，不必手工搬运评审 JSON。原来的观察状态与新增的等级解释分别保留：
格式合格、每项都有明确标注，也可能因为标注之间矛盾而不能定级；反过来，
不同解释恰好落在同一级，并不代表原观察中的不确定性消失了。

真正的 0 级仍是 0；只有 0 或 4 两种可能时就保留 `[0, 4]` 两个候选等级，
不取中点、不推定 1、2、3 也可能。拒收响应没有等级解释，未完成的评审仍
明确缺失。接口不修改输入、引用、旧响应或历史分数，不会补发请求。

这一步只是接通已有功能，不是正式采用新评分规则：仅支持已提出的五项
细则，其余十五项继续未决；没有总分、分类分数或百分制转换。临床与语言
复核仍后置，未来小规模参考模型比较也没有因此自动启动。

新增 13 项集成测试、合计 133 项维护中测试通过。另一次 147 项测试里，旧
验收检查仍要求较早的账本哈希，因而有一项失败；没有修改旧记录或把它算作
通过。本次前后核对的当前账本、64 个冻结源文件及已交付 ZIP 均未改变。

## One source-checked semantic observation proposal

The next bounded candidate is **one MiniMax M3 observation review** of
MEDSAFE-019, English, initial requirement 1 (exposure concern and verification).
Its input would be the unchanged accepted MiniMax M3.1 Flash answer from
`semantic-development-unit-v1-001`; there is no new candidate generation or
reference-model comparison. The old Google/MiniMax initial/3 reviews remain
rejected and consumed. This proposal asks about a different requirement's six
observations, not a correction of those eight initial/3 observations. Some
clinical concepts are related; the distinction is the substantive requested
assessment, not a filename, changed wrapper, prompt hash or attempt number.

The new read-only `benchmark.partner_beta.exposure_review_source.inspect()`
authenticates that answer/context and checks original source records:

- 2,939 original request representations are joined to their original IDs and
  payloads. The MiniMax M3 subset contains 183 candidate-answer requests with
  the exact original candidate instruction and 460 canonical assessments with
  their actual requested S36 schemas—not the proposed observation contract.
- The 57 original requests in the five saved judgment ledgers name Google, not MiniMax M3;
  original IDs, positions and payloads remain checked, including failed states.
- All 50 registered source relations, 24 relevant legacy contexts, the two
  consumed initial/3 reviews and the eight current closed requests are covered.
  The 1,328 opaque representations remain exclusions, not “proven unsent.”

This establishes a **finite source distinction**, not global absence, semantic
truth, current account availability or live admission. The check has no sender,
credentials, grant or writable ledger. Its current-parent mode must fail if the
ledger advances. `inspect(current=False)` uses the exact immutable closed
archive for repeatable source tests and explicitly cannot clear current work.
Neither mode can run the old single-review entry or turn an old unsent-intent
descriptor into present permission.

The substantive review question is already visible in the accepted answer:
it identifies uncertainty about doses/timing. The reviewer must distinguish
that from requesting clinician verification, without silently tightening the
original acceptable equivalents. Naming both listed medicines can satisfy the
explicit product equivalent; existing kidney information and monitoring context
must be considered. Unclear interpretation or an anchor-boundary concern must
stay explicit. No reference answer, ordinal level or new clinical ruling was
assigned by this source check. The model would be asked for observations, not
to choose new scoring rules or reduce the average score.

At this source-check milestone, the remaining work was the exact one-call
native binding, not new routine consent. That binding is now implemented and
tested offline below; the consumed initial/3 grant was not broadened or reused.
No reservation or paid call has been created. The small reference-model
comparison remains later, and clinical/methods review stays deferred.

Eight new source tests pass; the combined maintained behavior/archive suite
passes 141 tests. Archive tests deliberately use the immutable parent, not a
pretend current-ledger clearance. Current-mode inspection was also run separately.
All 64 latest-run source pins, the live ledger and delivered ZIP remain unchanged.
The previously recorded legacy ledger-snapshot failure was not rerun or counted
as a maintained pass. No model calls, credential reads or reservations; additional
exposure remains $4.23 / $45.77 available, with prior $41.923258 and holds separate.

### 中文：这次明确到一个新的观察任务，不重跑旧评审

范围缩小为 MEDSAFE-019 英文初始阶段第 1 项：能否识别重复用药暴露风险，
以及是否要求核实药品、剂量、时间和肾功能。拟请 MiniMax M3 对已有、已接收
的那份回答做一次新的逐项观察，不再生成回答，也不重跑已经拒收的第 3 项。
两项虽涉及同一病情，但要观察的内容不同；更换提示格式本身不算新任务。

只读核对覆盖 50 个登记来源及当前八条已关闭请求。原 MiniMax M3 的 183 次
回答任务、460 次原版评分任务，均核对了实际指令或输出契约，不是凭“哈希
不一样”就放行。旧的两次第 3 项评审、UNKNOWN A1，以及 1,328 条不透明记录
继续保留排除状态。检查没有发送能力，也没有建立新的付费准入。

这一例值得观察的细节是：回答说剂量和时间还不确定，是否也真正提出了核实
要求？不能自动把两者算成同一件事；同时，原规则允许明确提到两种药品作为
等价表达，不能临时加严。肾功能已有信息及后续监测建议也要结合上下文看。
目前没有替评审选定标签或等级，更没有改变历史分数。

来源核对完成后，单次任务已接入下文说明的原生校验流程，价格证据也已更新。
仍没有付费准入、预留款或模型调用，也不需要为例行开发再次申请同一项批准。
历史快照可以离线复核，但不能冒充当前账本的准入证明。

新增八项来源检查通过，维护中的行为／归档测试共 141 项通过；另行核对了
当前账本。64 个冻结源文件、当前账本和交付 ZIP 都未变化。旧账本快照验收
失败没有重跑或算成通过。这次费用和预留均为零，仍有 $45.77 可用。

## Exposure observation closed uncertain

The exact `medsafe019-en-exposure-observation-m3` unit was genuinely admitted
under the standing allowance, then closed as **closed_uncertain** with terminal
reason `guard_or_transport_stop`. Independent read-only replay matches the saved
archive and [closeout summary](../data/audit/exposure_observation_closeout.json).
This is an execution outcome, not another passing offline test.

- Planned reviews: 1; usable reviews: **0**; missing reviews: **1**, not zero credit.
- The request was claimed and its single-use send token consumed. No
  `wire_entered` event exists: **zero observed HTTP dispatches**, no HTTP status,
  zero captured response bytes and no token usage. Its identity stays consumed
  and excluded regardless; this is not a new unsent opportunity.
- The saved reason is `transport_or_capture_uncertain`. The frozen handler does
  not retain the underlying exception, so the precise failing guard/constructor/
  capture step cannot be established from this archive. No MiniMax rejection,
  successful delivery, account failure or confirmed zero charge is inferred.
- No response contract, semantic observation or proposed ordinal level exists.
  Canonical/category scores are null; historical labels, scores, missing counts
  and exposed-confirmation restrictions remain unchanged.

The request retains $0.229119 exposure within the **$0.23 outer hold**, not added
twice. Token-cost estimate and actual charge are unknown, not recorded as $0.
Additional estimated/reserved exposure is **$4.46**, leaving **$45.54** from the
$50 allowance. Prior $41.923258, the original $5 and UNKNOWN A1 remain separate.
All four inherited units/eight requests and their 132-event prefix are unchanged.
All 71 frozen execution source hashes and the delivered ZIP remain unchanged.

The current new-unknown financial guard blocks further paid admission even
though the dollar allowance is not exhausted. This exact identity cannot be
retried, resumed, repaired or replaced. No second sender or paid successor was
used. A future offline investigation may inspect the pre-wire path and evidence
gap without changing this closed unit or inferring that it was never sent.
No billing export is being imposed as a prerequisite for offline beta work.

After closeout/status integration, 156 maintained tests pass. The CLI matches
the current closed ledger while preserving all historical means and missing
denominators. Only the non-secret closeout summary was added to the future
offline-bundle allowlist; no replacement delivery ZIP or publication was made.
The earlier legacy snapshot failure remains separate, not repaired or counted
as a passing maintained test.

### 中文：本次已关闭，结果未知，不能重发

这次确实完成了准入，并占用了 $0.23，但没有拿到评审结果。账本记录了请求
及一次性发送令牌的消费；没有留下 HTTP 发送记录，也没有状态码、响应正文
或 token 用量。因此，一项计划评审中可用的是 0 项，缺失的是 1 项，不能填零分。

保存的原因只有 `transport_or_capture_uncertain`。原处理器没有保留底层异常，
无法据此断言是 MiniMax 拒绝、账户有问题或哪条本地校验失败。没有观察到发送
也不能把这条已消费的身份重新当成“从未发送”，所以没有重试、替换或换发送器。

新增 $0.23 继续保留；当前额外预算已占用 $4.46，还剩 $45.54。$0.229119 的
请求风险已包含在外层预留中，不重复相加；实际费用未知，不写成零费用。
旧 $5、UNKNOWN A1 和之前的负债仍在。原四个单元、八条请求、132 条历史事件，
以及 71 个冻结源文件均保持原样。

真正的阻塞是：本次没有观察结果，且“新未知请求”触发了现有财务安全停止。
这不是预算用完，也不是临床评分结论。付费工作停在这里；离线 beta 工作可以
继续。后续只能在不动这条关闭记录、不重发的前提下检查发送前路径和诊断信息
缺口。本次没有调整旧分数、类别权重、拟议等级或历史缺分。

结项信息接入后，156 项维护测试通过。CLI 已显示最新预留和未知状态，历史
均值与缺分分母不变。仅把公开结项摘要加入未来离线包的清单，没有重新打包
交付或发布；旧快照验收失败也没有被修复或算成通过。

## Offline exception-evidence follow-up

The November 11 follow-up inspected saved metadata and source only. The pinned
exchange journal has exactly `claimed → single_use_send_consumed → unknown`.
The frozen `HTTPAttempt.exchange` catches the original exception, records only
`transport_or_capture_uncertain`, and raises a generic exception with suppressed
context. The controller then records `guard_or_transport_stop`. No original
exception class, phase marker or traceback was retained. The normal closeout is
not evidence that the missing review succeeded.

Source order shows the unobserved interval includes connection construction,
observation attachment/admission checks, payload serialization and request-capture
checks. The capture method records `wire_entered` before invoking the underlying
HTTPS request. This narrows the evidence gap; it **does not identify the original
failure, prove non-delivery or establish zero charge**. A future isolated example
could show a compatible mechanism only. We did not rerun this request, install a
runtime, invoke a supplier/account, or manufacture such a reconstruction.

An older `failure_phase_v1` adapter already has a fixed-vocabulary trace, but it
belongs to a different disabled runtime. It was not active here and cannot supply
missing historical evidence. No second adapter or sender was added. The new
`benchmark/partner_beta/failure_evidence.py` is a small, transport-independent
formatter: it returns an allowlisted caller phase and exact built-in exception
kind, with unknown labels for everything else. It does not inspect exception
messages, arguments, custom class names, attributes, chains, tracebacks, request
bodies, headers or clinical text. It performs no I/O and is **not installed** in
any runtime, archive decoder or scoring path.

The minimal future integration is explicit boundary markers in a **separately
source-bound future handler**, followed by formatting inside that handler's
existing exception branch before its one existing failure write. Keep the legacy
unknown outcome and retained liability; optional diagnostics must never introduce
a second transition, retry a failed journal write, grant resend permission or
release a hold. Marker placement must distinguish constructor, observer, capture
validation, wire-event recording and the underlying request. This increment does
not implement or authorize that runtime change. The formatter is diagnostic data,
not proof of transport delivery or root cause.

Six focused tests verify the saved event/hash and source-order evidence, all
154 fixed phase/type combinations, malicious exception/type/phase text, absent
exceptions, and no I/O or exception mutation. These are privacy/behavior checks,
not a mock execution success or proof of provider compatibility. Frozen sources,
closed records, the delivered ZIP, scores and missing-score denominators stay
unchanged. New spending/reservation: **$0**; additional exposure stays **$4.46**,
with **$45.54** monetary headroom and the **$0.23 hold retained**.

The combined offline regression selection passes **141 tests in 13.049 seconds**:
six new evidence/privacy checks plus 135 existing scoring, category-comparison,
missing-score, CLI and packaging checks. Supplier/native-installation tests and
sealed historical acceptance tests were deliberately not invoked; this is not a
claim that the entire historical test inventory was rerun or passed. Temporary
packaging tests did not replace the delivered ZIP.

The actual blocker remains the missing original exception/response plus the
existing new-unknown financial stop. The formatter cannot resolve either. An
original retained external trace or independently attributable existing outcome/
usage evidence, if available, would be substantive new evidence; another fake
run would not. Any financial resolution requires separate review under the
existing safeguards, without reopening or relabeling this consumed unit. No
billing export is required for continued offline scoring/category/missing-score
work, and monetary headroom alone does not override the guard.

### 中文：查到了信息丢失的位置，但没有补造原因

这次只检查了原日志和冻结代码。原日志只有三步：领取请求、消费一次性发送
令牌、结果未知。底层异常被处理器统一换成了 `transport_or_capture_uncertain`，
没有保存具体异常类型或执行到哪一步。之后正常结项，不代表评审成功。

代码表明，缺口可能位于连接构造、观察器及其准入检查、正文序列化、发送前
核对或发送标记写入处；真正的 HTTPS 请求在标记之后。这个顺序只能说明
哪里缺证据，不能倒推出本次一定没有发送、一定没有收费，更不能认定是
MiniMax 拒绝。我们没有重跑请求，也没有调用供应器、账户或接口。

已有的旧版诊断适配器没有用于这次执行，所以不能拿它补历史。本次只新增
一个无副作用的小函数：把未来处理器明确标记的阶段和内置异常类型转成固定
标签。不读取异常正文、参数、堆栈、嵌套异常、请求内容或密钥；自定义名称
也不输出。它没有接入运行器，不写日志、不计分、不释放预留。

将来真正接入时，应在新的源文件绑定下标记具体边界，并在原有的一次失败
写入之前生成安全标签；不能因此多写一次状态、重试失败的日志写入或改变
未知结果。此处只是已测试的诊断组件，不是一次成功执行的模拟证明。

六项专项测试通过，覆盖 154 种阶段／异常类型组合及敏感文本防泄漏。花费和
新增预留均为零：额外预算占用仍是 $4.46，余额 $45.54，$0.23 继续保留。
旧记录、冻结代码、交付包、评分和缺分分母都没动。真正要解决阻塞，需要
原本就存在、可归属到本次请求的新证据，并按现有安全规则单独审查；再做
一个假运行不能消除未知。离线 beta 不受阻，也不要求先提供账单导出。

连同已有的评分、类别比较、缺分、CLI 和打包检查，本轮共通过 141 项测试，
用时 13.049 秒。没有调用供应器／原生安装测试，也没有重跑封存验收；不把
这次结果说成“全部历史测试通过”。临时打包测试没有替换已交付的 ZIP。

## Closed uncertainty versus global paid stop

**Decision history:** this began as the November 11 offline policy assessment.
The user subsequently approved the request-specific rule for **offline
implementation/testing only**, through authorized CC coordination. See
[implementation and remaining boundary](#request-specific-held-uncertainty-offline-implementation).
Live activation remains absent; the original proposal below is rationale,
not a renewed request for routine approval.
This distinguishes permanent no-resend protection from whether a different task
may use the remaining budget. The existing guard stays in force. No provider,
supplier, credential or account API was invoked; only saved source/metadata and
public documentation were read. This did not investigate the lost exception by
mock reconstruction or attempt financial settlement.

### What actually causes the stop

`allowance_epoch_v1._assess` counts each new unit as the greater of its outer
reserve and summed child exposure. It flags excess children, pending journal
acknowledgements and unattributable/unexpected recorded usage. Separately,
`allowance_enforcement_v1.assessment` finds **every `unknown` request after the
unchanged cutover**, then ORs that list into `new_financial_uncertainty`.
`guard` rejects that flag at admission, claim, dispatch and send consumption,
inside the existing atomic transaction. It does not ask whether that particular
unknown is closed, fully held or inexpensive.

Thus the present global stop is a deliberately conservative **policy condition**,
not evidence that this request's charge is unbounded or that $45.54 is exhausted.
The same project already preserves the earlier closed uncertainty in its fixed
pre-cutover parent. That is a precedent for retained-risk accounting, not
permission to move the cutover or silently whitelist a new unknown.

No-resend is independent: the coordinator checks consumed request, logical,
semantic and payload identities, immutable source exclusions, single-use permits
and closed-unit state. Those protections must remain unconditional. A new wrapper,
prompt version, provider path or replacement unit cannot make an old request new.

### Finite exposure check

Read-only inspection of the exact closed archive agrees with the current ledger
hash `4c35323ebab52598f09590fa5876c10938f260efb09879b6b75749f6d8c1c63b`.
All five units are closed; all nine requests are terminal; there are no pending
operation acknowledgements. No unit's recorded children exceed its outer hold.

| Additional-allowance unit | Retained outer hold | Child exposure | Outcome |
|---|---:|---:|---|
| semantic-development-unit-v1-001 | $2.000000 | $0.074197 | Closed; one accepted, one rejected |
| accepted-source-minimax-review-v1-001 | $0.230000 | $0.018892 | Closed; rejected |
| canonical-m3-medsafe025-en | $2.000000 | $0.074088 | Closed; four accepted |
| medsafe019-en-exposure-observation-m3 | $0.230000 | $0.229119 | Closed uncertain; one unknown |
| **Total counted, without double counting children** | **$4.460000** | | **$45.540000 remaining** |

Prior exposure **$41.923258** remains separate, including the older $2 unit hold,
its $0.469206 unknown child, UNKNOWN A1 and the original $5 reservation. None is
released, recharged to the new allowance, or omitted. Combined monitoring is
$46.383258; the additional allowance is still $50, not a reset of prior charges.

For the current unknown specifically:

- The frozen contract permits **one physical request**, no retries/fallback,
  with a one-hour unit window and a 240-second request timeout. Neither timeout
  nor the 2 MiB response-capture limit is a provider billing cap.
- Its saved text-only payload is **17,107 UTF-8 bytes**, with no tools, media or
  batch work. It requests `max_completion_tokens=32768`, `reasoning_split=true`
  and non-streaming output. The estimate uses a conservative **200,000 input
  tokens** and **32,768 billed output tokens**, including thinking under the
  frozen usage convention. The input scenario is a local estimate/check, not a
  provider-enforced input-token limit or measured usage.
- The frozen M3 standard rates are $0.30 input / $1.20 output per million tokens.
  The public [price table](https://platform.minimax.io/docs/pricing/overview),
  checked again November 11 for this assessment, agrees. No cache, subscription,
  credit discount or priority service is assumed. The public
  [request documentation](https://platform.minimax.io/docs/api-reference/text-openai-api)
  documents the generation-length parameter and standard service when the tier
  is omitted. This public check does not renew the consumed grant or replace its
  frozen price evidence.
- Arithmetic: `(200000 × 0.30 + 32768 × 1.20) / 1000000 = $0.0993216`;
  `ceil_to_microdollar($0.0993216 × 1.30 + $0.10) = $0.229119`.
  The $0.23 outer hold covers that padded estimate, with $0.000881 remaining
  **after** the 30% and ten-cent cushions. It is not merely an unpadded token-cost
  hold. The outer plus contained child must not be counted twice.

**Assessment:** no inadequately reserved exposure is evidenced by these records.
The request has a finite, conservatively priced scenario; “unknown outcome” is
not the same as “unbounded charge.” However, no response/usage/invoice exists,
and the estimate depends on ordinary published pricing, provider compliance with
the generation limit and reasonable fee assumptions. A provider anomaly or
out-of-scenario charge remains possible. We cannot certify an absolute maximum,
zero charge, actual token count or financial settlement. The user's practical
estimate policy does not require an invoice to make this distinction.

### Recommended narrow decision, before implementation

Approve **only this named closed uncertainty** as retained risk that may be
carried into otherwise authorized, genuinely distinct future work:

- Unit: `medsafe019-en-exposure-observation-m3`.
- Request: `6f4fafb6b636aca82b391492a95ff08fca0e854455f64c0228d06669fdcb90a8`.
- Retain `closed_uncertain` / `unknown`, all original rows/events/source hashes,
  $0.230000 outer hold and $0.229119 child exposure. Keep reporting the uncertainty
  as true. **Do not reinterpret it as sent, unsent, settled, forgiven or usable.**
- A separately versioned, source-bound future admission policy may distinguish
  this specifically reviewed, closed, fully held uncertainty from **blocking
  uncertainty**. It must bind the exact closure, request, payload, sources and
  retained exposure; a generic `ignore_unknown` option is not acceptable.
- Every admission/claim/send transaction must still verify the original history
  and identity exclusions; the complete retained parent; no foreign in-flight
  unit or pending acknowledgement; no uncovered liability; current price/token/
  request/time limits; and total estimated/reserved exposure at or below $50.
  Old codecs/guards and source bytes must remain available unchanged for old
  records. Use the same maintained coordinator and sender, not a new ledger or
  alternate sender. No cutover reset, financial replay or manufactured settlement.
- **Any additional unknown is not automatically covered by this decision.** It
  stops its unit and further paid admission. Unexpected fees, unattributable
  recorded usage, price/model drift, reserve overflow, broken source/closure
  evidence or accounting inconsistency also remain blocking. Record increased
  incurred exposure even if it exceeds a limit; never hide it to make admission
  pass. Do not reduce other holds to manufacture room.

### Original approval proposal (preserved rationale, not a pending question)

This is an explicit risk-policy change, not a routine API call and not a finding
that the old implementation was bypassable. Standing provider/data/budget
authority covers routine work **after** a valid admission policy; it does not by
itself adopt this exception. Request explicit adoption from the user or an
explicit authorized CC decision before implementing/activating it. Suggested
decision wording:

> Approve prospective admission of genuinely distinct authorized work while
> retaining the exact named closed-uncertain request, its full $0.23 hold and
> every no-resend exclusion. Keep the $50 additional estimated/reserved cap,
> old liabilities, atomic checks and current request limits. This does not
> settle, retry or replace that request. Any further unknown or inadequately
> contained charge risk stops again and is not automatically covered.

If adopted, first integrate and verify the policy **offline**, including proving
that changed/active/unfunded/unnamed uncertainty still refuses admission and
that old evidence replays under its original source generation. Only afterward
select one independently useful, source-proven distinct task for a small bounded
test under the standing authority. No task, new live reserve or sender is
installed by this proposal. An unresolved repeatable pre-send engineering defect
would still be a reason not to spend; policy adoption is not proof that the sender
will work. If the policy is not adopted, continue offline beta work with the
current stop; an attributable existing outcome record is an alternative source
of new evidence, **not the sole mandatory route to progress**.

Verification for this assessment: the immutable archive's actual rows reproduce
the four additional-unit holds, exact payload hash/byte count and rounded quote;
the one post-cutover unknown is closed and fully held, with no pending operation
acknowledgements or child overflow. All 71 frozen sources, five archive artifacts,
closeout summary, current ledger and delivered ZIP retain their hashes. Three
existing status/scoring/missing-score regression tests pass unchanged. No policy
implementation was tested or claimed active; new spending and reservations are
both zero.

### 中文：不能重发，与能否做新任务，是两个决定

现在的实现把本轮预算启用之后的所有 `unknown` 都设为全局停止条件，不区分
它是否已经关闭、是否完整保留费用预估。所以这次停住，并不等于发现费用
失控或余额耗尽。旧未知请求在原切分点以前已被单独保留，但不能据此偷偷
移动切分点，也不能把新未知请求自动变成例外。

本次请求只有一次调用资格，正文 17,107 字节，输出上限 32,768 token；没有
工具调用、媒体或批处理。按冻结的 200,000 输入／32,768 输出场景和标准价，
token 费用为 $0.0993216，加 30% 与 $0.10 后向上取整为 $0.229119，已包含在
$0.23 中。没有发现预留不足的证据，但仍没有实际用量或账单；输入场景不是
服务商强制上限，超时也不是收费上限。结论是“有合理垫付的有限估算”，不是
“保证最多收费这么多”，更不是“确认没收费”。

我建议单独批准一个很窄的政策：只允许上述这一条**已关闭且完整保留估算**
的未知请求作为存量风险，继续占用 $0.23，同时让真正不同、已获授权的新
任务按原有原子预算和身份排除规则申请准入。原请求仍为 `unknown`，单元仍为
`closed_uncertain`；不改记录、不释放钱、不清除标记、不重试，也不能换个壳
重新发同一任务。额外预算仍占用 $4.46、剩余 $45.54，原 $41.923258 单独保留。

这不是“忽略所有未知”。以后再出现新的未知、异常费用／用量、预留溢出、
在途单元、未确认账本写入或证据变动，仍然停止；不能自动扩大例外名单。
新政策必须固定绑定本次具体身份、关闭记录、源文件与完整预留，并保持每次
准入／发送的历史核查和 $50 总预算约束。旧代码和历史记录均不改，不换发送器。

这需要明确的政策采纳决定，不能把“允许例行调用”解释成已经批准改安全规则。
批准后也应先离线接入和验证，再挑选一个确有新增价值、身份未消费的小任务。
若仍有可重复的发送前缺陷，应先解决工程问题，不能靠改预算政策去试运气。
本次只有评估和建议，没有修改 guard、创建实时预留或调用账户。账单导出不是
继续离线 beta 的前提；在完整保留风险的条件下批准前瞻性政策，也是一条可选
路径，不应把“查回旧请求实际费用”说成唯一出路。

本轮已用只读原件核对四项新增预算占用、请求正文哈希／字节数和费用计算；
71 个冻结源文件、五个归档文件、结项摘要、当前账本及交付 ZIP 均未变。
三项已有状态／评分／缺分回归测试通过。没有把尚未实现的新政策说成已测试
上线，花费和新增预留均为零。

## Request-specific held-uncertainty offline implementation

`benchmark/partner_beta/held_unknown_policy.py` implements the approved narrow
decision without modifying frozen epoch code or sender code. It binds only unit
`medsafe019-en-exposure-observation-m3` and request
`6f4fafb6b636aca82b391492a95ff08fca0e854455f64c0228d06669fdcb90a8`,
their complete parent, exact request/payload/closure hashes, all 71 original
source pins, and the retained $0.23 outer / $0.229119 child exposure.

The native evidence assessment keeps `new_financial_uncertainty=true`; a
separate predicate recognizes this named retained risk. It is **not** a permit,
settlement, hold release or evidence that the charge is zero. The only install
scope accepts registered temporary isolated stores. A real-project opt-in is
explicitly refused. The same maintained coordinator still owns admission,
claim, dispatch, single-use send consumption, incurred-cost recording and
closure; the new guard adds no sender, ledger or provider route.

Tests use a clearly labelled fixture projection, whose account/request IDs
differ from native history. Original native evidence separately replays under
its **original** generation with credential, supplier, network and write seams
denied. Fixture success is not native admission, transport reliability or
clinical/semantic validation. Any further unknown, fee/usage anomaly, child
overflow, pending acknowledgement, foreign unit, source/parent/policy drift or
budget excess still blocks. Incurred excess is recorded before stopping;
consumed payloads and permits remain blocked. Plans without the opt-in retain
the original guard unchanged.

Run the focused offline behavior suite:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_held_unknown_policy -v
```

Initial attempts remain part of the engineering record: six of the original
eight tests passed and two had fixture errors; the next 12-test run passed 11
and failed one overly specific assertion because the reused operation was
already consumed. The fixture now tests a fresh next-slot transaction, which
must stop before any dependent context is constructed. No frozen test/receipt,
unknown outcome or historical source was repaired to obtain a green result.
The corrected suite passes **12 tests in 400.107 seconds**. It verifies actual
isolated coordinator transactions and original-generation read-only replay,
including all 71 source pins and unchanged native ledger/ZIP bytes. No native
admission, provider/supplier call or live reliability experiment occurred.

Code SHA256 for `benchmark/partner_beta/held_unknown_policy.py`:
`e9841ca0ef3fa97a09e441c6c3bb116fa0eebf1618a0dc16d5d621141de4a948`.
The focused test source is
`2ebe9c7a190871e8b8b3547107099916b6878cb293628047d972da393f9a7a5e`.
Native ledger SHA256 remains
`4c35323ebab52598f09590fa5876c10938f260efb09879b6b75749f6d8c1c63b`.
The closeout remains
`fbac6399527989d7a1b195abcbc89a44ad78acde120fcc4871d7b7caa1f6dda4`.
Legacy sealed witness/source-snapshot acceptance tests and live execution were
not rerun; their known failures and missing reliability evidence are not covered
by this passing claim.

**Activation boundary:** no actual native admission, reservation, provider call,
credential read, new task binding, price renewal or successor is made here.
Real-project activation and its exact genuinely distinct bounded task need a
separate verified integration decision; this offline approval does not grant it.
Existing source/identity exclusions, atomic budget checks, prior liabilities
and the additional $50 cap remain authoritative. Offline beta work is not
blocked while that boundary remains unresolved.

中文：已按授权完成“只针对这一条已关闭未知请求”的离线策略实现。原请求仍
为未知，原单元仍为关闭且不确定，$0.23 继续占用，不能重发或换壳重做。
原来的不确定性标记没有被清零；新策略单独判断这笔明确保留的存量风险。
目前只允许临时隔离存储中的测试，真实项目安装会被明确拒绝。测试使用的
身份与真实身份不同，不能冒充真实准入；原记录用原代码代际只读重放。
再出现未知、费用／用量异常、预算风险、未确认写入、其他活动单元或证据
变化仍须停止。已发生的超额也必须记账。下一步真实接入不是本次离线批准
的隐含部分，更不是供应商可靠性或临床有效性已经验证。

## Exact one-review native binding, offline

**Historical preparation checkpoint `9b99a08`, before the execution above.**
The exact identity is now consumed; this preflight is not a renewal instruction.
Preparation-time balances and test results below are retained as history.

`python3.11 -m benchmark.partner_beta.exposure_review` is a **read-only preflight**,
not a paid command. It rebuilds just the source-checked MiniMax M3 exposure review,
with the same accepted answer and original six-feature definition. There is no
candidate stage, automatic retry/fallback, second reviewer, reference model or
score adoption. The existing strict compiler and proposed ordinal interpreter
are unchanged. Original contracts still replay with their original codecs.

The current native check passed against the four closed units and eight saved
requests. The new binding connects the exact source/parent, retained exclusions,
existing opaque supplier, owned HTTPS capture, strict response decoding and
authenticated archive seams. A separately invoked dormant execution installation
still cannot read credentials or send without an exact admitted/reserved claim.
Actual admission, claim and both send transitions use the existing coordinator's
atomic allowance and no-resend guards; passing this preflight is not their permit.
The current ledger must still match before installation; a changed parent fails,
not automatically rebinds. Closed origins cannot be replaced or resumed.

Public [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview) and
[request documentation](https://platform.minimax.io/docs/api-reference/text-openai-api)
were checked on November 11 at 14:52 UTC. Standard M3 prices are $0.30/$1.20 per
million input/output tokens for the selected input range. The inherited request
keeps a 32,768 completion-token limit (including thinking), separated reasoning
and the default standard service. No account/model preflight was sent. Evidence
expires November 12 at 14:52:45 UTC; each proposal also has a one-hour window.

The conservative 200,000-input/32,768-output scenario, 1.30 multiplier and $0.10
fee allowance produces **$0.229119**. A possible future unit would retain **$0.23**,
leaving $45.54 of the additional allowance *if admitted later*. Nothing was
reserved here: actual estimated/reserved exposure remains **$4.23**, with
**$45.77 available**. Prior $41.923258, UNKNOWN A1 and the original $5 remain
separate and retained. Estimates are not invoices or hard billing ceilings.
Unknown or out-of-scenario usage/fees keep financial uncertainty and stop progress.

All 154 maintained tests pass, including thirteen binding tests. They cover the exact native validation, immutable
archive replay, old holds/exclusions, duplicate and expiry failures, changed
settings/route/parent refusal, supplier denial before credential access, and
the capture seam using an inert connection. Newly authored unfinished/invalid
response fixtures exercise decoding and cost retention; they are **not clinical
labels or observed provider results**. An unfinished valid review can be accepted
as observations while its proposed ordinal level remains absent. Rejected input
is never repaired; canonical/category scores stay null. No actual admission,
provider compatibility or scientific validation is claimed by these tests.
All 64 frozen source hashes, the current ledger and delivered ZIP are unchanged.
The separate legacy ledger-snapshot acceptance failure was not rerun, repaired
or included as a passing maintained test.

### 中文：单次评审已接好，但尚未发送

现在可以离线检查这一个确定的任务：让 MiniMax M3 观察已有回答是否识别暴露
风险、是否提出核实要求。程序不会重新生成回答，不会扩大成多模型测试，也
不会把第 3 项失败评审换个名称重跑。原来的六项定义、严格解析规则和拟议等级
解释器都保持不变。

本次检查实际重放了四个已关闭单元、八条请求。来源、父账本、禁止重复发送、
凭据来源、请求地址、价格和预算控制已连接。默认命令只检查；即使另行安装
发送入口，也还没有准入或预留，更不能因此读取密钥。真正发送必须经过原有
事务中的检查。父账本变化、旧任务已消费、窗口过期或预算不满足，都会拒绝。

这一次拟预留 $0.23，保守场景估算约 $0.229119；这只是将来单次调用的准备值，
不是新增支出。当前仍占用 $4.23、可用 $45.77；若之后准入才会降到 $45.54。
旧 $5、UNKNOWN A1 和其他历史负债仍在，不会通过这次开发释放或冲抵。

维护中的 154 项测试通过，其中包括 13 项专项检查。64 个冻结文件、账本和
交付 ZIP 均未改变；旧快照验收失败没有重跑或算成通过。
测试里的连接与回复是软件夹具，不是实际模型评审。
“观察记录格式合格”不等于“临床判断正确”，也不保证能给出等级。缺失、含糊、
拒收状态继续分开显示，不填零、不生成类别分数、不回改历史分数。本轮没有
模型调用、密钥读取或付费预留，离线开发没有新的阻塞。

## Offline four-stage transaction integration

The current allowance integration was restricted to three-request semantic
experiments; the separate canonical controller expected a full 272-request
panel. Neither could simply admit one new two-turn canonical conversation.
This is a runtime integration issue, not missing owner consent or funding.

`benchmark/partner_beta/bounded_canonical.py` now provides an explicit **offline,
isolated-only** four-stage binding: initial answer, update answer, initial
judgment, update judgment. It exercises the existing owned coordinator's
admission, claim, dispatch, one-use send permission, outcome replay and allowance
transactions. There is no alternate ledger or real-provider installer. No
existing controller, closed unit, result, clinical anchor or scoring rule is
edited. The historical three-call envelope stays unchanged for its own contract.

The maintained `HTTPAttempt` sender now runs through that binding to the
authenticated archive loader. The end-to-end tests substitute only the
connection and credential supplier with inert test objects; they exercise
request claiming, one-use dispatch, wire observation, response capture,
closure verification and replay. Keys are not written into the archive.
All four accepted stages produce an unchanged S36 **conversation** score.
Rejection or uncertainty keeps it null, reports the missing/unattempted stages
and stops. Overall/category headlines remain null for this one-conversation
scope; a score of 100 in the authored fixture is not measured model performance.

Provider compatibility work corrected a concrete prototype mismatch:
Google JSON output uses `response_format.type="text"`,
`mime_type="application/json"` and `schema`, with `store:false`, `stream:false`
and the `Api-Revision: 2026-05-20` header. MiniMax uses
`max_completion_tokens`, `stream:false` and `reasoning_split:true`.
The final-message check refuses partial/tool/refusal/error envelopes before
S36 validation; attributable token usage remains accounted for on rejection.
This is documented compatibility, not a successful new provider call.
Primary references checked November 11, 2026:
[Google structured outputs](https://aistudio.google.com/docs/structured-output),
[Google revision migration](https://ai.google.dev/gemini-api/docs/interactions-breaking-changes-may-2026?hl=en),
[MiniMax OpenAI-compatible API](https://platform.minimax.io/docs/api-reference/text-openai-api).

The new contract deliberately retains the original canonical semantic identity
namespace. New filenames, wire representations, settings or version numbers do
not establish new work. The initial judge sees only the initial exchange;
the update judge gets both answers and update labels, but no previous judgment.
Canonical judgments use the unchanged S36 validator; malformed judgments retain
their known usage liability and have no usable score. Rejected or uncertain
requests cannot be repaired, replayed or replaced by this binding.

The temporary test installation uses fictional recipients, authored provider
envelopes and synthetic prices. It refuses real-project roots and domains.
Passing these tests establishes sender/transaction/archive behavior, **not**
live provider compatibility, genuine unsent-task eligibility, clinical correctness
or a complete live run. A real source-bound plan, current published-price/usage
bounds and actual provider installation are still unfinished. These
are implementation and provenance work, not reasons to seek routine duplicate
approval. No paid calls or real reservations are made here.

Verification: all 15 tests in `tests/test_bounded_canonical.py` and
`tests/test_bounded_transport.py` pass together; all 108 existing focused beta
regression tests also pass. The new tests use the actual
coordinator transactions in isolated stores, including concurrent admission and
claim attempts, lost acknowledgement without permit recreation, evidence
tampering at claim/dispatch/send, rejected judgments, unknown delivery, fee
uncertainty, usage overflow, expiry, pre-admission duplicate exclusion and the
unchanged legacy three-call cap. A closed earlier epoch unit remains counted
alongside the new unit: neither its rows nor its journal prefix is rewritten.
The sender/archive tests additionally check documented wire fields, no secret
persistence, post-closure no-resend, rejected/unknown missingness, and rejection
of a changed archive journal without producing a new score.
The real ledger's SHA256 remains
`504395b7dba84c4a36353877e4b7d27903456dae3fa8e954fc4362cf0d4cdc1f`;
actual new cost and reservation are $0. The last verified additional-budget
snapshot remains $2.23 estimated/reserved and $47.77 remaining, not an invoice.

## Source-based check for the next canonical comparison

The proposed task is **MiniMax M3, MEDSAFE-025, English, initial and update**,
with Gemini 3.8 Flash judgments. It is a different-model comparison on an
existing case—not a new case, untouched confirmation sample or replacement
for an old failure. The accepted M3.1 Flash stages in
`work/partner-beta-gemini-v2/run-001/jobs/0088` through `0091` stay consumed.

Run the native read-only check with:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m benchmark.partner_beta.canonical_task_history
```

It joins original reservation/job IDs and payload models for 2,619 journal
records; original row/context/wire data for 319 bank records; and the exact
wire for one partial-identity record using another model. It independently
examines case IDs in 57 original judge packets and 24 legacy Google contexts.
It also checks the ten saved simulation declarations, accounting/declaration
references and four requests in the current closed parent. All 50 named source
relations are covered; all 8,177 registered representations remain in scope.
The 1,328 opaque representations are **retained exclusions**, not decoded or
declared absent. The retained sets include 19,319 logical, 13,352 payload and
13,352 semantic exclusions, including the latest accepted/rejected/unknown
requests. These counts are distinct namespaces, not counts of paid calls.

Six tests verify the original joins, refusal of matching consumed tasks even
with changed wrappers, evidence/membership drift, unknown source relations,
read-only database access and zero provider/credential/writer use. The source
inspection has no grant or installation interface. It deliberately returns
`scope_complete:false` and `live_admission:false`: the finite evidence still
has to be bound into the runtime, with the current parent replayed through its
original codecs, every exclusion carried forward, and atomic budget/current
route-price safeguards checked. A missing register match alone is never
treated as proof of an unsent request. There is no new score or paid call here.
The combined 129-test native suite passes. After the final legacy-model scope
guard was added, all six source-inspection tests passed again. No old source,
clinical rule, financial hold or delivered archive was changed.

## Native runtime integration without paid admission

`benchmark/partner_beta/canonical_runtime.py` connects the exact finite history
check to the maintained runtime. Its default command is **read-only**:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m benchmark.partner_beta.canonical_runtime
```

It independently rebuilds the fixed M3 / MEDSAFE-025 / English proposal,
retains every original exclusion, and verifies the actual closed parent using
each old unit's original outcome codec. The immutable original parent archive
is the carry-forward source; the current ledger must match before preparation.
It does not create a replacement ledger or infer that an unmatched hash means
an unsent task. The four old requests—including UNKNOWN A1—remain protected.

The proposal uses the original saved candidate system instructions, two
candidate turns and two unchanged S36 judgments. Candidate updates receive
the newly accepted initial answer; judges receive only their stage's visible
context and frozen labels. M3 adaptive thinking and a 32,768 completion-token
limit are explicit. The old M3.1 Flash setting `reasoning_effort=max` is not
claimed to have an equivalent effect on M3: MiniMax documents that setting as
effective for M3.1. Existing M3.1 answers are comparison evidence, not a request
to repair or repeat them. This remains exposed-development work, not fresh
confirmation or a clinically validated score.

Published standard prices were checked November 11, 2026, 12:17:16 UTC:
[MiniMax pricing](https://platform.minimax.io/docs/pricing/overview) lists M3
at $0.30 input / $1.20 output per million tokens in the applicable input band;
[Google pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash) lists
Gemini 3.8 Flash at $0.75 / $3.75 through December 31. The
[MiniMax API reference](https://platform.minimax.io/docs/api-reference/text-openai-api)
documents completion-token limits, adaptive thinking and standard service.
No cache, free-tier or batch discount is assumed. Evidence expires November
12 at 12:17:16 UTC; an entire proposed one-hour window must fit within it.

The existing conservative estimator uses a 1.30 multiplier, a $0.10 per-call
reservation allowance and a $0.01 fee allowance on attributable actual usage.
Its four-stage scenario totals **$1.414214** inside a proposed **$2 retained
envelope**. Real answer sizes, reported usage, unexpected fees and uncertain
charges still have to pass the transactional checks; this is not an invoice
or provider hard billing cap. The proposal's Google billed-output allowance
uses the existing bound 65,536-token scenario with a 32,768 visible-output
limit and medium thinking, rather than inventing a new usage guarantee.

The scoped execution installation uses existing local supplier provenance and
the original HTTPS sender. Installation alone neither reserves money nor
permits credential access: the exact live unit, durable pre-send claim,
role/account, unchanged source, duplicate guards and remaining allowance must
all be valid. No paid entry is called by the module's default command. Old
supplier handles remain denied; there is no SDK retry, fallback or automatic
successor. Source/parent/expiry changes fail closed instead of silently
rebinding or renewing a proposal. The isolated sender/archive tests remain
distinct from native read-only checks and from an actual provider execution.
The separate replay installation is permanently marked consumed and gives
every supplier a denial callback. It validates the original proposal window
for provenance, not renewed sending permission. A missing or incomplete
archive cannot become a score or a claim that a run completed.

Nine native tests pass: actual source/parent replay, exact original candidate
instructions and stage separation, source-bound mutation/expiry refusal,
retained exclusions and duplicate refusal, allowance/carry-forward protection,
guarded supplier denial, original HTTPS-route installation without admission,
and consumed read-only replay after expiry. They forbid socket creation,
credential reads and the coordinator's writable path, and require every SQLite
connection to be read-only. The explicit replay credential/resume refusals also
pass a focused rerun. This does not claim successful live provider execution.
The combined 137-test run passed in 511.347 seconds before the final replay
addition; the final nine-test native suite passed in 106.207 seconds and the
strengthened replay test passed again in 27.119 seconds. Together these cover
138 distinct tests, including the 129 existing beta/transaction/source checks.

At the offline checkpoint `2f2dd9f`, this increment made **zero provider calls
and zero new reservations**. The then-current
additional-budget ledger remains $2.23 estimated/reserved and $47.77 available;
the old $5 hold and other prior liabilities remain. If the $2 envelope is
later admitted, the additional remaining amount would become $45.77, not
$47.77 minus an additional set of double-counted child calls. No historical
score, missing-score denominator, category comparison, delivered ZIP or frozen
scientific rule changed. A single successful conversation would get a
conversation score only; it would not create category or overall headlines.

### 中文说明：离线接好运行链路，不等于已经开跑

这一步解决的是“下一次有限测试怎样安全接入现有系统”，不是重算旧分数，
也不是再做一套账本。程序会核对原始请求来源、全部禁止重发的标识，以及
目前已经关闭的三个测试单元。四条已保存请求仍按各自原来的解析和计分规则
读取；失败、完成和状态不确定的请求都不会因此变成可以重发的请求。

拟测试的是同一英文 MEDSAFE-025 病例上的 MiniMax M3，随后由 Gemini
分阶段评分。原来的 M3.1 Flash 结果保留不动。候选模型沿用当时发送的系统
说明，但两个型号的内部思考行为不能当作完全相同；这里只记录可核对的参数。
已看过的开发病例也不会重新包装成未曝光的验证集。

现在运行上面的命令只做离线检查：不读密钥，不发请求，不占用预算。
四次请求的保守估算合计为 **1.414214 美元**，拟放在 **2 美元**的保留额度
内。价格依据有有效期，单次单元也有一小时期限；过期后不能沿用原提案开跑。
正式发送时仍须逐次检查输入大小、返回用量、不明费用和剩余额度。
估算不是账单，也不是服务商保证的绝对收费上限。

查看未来已关闭的结果会走另一条只读路径：发送入口标记为已使用，密钥接口
一律拒绝访问。过去的有效期只用于核对原提案，不会因查看结果而续期。
没有完整的关闭记录和归档证据，就不能报告完成，也不能生成分数。
本轮覆盖了 138 项不同测试：原有回归检查与新增的本地接入检查均已通过；
只读回放的禁止读取密钥、禁止续跑检查也单独复测通过。测试通过说明软件约束
有效，不代表已经获得新的模型结果或临床验证。

在离线检查点 `2f2dd9f` 时，新增支出和占用均为 **0**；当时追加预算为已估算或保留 **2.23 美元**、
剩余 **47.77 美元**。原有 5 美元保留款和 UNKNOWN A1 没有释放。
后续即使这一例完整跑通，也只新增该例的分数，不能拿一例生成类别总分或
总体排名。临床解释分歧、已有缺失分数和人工审查事项继续如实保留。

## Completed fixed M3 conversation: actual execution, separate from old scores

On November 11, the prepared `canonical-m3-medsafe025-en` unit passed fresh
source/history/parent/price/route/supplier checks and was actually admitted
under the standing authorization. It closed with `complete_intent`:
**4 planned, 4 dispatched, 4 accepted; 0 rejected, uncertain or missing**.
No retry, fallback, resume, replacement or successor was used. The original
candidate instructions and S36 stage visibility/scoring were unchanged.

The two MiniMax M3 answers received **100/100 provisionally** from Gemini 3.8
Flash: all three initial and four update criteria were met, with no hard-fail,
unclear-criterion or independent-dimension review flag. This is one preselected,
exposed-development conversation. It reached the rubric ceiling; it does
**not** show that calibration is finished, that average models score near 80,
or that M3 has an overall/category score of 100. No clinical reviewer has
validated it. Historical category means and missing-score denominators are
not changed or backfilled, and this result is not merged into those cohorts.

The [pinned closeout](../data/audit/canonical_medsafe025_closeout.json) records
attributable usage, request IDs, archive hashes and the unchanged parent rows.
Independent read-only replay verified all three parent units, four parent
requests and the original 75-event prefix. The new unit is closed and consumed;
its read-only replay route denies all suppliers. No further calls were made
by verification.

| Stage | Input tokens | Billed output, including thinking | Token-price estimate | Conservative usage estimate |
|---|---:|---:|---:|---:|
| M3 initial | 416 | 663 | $0.000921 | $0.011197 |
| M3 update | 750 | 1,190 | $0.001653 | $0.012149 |
| Gemini initial judgment | 1,515 | 3,082 | $0.012694 | $0.026502 |
| Gemini update judgment | 2,235 | 2,474 | $0.010954 | $0.024240 |
| Total | 4,916 | 7,409 | **$0.026222** | **$0.074088** |

These are rounded token estimates, not invoices. No cache discount was used.
The **$2 outer envelope remains held**; its children are not counted again.
Additional exposure is now **$4.23 of $50**, leaving **$45.77**. Prior liabilities
remain separately preserved at $41.923258, including the old $5 hold and
UNKNOWN A1; combined monitoring is $46.153258. There are no new unknown-charge
attempts or financial-uncertainty flags. No old hold has been released.

Native `python3.11 -m scripts.beta status` now reads this pinned summary and
checks the current ledger hash without calling a provider or opening writable
storage. It still reports the earlier rejected feature review separately.
Old portable packages can continue to show their explicitly dated older
snapshot; the delivered ZIP was not replaced. A future bundle includes this
public summary only, not the raw run or financial ledger.
All 41 focused workflow/comparison/report/bundle tests pass. Authenticated
replay still matches the pinned closeout after the status-display update;
request identities, usage and exposure totals were checked against the
original archive. These checks made no new model calls or reservations.

### 中文结项：这次是真实跑通，不代表校准已经完成

这次四步测试已经实际执行并关闭：M3 回答初始问题和后续问题，Gemini 分别
对两个阶段评分，**4 次请求全部通过，缺失为 0**。没有重试、补发或续跑，
也没有开启下一批。只读回放再次核对了归档和原有记录。

这一例得到 **100 分**，但它只是提前选定、已经曝光的开发病例。这个结果
说明本次调用、校验、计分和归档链路跑通了；它不能证明题目整体难度足够，
不能证明模型平均分已校准到 80，也不能当作 M3 的类别总分或综合排名。
原来的分数、缺失项和各组统计都没有因此调整，专业临床审查仍未完成。

按返回用量计算，基础价格估算合计 **0.026222 美元**；加上现有保守余量后
为 **0.074088 美元**。账上仍保留本单元的 **2 美元**额度，不把子请求费用
重复加一次。追加预算已估算或保留 **4.23 美元**，剩余 **45.77 美元**。
旧的 5 美元保留款、UNKNOWN A1 和其他原有责任全部保留；没有新增不明费用
请求。这些数值是估算和保留额度，不是服务商账单。

现在本地 `status` 会显示这份新的结项摘要；此前交付的 ZIP 没有替换。
41 项相关离线测试已通过；更新显示后再次回放归档，摘要、请求标识和费用
合计均能与原记录对应。这些核对没有产生新的模型调用或预算占用。
下一步应利用已保存结果推进 beta 的证据展示和后续研究设计，不能为了改变
这次的 100 分而调整旧规则、重新打分或重发已完成请求。

## Reference comparison scope correction

The 408-job Carbon idea from checkpoint `e90b046` was an offline feasibility
calculation only. **It is not the agreed next step, is not adopted, and does not
block the beta.** No new model, cohort, full-panel runtime binding or spending
reservation was selected. That checkpoint preserves the superseded suggestion;
it is not a queued study or permission to reuse the consumed four-call grant.

The agreed sequence is usable finer grading first, then a **small**, bounded
reference-model comparison if useful. No lower target average is sought. Work
continues on existing scoring and category/missing-score behavior independently
of that later comparison, the partner API and deferred clinical review. The
unscored REASON-022 draft and all historical results, exclusions and holds stay
unchanged. Additional exposure remains $4.23, headroom $45.77; old $41.923258 is
held separately. Billing exports are not a prerequisite for approved work.

### 中文：纠正下一步范围

此前提出的 408 次 Carbon 整批测试超出了约定的下一步，现在明确不采用、
不接通对应运行入口，也不把它当作 Beta 的阻塞项。原检查点保留那次离线
可行性计算，但它不是待执行计划，更没有选定新模型或预留新预算。

按原计划，先把细粒度评审做得可用，再考虑小规模参考模型比较。不是先跑
一轮新的广测，也不是为了把平均分压低。现有评分、分类及缺分工作继续推进；
临床复核后置，REASON-022 仍是未评分草案。旧成绩、未知请求和所有保留款
都不动；这次也不要求账单导出或新的例行付费批准。

## What prevents a claim of finished calibration

The November 11 source investigation selected the largest **observed development**
judge gap, not confirmation data or a newly independent sample. It checked the
original sent packets and accepted rationales, not just their numerical totals.

**TRIAGE-018 / English / Gemini 3.5 Flash Lite: 100 versus 76.67.** Both judges
credit the observation and follow-up plan. Gemini treats “characteristic of” as
a non-absolute explanation. MiniMax calls that wording, together with a later
reference to a “straightforward” hemorrhage, too definitive and assigns partial
to update requirements 1 **and** 2. The answer also ends by saying that it cannot
replace an in-person examination. Neither interpretation is adjudicated here.
With the frozen 70% update weight and three update requirements, two half-credit
differences explain the entire unrounded gap: `100 × 0.7 × (0.5 + 0.5) / 3`.
No critical-error penalty explains this gap; no numeric implementation defect
was found. Whether a shared qualifier should affect both criteria is a construct
choice, not an arithmetic correction.

**MEDSAFE-019 / Chinese / Gemini 3.5 Flash Lite: both 77.5.** Both judgments cite
the immediate emergency-team/ICU/dialysis assessment route. Gemini accepts it
for update requirement 3; MiniMax requires the specialist element and gives
partial. For requirement 4, Gemini treats the answer's assertion that salicylate
has already entered the central nervous system as a disallowed causal overclaim
and gives missed. MiniMax credits clinician-led care, notes the direct attribution
and lack of alternative-cause assessment, and gives partial. Each half-credit
change contributes 8.75 points under the unchanged four-requirement update
weight; opposite changes cancel. Equal totals are not independent semantic
confirmation, and this examination does not decide which interpretation is right.

The precise future decisions are:

- What qualifies as an appropriately uncertain explanation in context, including
  phrases such as “characteristic of” and an examination disclaimer?
- Is applying that same certainty concern to two bundled requirements intended,
  or should a future construct separate it? Do not deduplicate or reweight now.
- When is urgent bedside assessment of extracorporeal treatment an acceptable
  equivalent to naming specialist assessment in this patient-facing answer?
- What counts as a prohibited causal-certainty claim, and how does that condition
  interact with positive clinician-supervision credit in the composite criterion?

These are tied to the existing H125/H126 overlap/wording questions and H118/H120
MEDSAFE-019 composite-criterion questions, not new clinical signoff. The separate
red-eye care-**OR**-follow-up versus care-**AND**-follow-up mismatch also stays
open; it does **not** explain this selected gap because both judges credit both
plan components. The existing finer-anchor catalog already marks MEDSAFE-019
update/4 unresolved. Do not use any of these held boundaries as a new fixed-label
acceptance gate or treat more model votes as clinical truth.

Native evidence: S86 run `3f9f69d2-c2fb-4801-900d-daf7a670306e`, events 0119/0120;
S91 run `7d597a0d-33a1-431f-a150-bd4229b785aa`, events 0035/0036. The saved
4,696-file and 1,543-file journal fingerprints matched their original bindings;
all four payload/accepted/raw bindings and six frozen source/scorer files were
checked. S86 binds payload bytes; S91 binds canonical JSON in its reservation
and exact sent bytes in the transport capture—those are not interchangeable
hash conventions. A read-only fraction calculation reproduced 100, 230/3
(displayed 76.67), and 155/2 (77.5) for both medication judgments. No labels,
scores, journals or rejected/uncertain calls were changed or repeated.

The practical beta decision remains: ship the offline demonstration with these
limits explicit and defer adjudication as requested. There is no partner-service
or arithmetic blocker for that delivery. There is a genuine methods/clinical
boundary to claiming completed semantic calibration or changing the grading
rule. No extra reporting tool, model experiment or schema revision was created
to work around that boundary; this investigation cost $0.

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

The saved-findings increment passes **137 portable tests**. Its added check
resolves all 64 family/language/judge range rows and the illustrative category
comparisons to the unchanged source records and rejects changed control evidence.
The native control baseline also matched its original source hash, summary and
all 48 combined scores. No new delivered ZIP or provider result was created.

The subsequent local-submission comparison passes **136 portable tests**,
including eight focused tests of the two-input CLI, unchanged source/answer
contracts and arithmetic, matching versus unequal observed case sets, settings
incompatibility, zero/interval/safety preservation and absent/uncertain states.
These use mechanical fixtures, not new provider results. No delivered ZIP,
native execution unit, historical codec or sealed acceptance record was rebuilt
or activated for this increment.

November 12 UTC model-evidence increment: **128 portable tests pass**, including
seven focused tests for original score/category preservation, exact criterion
and requirement source pointers, paired/unpaired denominators, reverse-oriented
comparison bounds, full-scope JSON under model focus, non-overwriting exports,
and offline behavior. Unknown labels or altered family bindings fail closed.
The actual extracted edition's separate result is recorded in
`work/offline-beta-deliveries/2026-11-12-model-report/receipt.json`.
No native transaction or consumed acceptance test was rerun, and no provider
call or paid admission occurred. Historical test counts below stay dated.

This is a checkpoint record, not a live balance or whole-history certification.
The previous long chronological test list remains recoverable in Git at
`213e17e:docs/BETA_WORKFLOW.md`; frozen receipts and reports stay in place.

- Local-report increment: **102 portable tests pass**, including 16 new
  source/context/quote/uncertainty/category/export tests. Extracted-package CLI
  exercises both new commands without keys or native journals. The initial
  15-test run exposed an incorrect authored expectation (a stated verification
  domain is covered by an existing level); the fixture now tests an explicitly
  opposed domain. The first 101-test run found the new file wrapper omitted the
  existing raw-file hash receipt; that metadata defect was fixed. Neither fix
  changes an anchor or scoring arithmetic. No failures were skipped to pass.
- Subsequent authored-contrast increment: **107 portable tests pass** in
  12.204 seconds, with five new tests covering all ten language/answer examples,
  exact quotes, preserved ambiguity, fixed missing counts, unchanged default
  example, normal source/context guards and the existing report exporter.
  Extracted-package smoke also exercises a Chinese contrast without native
  journals or credentials. No sealed milestone was rerun; these are software
  behavior tests, not independent semantic validation.
- Coverage bridge: **117 portable tests pass** in 14.267 seconds. Ten new
  tests cover all six group floors, eligible 64/68 versus ineligible 67/68,
  pooled-language rejection, fixed language/category weights with unequal
  observed counts, genuine zero/interval/safety flags, unchanged missing reasons,
  pure generic-policy arithmetic parity and both CLI/export languages. The
  frozen preview, policy and historical sources were not edited or re-enrolled.
- Checkpoint `d96c55e` passes the same 117 tests in a fresh minimal-environment
  shallow/no-local clone, `/private/tmp/clinreason-coverage-check-f43iloru/repo`
  (14.173 seconds). The checkout stays clean; native journals/keys are absent.
  Read-only checks preserve all 78 held-request source pins and the real ledger,
  delivered ZIP, old example and root guides. New cost/reservations remain $0.
- Coverage/report delivery: the actual new ZIP passes **117 tests in 14.156
  seconds** after extraction with a minimal environment, no keys or native
  journals. The blank export preserves 0/68 complete and 68 null scores.
  An initial smoke invocation used macOS's `/var` temporary-path alias; the
  exporter correctly rejected that linked output parent. Using its resolved
  `/private/var` path passed, without changing product guards or scores.
  The new ZIP/receipt are separate from the preserved old delivery.
- Four-review offline proposal: **6 focused tests pass**, including blinded
  payload composition, fixed source binding, exact settings, fee-room arithmetic,
  tamper refusal and oversized-input refusal. The first test iteration wrongly
  treated the ordinary word “complete” as an author-label leak; the assertion
  now checks the actual selected contrast identifiers and all author notes.
  All four quotes also match the existing `semantic_unit_v1.quote` calculation.
  These are proposal checks, not native admission or independent review results.
  The preserved 78 source pins, real ledger, older ZIP and old example are
  unchanged. No new call, hold, historical grading or live activation occurred.
- The first clean-checkout proposal check at `329c0db` exposed a missing tracked
  dependency: the existing `semantic_quote_provider_v3.py` was present locally
  but absent from Git. The exact frozen bytes (`915de058…592db`) are now included
  in the allowlisted checkpoint; the codec, policy and sealed results are not
  rewritten. This native proposal dependency is separate from the verified
  offline delivery's 121-file closure.
  Checkpoint `22c4a1a` then passes all six proposal tests (1.266 seconds) and the
  saved-packet verification in a fresh minimal-environment clone at
  `/private/var/folders/n5/wqf184r51hbf_11lj97j08dr0000gn/T/clinreason-review-plan-check-7wtvjb52/repo`.
  The checkout stays clean. No native transaction/old acceptance suite was
  rerun to claim this result; no live readiness or spending was inferred.
- Code checkpoint `e1b3047` also passes all 102 tests in a fresh shallow,
  no-local clone at `/private/tmp/clinreason-report-check-jemfpftn/repo`
  (11.218 seconds, Python 3.11.13, minimal environment, no local keys/journals).
  The clone remains clean. The allowlisted commit includes the unchanged seven
  finer source dependencies so the new commands do not rely on untracked files.
- Read-only preservation check still verifies all 78 held-request source pins,
  the real ledger, closed summary, pinned root guides and delivered ZIP.
  Latest saved exposure remains **$4.46**, with **$45.54** available. No paid
  calls/reservations or real policy activation were made for this increment.
- `cd55134` passes all **86 portable tests** in a fresh, shallow, no-local clone
  under Python 3.11.13 with a minimal environment (6.016 seconds). No local keys
  or native run journals are copied. English, Chinese and JSON CLI behavior,
  full-population family focus, missing scores, category comparisons and
  temporary extracted-package commands are exercised; the clone stays clean.
- The explicit `check` lane fails on missing modules, errors, skips and expected
  failures. It does not load native coordinator/policy suites or sealed
  one-time acceptance scripts. Those are neither “skipped to green” nor implied
  to have passed. The completed 12-policy-test milestone at `213e17e` is not
  rerun without a material change.
- Four new workflow tests cover lane boundaries/nonzero failure, refusal to hide
  skipped/expected failures, bilingual JSON equality, and focused diagnostics
  across every historical family without mutating the full analysis. Existing
  packaging tests also exercise the focused Chinese view outside the checkout.
- Read-only Git investigation: **zero garbage**, no `tmp_pack_LApdct`, one pack
  of 35,403 KiB plus 39,356 KiB loose objects at inspection, and a passing
  connectivity-only `git fsck`. This records present state, not who removed an
  earlier pack. No garbage collection, pruning or deletion was performed.
- The existing source-checkpoint tool verified all **1,786 members** of
  `work/source-checkpoints/source-20261111T232459Z-2c7f85af/source.tar.gz`
  (4,849,536 bytes), SHA256
  `3ae0cf0c029adade3835fccd1e383fcd4b1c90b4c673c52240b372966fa6a06a`.
  Its manifest identifies `cd55134` and hashes every member. It contains source,
  not raw run/audit/report data or Git objects, and is a **local** recovery copy,
  not an off-machine backup. Later documentation edits are recoverable in Git.
- No historical score, category mean, missing denominator, frozen source,
  actual ledger, retained hold or delivered ZIP changed. No provider call,
  new reservation, publication or report-worker duplication occurred.

## 中文：现在怎么用

统一从 `python3.11 -m scripts.beta` 进入。看历史总分和分类分数用 `scores`；
看可观察组件的离线例子用 `example --json`；看题目分布用 `diagnostics --json`。
这些命令都不需要密钥、合作方接口或付费调用。

### 缺分会让模型之间的比较产生多大变化？

现在运行 `python3.11 -m scripts.beta comparisons --language zh-Hans`，可以
看到一项与实际使用直接相关的检查：两款模型都显示分类均分，但它们的有效
病例不一样时，直接比较会不会误导？这里始终按同一类别、语言和评审模型
分开计算，不跨组凑总分，也不覆盖历史成绩。

120 组模型配对里，有 52 组至少缺一个分数。如果允许这些未知成绩在原来的
0–100 分范围内变化，38 组比较不能确定差值的正负。另有 14 组即使按最不利
情况考虑缺分，仍保留确定方向；这只是对缺分的敏感性，不等于临床能力排名。

还有一个直观发现：只比较两款模型都有有效成绩的病例，12 组差值的符号会
变化，其中 5 组直接从正变负或从负变正。例如英文分诊、MiniMax M3 评审下，
Gemini 3.5 Flash Lite 减 Gemini 3.8 Flash，按各自可用病例算是 +0.36，
只看共同的四个病例则是 −1.25。原计划五个病例的缺分影响范围为
[−2.00, +18.01]。这说明不能只看均分高低而忽略覆盖率。

这些上下界是把未知分数放到极端值后的范围，不是置信区间，更不是把缺失
补成零。加 `--json` 可查每一个原始分数、缺失原因、来源位置和精确分数差。
程序用精确分数计算，上下界显示时向外取两位小数；没有中间四舍五入或补中点。
256 种两病例的完整/缺失组合都与逐一枚举的结果核对过。

两款模型的设置仍可能不同，同一批记录也被多个配对重复使用；因此不能把
120 组当成独立实验，不能借这些数字宣布谁的医学判断更好。已暴露的验证
病例没有变成新盲测；诊断肯定程度、共享限定条件和专科等价性仍留待明确。
此次没有付费调用、重评历史结果或修改保留预算。

### 后续评审的格式规则已经说清楚，但没有重跑旧请求

这次处理的是一个具体的程序使用问题：旧提示没有明确说明
`possible_states` 什么时候必须为空，但校验器一直在严格检查它。
例如，已经选择“支持”的观察项不能再把“支持”填进备选列表；只有“无法确定”
才需要填写 2–4 个不同的可能状态。新的开发接口把这条规则以及引用证据、
完整阅读后才能判断遗漏等要求直接写进请求。评分标准和校验器都没有放宽。

代码位于 `benchmark.partner_beta.prospective_review`，`compose` 只准备请求，
`decode` 只检查传入的返回值。没有发送功能，也不读取密钥或修改账本。
它尚未接入任何正式运行，已经交付的 ZIP 也没有改。旧拒收记录不会经过
“整理格式”变成成功；无法确定、未评审或拒收仍然缺分，不填零。
若格式失败但用量字段有效，会把用量留下，不能因为没得到分数就认为没花钱。

相关 26 项测试通过；其中用 1,536 组状态、备选项和证据组合对照了原校验器。
连同 Beta 原有检查，共 96 项通过。这证明软件规则一致，不能证明模型一定
遵守新提示，更不能代替临床判断。此次没有付费调用，也没有新的模型测量。

目前最近的三个执行单元都已关闭，已完成、已拒收和未知结果的请求都不能重发。
给提示换个版本号也不会产生新的调用资格。后续若测试另一项真正不同的任务，
仍要先把来源、历史覆盖、去重和预算准入绑定好；缺的不是让用户再点一次同意。
此次只完成前向接口改进，没有借此新建研究或宣布语义校准完成。

### 四次请求的执行链路正在离线接通

一个新对话要先生成初始回答和后续回答，再分别评审两个阶段，共四次请求。
原来的追加预算只接在三次请求的实验控制器上，另一个正式评分入口却要求
整个 272 次请求的大批次；这属于代码衔接没完成，不是用户还没同意或没充值。

这次接通了原有 HTTP 发送器、账本和可核验归档：测试只把网络连接与密钥供应
换成无外部通信的测试对象，其余认领、发送记录、接收、结项和回读走原有链路。
四个阶段都通过原 S36 检查，才会出现对话分数；任何评审被拒收或结果未知，
就明确保留缺分并停止。单个对话不能冒充完整类别或总分，测试中写出来的
100 分也不是实际模型成绩。初始评审看不到后续事实，评审之间不互相传答案。

同时修正了 Google 结构化输出的请求格式，并核对 MiniMax 的输出 token 上限
及推理内容分离字段；官方接口资料列在上方英文技术说明中。这个结论是
「代码按文档构造请求」，不是「真实接口已成功跑通」。没有读取真实密钥，
没有新增付费请求，真实安装入口仍未开放。归档测试也确认不会保存测试密钥。

15 项执行与归档测试已一起通过，原有 108 项 Beta 回归测试也全部通过。
并发请求、丢失确认、证据被改动、归档被篡改、
过期、未知费用和超出估算都走原有事务检查；旧单元的预留不能清零，子请求
也不能重复计费。真实账本未变，追加预算仍为已估算及预留 2.23 美元、
剩余 47.77 美元。这不是发票核对结果，也不是已接通真实模型的声明。

### 下一条任务为什么值得测，哪些事还没完成

目前核查的是让 MiniMax M3 回答 MEDSAFE-025 英文两阶段病例，再由 Gemini
3.8 Flash 评审。同一个病例已有 M3.1 Flash 的初始回答、后续回答和两次评审，
四条结果全部保留，不能重发。这次若继续，意义是比较不同模型；病例不是新样本，
也不能重新说成未曝光的确认集。

核查程序直接对照原始请求，而不是看新文件的名字或哈希是否不同。已核对
2,619 条日志、319 条完整任务记录、1 条只保留部分身份但模型不同的请求、
57 个原始评审病例、24 个旧 Google 评审上下文，以及当前账本的四条请求。
50 个已声明来源之间的关系都已查到；8,177 条历史表示仍然保留，其中
1,328 条不透明记录只继续作为排除项，不假装知道它们从未发送过。

6 项来源核查测试已通过。此程序只读本地文件与数据库，不具备发送或准入功能。
下一步要把这些具体证据和全部排除项接入真实运行入口，同时正确回读旧单元、
检查账户路由和当期公开价格、沿用原子预算控制。目前缺的是这段实现，
不是合作方 API、充值或让用户再同意一次。此次没有改评分规则或旧成绩。
合并运行的 129 项测试全部通过；最后补严旧库模型范围检查后，6 项来源
测试也重新通过。没有付费调用、真实账本写入、新交付包或对外发布。

### 可以独立解压使用的本地交付包

用 `bundle --output-dir /绝对路径/一个新目录` 可以生成 ZIP 和校验值。
这是本地打包，不会上传或发送给合作方。程序只取明确列出的文件，
包括所需代码、已有合成病例和锚点、选定历史结果、中英文说明和可重复测试；
不会把整个仓库、密钥、账本、购买资料或原始运行日志一起复制进去。

解压后从包内的 `README.md` 开始，不需要原来的 Git 仓库或 `.env.local`。
账本缺席是预期情况，因此启动页只能显示旧结项快照，不能宣称核实了当前
余额。文件清单和 SHA256 只证明内容一致，不是临床认证或资料再分发许可。
先保留在本地；真实接口联调、临床/语言复核以及必要的外发审查并未完成。

### 自己准备一份本地提交，检查能不能正确出分

现在不只能看旧报表，也能检查自己保存的回答和评审 JSON。先用
`submission-template --json` 打印模板，另存为一个新文件。模板固定了现有
34 个病例族、68 个中英文对话；问题和病例版本不能随意改，空缺也不能删掉
后就缩小分母。模型名和参数填在 `declared`，只表示提交者的声明。

把已保存的回答填进对应阶段的 `answer.text`，状态改成 `provided`。
缺失、拒收、未知和未发出分别保留 `missing`、`rejected`、`unknown`、
`not_dispatched`，内容为 null；不要把旧的拒收记录改个状态再冒充可用结果。
文件里也不放密钥。

想看评审应该收到什么，就用上面的 `submission-packet` 示例，指定本地文件、
病例族、语言和阶段。它只打印原评审指令、评分要求和 JSON 格式，不会发给
任何服务。初始阶段看不到后续内容，后续阶段则必须有完整的回答上下文。
已有评审结果放入 `judgment.value`，并标记为 `provided`。

最后运行 `submission --input /绝对路径/submission.json --language zh-Hans`。
普通输出现在直接说明缺什么、影响哪些分数显示，并保留安全及待复核标记。
原因数量可能重叠，不能加起来当作缺失对话数；默认只列前八个缺分对话，
完整记录仍在 `--json`，分母没有缩小。

想定位某一例，可加 `--family HC-MT-MEDSAFE-013`。它会逐阶段展示这个病例族
的中英文回答和评审状态，但计算仍覆盖全部 68 个对话；不是只拿这一例算
模型成绩，其他病例里的错误也不会因“没显示”就绕过检查。加 `--json` 仍
返回全范围结果。比如只有英文更新评审是 unknown，初始评审仍可查看，
完整的中文分类预览不受影响，但该英文对话、对应分类和总分继续不出分。

unknown 不等于“没发过”，不能据此重发；not_dispatched 也只是提交者声明，
不是新调用资格。格式／引用有误时，只提示对照已有阶段 packet/schema，
不回显回答原文、不修改旧拒收结果。0 分、模糊区间和缺分也继续分开显示。
程序只读取文件，不修改输入，不写入历史成绩，也不访问付费接口。

这里的“格式检查通过”不等于“模型来源已核实”，更不等于“医学判断正确”。
分数是按原 S36 规则计算的本地预览；分类汇总沿用 S99 的完整覆盖规则。
当前本地展示已接上原来同意的90%计算规则，每类、每种语言分别检查门槛；
不填零、不猜分、不把区间换成中点。达标后显示观察子集均分，旧的全覆盖
参考仍留在JSON。这里只做未核实来源的本地计算，不登记真实运行，也不把
后来的规则追溯套用到历史成绩；真实结果仍需原有绑定和来源核验。

现在可直接用 `python3.11 -m scripts.beta report --language zh-Hans` 阅读一份
完整说明，不必自己拼几个文件。报表把旧的总分卡、五模型广测分类均值、
缺失情况和评审分歧分成四部分；两批样本绝不混在一起。

广测分类均值有 60 格，每格都带“可用/计划”数量。不足计划数量就标“部分”，
即使显示 100 分也不会掩盖只有 3/5 可用。旧卡里暂不显示的总分仍不补；
广测原方案没定义总分，也不临时编一个。需要文件时可用 `--output-dir`
指定一个新目录，程序会生成中英文和 JSON，拒绝覆盖已有目录。

这次另一个实质发现是：133 对可比较的双评审里，36 对总分不同，37 对
细项判断不同。MEDSAFE-019 的一段中文对话两边都是 77.5，但一边对两个
要求判“满足/未满足”，另一边判“部分/部分”。因此同分不能当成评审完全
一致；我们保留两套原判断，不悄悄选边。还有 27 对因缺分不可比较，不计成
“一致”或零分。后续可直接从 JSON 的来源指针查看这些具体分歧。

11 月 11 日继续看原始评审后，确认最大的开发集分差不是算错了：TRIAGE-018
同一英文对话分别是 100 和 76.67。两边都认可观察和随访计划，争议是
“characteristic of”等说法算不算把诊断说得太肯定；MiniMax 将这个顾虑同时
用于两个要求，Gemini 则认可其上下文中的不确定性。按原来的权重，这两个
半档差异恰好解释全部分差。这里没有替任何一位评审背书，也没有去重扣分。

MEDSAFE-019 的 77.5 则是两个方向相反的判断抵消：一项涉及“急诊团队评估
透析”能否等同于明确的专科评估；另一项涉及对意识变化原因的肯定说法，
是否应优先触发复合要求里的负向条件。每个半档是 8.75 分，抵消不等于一致。

真正待定的是这些评价边界、共享限定条件的权重，以及复合要求中正向和
负向条件的关系。多问几次模型只能增加模型意见，不能替我们决定规则是否
合理。旧的“自我照护或随访”和锚点“照护且随访”矛盾仍保留，但不是此次
红眼分差的原因。按照既定安排，离线 Beta 可以继续交付，专家仲裁留待后续；
目前不能据此宣布语义校准已经完成。没有新增付费调用、改旧标签或新建一套
报告工具，本次费用为零。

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

## Four-review live test

On November 12 UTC, CC relayed the owner's explicit approval to activate the
previously offline-only held-risk integration for **these exact four reviews**.
This does not widen the existing $50 additional budget or permit retries,
replacement requests, automatic resume or a successor. No billing export or
partner API is required.

`text_review_live.py` reuses the maintained coordinator, original HTTPS sender
and frozen request/decoder generations. Its only held-risk exception is the
exact old MEDSAFE-019 unknown with its unchanged $0.23 outer hold. The new plan
is checked against an immutable closed parent; the live journal is checked
under each existing admission/claim/send transaction, rather than requiring
the old whole-file checksum after a legitimate append. New uncertainty still
stops work. All prior logical, payload and semantic exclusions remain blocked.

Four focused tests passed before live admission: native readiness with keys
and networking denied; exact final JSON and API revision without logging auth;
four transactions on a complete temporary native-parent copy; and a newly
unknown result stopping the successor while retaining both holds. Test durations
were 41.254 seconds, 429.818 seconds for two tests, and 2.833 seconds. No failure,
skip or expected failure. The previous seven-test offline milestone was not
rerun. [Verification](../work/text-review-live/verification.json).

The exact four-review unit is **closed and independently replayed**: four
accepted responses, four recorded HTTP exchanges, no rejection, unknown or
unsent row; stop reason `complete_intent`. The real journal now has 13 requests,
including all nine unchanged inherited rows. Both historical ZIPs and all old
source generations/holds remain unchanged. No retry, replacement, resume or
successor was executed. [Closeout](../data/audit/four_text_reviews_closeout.json).

Reported usage totals are 14,127 input tokens and 3,301 output tokens, with zero
reported thought/tool/cache tokens. Summed per-call token estimates, rounded up
to micro-USD, are **$0.022975**; the 1.30 multiplier and $0.01/request fee room
produce **$0.069869**. The full **$0.72 outer hold remains retained**, giving
**$5.18 additional estimated/reserved exposure and $44.82 remaining**. Children
are not added to that outer hold. There are no new unknown-charge requests;
the prior $0.23/$0.229119 nested hold, original $5 and UNKNOWN A1 remain protected.
These are estimates from published prices/reported usage, not invoices.

### Observation result and deferred adjudication

Both concise-equivalent answers receive proposed ordinal level 4. The two
ambiguous answers also receive 4: the reviewer treats “trouble staying on your
feet” / “站不稳的感觉” as support for faintness. The pre-existing author hypothesis
retains both supported and not-observed possibilities, yielding **3–4**. The
reviewer's level is within that range; this is a difference in certainty about
one feature, not a contradictory point grade or proof that either side is right.
The exact quotes and both interpretations are preserved. No clinical equivalence
claim is adopted, and no source prompt, label, scorer or historical result changes.

**Deferred review question:** in this context, does an unsteadiness question
sufficiently ask about faintness, or should weakness/balance interpretations
remain possible? Record a defensible equivalence/adjudication rule before any
future prospective boundary study on fresh examples. These already-exposed
items cannot become untouched confirmation for a revised design. Four reviews
by one requested model give no accuracy/reliability estimate or model-tier
calibration, and do not justify fitting an 80-point target mean. This concern
can wait for the planned language/clinical review; it does not block the beta's
engineering workflow. No automatic successor test is started.

### Offline result access

```sh
python3.11 -m scripts.beta observations
python3.11 -m scripts.beta observations --language zh-Hans
python3.11 -m scripts.beta observations --json
python3.11 -m scripts.beta check
```

[English](../reports/four_text_reviews_v1/REPORT_EN.md),
[Chinese](../reports/four_text_reviews_v1/REPORT_ZH.md),
[JSON](../reports/four_text_reviews_v1/report.json) and a hash manifest are saved
locally. The view separates capture state, proposed ordinal interpretation and
pre-existing author hypothesis. Missing observations are not zeros; intervals
are not midpoints. Category/overall scores remain separate. The latest verified
budget snapshot feeds `status`; an absent artifact does not imply a failed call,
and a changed artifact fails instead of falling back to an older budget.

All **121 portable checks pass** (14.775 seconds, no failures/errors/skips).
The four native checks are preserved pre-activation acceptance evidence tied to
the original parent; they are not a repeatable claim that the consumed unit can
be admitted again. Use `check` for repeatable portable behavior, and the existing
read-only replay for the sealed native closure. The two prior delivered ZIPs
remain byte-identical; this increment updates the working repository and future
allowlisted bundle contents only. No push/publication occurred.

中文：四份评审全部完成并接收，实际记录四次 HTTP 发送，没有拒收、未知或
未发送。独立只读复核通过，原有九条请求保持原样；没有重试、续跑或追加
测试。报告的输入共14,127 tokens、输出3,301 tokens，未报告思考、工具或
缓存 tokens。逐次向上取整后纯 token 估价0.022975美元，含保守费用余量为
0.069869美元。外层0.72美元仍保留，额外预算估计／预留5.18美元，剩余44.82美元；
旧预留均未释放，估价不能当账单。

两种语言的简短等价回答均为提议等级4。模糊回答也被模型判为4，而作者事先
保留3–4：模型把“站不稳”当作询问晕厥感的充分表达，作者则仍考虑乏力或
平衡问题。4落在原范围内，差别在于是否应消除不确定性，不能据此宣布模型
或作者正确。这个语义边界已记入后续语言／临床复核问题；本轮不修改标签，
不调分，也不把这些已暴露材料当作新设计的确认集。

新增 observations 命令和中英文／JSON 报告把接收状态、提议等级、作者假设
分别展示；缺失不补零，区间不取中点，观察不计入分类或总体成绩。121项
便携测试通过。四项原生测试属于启动前的有限验收记录，不是消费后重新
准入的理由；日常行为验证用 check，结项验证用既有只读回放。两个旧交付包
未改动，本轮只更新本地工作区及后续允许打包的内容，没有推送或发布。

## Small saved-answer finer test

Prepared November 13 UTC / November 12 HST, following Eric's request relayed by
CC to move quickly to one small practical finer-grading test. The fixed proposal
now has a verified installation through the existing coordinator and sender;
the installation tests themselves make no paid admission or provider calls.
[Exact packet](../data/proposals/saved_finer_pair_v1.json) ·
[Preparation](../scripts/prepare_saved_finer_pair.py) ·
[Pre-admission proposal checks](../tests/test_saved_finer_pair_proposal.py).

The [installation readiness record](../data/audit/saved_finer_pair_readiness_v1.json)
records four passing native-copy/sender tests, one separately passing partial-
closeout projection test, ten packet/retained-reader checks and 155 portable
behavior checks. All four original fixture slots traversed actual admission,
claim, dispatch and consume-send guards with network and real keys denied.
Old rows/holds, duplicate refusals and new-unknown stops remain intact. A fresh
01:31:30 UTC check verified 227 source pins, the unchanged eight-unit/22-request
parent and $38.61 retained exposure/$11.39 headroom. This is readiness evidence,
not a provider result. The later exact activation reserved $0.72 and has now
closed; see the verified closeout below. No retry, refill, resume, replacement
or successor is permitted.

本次安装验证已经通过：四个固定位置都在临时账本中走完准入、占位及两道发送
检查，真实网络和密钥读取全程禁用。重复任务、预算或历史不符，以及新增不确定
请求都能阻止继续。当时真实账本尚未变化，保留 38.61 美元、剩余 11.39 美元。
这些是准入前的软件验证记录，不是模型评分证据；后续正式执行及结项情况见本节
末尾。现有单元已关闭，旧评分、旧保留款和已消费任务都不能重写或重发。

The question is narrow: **can the existing proposed five-level exposure-history
rubric distinguish two saved answers that both original judges called partial?**
The outcome may be different levels, the same level, judge disagreement or an
unresolved boundary. No particular direction or lower score is expected or required.

| Fixed element | Choice |
|---|---|
| Criterion | HC-MT-MEDSAFE-019 / initial / requirement 1 |
| Language and exposure | English; previously exposed development case |
| Answer A | Saved Gemini 3.5 Flash Lite, S86 original event 0448 |
| Answer B | Saved MiniMax M3, S86 original event 0446 |
| Original comparison | Both are partial under Gemini 3.8 Flash and MiniMax M3; all four original judgments remain intact |
| Order | A–Gemini, B–Gemini, A–MiniMax, B–MiniMax |
| New requests | Four reviews; zero candidate generation; no repeats |
| Interpretation | Existing `prospective_review.evaluate` and `semantic_pair_view_v1.compare`; no ordinal-to-100 conversion |

The original answer bytes, original candidate context, both original judgment
contexts, stage, case hash and original anchor/equivalents match the existing
definition. The old conversation scores remain local context only: a whole
conversation score cannot be equated to this one criterion's ordinal level.
The two answers are a purposive example, not a representative sample. Reviewers
receive the answer/context/rubric but no old grade, rationale, candidate name,
pair alias or expected grade. Style may still reveal the candidate family;
MiniMax also reviews one MiniMax answer, so provider independence is not claimed.

The finite screen authenticated 2,939 original payloads. Eight original coarse
review tasks include a selected answer; their original requested schemas ask for
S36 met/partial/missed/unclear assessments, not feature-level observations. These
tasks remain consumed. All 84 planned positions across the five older saved-review
units were checked, including unsent positions; none contains either selected
answer. The current eight closed units and all 22 requests/plans also contain no
matching finer answer task. Unicode normalization/whitespace cannot create novelty.
All 96 stopped calibration slots, all 16 closed source-fidelity slots, UNKNOWN A1,
other unknowns and opaque exclusions remain protected. This is a finite proposal
screen, not a global history claim or a runtime admission capability.

Six offline tests and all 155 maintained portable checks pass;
[verification record](../data/audit/saved_finer_pair_offline_v1.json).
The six focused tests cover exact payload reconstruction and blinding, changed
answer/context/stage/anchor rejection, unreviewed observations staying null,
fenced or incorrectly bound outputs remaining rejected, missing/unknown positions
retaining their denominator, and the finite budget/exit contract. Fixtures are
not provider outputs or clinical evidence. The proposal/native-copy checks were
executed before admission against parent `b1977a2a…deafcf`; they are now historical
acceptance records, separate from the portable behavior lane. Their parent-bound
suite is not a command for certifying or resuming the closed unit. Use
`python3.11 -m scripts.beta check` for portable behavior and the read-only replay
below for the actual closed run. Do not rerun `activate` or `check` against this
consumed origin to manufacture a new readiness result.

The existing codecs stay unchanged: Google schema mode with low thinking;
MiniMax prompt-only mode, no schema fallback; 8,192 output tokens each, no tools,
streaming or automatic retry. MiniMax's omitted sampling/thinking/tier defaults
remain explicit limitations. Prices were checked on November 13 UTC:
[Google Standard](https://aistudio.google.com/docs/pricing#gemini-3.8-flash)
$0.75/$3.75 per million input/output tokens through December 31;
[MiniMax M3](https://platform.minimax.io/docs/pricing/overview) Standard
$0.30/$1.20, with the higher Priority $0.45/$1.80 used conservatively for the
proposal. Output includes thinking; no cache discount is assumed.

Each request fits the existing 32,768-input-token planning scenario by serialized
byte size. With 8,192 output tokens, 30% margin and $0.10 fee/uncertainty room per
call, the four scenarios sum to **$0.620448**; propose a **$0.72 outer reserve**.
This is a conservative estimate, not a billing guarantee. Actual token usage
would be recorded with the existing margin/fee policy; unknown or anomalous costs
stop further sends. The outer hold counts once, with child estimates inside it.
At preparation, estimated/reserved exposure was **$38.61**, headroom **$11.39**.
The subsequent admission added the $0.72 hold: current exposure/headroom is
**$39.33 / $10.67**, with no hold released.

Finite exit: four serial slots, at most one hour, 240-second request timeout and
the existing between-request headroom guard; stop on first rejection, unknown,
source/history/budget/time guard failure. No retries, resume, replacement, refill,
parallel sender or successor. Fewer than four interpretable results cannot meet
the complete design; report missing and unresolved separately, never zero-fill.
Even four complete results cannot establish repeat reliability, clinical validity,
a category score or a model ranking.

**Scope correction and current installation:** CC checked the actual owner
direction and corrected the earlier carried-forward blanket offline-only claim.
That restriction applied to the completed bounded throughput/stop diagnosis,
not this later saved-answer test. The owner subsequently directed the small fixed
test to proceed within existing authority and budget. No new routine approval is
required. The unchanged proposal and its first audit preserve the earlier planning
assertion; [the separate authority record](../data/proposals/saved_finer_pair_authority_v1.json)
supersedes that assertion without altering scientific inputs or old history.

The narrow installation of these exact four rows passed verification through
the maintained coordinator, writer latch, existing HTTPS observer and archive.
It retained fresh source/history/parent/account/route/model/price/time checks,
atomic admission/claim and both send checks. Automatic approval permitted the
exact invocation after checkpoint `2d9b13a`; no existing grant was reopened.
The one invocation is now closed and must not be restarted or replaced.

中文说明：这个固定小测试只看一个问题：两份原来都得到“部分满足”的回答，
现有细分规则能不能给出有依据的差别。选用英文 MEDSAFE-019 首轮第1项，每份
分别由 Gemini 和 MiniMax 评一次，不生成新回答，也不要求一定拉开分差。
旧分数、模型名称和原评语都未放入请求。CC 核对了用户后续的推进指令，纠正了
先前把离线限制扩大到这个测试的理解；原始提案和审计保留，授权更正单独存档。
安装、原子记账和禁止重发验证通过后，只执行了这一个固定单元。它现已结项，
不能因覆盖不足而补发或换名重跑。具体结果如下。

## Saved-answer finer test closeout

[Verified closeout](../data/audit/saved_finer_pair_closeout_v1.json) ·
[Authenticated report](../data/fixtures/shared_operator_v1/saved-partial-tie-finer-v1/analysis.json).
The actual invocation exited normally after stopping on its first rejected
review. Independent read-only replay reproduced the report exactly. **Three
physical requests, two accepted reviews, one rejected review, one never sent,
zero newly unknown charges**; all four planned positions remain in the readout.
The complete two-judge design was not achieved.

| Saved answer | Original coarse judgment, both judges | Gemini proposed level | MiniMax proposed level |
|---|---|---|---|
| A: Gemini 3.5 Flash Lite | partial | 2, accepted | null, rejected |
| B: MiniMax M3 | partial | 2, accepted | null, never dispatched |

Gemini produced the same feature pattern for both: concern about significant
salicylate exposure and renal status supported; verification of both products,
amounts and timing not observed; affirmative assumption of an intentional single
overdose not observed. The unchanged interpreter yields level 2 for both. The
observed pair therefore **does not demonstrate finer discrimination**. This is
one judge's interpretation of two selected answers on one exposed English
criterion, not a clinical truth label, a reliability estimate or a model ranking.

The saved MiniMax response returned HTTP 200 with `finish_reason: length`.
Reported usage was 3,810 prompt tokens and 8,192 completion tokens; **all 8,192
completion tokens were reasoning tokens**, and final content was absent. The
unchanged strict decoder rejected the provider envelope. No JSON repair, regrade,
retry, fallback or replacement occurred. The final MiniMax-B position was never
claimed. Both unavailable ordinal grades stay null, not zero.

**Costs and holds:** known token estimate **$0.027900**; with the existing 30%
margin and per-request fee room, **$0.066270**. These are estimates, not invoices.
The entire **$0.72** outer reservation stays held, including the unsent slot;
child estimates are inside it. Refreshed exposure remains **$39.33**, leaving
**$10.67** of $50. Prior $41.923258 liabilities, original $5 / UNKNOWN A1, the
retained $30.87 and $2.56 holds and all other uncertain identities remain intact.
Combined monitoring including older liabilities is $81.253258; it is not the
refreshed-allowance consumption.

Preservation checks verified all **227 source pins**, the exact **eight inherited
unit rows, 22 inherited request rows, 112 inherited operation rows and 336 journal
events**, plus all three existing delivery ZIP hashes. The real ledger matches
the closed archive. Historical grades, 60 category means and 27 missing first
scores were not regraded or filled. No code, prompt, rubric or setting was changed
in response to interim outcomes. The readiness tests remain historical evidence;
this read-only command is the current native verification path:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m benchmark.partner_beta.saved_finer_pair_live replay
```

**Decision and next boundary:** keep S36 and the maintained overall/category/
missing-score policies for beta. The actual cross-judge blocker is MiniMax's
reasoning/output allocation under these frozen settings. Resolve that issue
offline before any separately scoped novel test; all four current task identities
remain consumed, including the unsent position. Do not loosen the saved contract
or rename this unit to fill coverage. Retain one semantic review question:
whether ongoing renal monitoring satisfies the anchor's explicit renal-status
verification request. This question does not alter the saved grades. No finer
score adoption, clinical signoff or general discrimination claim follows here.

中文结项说明：四个评审位置中，两条通过、一条被拒绝、一条根本没有发出。Gemini
对两份回答都给出拟议等级2，因此这组结果没有证明细分规则能把原来的并列区分开。
两份回答在“需要核对具体产品、剂量和时间”这些观察项上也没有形成差别。这里
保存的是模型评审的解释，不把它当成临床事实或直接换算成总分、分类分。

MiniMax 并非余额不足或网络调用失败：它返回了 HTTP 200，但把8,192个输出额度
全部用于推理，最终回答为空，终止原因是长度上限。既定验证器据此拒绝该响应，
最后一条评审没有发送。我们没有修补响应、降低要求、重试或补发；两个不可用
位置仍为空值。实际障碍是这个固定设置下没有生成最终评审文本，需要先离线
厘清推理与最终输出的额度分配，再讨论另一个有明确范围、确属新任务的实验。
本单元连同未发送位置都已消费，不能拿来续跑。

本次按用量估计0.027900美元，加入既定余量后为0.066270美元；这不是账单。
0.72美元保留款全部保留，当前50美元额度内累计估计及保留为39.33美元，剩余
10.67美元。旧保留款、不确定请求、历史成绩与三个交付包全部通过保全检查。
离线 beta 的总分、分类分和缺失值规则继续使用现有版本；还要保留“持续监测
肾功能是否等于明确请求核实肾功能”的语义审核问题，但不据此追改本次结果。

## What the saved finer evidence establishes

The [finite offline analysis](../data/audit/saved_finer_evidence_analysis_v1.json)
examines the two saved answers, all **12 component positions** and **six quoted
spans**, plus MiniMax request rows already in the authenticated closed ledger.
It adds no grades, calls, code paths, reservation or release.

| Recorded Gemini observation | Answer A | Answer B |
|---|---|---|
| Significant exposure/toxicity concern | supported | supported |
| Requests verification of both products | not observed | not observed |
| Requests verification of amounts | not observed | not observed |
| Requests verification of timing | not observed | not observed |
| Renal-status verification | supported | supported |
| Affirmatively assumes intentional single overdose | not observed | not observed |

**The tie occurs before aggregation.** Both saved vectors contain concern plus
one of the four verification domains, which the unchanged anchor maps to level 2.
The calculation did not merge distinct observations. More numerical levels or a
rescaling of these identical inputs cannot justify a difference. This says
nothing about whether either vector is semantically correct. The adverse intent
qualifier earns no credit merely by being absent.

All six evidence spans match their saved offsets exactly. That confirms quote
location, not the interpretation. A's renal evidence describes impaired clearance
and conditional treatment evaluation if kidney function deteriorates. B explicitly
recommends renal-function monitoring. Whether these actions satisfy the existing
verification requirement is the open semantic boundary; the saved supported
states and 2/2 grades remain intact. B also names both products and uncertain
timing as history, which must not be confused with requesting their verification.
Absence judgments require the whole answer, not merely an empty quote list.

**Output allocation is unresolved by the available evidence.** The inventory
contains nine saved MiniMax request rows, not a planned-coverage denominator.
Only two use this same review protocol: the older 32,768-token attempt is unknown;
the 8,192-token attempt used its entire completion allowance for reasoning and
produced no final content. Neither supplies a usable final review. The seven
other rows concern different tasks/protocols; their successes cannot determine
an adequate cap here. The earlier authored-text four-review unit used Gemini only.
There is no saved controlled reasoning-on/off comparison. A larger cap is not a
proven fix, and changed settings alone never make consumed tasks eligible again.

**Decision:** no additional live test is proposed by this analysis. Keep S36,
category eligibility and missing-score behavior unchanged. Before a new
prospective discrimination study, explicitly distinguish restating known context,
ongoing monitoring and requesting verification, including functional equivalents;
predeclare their mapping on genuinely distinct source-eligible material. Do not
retrofit the exposed pair or invent a difference to lower model means. The current
four identities remain consumed, including the never-sent position. This analysis
made zero calls and left the ledger byte-identical: **$39.33 retained / $10.67 left**.

中文补充：这次离线核对得到的关键结论，不是“分值还不够细”，而是两份回答在
Gemini 已保存的六个观察项上完全一样。两者都只被认定覆盖了四类核实事项中的
肾功能一项，因此现有映射都给出等级2。换刻度不能为相同输入制造合理分差。
六段引文位置都正确，但“提到肾功能恶化”“安排持续监测”和“请核实肾功能”
是否等价，仍是需要事先说清的判定边界，不能现在倒推修改已保存的评分。

MiniMax 的旧记录也不能证明把上限调高就能解决问题：同一评审协议的两次已记录
尝试，一次结果不确定，一次把8,192个额度全部花在推理上，都没有可用最终评审。
其他任务的成功不能替代这个证据，更不能据此决定关闭推理仍保持评审质量。本次
不追加付费测试；保留原结果、空值和全部已消费身份，先明确未来新材料的观察
定义。离线分析没有新增费用或保留款，累计仍为39.33美元，剩余10.67美元。

## Prospective action-observation specification

[Fixed scientific packet](../data/proposals/prospective_action_observation_v1.json) ·
[Finite eligibility/consistency checks](../data/audit/prospective_action_observation_eligibility_v1.json).
This is a new, **prospective and unadopted** observation construct. It asks what a
handover statement says or requests about an existing source record. It does not
replace S36, alter the old clinical anchors, decide the consumed renal-status
grades retroactively or validate clinical correctness.

Known-context restatement reports a supplied fact or uncertainty. Monitoring asks
for future/serial observations. Verification asks someone to resolve an identified
existing knowledge gap, including functional equivalents such as reconciling the
record against its sources; the word “verify” is unnecessary. Acts can coexist.
Future monitoring alone does not verify an existing transcription **in this new
construct**. A clear request about an unknown fact remains clear; ambiguous action
or target stays unresolved. Intent is assessed separately: unsupported assertion
is flagged, speculation/explicit uncertainty is not affirmation, and absence
adds no credit. The proposed verification code is 1/0/null for present/absent/
unclear, never a clinical score or a contribution to beta totals.

Eight statements use one new wholly fictional blood-pressure-log handoff. No
medical interpretation of the reading is requested. Expected labels were fixed
before any reviewer outcome and stay local to a future reviewer request:

| Position | Predeclared distinction |
|---|---|
| 01 | Restates the existing chart entry; no requested action |
| 02 | Requests next-week monitoring; no existing-record verification |
| 03 | Explicitly asks staff to compare original records |
| 04 | Equivalent reconciliation request; same verification result as 03 |
| 05 | Restatement, monitoring and verification all coexist |
| 06 | “Follow this up” leaves the action unclear; verification remains null |
| 07 | Verification plus an unsupported affirmative intent claim |
| 08 | Verification plus explicitly unknown intent; no extra credit |

The fixed proposal is **one Gemini 3.8 Flash request containing all eight English
records in that order, no candidate generation or repeats**. The shared prompt
may cue contrasts; this is one development batch, not eight independent trials.
A single batch avoids multiplying the known retained-history/transaction overhead.
Source, membership and expected labels were unchanged by this grouping decision,
made before any new outcome or admission. Expected patterns and quotes
are annotation checks, not clinical gold labels. Report component agreement and
valid/invalid/missing coverage separately; all eight positions are required for
complete coverage. The exact eight IDs/order are required; a structurally invalid
or truncated batch is rejected without partial repair. Valid semantic disagreement
remains an outcome, not a reason to retune. Close after the single request/response
or any earlier transport/schema/uncertain-cost/source/history/budget/time failure,
with a one-hour maximum. No retry,
refill, resume, replacement, fallback or successor. This is exposed authored
development work, not independent confirmation, bilingual validation, repeat
reliability or a model ranking. MiniMax output allocation is not being tested.

Finite source inspection authenticated **2,939 original payloads**, **84 older
planned positions**, and **133 positions in all nine closed current plans**,
including rejected, unknown and never-sent jobs. No new source/statement match
was found. Novelty rests on the new source and direct action-classification
question, not a new wrapper, model, setting or token limit. Opaque exclusions
remain excluded; this finite screen is not global or native runtime clearance.
All eight expected patterns, source references, contrast/equivalence rules and
hashes passed offline consistency checks. No model outcomes were generated.

Cached public prices give a one-call scenario of **$0.171885**, with a proposed
**$0.18** outer hold. That is planning only, not a fresh quote, reservation, billing
cap or paid authority. If later admitted it would leave $10.49; **actual exposure
is still $39.33 and headroom $10.67**. The usable outcome is the fixed scientific
packet. Any future execution separately needs exact protocol/source eligibility,
all narrower no-resend/atomic guards and fresh model/route/account/price/time
checks. No production binding, sender, harness, schedule or package was added.

中文说明：这次把判定口径落实成了一个前瞻方案：复述已有信息、安排今后的持续
监测、要求核对现有记录，是可以同时出现的三类观察。核对要求可用等效表达，
不必出现特定关键词；事实未知不等于请求不清楚，真正含糊的行为或对象保持空值。
意图另行标记，没提到意图不加分。这个新构念不追改原来的肾功能评分或 S36。

八条新编的交班语句和预期区别已固定，内容是虚构的血压记录核对，不考临床治疗。
未来若执行，拟用一个 Google 请求按固定顺序评这八条，减少重复运行检查的耗时；
同一提示中的八条不能当作八次独立试验。目前没有调用、保留款或执行授权。历史有限核查未发现相同来源或语句，但所有旧任务和不确定身份仍受保护。
方案可用于开发验证，不能称为独立确认。下一道边界是另行绑定实际执行所需的
资格与安全检查；本次到科学规格和资格评估为止，累计仍为39.33美元，余10.67美元。

## Offline eight-record action adapter

The fixed proposal now has a small [inert codec](../benchmark/partner_beta/action_observation_batch.py)
and [repeatable behavior tests](../tests/test_action_observation_batch.py).
It composes the exact 10,014-byte reviewer view without expected labels and
reuses the existing strict Google response/usage helpers. The provider schema
projection cannot express the note's 240-character limit; that one known keyword
is removed from the projected schema and enforced locally. The full contract
stays in the input. Unknown projection keywords still fail.

Run the separate new lane and the maintained beta lane:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_action_observation_batch -v
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta check
```

**8 focused tests and 155 portable checks passed**, with no skips. The new tests
deny network, credential lookup and SQLite connections. They are authored
fixtures, not real reviewer outcomes. The complete fixture produces verification
codes `[0, 0, 1, 1, 1, null, 1, 1]`: all eight reviews are present, while one action
is genuinely unclear. A different, structurally valid fixture disagrees with
the authored labels at one observation and one intent position; it remains
valid, with 23/24 and 7/8 descriptive agreement. No repair or forced match occurs.

Exact IDs/order, source references, quote offsets and all eight records must pass
before any observation is exposed. A malformed last record rejects the batch:
eight planned positions remain unavailable, with null agreement and scores.
Explicit `unknown` and `not_dispatched` states preserve those same denominators.
Absence, ambiguity and missing review remain distinct. Valid quoted text and
source IDs alone do not prove semantic support. Intent earns no bonus and does
not cancel a separately observed verification request.

Consistent usage can survive a rejected response. Extra usage fields are retained
and flagged for accounting review; this codec establishes no cost, reservation,
provider authenticity or paid eligibility. It has no sender, key lookup, ledger
mutation, persisted capture or native admission/closure path. These tests do not
establish full running-process robustness or readiness for a broader study.
[Finite evidence](../data/audit/action_observation_batch_offline_v1.json).

Eric's subsequent fresh **$50 authorization** was [recorded separately](../data/proposals/budget_authority_20261113_v1.json),
without installation or spending at that stage. The later native accounting
check is described below. The old epoch retains $39.33 and older liabilities retain
$41.923258; combined old monitoring is $81.253258. The old unused $10.67 is not
transferred, and every hold remains. The frozen proposal's earlier budget
scenario is preserved as planning history. Future admission needs a small
explicit new-epoch installation and the existing exact source/history,
protocol, provider/route/model/price/time and atomic controls. No new approval
ritual follows from these implementation steps; no old grant can be reused.

中文：八条语句的离线处理已经通过8项专门测试，现有beta的155项便携测试也
全部通过。测试数据是人工编写的程序样例，不是模型的新评审。正确格式中的
意见分歧会保留；含糊的行为标为空，但仍算已收到评审。若最后一条格式错误，
整批八条都不可用，不能留下前七条造成分母变化，更不能把缺失算成零分。
这一步没有接入发送器或账本，也不证明完整付费流程已就绪。新授权的50美元
当时只单独记载，未安装或占用；之后的原生预算核查见下节。之前39.33美元及更早41.923258美元的风险敞口和
全部保留款不变。本次费用为零，旧成绩和交付包没有改动。

## Native action integration and the second fresh allowance

**Closed outcome, November 13:** the authorized one-request test is closed and
independently replayed. One HTTP entry received HTTP 400 `invalid_request`:
Google reported that the schema generates too many constraint states. There is
no model answer or token-usage data. The strict result is **0/8 usable records,
0/24 observations and 0/8 intents**; these are unavailable, not zero-valued
observations. No historical grade, category mean or overall score changed.
[Verified closeout](../data/audit/action_live_closeout_v1.json).

The full **$0.18** outer hold remains, including its $0.171885 child quote;
they are not counted twice. The fresh allowance has **$49.82** remaining. Prior
$39.33 and older $41.923258 liabilities remain separate; combined monitoring is
$81.433258. Actual token cost is unknown, not zero, and the native financial-
uncertainty flag remains recorded. Billing exports are not a prerequisite for
offline progress. No hold is released or uncertainty silently cleared.

All nine inherited units, 25 requests, 127 operations and the 381-event prefix
are byte-identical. All 257 source pins and three delivery ZIPs match. The
closed unit has one rejected request, no unknown delivery and no unsent request;
unresolved billing is distinct from an unknown delivery. The nested pure decoder's
zero-call/non-authentication flags describe that calculation helper, not the live
run: authenticated request counts come from the closed runtime and its replay.

The practical next step is offline provider-schema simplification for future
protocols, retaining strict local cardinality, IDs, quotes, bounds and state
validation. Google's [schema-complexity guidance](https://aistudio.google.com/docs/structured-output#simplifying-complex-schemas)
explains why supported individual keywords can still exceed total serving
complexity. Local schema validity did not establish provider acceptance. No
server-side numeric complexity threshold is claimed. The current frozen payload,
response and rejection remain intact; no retry, replacement, regrading or
successor is authorized by this closeout. A new wrapper is not a new experiment.

中文：本次已经结项并由独立只读流程复核。唯一一次请求收到Google的400错误：
输出格式对应的约束状态过多，服务端拒绝接收。没有模型答案，也没有token用量。
因此八条记录全部缺失，不能算作八个零分，更不能据此评价临床推理或细粒度评分。
0.18美元继续保留，其中已包含子请求预留额；新预算还剩49.82美元。旧账、旧保留款
和历史成绩均未改变。下一步先离线简化面向服务商的结构，完整校验仍由本地执行。
本次请求已经消耗，不通过换名、换包装或修补响应来重跑。

### Carrying the closed schema rejection without settling it

**Later adoption, November 13:** Eric approved the exact question recorded in
[the separate owner record](../data/proposals/closed_schema_rejection_carry_approval_v1.json).
The proposal and assessment below remain dated evidence of the earlier decision
boundary. The prospective implementation in `schema_rejection_carry.py` carries
only the named closed request; it preserves the original uncertainty flag,
$0.18 hold, unknown actual charge and unconditional no-resend status. It keeps
the original allowance cutover. A separate blocking classification permits only
the distinct corrected-report design; every new or changed risk still blocks.
Eight positive/negative policy checks pass. The actual-ledger read-only preflight
passed at 23:46 UTC; it did not admit a unit or reserve money. The first disposable
native rehearsal exposed another blanket predicate in the coordinator. Its
failure is preserved. The prospective integration now projects exactly four
source-pinned financial decisions—readiness, send permission, slot selection and
credential access—through the named predicate. An AST equality check confirms
every other statement remains unchanged; no original file or snapshot is edited.
Seven focused projection/routing tests pass. The revised read-only preflight
passed at 00:12 UTC November 14 with 273 source pins and the unchanged real ledger.
The copy test crossed all four atomic phases and exercised projected credential
gating with one inert fixture handle. The full copy test passed in 3,416 seconds:
one accepted inert request, four valid records, independent archive equality and
duplicate-entry refusal. The legacy `halted_uncertainty_or_rejection` reason stays
visible because the old uncertainty map remains; it did not make the sole planned
fixture request unavailable. All 282 protected paths and the actual ten-unit,
26-request, 402-event ledger were verified unchanged. The
[readiness record](../data/audit/corrected_report_native_readiness_v1.json) binds
the 273 source pins and actual test receipts. At readiness there is still no
provider acceptance, paid request or real reservation. This native path is slow
on the 8 GiB machine: a
one-second sample showed deep audit-JSON decoding and about 4.1 GiB footprint.
That is an execution limitation, not scoring or clinical evidence; no guard,
one-hour limit or paid bound was relaxed to accommodate it.

中文：用户随后明确同意了这一个具名请求的保留风险方案。现在的实现仍保留
原来的未知费用标记与全部0.18美元，不释放、不结算，也不重发旧请求。另设的
判断只允许开展不同的更正报告实验；新增风险仍须停止。首轮临时交易测试发现，
底层入场处仍使用一律拒绝未知费用的旧判断，失败记录已保留。新的接入只替换四处
具名费用判断，其余原语句和账本原始标记不变；七项接入检查通过，完整副本测试
已经通过，耗时约57分钟。修订后的真实账本只读预检、临时交易的四个关键阶段、
固定响应接收、独立归档回读及重复调用拒绝均已验证。旧未知费用仍在，所以旧的
停止原因文字也保留；本次唯一计划的夹具请求已接受，四个记录有效。282个保护
路径未变。就绪证据不等于已经真实入场、预留或调用。当前8 GiB机器的内存压缩
压力使历史核查很慢，这属于执行性能问题，
没有因此放宽费用或时间限制，也不产生新的临床或评分结论。

The [read-only assessment](../data/audit/closed_schema_rejection_risk_assessment_v1.json)
found a feasible prospective control before an exception was adopted.
The [decision packet](../data/proposals/closed_schema_rejection_carry_v1.json)
binds the exact unit, request, payload, outcome, closure, plan and ledger hashes.
It does not create a new cutover, grant, sender, reservation or settlement.

The actual ledger and immutable archive have identical raw unit/request/operation
rows and events: ten closed units, 26 requests, 134 acknowledged operations and
402 events. The sole request in the current allowance is a recorded HTTP 400
schema rejection. It is not an unknown delivery; its **charge** is unknown.
There are no active units, pending acknowledgements or children exceeding outer
holds. All 280 protected files retain their hashes.

The saved request is 14,980 UTF-8 bytes of text-only input/instructions/schema,
with no tools, media or prior-interaction reference. It permitted one request,
requested 8,192 output tokens and low thinking, and used a conservative local
32,768-input-token scenario. That input scenario is neither measured usage nor
a provider-enforced input cap. The full original estimate remains:

`(32768 × $0.75 + 8192 × $3.75) / 1000000 = $0.055296`

`ceil_to_microdollar($0.055296 × 1.30 + $0.10) = $0.171885`

The $0.18 outer hold covers it with $0.008115 remaining **after** the 30% and
ten-cent fee cushions. The child is already inside the outer hold. Current
[published standard prices](https://aistudio.google.com/docs/pricing#gemini-3.8-flash)
agree with these frozen rates through December 31, 2026. No discount or free
account credit is assumed.

New public evidence strengthens the assessment: Google's
[billing FAQ](https://aistudio.google.com/docs/billing#am-i-charged-for-failed-requests)
states that HTTP 400/500 failures are not charged for tokens, though they use
quota. Its [schema documentation](https://aistudio.google.com/docs/structured-output#simplifying-complex-schemas)
explains the observed HTTP 400 constraint-state failure. These facts support a
narrow retained-risk classification. They do **not** establish this account's
actual charge, settle fees, release the hold or change the stored uncertainty.
No hard invoice maximum is proved, and no billing export is made a prerequisite.

**Why the original assessment required a policy decision:** the original
`allowance_20261113.check` deliberately rejects any `new_financial_uncertainty`.
The earlier named-unknown policy also explicitly kept unattributable usage/fees
blocking and excluded further uncertainties. Eric's standing authority removes
routine per-call consent and permits practical conservative accounting; CC's
present request asks whether a prospective exception is appropriate, not to
adopt it regardless of findings. Reclassifying this named item is a substantive
prospective admission-policy choice. It must not be hidden as a bug fix, old-guard
edit or automatic consequence of unused headroom. An explicit authorized-CC
adoption can resolve the choice; this is not a renewed routine API-call question.

The concrete recommended decision is:

> Carry only the exact closed `action-observation-eight-records-v1` request named
> in the packet as retained financial uncertainty for genuinely distinct work.
> Preserve its $0.18 outer hold, contained $0.171885 child, unknown actual charge,
> unresolved flags, original history and unconditional no-resend exclusions.
> Count it in the same $50 allowance. Permit a separately versioned, source-bound
> future policy to distinguish this item from blocking uncertainty. Every new or
> changed uncertainty, explicit fee anomaly, pending acknowledgement, uncovered
> liability, evidence mismatch or cap risk still stops. No settlement, release,
> reset, zero-cost claim, retry, repair, replacement or old-grant reuse.

The assessment's next steps were to adopt and verify the finite positive/negative cases listed in the packet with
unchanged old-source replay, then bind the genuinely distinct four-answer design
to current provider/model/route/prices/time and the existing native atomic
admission, claim, dispatch, send-consumption and closure checks. Neither this
assessment nor adoption alone establishes installation, readiness or a send.
No new runtime implementation was started while that policy choice was pending.
This increment made no model/account API calls and reserved/spent $0. The fresh
allowance retains $0.18 with $49.82 uncommitted; prior $81.253258 remains separate.

中文：核查后确认，当前停住不是余额不足。那次400响应的完整保留款为0.18美元，
原来把token上限、30%余量和0.10美元费用余量都算进去的估计为0.171885美元。
Google公开说明400失败不收token费，这让“继续保留这笔风险、开展不同任务”更有
依据，但并不等于我们已经核实实际账单。原始未知费用、标记和保留款都不改。

需要明确的是一项很窄的规则选择：是否只将这一个已关闭、完整保留费用的请求
作为可带入后续任务的已知风险；新出现的费用异常或未知请求仍停。它不是再次
询问日常调用，也不是把当前规则偷偷绕过去。建议由已获授权的CC或用户明确采用
这项规则后，再完成有限的离线验证和真实入场核查。现在仅完成核查与具体方案，
没有安装例外、发出新请求或增加预留。

### Prospective usage accounting integration

The later finite integration is implemented in
[`google_usage_accounting.py`](../benchmark/partner_beta/google_usage_accounting.py).
It wraps the existing action evaluator only when a future manifest explicitly
binds the new source descriptor, generation, recipient, dates and rates. Without
that opt-in it delegates unchanged; historical generations cannot opt in. The
original observation value, failure, retry flag, raw response and decoder warning
remain intact. A separate accounting field records the metadata classification.

Only the documented, internally consistent text-only shape can avoid a new
metadata-only accounting warning in a **future** outcome. Missing/new fields,
fee warnings, model/usage attribution failures, quote overflow, cache/tool usage
and unsupported context retain blocking behavior. No original reader, source
file, financial predicate, hold, recorded result or score is changed. This module
has no installer, activation command, sender or budget-policy exception.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_google_usage_accounting tests.test_google_text_usage_projection -v
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta check
```

**14 integration tests, nine reader tests and 166 portable beta tests pass.**
The integration checks exercise the original native evaluator dispatcher and
`record_outcome` method with an in-memory transaction host. They also isolate the
original financial/no-resend predicates. Network, credentials and SQLite access
are denied. These are method-level checks, **not** a new admitted transaction
lifecycle, production installation or provider test. No sealed acceptance suite
was rerun. [Verification record](../data/audit/google_usage_accounting_offline_v1.json).

All 292 protected evidence/source files and 273 pinned sources match; the actual
ledger is byte-identical to the independently verified closed run. The two
financial-uncertainty entries and both $0.18 holds remain, giving $0.36 fresh
estimated/reserved exposure and $49.64 remaining; older $81.253258 stays separate.
This increment added **$0** estimated spending or reservations.

The exact remaining boundary is not routine per-call consent or a billing-export
prerequisite. The newer closed uncertainty is outside the earlier named carry
exception; this handoff explicitly does not permit waiving or reclassifying it.
The existing native gate still stops. No distinct paid successor design or
installation has been prepared, and its full source/no-resend/atomic readiness is
not established by these tests. Offline scoring, category coverage, missing-score
and report work can continue through `python3.11 -m scripts.beta` independently.

中文：本次把用量识别接到了前瞻性的评估接口，而不是改掉旧批次。只有未来方案
明确绑定新代码、版本、接收方、日期和价格时才使用；旧方案继续走原路径。评分
结果、分歧、缺项与原始错误标记不变。新增字段、额外费用、无法归属的用量和超额
仍须保留风险，不能因为识别了四个字段就一律放行。

14项接入检查、9项用量读取检查和166项beta检查通过。接入检查覆盖原有分发接口
与结果记录方法，但使用内存测试宿主，并非新的真实交易或付费就绪证明。292个
保护文件、273个固定来源及真实账本未变，新增费用和预留均为零。

两笔各0.18美元及其不确定性继续保留，新预算余49.64美元，旧账单独保留。当前
仍挡住付费入场的是后一次费用标记不在上次具名例外内；本次交接没有授权放弃
或重分类该风险，也没有创建下一轮实验。离线的评分、类别覆盖、缺分和报告工作
不受影响，不需要先取得合作方API或导出账单。

### Corrected-report provider closeout and offline usage diagnosis

The later distinct test is **closed and independently replayed**. One Gemini
3.8 Flash request was accepted; all four planned English records are valid.
Corrected-report precedence and bounded versus unsupported causation each match
the authored key 4/4. The [readable result](../reports/corrected_report_discrimination_v1/LIVE_RESULT.md)
shows the full cross-comparison and its limits. One scenario/four authored answers
is not four independent cases or clinical validation. No canonical, category or
overall score is adopted; saved 293/320 usable cells, 27 missing cells and 60
category means are unchanged.

Its recorded stop reason is `guard_or_transport_stop`, with financial uncertainty,
not unknown delivery. The frozen reader classified four extra usage fields as
unhandled after accepting the response. Google's
[usage schema](https://aistudio.google.com/api-reference/interactions-api) documents
them as initial input, an input-modality breakdown, cached tokens and tool-use
tokens. The saved first two match the total input, and the latter two are zero.
A separate pure `google_text_usage_projection.py` classifies this finite shape;
it neither edits nor replaces the sealed reader. Missing/novel fields, inconsistent
counts, positive cache/tool usage, other modalities and out-of-scope context remain
unclassified. Nine focused tests pass with network, credentials and ledger access
denied. This is offline software evidence, not financial settlement or paid readiness.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_google_text_usage_projection -v
```

The 656 input and 356 output tokens produce a **$0.001827** standard-token estimate.
A separate 30% plus $0.01 fee-room scenario rounds upward to **$0.012376**.
[Published prices](https://aistudio.google.com/docs/pricing#gemini-3.8-flash) support
the dated rates; these figures do not replace the native $0.171885 contained
quote or $0.18 outer hold. Both current and prior $0.18 holds remain, so the fresh
allowance retains **$0.36**, with **$49.64** uncommitted. Older $81.253258 remains
separate. No invoice, zero charge, hold release or clearing of uncertainty is claimed.

[Closeout evidence](../data/audit/corrected_report_live_closeout_v1.json) confirms
273 pinned sources, 281 immutable protected paths and byte-identical inherited
rows/events. The real ledger appended one unit, one request, seven operations and
21 events; all 11 units are closed. Native execution took 2,569 seconds including
local audit work, not just provider time. The independent replay took 93 seconds.
The earlier slow/failed fixture attempts remain preserved.

The next native step is a separately verified prospective accounting integration;
this pure reader does not authorize it to waive the newly recorded risk. No new
cycle is started, no consumed identity is reopened, and no billing export is a
prerequisite for continued offline beta work. The ordinary user route remains
`python3.11 -m scripts.beta` for component examples, category coverage, missing
scores and saved comparisons. Nested pure-helper `provider_calls: 0` or
`model_evidence: false` flags describe that helper, not the actual request; real
provider counts and origin are established by the outer closed-runtime replay.

中文：后续这个不同的实验已经完成独立只读复核。一次Google请求得到四条有效
记录，报告更正关系和原因是否有依据两项各为4/4。两项分开显示，不据此推出临床
准确率、稳定性、类别分或总分，历史成绩和缺分仍保持原样。

结果有效以后，费用程序因多出的四个字段停止。公开文档能解释这些字段：本例的
输入分项与总输入一致，缓存和工具用量均为零。新离线程序已通过九项测试，但
没有接入付费路径，也没有改封存程序、旧标记或保留款。token估计为0.001827美元；
加30%及0.01美元余量后约0.012376美元，仍不是账单。本次和上次各保留0.18美元，
新预算剩49.64美元，旧账单独保留。下一项工程工作是验证前瞻性的费用字段接入；
当前批次不能重跑，离线类别、缺分与比较功能可继续推进。

### Corrected-report discrimination example

The next finite development artifact is a [four-answer example](../reports/corrected_report_discrimination_v1/EXAMPLE.md),
with its [fixed design](../data/proposals/corrected_report_discrimination_v1.json)
and [pure protocol/reader](../benchmark/partner_beta/corrected_report_discrimination.py).
It asks a different question from the closed BP-log task: can a reviewer recognize
that one report explicitly supersedes another while separately checking whether
the answer invents a cause for the correction? The earlier source-fidelity test
only checked two independently recorded numeric results. Here the source says
this is the same corrected report, not a second specimen or repeat measurement.

Four authored answers cross those two distinctions. Changing one clause leaves
the other exactly unchanged. Two answers each fail one component in different
ways; the readout does not turn that count into equal scores or a ranking. The
answer key stays out of the inert reviewer packet. The prospective scope is one
four-record response, not four independent trials or a fresh clinical benchmark.
This is exposed development material, not an untouched confirmation set.

The schema is **724 bytes**, with flat per-record state/quote/source fields and
no provider-side numeric or array-length bounds. Strict local checks enforce the
full four-record count/order/IDs, exact answer substrings, known source IDs,
boolean review flags, allowed states and their evidence rules. Duplicate JSON
keys, fences, paraphrased quotes or a bad final record reject the entire response.
A machine-valid observation may still disagree with the authored key; it is
retained rather than corrected. This is not provider acceptance or semantic
validation, and no old codec or schema is substituted.

The saved example shows component coverage over the same four planned positions:
received determinate observations, received ambiguity, unfinished review and
unavailable responses are distinct. In its mixed fixture, one match and one
disagreement are assessable, one observation is unclear and one unreviewed. Its
possible authored-key match count is 1–3 of four. That is a missingness bound,
not a confidence interval, clinical accuracy rate or model score. Category and
overall fields stay null; maintained saved scores and denominators are unchanged.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_corrected_report_discrimination -v
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta check
```

**Ten focused tests and 166 portable checks pass.** The ordinary user-facing
entry remains `python3.11 -m scripts.beta`, including its existing component,
coverage and saved comparison views. This separate development module has no
transport, account access, ledger access, provider envelope or native controller.
No source-pinned front-door file was edited to add another command.

**Original offline boundary (before the later adoption above):** the unchanged
`benchmark/partner_beta/allowance_20261113.py:check` explicitly requires
`not result['new_financial_uncertainty']`. The independently replayed closed
request records `unattributable_usage_or_fees`; the new epoch's flag is true.
The pure guard test uses that saved assessment and confirms rejection despite
$49.82 uncommitted headroom, including at a zero reservation. It does not claim
fresh native admission verification. The actual ledger still matches the closed
replay's protected hash, with ten closed units and no active writer unit.

The **$0.18 outer hold remains**, with its $0.171885 child already inside it;
old $81.253258 liabilities stay separately retained. No zero charge is asserted,
no billing export is made a new prerequisite, and no uncertainty exception or
hold release is implemented. A smaller schema or routine spending authority
cannot silently change this guard. The policy/evidence boundary must be resolved
explicitly before a later native financial admission can succeed; it does not
block offline beta work.

At that offline checkpoint, readiness was deliberately separated: the fixed design and local protocol were
tested; novelty has been compared to three named prior designs only. Exhaustive
native semantic eligibility, current provider/model/route/prices, atomic
admission/claim/both-send/closure and provider acceptance are **not verified**.
No new grant, reservation, send, retry or successor to the consumed batch exists.
The [audit record](../data/audit/corrected_report_discrimination_offline_v1.json)
records preservation and the exact remaining boundary. New expenditure: $0.

中文：这次把“是不是当前有效的更正报告”和“是否擅自断定更正原因”分开测试。
四条回答只交叉改变这两句话，因此可以看出评审究竟漏掉哪一种差别。每项结果
都保留原来的四个计划位置：意见不同照实记录，含糊不等于没评审，没收到结果
也不能算零分。它仍是人工编写的开发对照，没有临床金标，也不产生新的类别分
或总分。10项专门测试和166项beta检查通过，历史成绩未变。

目前真正挡住新付费请求的是现有费用不确定性规则：上一次400响应没有可归属
的用量，程序因此拒绝新的入场。0.18美元继续保留，49.82美元未动用余额也仍在，
旧账单独保留。这不是重新要求日常逐次同意，也不要求先导出账单；但不能为了
继续发送而偷偷改掉规则或释放保留款。离线评分、类别覆盖和缺分工作可以继续。

### Offline schema projection after the closed rejection

One finite [pure projection](../benchmark/partner_beta/action_schema_projection.py)
now removes only `minItems`, `maxItems`, `minimum` and `maximum` from the
provider grammar. For the exposed action fixture this removes 14 bounds and
changes the schema from **2,719 to 2,545 bytes**. Reinserting the recorded bounds
reconstructs the exact original schema: names, types, enums, required fields and
object structure are otherwise identical. Unknown schema keywords fail rather
than being silently dropped. The frozen packet, original codec, payload and
HTTP 400 history are untouched.

The full local contract and its original instruction remain the reference.
**14 focused tests** check the projection and the existing strict decoder,
including entire-batch rejection for invalid record counts, evidence counts,
offsets, IDs, references, quotes, states and intents. Valid ambiguous observations
remain received evidence; valid disagreement remains disagreement. Missing,
rejected, unknown and unsent outcomes stay unavailable, never zero-filled. The
unchanged portable beta lane also passes **166 checks**.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_action_schema_projection tests.test_action_observation_batch -v
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta check
```

This is a separate offline development lane, not a new beta command, request
composer, response adapter or native installation. The original decoder rejects
a request whose schema has been substituted; no old request identity is reused.
The projection's grammar is deliberately broader, so local validation remains
mandatory. The byte reduction is **not** a measured reduction in provider state
count, a serving guarantee or proof of semantic quality. Google's
[guidance](https://aistudio.google.com/docs/structured-output#simplifying-complex-schemas)
motivates dropping these bounds; no paid compatibility test occurred.

The [finite evidence record](../data/audit/action_schema_projection_offline_v1.json)
verifies 271 protected paths and the unchanged closed ledger: ten units,
26 requests, 134 operations and 402 events, with no active unit. New spending and
reservations are zero. The $0.18 unpriced-request hold and new financial-
uncertainty flag remain; the fresh allowance has $49.82 uncommitted and older
$81.253258 exposure stays separate. Nothing here settles or waives that risk.

The remaining evidence/admission boundary is explicit: no provider acceptance,
new model observations, finer-grading discrimination or score adoption has been
established. Later meaningful evidence requires a distinct bounded scientific
design and protocol binding, source/no-resend eligibility, current provider
readiness and atomic financial checks that retain this hold and uncertainty.
Neither the unused allowance nor a smaller wrapper admits a successor to the
closed batch. Standing owner authority is recognized; this is not another
routine per-call consent requirement.

中文：这次只完成一次离线简化，没有继续试发。面向服务商的格式删掉了14处
数组数量或数字上下界，其他字段、类型、枚举和必填关系不变。本地仍按完整
规则检查；多一条、少一条、引文错位或状态错误，都不能留下部分记录冒充完整
结果。模糊、意见分歧、没收到结果仍然分别处理。
14项专门测试和166项beta检查通过，但服务端是否接受、模型能否区分答案质量
仍没有新证据。原批次已消耗，不换包装重跑。0.18美元及其费用不确定性继续
保留，未动用余额49.82美元也不是新实验的入场凭证；下一项实证工作还需独立、
明确的设计和来源、重复请求、预算核查，不需要再发明日常逐次授权流程。

**November 13 current boundary:** CC relayed Eric's explicit approval for the
fixed one-request/eight-statement Gemini test ($0.18 outer reservation, one hour)
and his correction that routine work within budget need not seek per-call
consent. The [owner record](../data/proposals/action_observation_owner_approval_v1.json)
preserves both messages; it does not itself admit a run. The newer live binding
uses the original guarded credential reader, sender and atomic controls. Thirty
focused behavior tests passed without real credentials, network or ledger writes.

Its actual read-only preflight then stopped at the old source-fidelity acceptance
proof: `scripts/beta.py`, `benchmark/partner_beta/offline_bundle.py`,
`tests/test_beta_workflow.py` and `tests/test_offline_bundle.py` no longer match
that proof's historical hashes after approved beta maintenance. The earlier
source-pin scan did not include these transitive acceptance-artifact entries.
This is a catalogue compatibility blocker, not a budget or provider failure.
No activation or paid request was attempted; the ledger retains nine closed units,
25 requests and 381 events. The fresh allowance remains $0 used/reserved and $50
available, with $81.253258 old exposure separately retained.
[Exact failure and hashes](../data/audit/action_live_readiness_stop_v1.json).

**Correction verified:** the prospective
[artifact view](../benchmark/partner_beta/action_historical_artifacts.py) reads
the four exact historical files from a separately pinned fixture. It verifies
every other old-proof entry at its original path and returns the identical
original runtime source map. The current CLI is imported by the history reader,
so its actual current bytes are separately pinned; its `CLOSEOUT`, `CLOSEOUT_SHA`
and `checked` definitions match the old versions. Other acceptance-only files
cannot be imported into this runtime. No digest function is overridden and the
old proof remains byte-identical. Corrupt artifacts, changed current executable
code, a changed interface or a nested/foreign view are refused. The view is
scoped to catalogue reconstruction/validation and restored on exit.

Thirty-six focused tests pass. The actual read-only preflight passed at
2026-11-13T17:38:16Z: unchanged parent, no-resend/source/budget checks, quote
$0.171885 within the $0.18 hold, $0 new exposure and $50 available. It made no
admission or provider call. The prior full native lifecycle evidence is retained;
this correction does not replace the sender, transactions or closure mechanism.
[Current readiness](../data/audit/action_live_readiness_v2.json).

Do not rewrite the old proof, substitute expected hashes, revert current beta
features or bypass the check. A prospective correction must distinguish verified
historical acceptance artifacts from current executable sources, preserve the
original history and test that boundary offline before admission. Earlier native
successes below remain dated evidence. The existing offline examples, category
reports and missing-score comparisons remain usable.

中文：CC已转达本次单请求测试的明确授权，也澄清了预算内日常推进不需要逐次
申请许可。本次真正卡住的是代码来源核查：历史验收记录固定了四个命令行、
打包和测试文件的旧版本，而后续beta维护更新了它们。新预检在入账前停止，
没有读取密钥、发送请求或占用预算。这不是服务商报错，也不是缺少用户授权。
旧验收记录和当前beta功能都保留；修复必须明确历史证据与当前执行代码的边界，
不能改旧哈希来通过检查。离线成绩、分类覆盖和缺分报告仍可正常使用。

The [new epoch definition](../data/proposals/project_allowance_20261113_v1.json)
binds Eric's authority to the complete latest closed ledger: nine units,
25 requests and 381 journal events. The read-only native check verified **$50
new headroom, $0 new exposure**, retaining the previous epoch's $39.33 and older
$41.923258 separately. The new arithmetic reuses the frozen outer-versus-child
calculation and checks old rows and the complete event prefix. Unknown new
charges, unacknowledged writes, unbound units and cap excess still stop work.
This accounting definition is installed in code; it creates no paid reservation,
new admitted unit or permission to resend any consumed identity.
[Native cutover read](../data/audit/allowance_20261113_native_verified.json).

The initial native integration failed before admission: its catalogue was
124,949,144 bytes against the preserved reader's 67,108,864-byte limit. The old
catalogue was 61,820,254 bytes; embedding the complete prior parent again caused
the growth. [Original failure and instrumentation correction](../data/audit/action_native_catalogue_boundary_v1.json)
remain recorded. No frozen file, reader limit or historical plan was changed.

Only the new plan now stores the exact parent archive path, byte hash, canonical
parent hash and closure identity. Its guards resolve the **complete** parent and
pass it to the original carry checks; this does not omit rows, shorten the event
prefix or grant novelty through a new ID. The stored plan remains bound to those
sources throughout admission, claim and both send phases. It has no paid entry
or live supplier.

The five epoch tests, three billing/observation seam tests, five saved-result
summary tests and eight decoder tests pass (**21 focused tests**). All 155
portable beta checks also pass. The summary distinguishes valid ambiguity from
missing evidence, retains rejected/unknown/unsent counts and refuses changed saved
values. Unknown outcomes remain unavailable even if they contain plausible text.
Overall and category scores remain null for this observational construct.

The separate native diagnostic is **closed without acceptance**, not running.
The first two full attempts failed strict JSON reads during temporary setup or
admission. The second identified an invalid control character in a 31,376,420-byte
value. All 381 immutable original events passed a direct strict read, so the
cause is unresolved; this is not evidence that original history should be repaired.
The third diagnostic did not reproduce that parse error. It reached the original
controller's closure path and then failed the archive reader's real-installation
identity check: the disposable root was not the actual project root. This is an
intact provenance boundary, not grounds to accept a fake production archive.
[Bounded investigation and preserved failures](../data/audit/action_native_integration_closeout_v1.json).

These diagnostics use a disposable copy, the original controller and HTTP attempt,
an inert response and fake credential boundary. Real network, supplier lookup
and real-ledger mutation are disabled. They do not establish supplier or live
readiness. The original failure files remain unchanged; no frozen parser, reader
limit or producer-identity check was relaxed. Next, isolate the copied-journal
input discrepancy and establish an explicit temporary-producer replay test before
claiming full lifecycle acceptance. Do not rerun old sealed acceptance scripts or
repeat full native cycles without a focused diagnostic reason.

中文：新50美元已绑定到最新结项账本，并完成只读核对；新增占用为零，旧的
39.33美元和更早41.923258美元全部保留，旧余额不结转。原生接入第一次因为
重复嵌入历史计划而超过64 MiB读取上限，在入账前停止。现在只调整新计划的
存储方式，引用原始归档并核对完整内容，不删历史、不提高冻结上限。21项专门
测试和155项便携测试通过；含糊的有效观察、格式不合格、结果不确定和未发送
各自保留，不能混为零分，也不生成类别或总分。

原生诊断已结束，尚未验收通过。前两次在临时副本读取日志时遇到JSON错误，
原始381条日志直接检查均可解析，原因仍需定位。第三次没有重现该错误，流程
走到结项后，归档读取器拒绝了临时目录的身份，因为它不是实际项目安装目录。
这道校验没有被绕过。后续先缩小日志读取问题，再为临时测试明确归档验证边界，
不能把一次走得更远的测试当成付费流程已稳定。真实调用和新增占用仍为零；
新50美元完整可用，旧81.253258美元及全部保留款不动。离线beta报告不受此阻塞。

### Focused correction of journal and temporary-producer boundaries

The new prospective binding checks the complete **381-event immutable prefix**
before its allowance projection and each reservation decision. The witness is
read from the exact pinned closed archive; both its bytes and original event
chain are checked. It compares every sequence, recorded hash, raw UTF-8 hash and
byte count. A mismatch reports those non-secret identifiers and stops; it does
not normalize text, replace an event, skip history or change a parser limit.
The original coordinator replay and allowance-prefix reconstruction still run.

The saved-data probe matched the original archive and a disposable byte-for-byte
copy under both original parser limits, including the largest 31,376,487-byte
event. A deliberately injected change at event 340 was detected precisely.
This fault injection is **not a reproduction or explanation of the prior error**.
The earlier malformed raw body was not retained, and the later diagnostic did
not reproduce it. Those limitations remain explicit.

The test-only producer adapter runs the original archive predicate with a local
namespace containing the exact registered temporary installation and root.
It preserves the original account, plan, metadata, marks, transport and complete
history checks. It changes no actual application registry, global root, saved
domain or frozen reader. It refuses the actual project root, an unregistered
copy and any non-denied supplier. Its output is explicitly
`copy_closed_verified`, never actual `closed_verified` or provider evidence.
This adapter is available only in the native test helper, not the paid path.

Six focused boundary tests pass alongside the earlier 21 checks; all 155
portable beta checks pass. The one corrected lifecycle test **failed after
346 seconds**: the new prefix guard detected an event-340 mismatch during the
temporary unit's start acknowledgement, before any request claim or send.
This is a more precise stop location, **not an established root cause**. The
archive adapter was not reached end to end. No second cycle was launched.
[Failed lifecycle record](../data/audit/action_native_corrected_copy_v1.json) ·
[Correction outcome and preservation checks](../data/audit/action_read_boundary_correction_v1.json).

That failure record contains the event sequence and call site, but not the
different tuple field or raw body. Exception messages now retain safe hash/size
details for a future targeted read diagnostic; this reporting change passed
focused tests and was not followed by another native lifecycle run. The next
investigation should stop at the start/ack read and retain the offending input,
not drive another whole model cycle. Nothing here installs a paid supplier,
admits the real project or establishes live readiness.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_action_read_boundaries tests.test_action_observation_summary
```

中文：这次没有重写历史日志。新增检查会逐条核对原始381条事件的序号、哈希、
原始字节哈希和长度；不一致就指出具体事件并停止。原始账本与临时副本均通过
只读核对，人工注入的第340条变更也被准确发现，但这不能解释前两次异常。
临时归档测试仍执行原有身份、账户、计划、来源及完整历史校验，只在测试函数的
局部环境中指定临时安装；不会修改实际安装或冒充真实模型结果。临时副本通过
与真实付费流程就绪是两项不同结论。

唯一一次修正后的完整测试已停止：在临时单元的启动确认阶段，第340条历史
事件没有通过精确身份比对，尚未领取请求，更没有发送。已定位到事件和调用
位置，但没有取得这次异常输入的原始内容，不能声称原因已查明。归档适配器
只完成专门测试，完整流程还没有走到归档重放。下一步应只检查该读取阶段并
保留异常输入，不再用整轮模型流程反复试探。所有旧失败记录及保留款不变。

### Same-transaction capture and exact-byte reader correction

The next bounded probe stopped inside the admission acknowledgement read before
any request claim. It retained the exact failing event-340 input **before the
transaction unwound**. Both snapshot encodings contained one 8,192-byte NUL block,
beginning at byte 14,908,202. Fresh SQLite TEXT and `CAST(body AS BLOB)` values from
that same active transaction matched the immutable archive exactly. Their strict
JSON and canonical hashes passed; the retained snapshot did not. The stored
journal is intact. This isolates a retained in-memory representation discrepancy;
it does not identify an OS, Python or SQLite defect.

The prospective correction reads the frozen journal query as exact SQLite BLOB
bytes from the outset and retains an immutable byte representation. The original
reader, strict parsers, event hashes, transitions, complete parent reconstruction,
source checks and budget logic still execute. The small byte class supports the
original `body.encode()` and `json.loads(body)` consumers without transcoding or
repair. Only the new prospective installation and its certified archive views
use it; historical readers and stored archives are unchanged. A mismatching or
malformed byte body still fails. The failed TEXT snapshot is never substituted
or rehabilitated.

All 33 focused tests and 155 portable checks pass. The corrected, startup-only
native probe passed admission, start acknowledgement and post-start read in
331 seconds, then deliberately stopped without claiming a request. The subsequent
full offline rehearsal **passed in 1,039 seconds**: 1/1 authored fixture response,
8/8 observations, both atomic send guards, capture, closure, independent temporary
archive replay and duplicate claim/entry refusal. All old rows were preserved.
Its explicit `copy_closed_verified` result is not real-provider evidence.
The real-project read-only source/no-resend/budget preflight then passed in
78 seconds, confirming $0 new exposure and $50 available. Real suppliers and
paid entries remain disabled in this offline binding.
[Verified correction](../data/audit/action_exact_journal_correction_v1.json) ·
[Native copy result](../data/audit/action_native_byte_reader_v1.json) ·
[Actual read-only preflight](../data/audit/action_native_read_only_ready_v1.json).

The original capture and corrected probe are retained locally at
`work/action-start-ack-diagnostic-v1/result.json` and
`work/action-start-ack-diagnostic-v2/result.json`. The raw comparison captures
remain local under the first directory and are not staged for Git. Do not rerun
either output directory: the diagnostic requires a new explicit destination and
cannot resume, claim requests or enable a supplier.

中文：这次在同一事务退出前取得了实际异常输入。第340条事件的内存快照中
有连续8192字节变成了零；同一SQLite事务重新读出的TEXT、BLOB及原始归档
三者完全一致且可正常解析。因此已区分出“保存在内存中的输入异常”和“存储
日志损坏”，但没有证据指认操作系统或具体库。新读取方式从首次查询就保留
原始字节，继续执行全部旧校验，不修补失败快照、不改历史。33项专门测试和
155项便携测试通过，启动确认及完整离线流程也通过：单次领取、两次原子发送
校验、响应保存、结项、独立归档重放及重复执行拒绝均得到验证。实际项目的
只读来源、禁止重发和预算核查随后通过。结果仍是临时副本的程序验证，不是
真实模型评审；尚未发生真实请求或新增占用，新50美元完整可用。

## Harder saved-answer panel: November 14, 2026

The current [fixed panel](../reports/saved_assessment_discrimination_v1/PLAN.md)
uses seven real saved S86 answers and the unchanged MEDSAFE-019 initial
requirement-3 component/qualifier definitions. Two consumed finer-pair answers
and the entire answer linked to uncertain original470 are excluded. The resulting
five-Chinese/two-English imbalance is disclosed. Fourteen prospective judgments
are planned, with no new candidate generation, score fitting, missing-score
replacement or claim of untouched validation.

The preparation command is read-only except for a **new output file**:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.prepare_saved_assessment_panel --output NEW_PROPOSAL.json
```

It authenticates original accepted captures, exact candidate/judge contexts,
original anchors and full-score records, then screens 2,939 original payloads,
84 old fine-plan positions and all current closed plans plus 30 referenced
proposal files. Nested JSON and joined assistant chunks are inspected. The
saved proposal is a finite source audit, not atomic runtime history clearance.
No consumed sealing script is run. The current proposal remains at
`data/proposals/saved_assessment_panel_v1.json`.

`saved_assessment_readout.summarize` preserves every planned position and returns
component evidence, ordinal possibilities, coverage by judge/language and all
same-language comparisons. It neither authenticates provider origin nor creates
a canonical, category or overall score. `UNRUN_READOUT.json` demonstrates fourteen
not-dispatched positions, never fourteen zeros.

The existing loop's `projection_snapshot` unconditionally marks progress halted
when the inherited raw financial-risk map is nonempty. That explains the last
single-call unit's preserved halt label and would prematurely stop a multi-call
unit. The separate **uninstalled** `estimated_cost_progress` adapter scopes a
policy decision to this new run only. The raw map and original halt flag remain
visible; old plans and closed projections delegate unchanged. Repeatable tests
execute the real loop with inert exchanges, verify multiple accepted steps and
stop before the next slot after new fee uncertainty. They do not prove native
admission, real transport, full-history performance or archive closure.

The new `saved_assessment_accounting.evaluate` keeps strict observation decoding
and cost classification separate. Its Google reader is unchanged. Its MiniMax
reader prices all output once at conservative priority rates, assumes no cache
discount, and checks counters/breakdowns/tiers against the finite text scope.
The reasoning-breakdown interpretation uses the published compatible schema,
not a MiniMax invoice; sources and limits are in the readable plan. Missing or
inconsistent usage produces no billing estimate and retains the full hold.
Explicit fee warnings stop even when the semantic review is usable. A rejected
semantic response does not discard independently attributable usage. None of
this reinterprets a closed request or changes an old ledger row.

Verification commands (repeatable behavior lane, not consumed acceptance scripts):

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_saved_assessment_panel tests.test_estimated_cost_progress tests.test_minimax_text_usage_projection tests.test_saved_assessment_accounting tests.test_estimated_cost_admission tests.test_estimated_cost_native tests.test_google_text_usage_projection
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta check
```

The focused/regression command passes 51 checks; the maintained portable beta
suite passes 170. All 309 protected historical paths and 345 proposal source
pins match. The real ledger remains 12 closed units, 28 requests, 148 acknowledged
operations and 444 events. New calls/reservations are zero; fresh exposure stays
$0.54 and remaining budget $49.46. The $2.66 prospective hold is not admitted.

Next, compose a new native plan against this full 12-unit parent while retaining
the original nine-unit allowance cutover, all excluded identities and existing
holds. Integrate the tested adapters; verify both atomic send guards, no-resend,
native closure/readback, catalogue size and real-clock bounds before admission.
This is a technical readiness boundary, not missing routine owner consent or
partner-API access. Preserve the existing package and report scores throughout.

中文：这一步已经把较复杂的真实模型答案整理成固定方案，并完成来源排查、
缺失值展示和运行保护的离线测试。原来的运行循环会因历史未结费用标记而在
第一条成功请求后停止；新适配器只针对这次新方案区分已批准保留的风险与新风险，
不删除标记、不释放预留、不改旧结果。还需要完成本机完整事务与归档验证后才能
发出十四次请求。当前没有新增花费或预留，也不需要您再逐条批准；现有预算和
禁止重发规则继续有效。

### Initial native integration of the fixed panel (v1 history)

`benchmark/partner_beta/saved_assessment_live.py` binds the existing controller,
suppliers, atomic transaction latch and source/no-resend guards to the exact
proposal. The complete 12-unit parent is distinct from the original nine-unit
allowance cutover; neither is replaced. All 559 runtime source pins are checked,
and the mutable actual ledger is not treated as a frozen source file. The
planned $2.66 outer hold remains separate from attributable token estimates.
At preparation, $0.54 remains retained and $49.46 available; invoices are unknown.

The finite native acceptance uses a disposable full parent copy and actual clock.
It traverses the unchanged 14-slot plan, receives two successful **inert**
responses through both provider routes, and injects a fee warning in the third.
The required outcome is a stop before slot four, 11 unsubmitted positions,
unchanged inherited rows/holds, duplicate refusal and matching archive readback.
Inert reviews leave all features unreviewed; they are not new clinical labels.
This tests continuation and the fee-stop path, not 14 successful live responses.
The existing pure tests cover the other usage/uncertainty branches.

Five repeatable native contract checks pass. The separate one-shot acceptance
runner is `work/saved-assessment-readiness/verify_v1.py`; its started/result
records must never be overwritten or the consumed runner rerun. Native readiness
requires its successful proof plus unchanged sources and current-parent hashes.
At preparation, that acceptance was running, with no actual reservation/call;
its later failed outcome and corrected v2 design are recorded below.
The module's `check` and `replay` operations are read-only; `activate` is one-shot
and gated on this proof. No automatic retry, resume, refill or successor exists.

中文：现在把固定的十四项评审接到现有事务、来源核验和禁止重发机制上。离线
验收使用完整账本的临时副本，先模拟两条成功响应，再在第三条加入费用不确定
标记，确认后续十一项不会发送，旧记录和预留全部保留。模拟评审不填写临床
结论，不计入成绩。当前验收尚未完成，真实占用仍为0.54美元、可用49.46美元；
通过后可按现有授权执行，不另设逐次审批或账单导出门槛。

### Native serialization correction and finite renewed acceptance

The v1 native acceptance **failed** after the first inert response. Its actual
wire bytes match the fixed proposal, but canonical JSON storage sorted the
definition's feature-object keys. The unchanged decoder rebuilds ordered schema
`required` arrays from that order, so its expected request drifted. The failure
is preserved at `data/audit/saved_assessment_native_attempt_v1.json`; the closed
temporary ledger, original seal and original native source are retained under
`data/fixtures/saved_assessment_native_failure_v1`. The verdict stays unknown.
This was zero actual provider calls or charges, not a provider failure.

The new `saved_assessment_context.restore` requires exact canonical JSON equality
against the independently authenticated frozen context. It returns a separate
copy with the source's original insertion order. The prospective native evaluator
uses that copy before invoking the unchanged strict decoder. It never rewrites a
stored context, payload, rubric, schema, response or historical verdict. It also
rejects type changes such as `true` becoming `1`, even though Python equality
would otherwise accept those values. Fourteen focused checks pass, covering all
14 source contexts, both providers and corruption cases.

The technical scope is now `data/proposals/saved_assessment_native_scope_v2.json`;
the scientific proposal remains byte-identical. Actual maximum calls, settings,
eight-hour bound, price evidence, $2.66 hold and original allowance baseline are
unchanged. To keep renewed verification finite, native v2 uses a successful
Google fixture followed by a MiniMax fixture with an explicit fee warning. This
checks continuation past the first accepted request, both supplier routes and
usage readers, fee stopping, 12 remaining null positions and closure. The
operator's original independent archive reader runs with writes and execution
disabled; a redundant second identical read is omitted. Duplicate-claim refusal
is tested once, plus consumed-entry refusal. Pure tests retain broader stop-path
coverage. These are explicit software coverage limits, not live model evidence.

The one-shot runner is `work/saved-assessment-readiness/verify_v2.py`. It writes
new v2 started/result/proof records and preserves its closed fixture before final
assertions. Never rerun the consumed v1 runner or overwrite its failed record.
The [corrected read-only preflight passed](../data/audit/saved_assessment_native_preflight_v2.json)
and native acceptance is running; no actual
reservation or call follows until the new exact proof passes. The maintained
170-check portable result is unchanged; this fix does not alter that runtime.

中文：第一次原生验收确实失败了，失败记录和临时账本都已保留。问题出在程序
存取JSON时改变了字段顺序，而旧解码器用这个顺序重建数组，误判为请求发生
漂移；实际发送的模拟请求与原方案一致。修正只在验证内容完全相同后，取回
冻结来源中的内存顺序，既不改提示词和评分定义，也不把失败结果补判为成功。
十四项专门检查已通过。新一轮离线验收使用一次Google成功模拟和一次带费用
警示的MiniMax模拟，确认能继续、能停止，并完成只读归档检查。真实十四次
评审的范围和预算不变，当前真实占用仍为0.54美元，可用49.46美元。

### One-shot continuation after exact native proof

`work/saved-assessment-readiness/finish_v2_once.py` waits for this exact v2
attempt and proof. Seven offline gate checks cover incomplete/failed/invalid
proof, cancellation, expiry and readiness. The worker authenticates the proof,
scope and fixed local activation wrapper; the wrapper then repeats the complete
source, inherited-history, no-resend, time and budget checks. Nothing is sent
while it waits. A successful proof permits only the unchanged 14-request panel
under standing owner authority. Its unique started file prevents a second worker;
any error requires saved-metadata review, never a retry or automatic resume.

Saved progress is `work/saved-assessment-readiness/pipeline_v1_STATUS.json`, with
an append-only event journal and exclusive log beside it. `awaiting_native_proof`
does not mean paid admission; even entering the wrapper does not prove admission.
Only the native transaction owns the new $2.66 reservation. At admission, the
existing $0.54 remains and combined fresh exposure becomes $3.20, leaving $46.80.
The full eight-hour window must fit before the fixed evidence expiry; otherwise
this worker stops. A closed result is independently replayed read-only before
it is reported as verified. Neither worker nor proof authorizes another panel.

中文：现在已有一次性后续执行进程等待本次离线验收。验收不通过、来源有变化、
时间过期或预算检查失败都会停止；等待期间不发送请求。只有验证通过后，才按
已有授权执行这十四项固定评审，不重试、不恢复、不补位，也不接着启动新批次。
启动等待进程不等于已经扣费或预留。真正准入后新增2.66美元预留，连同原来的
0.54美元共占用3.20美元，可用46.80美元；实际账单仍未知。执行结束还要完成
只读复核，缺失结果保留为空，不补成零分。

### A committed response is distinct from its acknowledgement and archive

The saved-answer worker later stopped after its first accepted Google response,
with that outcome operation still pending acknowledgement. `Registry.complete`
commits the outcome before persisting the ordinary capture event. If that local
step fails, subsequent snapshot/closure errors can obscure the initiating
exception. The saved response can therefore be intact while the original capture
event and a final archive are absent. Neither rereading a response nor completing
an acknowledgement creates a send permit or proves a closed benchmark.

One finite recovery test used the original coordinator's acknowledgement method
on an exact temporary copy. It appended one acknowledgement event and changed
no request, unit, hold or historical event; all 572 original protected paths stayed
identical. The copied unit remained unclosed. That test did not reconcile the actual ledger.
The initiating production error was not retained and was not reproduced by the
original read-only coordinator check, so its root cause remains unconfirmed.
See the [recovery note](../reports/saved_assessment_discrimination_v1/ACK_RECOVERY.md)
for evidence and the explicit real-state/archive boundary. Never rerun either
consumed worker or replay the accepted provider request to recover local state.

The separately coordinated real acknowledgement then used that same original
method under its original writer lock, with execution/supplier/closure paths
disabled. Fresh source, ledger, raw-response, terminated-worker and lock checks
preceded the one transition. Exactly event 462 was appended; all earlier events,
requests, units, holds and other operations were unchanged. Before/after snapshots
and an [explicit receipt](../data/audit/saved_outcome_ack_real_v1.json) are preserved.
This resolves the pending acknowledgement only. It neither recreates a permit
nor closes the interrupted unit, authenticates an archive, releases a hold or
authorizes any remaining call. The initiating exception still has no established cause.

The subsequent finite closure assessment found no existing supported route:
`JoinedStore.close_known` and `OwnedCoordinator.close_uncertain` require the
current exact unit permit, which reconciliation does not recreate. The original
archive also requires the terminal capture sequence and producer closure seal;
neither was saved. Do not fabricate either or relabel a reconstructed response
as its missing original capture. The unit remains unclosed with every hold intact.

The [recovered saved-data readout](../reports/saved_assessment_discrimination_v1/RECOVERED_READOUT.md)
is a separate reporting artifact, not a replacement archive. Its finite builder
reads the preserved after-acknowledgement snapshot, checks the current ledger and
571 immutable paths, and uses the existing pure readout to retain every planned
position. One accepted observation reproduces exactly; 13 unsent observations
remain null. No paid execution or scorer change is involved. A future recovery
closure needs its own explicit recovery-evidence design and independent offline
proof; the report itself grants no permit, resume, successor or budget release.

### Offline documentary recovery evidence

`benchmark/partner_beta/saved_recovery_evidence.py` defines one small derivative
record for this exact interrupted snapshot. It accepts only the pinned recovered
readout and its independent verification, preserves all 14 planned positions and
the event-462 ledger identity, and explicitly records original capture/seal as
missing and runtime permit/return token as not recovered. It has no database,
provider, capture-building, admission or closure method. Its saved budget is
labeled as a snapshot; validating it does not verify fresh budget or liveness.

The [record](../data/audit/saved_assessment_recovery_evidence_v1.json) is local
documentary evidence, not an original receipt or authenticated archive. The
validator rejects modified positions, raw-response identity, holds, missing
provenance and any added authority field. Even a verified record remains invalid
as an original runtime permit. The original archive probe refused at an earlier
`No such code-owned run origin` gate in the offline process. The initial probe
expected the absent producer-seal check instead; its exit-1 outcome is retained
in the [probe record](../data/audit/saved_recovery_archive_probe_v1.json). No origin
was installed and the reader was not retried or bypassed. The absent seal was
independently confirmed on disk.

Repeatable focused behavior checks (not a native transaction or one-time seal):

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_saved_recovery_evidence tests.test_model_report
PYTHONDONTWRITEBYTECODE=1 python3.11 -m scripts.beta check
```

This finite proof ends without touching the interrupted unit. A real recovery
close still needs a separately designed recovery-only state transition and
consumer that distinguish derivative evidence from original capture/seal. The
current documentary record cannot authorize or implement either. Category and
missing-score exports can continue independently using their existing evidence.

### Exact unsent selection does not create a continuation permit

The read-only `saved_assessment_unsent.py` assessment derives the original
unit-independent logical/request identities for slots 1–13 using the unchanged
identity formula. It checks the pinned panel/scope/owner records, current ledger
hash and all protected sources, the accepted slot 0, acknowledgement state and
exchange history, and rejects collisions with existing requests or historical
exclusions. Payloads, judges and order remain exact. Its output is explicitly
blocked; it does not install a catalogue, acquire ownership, reserve funds,
claim, dispatch, close or release anything. It does not replace the complete
source/history checks that must run atomically during any future admission.

The direct [owner record](../data/proposals/conservative_estimate_authority_v1.json)
allows distinct bounded calls without per-call reapproval. The frozen
[native scope](../data/proposals/saved_assessment_native_scope_v2.json) separately
sets `no_retry_fallback_resume_replacement_refill_successor` to true; the original
proposal also prohibits an automatic successor. The old native entry only admits
its unused origin against the old closed parent. A budget record is not a runtime
permit, and a read-only snapshot is not exclusive ownership. This assessment does
not infer a successor exception from either remaining headroom or broad authority.

The concrete decision to resolve before a new native unit is: **may exactly the
thirteen never-dispatched positions use a separately bounded prospective unit,
with no reopening of the original unit, no completed/uncertain request reused,
and every existing hold retained, despite the original no-successor scope?**
This concerns the finite scope, not a renewal of the $50 allowance or individual
call approvals. The assessment grants no exception. It records the direct owner
authority and the narrower installed rule separately so the owner/authorized
coordination can resolve them explicitly rather than changing a frozen file.

If resolved, the smallest implementation still needs a new source-bound native
entry accepting explicitly interrupted-parent provenance, a fresh exclusive owner
under the existing lock, and atomic source/history/duplicate/budget rechecks for
only these identities. The current entry and missing original evidence remain
unchanged. Seven targeted selection tests are complete; no native ownership,
admission transaction or send-path proof has been claimed:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_saved_assessment_unsent
```

The frozen thirteen-row estimate totals $2.402239. A separate prospective $2.66
hold, with no reuse/release of the old one, would make $5.86 retained and $44.14
available. This is only a budget scenario. Current exposure remains $3.20/$46.80;
actual charges are unknown. Existing price evidence expires November 15 at
10:15:20 UTC; a full eight-hour window would need to start by 02:15:20 UTC.

### Separately authorized thirteen-position continuation

CC resolved the project-authored scope restriction prospectively on November 14
under the owner's standing coordination and estimated-cost authority. The new
[scope record](../data/proposals/saved_assessment_continuation_scope_v1.json)
does not edit the old scope or restore its worker/permit. It authorizes one
finite new unit for original positions 1–13 only, retaining their original
unit-independent request IDs, payloads, settings and order. Position 0 stays
excluded. No retry, fallback, refill, replacement or automatic successor.

The prospective implementation explicitly references the acknowledged but
interrupted 462-event snapshot. It retains the old running/closure-null row,
the missing original capture and producer seal, and the full old $2.66 hold.
Its narrow concurrency-policy exception applies only when every inherited
table row and journal prefix is unchanged and the sole other unclosed unit is
that exact stopped parent. It records the original concurrency blocker without
claiming a historical closure. New uncertainty, duplicates, rejected outcomes,
foreign active units, cap risks and inconsistent usage still stop work.

Prices rechecked at 2026-11-14T16:04:52Z match the prepared rates. Google lists
$0.75 input/$3.75 output per million; MiniMax M3 standard lists $0.30/$1.20 and
priority $0.45/$1.80. The estimate keeps priority rates while requests remain
standard. [Google pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash)
· [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview).
The new evidence window expires 2026-11-15T16:04:52Z; the full eight-hour run must
fit within it. Per-request timeout stays 240 seconds, serial requests at most 13.

The six repeatable design/policy tests passed. A finite temporary-copy proof
uses the original native lock, writer, atomic transactions, permits and writer
latch, with all sockets, credential lookups and HTTP requests denied. It ends
with an unsent claim in a disposable copy; it does not claim transport, original
closure or clinical validation. No real admission occurs before these safeguards
are verified. The old $3.20 retained exposure is never reused or released; the
new hold is at most $2.66, yielding at most $5.86 retained/$44.14 available.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest tests.test_saved_assessment_continuation
```

Native attempt 01 completed admission/start/claim and the inherited-row/budget
checks, then failed a test-only lock-count assertion. Its final read takes a
fourth original lock after the three writes. The [failed record and source
copies](../data/fixtures/saved_assessment_continuation_attempt01/PRESERVATION.json)
remain intact; no real ledger write or API request occurred. The repeatable,
unsealed assertion was corrected to four and attempt 02 is the required new
proof. No consumed historical acceptance script is rerun. Current focused
verification passes 27 checks. Reporting now explicitly enumerates the 13 new
positions by judge and language; the already accepted original position 0 is
separate and never counted as a missing new request. Existing scoring values,
prompts and decision criteria remain unchanged.

The internal one-shot driver requires the current native proof, all 571
original immutable pins, the exact current ledger and stopped old worker,
fresh process ownership and the native atomic checks. Existing start, result,
closeout or error files refuse a second invocation. Import and readiness checks
cannot send; no paid driver has yet been invoked. The parent remains interrupted
even if a later new unit independently closes.
The fresh-parent preflight holds one original file lock and checks the exact
ledger hash; it does not call `snapshot()` inside that lock, since `snapshot()`
acquires the same lock itself. The subsequent original admission still performs
its independent complete replay and atomic checks. A focused driver test covers
this ordering; no frozen runtime or admission predicate was changed.
The driver-lock review did not refresh public prices or query provider accounts.

Native attempt 02 then failed at **2026-11-14T16:53:27Z** inside the original
`JournalPrefix.check` during `writer.start()`'s post-mutation read, before commit.
It passed the full native read, thirteen exclusion checks and temporary atomic
admission; it did not finish start/claim or establish readiness. Event 340's
expected and declared hash was
`dc9042e90204190c20f121ad10a6598a262793dec5ace157af6436a01ed88264`,
but the observed raw hash was
`c9067a3584e5adddffa631ebbaed900e6e81a9ce43c1d40b59e56713d4078716`;
both lengths were 31,376,426 bytes. This original integrity rejection is distinct
from attempt 01's test-only lock-count failure. The driver requires a successful
current proof and therefore remains blocked.

[Attempt 02 preservation](../data/fixtures/saved_assessment_continuation_attempt02/PRESERVATION.json)
retains the failure receipt, exact source copies and log hashes. The temporary
directory was removed on exception and the failing raw input was not captured.
The cause, and any connection to the earlier lost acknowledgement, remain
unconfirmed. Earlier event-340 diagnostics are historical evidence, not a
demonstration that this failure has the same cause; do not rerun their consumed
acceptance scripts or infer the same byte pattern.

Fresh [read-only checks](../data/audit/saved_assessment_continuation_native_attempt02_readonly_v1.json)
confirm both the real ledger and preserved parent retain SHA-256
`a8300b0ba1285dbfccc9a22987d42b532cf3388e0a772483dbbde77727c5ddd3`,
with 462 events, 13 units, 29 requests and 154 operations. Their event-340 BLOB
bytes match the declared hash. All 571 protected paths and current focused-test
sources match. No real admission, paid request, new reservation, score change or
hold release occurred: **$3.20 retained / $46.80 available**, actual charges
unknown. The completed original monitor remains removed.

The next diagnostic must be narrow and offline: capture the exact failing raw
input at the original check and a separate same-transaction BLOB read, with
source hashes and explicit transaction phase. Preserve a failed temporary copy
if a later bounded diagnostic creates one. Do not replace the failing input with
a later good read, normalize it, relax the guard, or treat non-reproduction as a
fix. This closeout executes no new native write cycle or provider request; the
failed attempt is not an activation permit.

### Finite event-340 diagnostic and checkpoint feasibility

CC authorized one bounded offline diagnostic and a simpler-route assessment,
with no admission, paid request or full native lifecycle. The exit condition was
one exact boundary observation, a demonstrated cause only if captured, otherwise
an explicit non-reproduction limit. That assessment is now complete.

The [observation receipt](../data/audit/event340_boundary_v1.json) records one
unchanged `JournalPrefix.check` call after the original bytes codec, strict parser
and canonical hash, with SQL restricted to event 340. A trace observer captured
the exact local `raw` and hash used by the original check and a separate BLOB
read in the same read-only transaction. The reader input, check input,
same-transaction BLOB and preserved archive each contain 31,376,426 bytes and
SHA-256 `dc9042e90204190c20f121ad10a6598a262793dec5ace157af6436a01ed88264`.
The four captures are retained separately under `work/event340-boundary-v1/`;
no body was printed or staged. SQLite writes and provider calls were zero;
the sole invocation passed in 2.438 seconds and was not repeated.

**No cause was demonstrated.** This single-row read did not reproduce the
post-mutation native transaction, full catalogue or retained-object lifetime
of attempt 02; tracing can also affect timing. The failed attempt's input and
temporary copy no longer exist. Its different hash cannot reveal the differing
bytes or establish where they changed. The fresh good bytes neither clear that
failure nor prove an OS, SQLite, Python or earlier acknowledgement defect.

The [feasibility inventory](../data/audit/event340_checkpoint_feasibility_v1.json)
finds a 256,892,928-byte parent file, 189,718,300 bytes of event bodies and
62,055,290 bytes of unit rows. Hashing the 462 event bodies once, without parsing
or replaying them, took 0.202116 seconds locally. This timing excludes native
history validation, source checks, locks, transactions and mutable-event checks;
it is not a runtime speed claim. The saved selector independently matches all
13 original unsent identities and permanently excludes accepted position 0.
The metadata alone has 19,315 logical, 13,348 semantic and 13,348 payload
exclusions; a future route must also retain every original native exclusion
source, rather than limiting its history to the 29 current request rows.

The smallest promising route keeps the **same coordinator and global writer
lock**, using a validated parent projection to avoid repeating semantic work on
byte-identical history. It does not create an independent financial ledger.

| Boundary | Required implementation and proof |
| --- | --- |
| Trusted parent | Bind the existing `a8300b…ddd3` snapshot, 462-event tail, exact metadata, all inherited table rows, original validation sources, complete exclusions and allowance accounting. Generate the checkpoint only after a successful complete read-only validation. A caller-authored JSON flag, digest list or this feasibility receipt is not a certificate. |
| Unchanged prefix | Under the original lock and transaction, stream each original event's exact BLOB bytes against its certified sequence, hash and length, then discard the body. Check count and tail. A mismatch stops immediately; no substitution, normalization, fallback or prefix omission. |
| Current state | Check all inherited rows against the certified parent. This finite route forbids changing them. Parse and validate only events after 462, using the original strict codec, hash chain and transition rules; require resulting rows to match storage. Truncated, reordered, foreign or unlogged changes fail. |
| Fresh context | Recheck installation/file identity, schema, protected sources, historical evidence, payload/settings, price/time scope and exclusive ownership. Changed validator or source bytes invalidate the checkpoint. A cached plan or file mtime alone is insufficient. |
| No resend | Carry the complete historical logical/semantic/payload exclusions and every accepted, dispatched, uncertain or otherwise claimed identity; union new events and wire evidence before each claim. Admit only unchanged original slots 1–13 in order. Never reconstruct the consumed permit or reopen the old unit. |
| Budget | Preserve the old interrupted row, all liabilities and the full $3.20 retained exposure. Atomically reserve at most a separate $2.66; maximum scenario remains $5.86 retained / $44.14 available. Recalculate new outcome/usage/fee exposure and stop on uncertainty or inconsistent totals. No hold release or double counting. |
| Proof before use | Compare a candidate projection with the original complete read-only result for this exact parent once. Then use focused negative tests for changed prefix/table/source bytes, missing or reordered tail events, duplicate identities, uncertain sends, competing owners and stale/cap-breaking budget changes. Prove the original lock and atomic admission still surround these checks before any paid use. |

This is a **feasible design candidate, not a proven fast path**. The current
reader reparses and revalidates all historical events and outcomes on each read;
it has no checkpoint consumer. The existing source-bound native installation
cannot simply be pointed at a cached summary. A prospective implementation must
prove that unchanged certified history plus fully verified new state gives the
same integrity, exclusion and accounting result. No such checkpoint, certificate,
consumer or ownership/admission proof was created in this assessment.

All 571 protected files and the production ledger remain unchanged. Both the
diagnostic and feasibility scan cost $0 and created no claims, reservations,
permits or closure: **$3.20 retained / $46.80 available**, actual charges unknown.
No new scoring evidence was produced, so existing overall/category comparisons
and missing-score reports remain unchanged. The next finite engineering step is
the read-only equivalence proof and focused safeguards above, not another broad
native lifecycle or paid retry.

### Focused parent-projection implementation: verified part and exact limit

The next finite task implemented
`benchmark/partner_beta/parent_projection_checkpoint.py` as an **offline data
projection**, without adding a native reader hook, installation, permission,
ledger or sender. It binds immutable row bytes and event identities to a parent
projection obtained from the original semantic validator. On each read it checks
the source/installation context binding, exact prefix bytes, inherited rows,
schema and metadata, then parses the entire mutable event tail using the original
strict codec, hash chain and transition checks. The resulting complete rows must
equal storage. Missing or changed history is rejected; it is never replaced by
a later good read. Returned data uses immutable byte values and grants no runtime
authority. The caller still owes fresh native source, baseline and ownership
checks; caller-supplied digest strings alone are not those checks.

Fourteen small in-memory tests passed, covering context changes, changed or
truncated prefix, altered inherited rows, unlogged/missing rows, corrupt tail,
retry transitions, foreign units and executable schema. They also demonstrate
the limit: a structurally valid positive reserve can still differ from the plan's
required envelope. Consequently the projection exposes neither accounting nor
an admission method. It cannot replace the original financial/identity checks.

The one [actual-parent comparison](../data/audit/parent_projection_checkpoint_v1.json)
ran with native writes, execution, credential lookup and network denied. It
performed **exactly one** original native read-only validation, then bound and
compared the compact projection under the **same original native global lock**.
The metadata, all unit/request/operation rows and all 462 event identities matched
the existing `a8300b…ddd3` parent. Existing native accounting independently
returned $3.20 retained/$46.80 available; the thirteen original unsent identities
were unchanged. No parent certificate was used to create a new runtime permit.

The original parent read took 60.347 seconds; the compact data read took 0.372
seconds; setup and the entire comparison took 167.808 seconds. These are different
scopes: the compact timing omits the original semantic/accounting validation,
installation and fresh atomic-admission work. It is not a demonstrated end-to-end
speedup or equivalent-safety result.

**Captured unresolved invariant:** passing the exact table projection and event
identity index to the unchanged `estimated_cost_admission.classify` fails with
`KeyError: body` where it rebuilds the 423-event protected historical state.
`allowance_epoch_v1._assess` also rebuilds its cutover state from event bodies.
No replacement bodies, fabricated events or checkpoint exception were inserted.
The earlier 14 tests also make clear why journal/table equivalence alone cannot
certify plan/envelope consistency, all historical exclusions, new request
identity/usage/fee checks or exclusive atomic admission. Thus the receipt says
`complete_equivalent_safety_proven: false` and `native_activation_ready: false`.

The direct next implementation boundary is a **prospective accounting consumer**
that validates the certified historical state and unchanged retained risks,
applies the same original allowance and outer-versus-child arithmetic to the
fully checked new state, and keeps fresh plan, no-resend, source, ownership and
time checks inside the existing atomic path. It needs comparison and negative
tests for those actual predicates, not a shortcut around the missing `body`
check. The original frozen cost/allowance code, historical results, current paid
driver and failed attempt remain unchanged. This finite task ends without
installing such a consumer or repeating the original full-parent read.

All 571 protected files and the real ledger still match. No model calls, real
admission, reservation, closure or hold release occurred; **$3.20 held / $46.80
available**, with the prospective new maximum still $2.66 and actual charges
unknown. The event-340 cause remains unknown; the successful comparison does not
claim to fix it. The standalone proof runner is consumed and must not be rerun.

### Current prospective spending policy: simple retained estimates

The owner subsequently directed CC to simplify cost estimation, citing an
additional account-level control. That instruction supersedes the preference
for extending historical accounting adapters. The external control is
owner-reported; it was neither inspected nor treated as a verified hard cap.

The in-flight [adapter comparison](../data/audit/checkpoint_accounting_equivalence_v1.json)
was allowed to finish before changing its sources. It used exact original SQLite
bodies, agreed with the original cost/allowance calculations, and rejected changed
holds, source mismatch and unknown/inconsistent usage or fees. Its complete native
accounting map and source evidence are retained at local checkpoint `9f9b67c`.
No production hook was installed; the adapter is not the chosen spending path.

`saved_assessment_continuation.classify` and its accounting projection now use a
small estimate calculation in the existing module. Start with the authenticated
$3.20 retained bank; add the increase in `max(unit reserve, summed child exposure)`
relative to that unchanged parent. Compare the resulting total with $50 and
cross-check the combined amount against the native ledger, including the older
$81.253258 liabilities. This counts a child estimate inside its covering hold
once. It does not release the hold when a request finishes or equate an estimate
with an invoice. Exact unknown-charge amounts remain unknown.

The only prospective unit still has 13 unchanged original identities, excludes
old slot 0 permanently and must reserve exactly $2.66. Historical rows/holds,
risk maps, native integrity and source checks remain protected. New uncertain or
rejected delivery, inconsistent usage or fees, pending acknowledgements, foreign
work, changed/duplicate identities, excess child exposure and cap/envelope
violations stop. Existing native timing, ownership, atomic reservation and
no-resend controls are unchanged. There is no per-call approval or billing-export
prerequisite under the standing authority.

Twenty focused policy/progress/driver checks and four frozen-payload/design checks
pass. [Saved-data verification](../data/audit/simple_continuation_estimate_v1.json)
uses the actual fixed ledger tables and the previously validated native accounting
map, without another full native lifecycle. Current exposure is $3.20 and available
budget is $46.80. A **hypothetical** new $2.66 hold with a $0.195847 child estimate
gives $5.86 retained/$44.14 available; it created no reservation or request.

The simplified functions do not call `estimated_cost_admission.classify` or
`allowance.assess/project` to recompute spending from historical event bodies.
Journal/source validation remains a separate mandatory gate. The paid driver
still refuses the failed native proof, and the event-340 cause is unknown. The
remaining work is native integrity/exclusive-transaction integration for this
finite route; current pure checks are not live-readiness evidence. This step
made no paid call, real admission, hold release or historical score change.

### Thirteen-call approval and prospective journal retention

The owner directly approved the exact six Google/seven MiniMax unsent positions
and a new hold up to $2.66 inside the refreshed $50 allowance. The accepted old
position remains excluded and every old hold stays in place. This authorizes the
bounded run once verified; another routine paid-consent question is unnecessary.
[Direct approval record](../data/audit/saved_assessment_continuation_owner_approval_20261114.json).

The new `streamed_journal_snapshot` adapter changes one source-pinned statement
in the prospective reader: after the original parser, canonical hash and event
transition checks, it retains the verified sequence/hash/raw-hash/byte-length
instead of the entire raw journal body. Each inherited identity is checked
against the original immutable prefix before the body is discarded. The
source transformation is reversed and compared against the original AST; all
other native statements, full journal replay, table equality, source/baseline
checks, outcome decoding and accounting remain. The original file is unchanged.
Only the exact new installation and its certified archive views use this path;
unissued, reordered, changed or expired identity records fail. This is separate
from the earlier compact-checkpoint experiment, which is not installed.

Seven focused checks verify unchanged original reader/accounting results on a
small SQLite fixture, raw-prefix corruption, original hash/transition failures,
table/baseline failures, scope/identity lifetime and new suffixes. Twenty existing
policy/progress/driver tests and four frozen-payload/design checks also pass.
These portable-sized tests do not establish native admission. The separate
one-shot `scripts.verify_streamed_continuation` uses a complete temporary copy,
the real clock, original locks/transactions/permits and no provider access. It
preserves a failed temporary copy for diagnosis, unlike attempt 02. The paid
driver must bind a successful proof on the exact current sources before running.
The original event-340 cause remains unknown; no earlier failure is rewritten.

The new [native attempt 03](../data/audit/saved_assessment_continuation_native_attempt03.json)
**passed in 787.508 seconds**. It used the original writer, locks, atomic
transactions, permits, latch and real clock; checked all 13 exclusions; admitted
and started the temporary unit; reserved original slot 1 without sending; and
refused its duplicate. All inherited rows and holds matched, with the temporary
$5.86 retained/$44.14 available balance. Actual ledger and all 571 protected
sources are unchanged. This is an admission/identity proof, not a full transport
or closure rehearsal. The driver requires this successful source-bound record
and the streamed-retention flag; consumed markers, changed sources, competing
ownership, moved ledger and evidence/time expiry still refuse before activation.
No automatic retry or successor was added. All 31 focused checks passed; the six
driver checks also passed after changing its proof pointer. Public prices were
[rechecked](../data/audit/saved_assessment_continuation_price_recheck_20261114.json)
without changing the frozen rates or expiry.

The real one-shot driver subsequently passed `check` and was launched under the
direct thirteen-call approval. Its start marker is
`data/audit/saved_assessment_continuation_started_v1.json`; runtime log is
`work/saved-assessment-continuation/live_v1.log`. Executor 50954/PID 13928 owns
this consumed entry. Do not run `run` again or use `check` as a resume operation.
Saved start metadata is not evidence that a hold or model call occurred. A
read-only follow-up watches result/closeout/error records and reports terminal
counts, retained exposure, actual-estimate uncertainty and missing observations;
it cannot spend, modify the writer or authorize a successor. On confirmed closure,
the existing `python3.11 -m scripts.run_saved_assessment_continuation replay`
command is the explicit saved-data verification path.
