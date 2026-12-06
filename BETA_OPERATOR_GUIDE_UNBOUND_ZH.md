# ClinReason 本地测试：现在从这里看

更新于 2026-11-09。这是一份持续维护的当前说明，**不放入已封存运行的哈希清单**。
旧版 `CURRENT_STATUS*` 和 README 可能只记录当时的阶段，里面的余额和“下一步”
不一定适用于今天。我们保留原件以便审计，不回写旧历史。

### 新跑出的归档为什么还不能自动加入对比？

本机见证方案已经获批，并做成了独立版本；但**还没通过验收**。第一次把运行
编号存在`run`属性里，盖住了测试框架的同名方法，第一项测试还没开始就停了。
CC随后批准保留原件、另建版本，只修正这个属性名。新测试没有改变判定条件，
但配套的新验收脚本多写了一个右括号，静态检查时就发现了。因此新脚本根本
没有执行，四个模拟请求也始终没有开始。这是我们新写脚本的问题，与合作方
接口、模型或账户无关。

两次材料都已保留，见证目录、新执行申请和付费调用均未产生。CC要求再遇到
任何错误就停，本轮已照做，没有继续改错或重跑。不要绕过验收，手动运行
`local_producer_witness_v1 run-inert`。产品模块、公开入口和固定源码策略均未改动。

该方案的前提是信任本机应用及其见证记录，不意味着能防住同时篡改代码和
记录的人，也不会引入签名密钥或证明任意合作方文件可信。
[原设计核对记录](data/audit/producer_authority_decision_v1.json)保留不变；
[原失败封存记录](data/audit/local_producer_witness_v1_failure_closeout.json)及
[本次静态检查失败记录](data/audit/local_producer_witness_v1_corrected_failed.json)均已保存。
本次测试套件调用次数和模拟请求数都是零，不能说产品已运行后失败。
下面已核验的归档入口仍能使用，原24份真实账本
清单也没有变化。

## 文件换了位置，还能核验和出报告吗？

现在可以，但这里说的是**已经核验过的材料原样复制**，不是随便交一份合作方
JSON就能打分。程序会根据原来的独立封存记录认出材料；自己重算哈希、改名字
或加一个“可信”标签都不算新凭据。本项目中被封存的来源文件仍须保留。

先查看当前认可哪些材料，以及各自应该使用的凭据哈希：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.portable_saved_v1 catalog
```

例如，把已有实测对比读数交给新入口：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.portable_saved_v1 report --kind measured_readout --input data/audit/saved_extension_report_v2_readout.json --receipt-sha256 1b88f807b89d8c07088b530a4e58946c29286730bda3e92edfe1275bbb25892d --language zh
```

`--input`也可以指向内容逐字节相同的本地副本。对实测材料，这一步是核验并
重现旧报告，不是重新运行模型、重放执行账本或重新判分。原来双方完整的
17／18段对话、一段缺失，以及原模型参数和旧评分口径都会保留；不会把后来
采用的90%覆盖门槛倒套到旧成绩上。

模拟归档则传整个文件夹，使用`report --kind fixture_archive`，并提供目录清单
中的原凭据哈希。要比较两份不同模拟运行，用`compare`，分别传`--left`、
`--right`文件夹，以及`--left-receipt-sha256`、`--right-receipt-sha256`。
这条路径会只读回放归档，仍按原主题、语言分母判断是否能显示汇总分。
同一运行的两份副本不算两个模型。输出语言可选`en`、`zh`或`json`。

**材料副本放在`data/fixtures`，不要放在`work`。** 之前的测试准备把副本放进
`work`，触发账本清单检查，测试尚未开始就停了。经单独授权，我们核对并
可恢复地迁移了那13份文件，恢复原24份账本清单，然后只运行了一次修正后的
测试：12项全部通过，用时129.155秒。失败源码、原日志和产品实现均未改写，
没有给扫描器加例外，没有新增请求、支出或释放预留。两版一次性核验脚本的
输出都应保留，不要在原输出上重跑。

[实测报告示例](reports/portable_saved_v1_corrected/MEASURED_ZH.md) ·
[模拟对比示例](reports/portable_saved_v1_corrected/COMPARISON_ZH.md) ·
[修正后的核验记录](data/audit/portable_saved_v1_corrected_verified.json) ·
[迁移证据](data/audit/portable_saved_v1_relocation_verified.json)。

临时账本清单阻塞已经解决。真正接入新合作方归档时，仍需独立确认来源、生成
过程和协议，不能仅靠对方提供的哈希来认定结果可信。

## 已经跑完的结果，现在怎么对比？

不用重新跑，也不用手改JSON。下面两条命令只读取已经保存的归档：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_comparison_v1 --left complete --right interval --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_comparison_v1 --left complete --right unknown --language json
```

左右各选一个不同名字：`complete` 是完整模拟，`unknown` 是结果不明的模拟，
`interval` 是区间分数模拟。这次只接入这三份已有且封存的材料，不接受任意新目录，
也不能把它们当成真实模型成绩。程序会从已核验交付记录里分别取得两份凭据的
原哈希，再核对各自的归档；不是临时算一个新哈希就信任它。需要额外确认时，
可传 `--left-receipt-sha256`、`--right-receipt-sha256`，与原值不一致就拒绝。
语言可选 `en`、`zh`、`json`。

对比前还会检查原病例计划、模型实际参数、来源、裁判、评分器和覆盖规则。
只有双方都完整的对话才进入共同集，但门槛仍按原计划逐主题、逐语言计算。
这三份材料的任意两份只有**1／68段共同完整对话**，因此目前总分差和所有主题差值
都不显示。区间例子仍保留45到55的边界，不取中点，不把缺失算成零。
“不在共同集”与原来“结果不明、没发送或依赖缺失”是两回事，报告和JSON会分开保留。

直接看[中文对比样例](reports/offline_comparison_v1/COMPARISON_ZH.md)或
[英文样例](reports/offline_comparison_v1/COMPARISON_EN.md)。12项定向测试通过；
区间差值与双方缺失不同的边界另用纯算术副本检查，不冒充新跑出的结果。
本轮连模拟请求都没有新增，也没有重启控制器、写真实账本、改旧成绩或增加支出。
这证明了保存结果的对比流程，不代表真实模型接入兼容或排名成立。
[核验记录](data/audit/offline_comparison_v1_verified.json)。

## 现在可以不改配置文件，直接演练“运行—看状态—出报告”

新增的 `offline_operator_v1` 入口接的是已有控制器，不另造一套评分演示。
它先登记原计划和覆盖规则，再走原子申请、回答与评判流程，最后保留关闭日志和
可重复核验的分析。全程使用本地模拟响应，不连合作方、不调用付费模型。
临床审查推迟不影响这项工程演练，但这也不是临床有效性验证。

在项目目录执行下面一条命令即可；`my-offline-check` 要换成尚未使用过的名字：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_operator_v1 run --name my-offline-check --scenario complete
```

不用手改任何内部JSON。程序会显示模拟进度，结束后给出结果目录及核验用的
receipt SHA-256，并自动生成 `analysis.json`、`ANALYSIS_EN.md`、`ANALYSIS_ZH.md`。
同时保留原登记文件、关闭记录和原样复制的归档。结果在
`data/fixtures/offline_operator_v1/<名字>`，**这些是流程测试材料，不是模型实测成绩**。
另外两个固定场景 `unknown` 和 `interval` 分别演练结果不明和区间分数。
同名目录不能覆盖、续跑或重试；中途停止的目录也一样。

不想重跑，可以直接读已交付的[中文分析](data/fixtures/offline_operator_v1/acceptance-v1-complete/ANALYSIS_ZH.md)
或[英文分析](data/fixtures/offline_operator_v1/acceptance-v1-complete/ANALYSIS_EN.md)。
以下命令只核验归档和显示结果，不发送任何请求：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_operator_v1 status --name acceptance-v1-complete --receipt-sha256 23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.offline_operator_v1 report --name acceptance-v1-complete --receipt-sha256 23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644 --language zh
```

自己的演练用程序输出的名字和哈希；语言可选 `en`、`zh`、`json`。不带哈希的
`status --name <名字>` 只告诉你哪些文件存在，不算完成核验，不给成绩，也不据此
判断进程是否存活。发生中断时保留已有材料；没有通过关闭日志核验，就不会宣称
有最终结果，更不会偷偷续跑。

报告同时列出总分、主题分、各主题的中英文覆盖数和门槛、缺失原因、逐段对话的
点分或区间、安全评估状态。原定向上取整90%的规则不变：每个主题、每种语言分别
检查，不缩小分母，不把缺失填零，不取区间中点。新演练不会用这套绑定回改旧实测。

验收中，全量模拟只跑了一次，272次模拟请求完成68段对话；机械性的部分得分样例
得到50分，不能说成某个模型考了50分。结果不明场景发送6次、区间场景发送4次，
两者都保留67段缺失，总分不显示。还验证了原子申请后、发送前中断：发送数为零，
审计材料保留，同名重启被拒绝。第一轮测试工具把进度文字混入JSON，导致准备阶段
失败；原错误和源码都保留。只修正了测试工具的捕获方式，复用已完成全量归档，
没有重跑全量。随后12项定向测试通过，详见[核验记录](data/audit/offline_operator_v1_corrected_evidence.json)。
新增付费调用、预留和释放均为零；同一笔50美元中，估算及预留39.923258美元，
余10.076742美元，所有保留项仍各计一次。

先看[当前合作方交接摘要](docs/PARTNER_BETA_HANDOFF_SUMMARY_V2_ZH.md)：带日期区分完整
基线与部分比较，并集中说明模型身份、就绪范围、后续接入信息和现有预算。只读命令：
`PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_handoff_summary_v2 --language zh`。
九项定向测试及保存JSON命令核验通过；摘要不调用模型，也不启用未来计时适配器或
真实合作方接口。

### 通用测试流程这次接上了什么？

缺失成绩规则已经接入当前的原子执行控制器和归档报告，代码是
`benchmark/partner_beta/generic_coverage_v1.py`。运行开始前先保存病例原计划、
政策、代码来源及运行身份的绑定；每次申请和发送前检查。回答和评判的两个阶段
都有对应身份，保存的会话分数还要与已关闭日志的重放结果一致。旧成绩不回改，
已封存的控制器、评分器和记录也没有改动。

这次从头跑了一套**纯本地模拟**：34个病例家族、68段双语会话、272个请求全部完成。
另一个故障演练只发出6次请求就按真实控制器规则停止，其中5次有效、1次结果不明，
留下67段缺失会话，总分不显示。区间分数保留上下界。门槛刚好达标、双方缺失病例
不同等例子另列为算术测试，不会伪装成一轮几乎完成的真实运行。

测试记录有一处需要讲清楚：[本次收尾记录](data/audit/generic_coverage_v1_closeout.json)
包含12项测试，11项通过，1项原先错误地期待100分；已有模拟评判全部给部分得分，
评分器算出50分才是正确结果。这不是模型成绩，也不是评分器故障。我们保留了失败
记录，只改正这一条断言，再用已保存结果核对通过；没有重跑整套测试，不能说12项
已全部重新验证通过，更没有为此改评分或重新调用模型。

目前通用入口仍只接受虚构测试接口。Gemini／MiniMax各自的严格参数兼容检查是另外
的配置核验，不能据此宣称真实合作方接口已经接通。默认真实调用入口仍关闭；后续
需要合作方模型及接口说明，以及真实运行注册、密钥、传输、预算和时限的可信绑定。

24份真实账本和1,342份保护文件未变。本轮新增费用及预留均为零；同一笔50美元额度
中，累计估算及预留为39.923258美元，余10.076742美元，原来的5美元预留继续保留。
这些数字不是发票；历史模拟账本里的余额也不是今天的真实预算。

### 以后缺一部分成绩，什么时候还能出分？

你已确认的规则现已实现，版本为 `future-coverage-90-v1`，
[19项定向测试全部通过](data/audit/coverage_policy_v1_verified.json)。不是看全体完成率
够不够90%，而是每个主题的中文、英文各自检查，所需数量一律向上取整：

| 完整面板的主题 | 中文、英文各需完成 |
|---|---|
| 分诊 | 7／7 |
| 用药安全 | 12／13 |
| 临床推理 | 13／14 |

一段对话只有在初始、更新两个阶段的回答和评判都有效，并且已有完整会话分数时，
才算完成。达标后，先求各语言已完成对话的均值，再按中英文各一半、三个主题各
三分之一汇总。区间成绩仍显示上下界，不取中点，也不把这类会话删掉。缺失不填零；
主题必须两种语言都达标，总分必须六组全部达标。原计划数、已完成数、缺失原因和
样本选择局限会与暂定分数一起显示。

比较两个模型时，只看共同完成的病例，但门槛仍按原计划计算。两边各完成67／68，
并不代表能比较：旧演练中共同病例只有66个，其中英文用药为11／13，未达到12个。
小范围也不能放宽：计划3个就必须完成3个。因此旧17／18报告仍然不出Gemini总分，
不会因这次采用新规则而回写历史。五档评分及正式质量维度尚未采用。

[代码](benchmark/partner_beta/coverage_policy_v1.py)要求未来控制器在首次发送前保存
并核验计划、政策、协议和来源身份，结果必须属于同一个新运行。默认入口拒绝未注册
运行；本次采用的是规则，没有注册或启动真实测试，也不新增日常费用审批关卡。
本次费用及预留为零，累计估算加保留39.923258美元，可用10.076742美元。

这条规则现在还接上了[持久化离线桥接](benchmark/partner_beta/saved_coverage_bridge_v1.py)，
[13项测试通过](data/audit/saved_coverage_bridge_v1_verified.json)。先把政策绑定写进
运行注册文件，再允许控制器申请占用；结束后从原日志核验回答、评判及已保存的会话
分数。两个模拟阶段形成一段区间成绩，原计划12段仍有11段缺失，因此没有总分。
不明费用和失败记录都保留，没有补发。

不同模型不必使用相同的候选生成参数：Gemini、MiniMax分别核对各自已采用的准确
设置，同时必须保持裁判、计分程序和来源版本一致。本次MiniMax只验证了已保存的
设置配置，**没有运行或生成可比较成绩**；这种配置也不能冒充结果。MiniMax的真实
结果接入及正式运行注册仍待完成。真实入口继续关闭，旧报告和预算没有变化。

最新看[扩展病例实测比较](reports/saved_extension_v2/MEASURED_ZH.md)：24次请求各发送
一次，23份评判通过，新增12段对话中11段完整；加上此前范围，18段计划对话中有
17段可配对。最后的TRIAGE-018中文更新响应虽为HTTP 200，却超出响应后的240秒
计时门槛，因此仍不计分、不填零。原规则未变，扩展范围的Gemini总分及分诊分数
暂不提供。累计临床推理为**95.28／92.50**、用药安全为**88.89／98.33**
（Gemini／MiniMax）；只代表此样本，不是全球排名。本地只读命令：
`PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.saved_extension_report_v2 --language zh`。

[v2报告修正](docs/SAVED_EXTENSION_REPORT_V2_ZH.md)让JSON及双语显示保持目录顺序，
并拒绝“已接受却带失败标记”的矛盾记录。八项定向测试和实际只读JSON命令通过，
网络、密钥及运行注册入口调用均为零。分数没有变化，
[原v1报告](reports/saved_extension_v1/MEASURED_ZH.md)继续保留；可查
[核验记录](data/audit/saved_extension_report_v2_verified.json)。

此前[完整基线与小范围实测比较](reports/analysis_v2/MEASURED_ZH.md)继续保留。MiniMax
M3.1 Flash的完整基线仍为**96.65**，覆盖34个病例族、68段对话。另有三族、六段
对话的完整配对比较：MiniMax为**95.28**，Gemini 3.5 Flash-Lite为**88.89**；
12份新评判全部有效。Gemini的全量总分仍不可用，不能拿小样本宣布全球排名。
两边都由Gemini 3.8 Flash评判；同供应商评判可能有偏倚，但尚未测得偏倚或证明优势。

新增[同口径分差说明](reports/score_gap_v1/MEASURED_ZH.md)：36个配对条目—语言位置中，
有五处等级不同。附录逐项连回原要求和有效判分，并核对初始／更新阶段30/70权重及
对话舍入。中文推理对话虽然同分，但我们没有直接认定回答一样：六个条目核对后，
等级确实都相同，不存在一增一减的抵消。这只是解释已有评判，没有重新打分，也不
构成临床结论。可查[完整条目与证据定位](data/audit/score_gap_v1_readout.json)及
[核验记录](data/audit/score_gap_v1_verified.json)。本地只读命令：
`PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.score_gap_v1 --language zh`，
也可用`en`或`json`。此次没有新增调用、费用或预留。

[扩展比较说明](docs/SAVED_EXTENSION_V1_ZH.md)记录了这次已关闭单元：新增六族、
计划12段对话、24次请求。按实际用量估算**0.335705美元**，加既定余量为
**1.636413美元**，包含在保留的2美元内。本单元没有不明费用，历史不明预留仍保留。
同一笔追加50美元中，当前估算加保留为**39.923258美元**，可用**10.076742美元**。
23美元历史保留、此前7.10美元、已完成比较的2美元及这次新增2美元各计一次。
此前含余量估算0.747003美元仍包含在原来的2美元内，不重复加算。下文历史余额不是当前余额。
此前[精细评分收尾](docs/FINER_LIVE_V3_CLOSEOUT_ZH.md)中的不确定请求、重复试验
缺失及可能多给分的发现继续单独保留，没有用来补齐这次配对成绩。

## 已经能做什么

保存回答的运行链路已接入新的计时规则，并完成
[离线核验](data/audit/saved_answer_timing_v1_verified.json)：修正后的14项测试全部通过。
这次实际走过文件注册读取、原v2判分解析和审计日志；24份待发送内容逐字节核对，
其中初始／更新两个阶段使用模拟HTTP运行，没有调用供应商。测试发现并修好了一个
问题：代码发生变化时应停止新增判分，但仍要保存拒收响应及费用依据，而不是连失败
记录也无法写入。首次失败日志保留，旧的有效记录不受影响。

这不代表真实调用入口已经就绪。还需给新单元绑定从未发送的计划、当前预算和账户、
价格及时间／请求上限，并验证真实密钥与网络接入；不能重用已关闭的24次请求。
历史拒收评判仍不计分。本次费用及预留均为零，累计占用39.923258美元，可用
10.076742美元，原有保留款全部保留。

[未来计时适配器](docs/TRANSPORT_TIMING_V1_ZH.md)已把HTTP响应读完前的耗时与本地
核验分开，17个定向离线测试通过。核验期间仍受原单元截止时间约束，生产入口保持
关闭，历史拒收评判不改判、不补分。此次没有费用或预留变化，可查
[保全核验记录](data/audit/transport_timing_v1_verified.json)。

[旧回答导入器](docs/SAVED_ANSWER_IMPORT_V1_ZH.md)是保留的准备记录，不是今天的
成绩单。它核验的12份Gemini真实回答，现已在独立关闭的2美元单元中取得12份有效
新v2评判。当前比较请看[整合实测报告](reports/analysis_v2/MEASURED_ZH.md)。旧导入
报告仍保留当时“没有新评判”的历史状态；旧S99成绩没有被冒充为新v2分数。

新增[未来请求故障定位适配器](docs/FAILURE_PHASE_V1_ZH.md)，已完成离线实现，生产仍
关闭。固定安全代码可区分本地检查、构造连接、请求、等响应和捕获故障，不记录
异常原文。20个定向测试通过；即使失败记录写入也失败，持久占用和禁止重试仍保留。
旧的不确定原因没有改写，没有真实调用、激活或新增预留。

新增[全部非满分会话清单](reports/attention_v1/MEASURED_ZH.md)，列出26项原实测结果，
按重建精确单点从低到高显示；各阶段及未满分条目的贡献都能追到原分数和判分位置。
原34族、68个会话、446项标准—语言分母不变，这是筛选展示，不是重新取样计分或
临床定论。[阅读说明](docs/CASE_ATTENTION_V1_ZH.md)解释了原显示分数与重建值的区别，
也说明病例族／语言只是已有测量单元身份，不是新编来源变体ID。

新增[响应分类说明](docs/FINER_OUTCOME_DIAGNOSTICS_V1_ZH.md)，把合法的不确定性、
格式错误、严格试验资格和费用问题分开看。[真实已关闭单元报告](reports/finer_outcome_v1/MEASURED_ZH.md)
保留13项接受、1项不确定、2项未执行；本地独立检查为13份有效、3项无法评估。
20个定向测试方法通过，实际只读重放与旧结果完全一致。没有重打分、付费调用或
释放预留；这次有限修正到交付评估为止。

新增[三处评分边界提案](docs/RUBRIC_CLARIFICATION_V1_ZH.md)，分别说明用量／时间
核对、从上下文推断监测，以及专科评估与聊天选药的区别。六个条目—语言观察只
来自两个病例族的四份回答，标注14处原文，不能算六个独立病例。14个来源及结构
测试通过，但不代表语义审核通过；三处是否采用仍待判断，旧成绩全部保留。

最新完成的是[请求检查的离线优化](docs/FINER_BOUNDARY_V1_ZH.md)：七处实时安全检查
全部保留，完整历史快照读取减半。一组磁盘测量从231.406秒降到114.541秒，内存
测量中位数却略慢；这些是有限条件下的观察，不是实际调用速度承诺，也不能当作
严格隔离后的因果结论。20个定向测试方法通过，244个受保护路径和实际20份账本
清单不变。新增真实入口仍关闭，没有调用、预留、调分或复用已关闭运行。

现在可以先打开[中文整合实测报告](reports/analysis_v2/MEASURED_ZH.md)，或查看
[报告阅读说明](docs/ANALYSIS_REPORT_V2_ZH.md)。命令是
`PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language zh`；
改为`--language json`可输出结构化数据。这个固定本地入口先核验完整基线，再回放
已关闭的配对记录，之后才显示结果。不调用供应商、不读密钥、不改账本。
已封存v1报告及机械样例命令继续保留，但不能当成最新比较或当前预算。

已有一套完整实测：**34 个病例族、68 个双语会话，每个会话两个阶段**。回答由
MiniMax M3.1 Flash 生成，Gemini 3.8 Flash 判分。原来的暂定结果保持不变：
总分 **96.65**，分诊 **98.21**，用药安全 **96.96**，临床推理 **94.79**。

现在，完整评分、缺失处理、逐项原始依据和暂定维度诊断已经接进同一个本地入口。
完整实测重放后，整份原评分卡及维度观察都完全相同。报告始终保留原计划的
**68 个会话和 446 项标准—语言单元**。

比较入口也已接好。两个模型名称可以不同，但测量协议必须相同。它分别显示双方
各完成多少、共同完整多少，不会把失败的病例悄悄删掉。演练中两边各完成 67 个，
共同可比的只有 66 个。机械样例只是检验代码，不是第二个实测模型，也不拿来排名。

已有控制器生成的归档日志也已接通，包含实际记录的失败与中断状态。原 272 次模拟
请求直接复用，不重跑，也不重新激活运行。详见
[归档读取说明](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/ARCHIVED_OPERATOR_REPORT_V1_ZH.md)。

## 想看什么，运行哪条命令

先进入 `/Users/guanyunhe/Documents/ChatGPT/ClinReason`：

| 想解决的问题 | 本地命令 |
|---|---|
| 哪些会话没拿满分，原条目各贡献了多少？ | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.case_attention_v1 --language zh` |
| 精细响应是合法待定，还是不满足本轮严格资格？ | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.finer_live_v3_closeout_v2 --language zh` |
| 看原总分、主题分数及维度覆盖 | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 saved` |
| 查每个请求、阶段和判分依据 | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 saved --detail` |
| 演练拒绝、结果不明、未发送和评分区间 | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 rehearse` |
| 同时看完整基线和同口径实测切片 | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.analysis_report_v2 --language json` |
| 演练双方缺失病例不一样时的比较 | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.matched_comparison_v1 rehearse` |
| 运行停了，怎样读取真实控制器日志 | `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.archived_operator_report_v1 readout` |
| 核对新交付的文件未变 | 分别运行 `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partial_outcomes_v1 verify` 和 `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.matched_comparison_v1 verify` |

以上命令只输出 JSON，不调用供应商、不读取密钥、不修改旧运行或预算账本。实测
入口目前只认指定的已封存 v2 记录，不会直接信任任意合作方上传文件。

## 哪些话现在还不能说

已封存报告v1有一处需要说明：“另行保留的历史拒收尝试：0”仅指该来源／协议，
不是整个项目没有拒收。之前两次精细评分实验的拒收仍在后文保留。完整JSON已有
全部病例原分数与证据。新增[非满分附录](reports/attention_v1/MEASURED_ZH.md)已补上
低分／非满分展示：26项全部列出，不只取前几名；按重建精确值及稳定身份排序，
保留原分母和判分，不推断模型排名或临床错误，已封存v1仍保持原样。

“模型容易拿高分”的问题还没有解决：已存结果中 **42/68 个会话为满分**。我们
不能据此宣布评分校准结束。希望一般模型约 80、较弱模型约 60–70、较强模型约 90，
仍是区分度设计目标，不是把现有分数硬调到这些数的公式，也不能用已暴露的确认集
继续迎合目标调分。

五种质量构念目前是**暂定诊断映射**，不是已采用的正式能力分数。这个面板没有
独立可计分的沟通主条目；事实准确和不确定性的覆盖也很窄。混合条目不能拆成多份
得分。关键安全错误及独立复核意见继续单列。临床和双语专家复核仍按原计划后置。

缺失分数不填零；缺少阶段不能编一个阶段补齐；未评估不代表安全。原来要求完整
输入才能出总分的规则对历史报告仍有效。未来运行已采用上面的90%分组覆盖规则，
正式维度资格仍未采用。即使共同病例已对齐，也不能自动消除缺失带来的选择偏差或发布排名。

## 进展、预算和接下来真正要解决的事

- **已完成：**统一报告、完整结果精确重放、缺失/失败演练、同协议配对比较。
  真实控制器归档读取也已接通，128 项定向检查通过。随后完成了原样 schema 的文档核对，
  另有 14 项新增清单测试通过，未重跑已有的 1,044 个合同探针。均不是全仓库测试。
  中英文说明和版本化验收记录已保存。随后完成的公开覆盖政策预览又通过 23 项新增
  定向检查，涵盖准确门槛、双阶段完整性、区间数量及共同病例要求；旧预览仍保留当时
  未选定政策的状态。新采用规则另有上面的19项测试，不回写旧预览。两份模拟归档
  已原样复制到项目固定目录，通过逐字节和只读
  重放核对，没有新跑模拟。稳定读取请使用
  [持久副本说明](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/DURABLE_OPERATOR_FIXTURES_V1_ZH.md)
  中的新引用命令；旧版 saved/readout 核验入口仍保留原临时目录依赖，没有回写历史。
- **上述离线阶段的历史成本：**新增调用、费用和预留均为零。当时沿用同一个累计 $50 上限，估算加预留为
  **$28.823258**，剩余 **$21.176742**。历史 **$23** 预留全部保留，包括原来的
  **$5**。估算不等于账单，也不要求先拿到供应商账单导出才能推进。
- **真实比较范围：**已有一个完整面板基线，以及第二个模型三族、六段对话的完整
  配对实测。第二套全量分数仍不可用；机械样例、旧协议和精细评分试验不能补齐。

- **更细评分的证据缺口：**另行批准的 $7.10 单元已经验证真实绑定，并获得有效
  主要响应。但请求被接受不代表所有 schema 约束都由服务商强制执行，也不代表
  语义锚点和重复稳定性已经合格。40 个主要条目—语言单位中，10 个有细分等级，
  30 个仍不可测；已有等级中 8 个在最高档。不确定请求继续禁止补发，历史结果不删除。
  官方文档当时能支持的范围仍保留在
  [schema 核对结论](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/FINER_V3_SCHEMA_AUDIT_V1_ZH.md)。
  [覆盖政策预览](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/COVERAGE_SENSITIVITY_V1_ZH.md)
  展示全部完成与已讨论的 90% 向上取整要求。这次 $7.10 单元现已关闭；它和之前
  的 $6 单元都不会自动授予下一轮测试或付费修复循环的权限。
- **判分政策：**未来缺失汇总规则已按你的确认单独采用。新的细分类别或正式质量
  分数仍待决策，因为它们会改变分数含义，不能假装只是接通一个接口。
- **后置事项：**合作方接口和专家复核。它们不应阻止其他条件已具备的本地工程；
  这里不新增日常审批关卡。

CC 已收到完成内容、预算和具体限制。后续工作写在
[当前开发队列](/Users/guanyunhe/Documents/ChatGPT/ClinReason/DEVELOPMENT_QUEUE_UNBOUND.md)，
避免完成一个包后又回到旧页面重复排队。Beta 目标仍为 **2026-11-13 01:24 UTC，
纽约时间 11 月 12 日晚 8:24（EST）**。

## 进一步查看

- [缺失结果报告说明](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTIAL_OUTCOMES_V1_ZH.md)
- [同协议比较说明](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/MATCHED_COMPARISON_V1_ZH.md)
- [统一报告验收记录](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/partial_outcomes_v1_verified.json)
- [比较验收记录](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/matched_comparison_v1_verified.json)
- [细评分生产接口现状](/Users/guanyunhe/Documents/ChatGPT/ClinReason/CURRENT_STATUS_FINER_PRODUCTION_V1.md)
- [类别条目提案现状](/Users/guanyunhe/Documents/ChatGPT/ClinReason/CURRENT_STATUS_CATEGORY_ANCHORS_V1.md)
- [Current English operator guide](/Users/guanyunhe/Documents/ChatGPT/ClinReason/BETA_OPERATOR_GUIDE_UNBOUND_EN.md)
