# ClinReason offline beta — local evaluation copy

Model-evidence, coverage/report and authored-example build template, updated
November 13, 2026 (Hawaii). Earlier delivered ZIPs remain unchanged; the member
manifest identifies the contents of each separately built package.

This package runs without a partner API, API keys, package installation or native
run journals. It contains selected saved results and the frozen synthetic
34-family bilingual case scope, not a complete audit-history backup.

Use Python 3.11.13 (the tested runtime). Open a terminal in the extracted folder:

```sh
python3.11 -m scripts.beta
python3.11 -m scripts.beta check
python3.11 -m scripts.beta scores
python3.11 -m scripts.beta report
python3.11 -m scripts.beta report --language zh-Hans
python3.11 -m scripts.beta report --model MiniMax-M3 --language zh-Hans
python3.11 -m scripts.beta example --json
python3.11 -m scripts.beta example --language zh-Hans
python3.11 -m scripts.beta example --contrast action_components
python3.11 -m scripts.beta example --contrast coverage --language zh-Hans
python3.11 -m scripts.beta diagnostics --json
python3.11 -m scripts.beta diagnostics --family HC-MT-TRIAGE-020 --language zh-Hans
python3.11 -m scripts.beta comparisons
python3.11 -m scripts.beta comparisons --model MiniMax-M3 --peer gemini-4-argon
python3.11 -m scripts.beta observations
python3.11 -m scripts.beta trace
```

To exercise missing-score handling before supplying any judgments, create a
blank local submission and export it. Choose unused output names:

```sh
python3.11 -m scripts.beta submission-template --json > local-submission.json
python3.11 -m scripts.beta submission-report --input local-submission.json --output-dir local-report
```

The blank demonstration deliberately has **0/68 scored conversations**. Its
category/overall scores stay withheld; the export explains the missing inputs.
Add your saved answers and contract-valid judge records using the workflow below
to inspect eligible observed-subset means. Nothing is sent to a provider.

`example --contrast action_components` displays eight fixed author annotations:
known context, future monitoring, verification and intent remain separate.
`example --contrast coverage` illustrates category/overall eligibility with
invented scores, including missing, zero and interval cases. Neither is measured
model performance. Add `--language zh-Hans` for Chinese explanations; English
source statements stay unchanged. Submission reports also list the exact
category/language groups blocking an overall score, with required counts and
missing reasons. These are evidence gaps, not instructions to resend requests.

The current ready-to-read reports are in `reports/model_comparison_beta_v1/`;
the earlier `reports/beta_handoff/` remains preserved. Exact category scores,
planned/usable counts and unresolved judge differences stay in their original
cohorts. Missing scores are not zero. No scores or labels are revised by this
package. All results remain provisional and clinically unvalidated.

`report` organizes the saved evidence around each of the five tested models:
overall-score eligibility, 12 category/language/judge means, missing stages,
and criterion-level full credit, shared gaps and unresolved label differences.
Each criterion retains its exact source requirement, language and label pointer
in JSON. These are observations from saved judges, not new clinical findings.
Unpaired labels remain separate; shared gaps and label differences can overlap.
`report --model MODEL_ID` also prints the model's matched-case comparisons with
the other four models. Text focus leaves the JSON scope and denominators intact.
Use `--output-dir NEW_FOLDER` for a non-overwriting bilingual/JSON export.

New exports also include `SCORE_DISPLAY.json`: five models, all 60 saved category
slices, the original mean display strings, explicit usable/planned/missing counts
and missing-stage causes. Cohort-specific overall eligibility stays separate;
undefined or withheld scores remain null. This is a compact display contract for
later integration, not a new scorer or ranking. The existing report JSON and
text remain unchanged. The manifest covers the new file. The old 96-request
proposal paragraph in the full report is preserved history; that unit is closed
and is not a runnable next step.

The separately included `reports/record_completeness_bilingual_v1/` distinguishes
authored examples from the verified result of one simple bilingual control:
8/8 usable records and 4/4 author-key matches per component/language. It adds no
category or overall score and does not establish clinical validity or repeat
stability. `observations.json` is the compact saved readout; native audit links
in the explanation require the source checkout, whose ledger is not shipped.

`comparisons` shows common-case differences and worst-case missing-score bounds
within each category/language/judge. It does not fill missing scores, replace
saved category means, or rank models. Bounds are not confidence intervals.
Add `--model LEFT --peer RIGHT` to inspect two saved configurations, including
original means, matched-case counts/differences, missing-stage sources, settings
and judge dependencies. All differences use LEFT minus RIGHT; JSON remains the
full 120-comparison inventory. This reads actual saved results, separately from
the authored `example` fixtures; old delivery ZIPs do not gain this new option.

`observations` displays the separately saved four-review text test when its
verified closeout is included. It preserves rejection, unknown, unsent and
ordinal-range states. Those observations do not enter category/overall scores
or establish clinical validity. An older copy without the closeout says so;
it does not infer that a provider call failed.

`diagnostics` separates both-judge perfect scores from one-judge ceilings and
unpaired judgments, with category/language/split denominators. Its logical
missing-outcome bounds do not fill scores or establish clinical calibration.
Use `diagnostics --family EXACT_ID` to inspect original item means/spread,
criterion labels, same-answer judge gaps and incomplete stages. Only the text
is focused; JSON and denominators stay full-scope. Equal totals need not mean
equal criterion labels. No anchor changes or prospective grading rule is implied.

`check` runs an explicit portable behavior suite, not whole-repository discovery
or the sealed/native execution suites. Missing modules, errors and skipped or
expected-failure tests return failure rather than silently passing.

For your own saved answers/judgments, use `submission-template`,
`submission-packet` and `submission --input FILE`. Follow
[the bilingual workflow](docs/BETA_WORKFLOW.md#check-a-new-local-submission-without-a-partner-api).
The submission output explains missing-stage causes and affected score displays.
Add `--family EXACT_ID` to inspect both languages of one family without changing
the 68-conversation calculation or full JSON. This is display focus, not recovery.
These are **unverified local calculations**, not authenticated provider results,
live-run admission, clinical validation or permission to repair an old rejection.
No supported command sends model requests. Legacy provider symbols are included
only because the frozen scorer imports them; this is not a network sandbox or a
supported live API installation. Do not invoke unrelated legacy modules.

Use `submission-report --input FILE --output-dir NEW_FOLDER` for a verified
local export of that preview: JSON, English, Chinese and a completion manifest.
The folder must not exist. The fixed 68-conversation scope is preserved. Local
views now reuse the agreed 90% per-category/language arithmetic: floors 7/7,
12/13, 13/14. Eligible means describe observed complete subsets; missing scores
stay null. JSON `coverage_preview` holds these means, while the original S99
full-coverage reference remains under `overall`/`categories` (under `canonical`
in reports). This does not enroll or authenticate a future run. Optional `finer-packet` and
`submission-report --finer-input FILE` expose the existing five-criterion pilot
separately, with exact evidence and possible ordinal levels. They neither change
canonical scores nor fill missing reviews. Update-stage context must match the
frozen earlier answer. See [the local report workflow](docs/BETA_WORKFLOW.md#export-a-local-report-and-inspect-finer-observations).

`MANIFEST.json` lists exact member hashes and source paths. The ZIP hash supplied
at build time can be compared using `shasum -a 256 clinreason-offline-beta.zip`.
These checks detect changed bytes; they are not signatures, provider-provenance
attestations or clinical/source-redistribution clearance.

No `.env` files, credentials, financial databases, purchased assets, private
patient records, Git history or raw run directories are included. The status
command shows an **old closed financial snapshot** and should report that the
local ledger does not match because that ledger is absent. It does not establish
today's balance, current process status or new spending authority.

Some historical links in the longer workflow point to native-repository audit
material deliberately not included here. The supported commands and portable
tests require only this package. Do not run historical one-time sealing scripts
or infer that the package is the complete clinical/evidence archive.

This is a **local engineering handoff**, not a public release. Nothing was uploaded
or sent to a partner. Clinical/bilingual review and any required source-reuse or
external-distribution review remain outstanding. Keep the bundle local unless a
separate sharing/release decision is made. Do not represent exposed cases as a
new untouched holdout.

## 中文：解压后就能用，但它不是正式发布版

新导出的报告目录中增加了`SCORE_DISPLAY.json`。它把五款模型的60个分类分层、
原始显示数值、有效／计划／缺失数量和具体缺分原因放在一起，便于以后接界面。
没有总分定义或条件不足时仍保留空值，不把缺分补零，不合并语言或评审。旧报告
里的96次调用计划只是历史记录，那个单元已关闭，不能恢复执行。

另附的中英文材料不完整对照已经得到一次真实评审：八条回答可用，两个观察项
在每种语言中各四项，都与作者预设一致。它是简单的组件区分检查，不是100分
的模型成绩，也不表示临床校准完成。人工示例和实际读数分别存放，原有总分与
分类分没有变化；完整的原生审计数据库不包含在此便携包中。

这是含按模型查看证据、覆盖率／报告及文字观察功能的新版说明，旧交付包均未重制。
每个另行生成的包以其文件清单为准。想先看缺分如何
处理，可以用上面的两条命令生成空提交，再导出本地报告。空提交有68个计划
对话、0个已评分对话，所以总体与分类均分暂不显示；这不是模型得了零分。
之后按工作流填入已有回答和符合格式的评审记录，才能检查可显示的暂定均分。

这个包是便于本地演示和验收的工程交付件。它不依赖合作方接口，不用填 API
密钥，也不需要安装第三方库。请在解压目录运行上面的命令，使用已测试的
Python 3.11.13。新的中英文现成报表在 `reports/model_comparison_beta_v1/`，
较早的 `reports/beta_handoff/` 仍保留原样。

想了解某个模型的表现，运行 `report --model MiniMax-M3 --language zh-Hans`。
先看它在哪批样本中有资格显示总分，再看按语言、评审分别列出的分类均值，
随后看具体要求上的满分、双方缺口、标签分歧，以及哪一步缺分。新视图把原
要求文字和标签连在一起；中文病例保留中文，英文病例保留英文，便于核对。
双方都给 partial/missed 的要求也可能存在程度分歧，两组数量不能相加。
只有一方有分的记录单列，不能当成两方一致。文末的逐对比较只比较同病例、
同语言、同评审的保存结果，设置差异和缺分仍会限制解释。这不是临床定论。
模型筛选只改变文字显示，JSON 和原计划分母始终完整。

这里保留的是已有分数和案例材料，不是重新评审。分类分数带原来的计划量、
可用量和缺失情况；两批历史样本、两位评审不会合并，缺失不填零。观察组件
示例用于解释可见行为，不能把组件数量当成质量分数。临床校准并未因此完成。

`comparisons --language zh-Hans` 检查缺分是否影响两款模型的分类比较，
同时展示共同病例与原计划分母的区别。范围不是置信区间，也不是新成绩；
不填缺分、不替换旧均分、不据此排名。

`observations --language zh-Hans` 单独查看四份文字评审。接收、拒收、结果未知
和未发送分别列出，序数等级有范围时保留范围，不取中点、不补零。这些观察
不并入分类或总体成绩，也不代表临床验证。旧副本若没有这份结项记录，会
明确提示材料未随包提供，不能因此推断模型调用失败。

`diagnostics --language zh-Hans` 区分双方满分、仅一方满分以及缺少配对评审。
分类、语言和历史分组分别保留计划分母；缺失范围不是补分或临床校准结论。
加 `--family 病例族ID` 可直接看该病例已有均分、离散度、要求标签、评审差异
和缺失阶段。仅缩小文字显示；JSON 与分母不缩小，同分也不代表标签一致。
`check` 是可重复的离线测试入口，不扫描封存验收或原生交易测试；报错、缺少
模块、跳过或预期失败均不算通过。

如果想检查自己保存的模型回答，可先打印提交模板，再用本地 packet 命令看
评审格式，最后读取自己的提交文件得到预览。具体步骤见工作流文档。通过
格式检查不代表模型身份或评审正确性已经核实，也不能把过去的拒收或未知
调用改成成功。所有这些命令都不会调用付费服务。

提交预览会直接解释缺分原因和受影响的分数显示。加 `--family 病例族ID`
可定位两种语言的逐阶段状态；计算和 JSON 仍保留全部 68 个对话，不缩分母。

用 `submission-report --input 文件 --output-dir 新目录` 可导出 JSON、中英文
报告和完成清单，已有目录不会被覆盖。细粒度评审通过 `finer-packet` 准备，
再用 `--finer-input` 单独显示观察、引用和可能等级；不折算成百分制、不补缺分、
不修改常规成绩。更新阶段的前序回答不匹配时，不套用冻结锚点。格式核验
不代表临床校准完成，也不证明输入确实来自所声明的模型。

包内没有密钥、账本数据库、购买的原始资料、私人病历、Git 历史或完整运行
日志。启动时看到的预算只是旧的结项快照；本地账本缺席是预期状态，不是
资金已重新核实，更不是新的消费权限。部分旧审计链接需要回到原仓库查看。

本地提交与导出报告现已接上原来同意的90%规则：每种语言分别按7/7、12/13、
13/14检查，不能合并语言凑覆盖率。达标后显示的是已完成子集的暂定均分，
缺分仍为空；原全覆盖参考留在JSON，旧历史报表不套用这次本地展示更新。

清单和 SHA256 用于检查文件有没有变，不等于签名认证或临床背书。本次只
生成本地文件，没有对外发送，也没有公开发布。临床、语言和必要的资料
再分发审查仍保留；不要把这个工程包直接当成已获准公开传播的产品。
