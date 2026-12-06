# 合作方模型接入：本地运行说明

现在有一个新的统一入口：`scripts.partner_beta_gemini_v2`。它把可配置的候选模型接口接到已经冻结的 Gemini v2 评分流程上，沿用原有 S36/S99 计分和报表规则。**目前只开放离线模拟，不能据此宣称合作方的真实接口已经可用。**

## 这次具体接好了哪一层？

新入口使用 `controller_gemini_v2.py` 完成任务编排、题目和评分请求组装、返回值校验、预算检查、日志记录以及成绩汇总。模拟模块 `partner_gemini_v2_mock.py` 只提供本地假响应和隔离的模拟账本；它的演练函数调用的也是这个统一控制器，并非另走一条演示流程。

旧的 `scripts.partner_beta` 仍然保留原来的双评委路线，没有被偷偷改成新协议。较早的 `scripts.partner_gemini_mock_v1` 也原样保留，作为本次开发过程的审计记录。以后验证这套新接入流程，请使用新入口，不要混用旧命令。

## 怎么运行

工作目录是 `/Users/guanyunhe/Documents/ChatGPT/ClinReason`。以下命令不读取 API 密钥，也不读取 `.env`。

先查看计划，不执行任何题目：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 plan --candidate-config config/partner_beta_gemini_v2.example.json
```

如需自己再做一次模拟，为它起一个**从未用过的目录名**。例如，确认下列目录不存在后再运行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 run-mock --directory work/partner-beta-gemini-v2-controller-v1/operator-example-001 --candidate-config config/partner_beta_gemini_v2.example.json
```

如果只是查看本次已完成的演练，用下面的只读命令即可，不会重复执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 report --directory work/partner-beta-gemini-v2-controller-v1/rehearsal-001
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 export --directory work/partner-beta-gemini-v2-controller-v1/rehearsal-001
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 analysis --directory work/partner-beta-gemini-v2-controller-v1/rehearsal-001 --language zh
```

最后一个命令把 `zh` 换成 `en`，即可查看英文报告。回放不仅读取汇总表，还会从冻结资料重新构造请求，核对原始响应、解析结果、用量及账本事件。源文件校验失败时应排查原因，不能修改冻结清单来消除报错。

## 配置文件里能改什么？

[配置示例](/Users/guanyunhe/Documents/ChatGPT/ClinReason/config/partner_beta_gemini_v2.example.json)不含秘密信息。当前模式固定为 `offline_fixture`，控制器和评委协议也必须使用指定版本。候选模型采用 `chat_completions` 数据结构，名称必须带 `fixture-` 前缀；接口地址、密钥变量名和真实报价必须保持空值。真实地址、密钥字段、未知配置项以及其他评委协议都会被拒绝。

配置中的超时和响应体大小有格式与范围检查，但模拟不会证明真实网络层已经实现了这些限制。输出上限保持既定的 32,768，不能借配置顺手改变实验设置。

新候选模型必须完整生成自己的答案：34 个病例家族，各有中英文版本，每个版本两轮。因此是 **136 次候选回答加 136 次 Gemini 评分，共 272 个主要模拟任务**。不会借用之前 MiniMax 的答案。旧真实运行的 236 次是补齐参考模型的特殊批次，其中复用了 36 个已保存答案，与本次新候选流程不同。

每次运行都保存冻结清单、逐次请求和响应、评分结果、费用记录、隔离数据库、结束记录以及 `fixture-report.json`、`fixture-export.json`。后者去掉不稳定的日志身份字段，便于检查结果是否可复现；完整审计日志仍然保留。已使用目录不能覆盖，也不能续跑。

## 分数怎样算，异常怎样处理？

评委仍是冻结的 Gemini `v1beta/interactions` 协议和 `gemini-3.8-flash`，保留原有标准档、关闭存储、medium thinking、32,768 输出设置和 v2 证据目录结构。在这里，这些只是被检查的请求描述，不会发往网络。

一个病例版本的两轮都有效，才按原规则计入。类别等权、类别内家族权重、中英文权重、安全分数上限、严重错误标记和区间分数处理方式都没有调整。缺失不是零分，区间不能取中点伪装成确定分数。覆盖率新提案仍未启用。证据编号、轮次和结构校验也不等于验证了临床内容本身。

只有已经确认收到、用量明确、但格式不合格的新评委响应，才适用现有的有限补救规则：同一位置最多一次，整份冻结版本合计最多六次，补救请求内容完全相同，保留原记录并使用独立且关联的请求身份，取第一个有效结果。候选回答、有效低分、评分分歧、完成过的请求、是否送达不明或用量不明的请求均不能重发。不能换窗口重置次数，也没有自动续跑、替换或补位。

## 真实预算没有因为模拟而增加

当前真实项目的估算加预留总额仍是 **28.708905 美元**，同一笔 50 美元授权中还剩 **21.291095 美元**。原有 23 美元历史预留全部保留，其中包含最初的 5 美元。这里的数字是保守估算和预留，不是账单；无需先拿到账单导出才能继续推进。

模拟账本单独存放，以这个真实基线做压力测试，不写真实账本。默认模拟单元上限为 5 美元；每次假请求之前都先预留，遇到待确认负债不能继续申领。Gemini 部分复用冻结价格计算方法，候选模型则使用明确标注的虚构价格，两者都不能被当成合作方的现行报价。模拟费用不会叠加到真实开支。用量异常时保留风险金额并停止，不能把金额压低到预算之内再称“未超限”。

## 距离合作方真实测试还差什么？

统一的配置、编排、评分与报告路线已经实现；新入口的真实网络传输、正式准入和真实账本绑定尚未实现或验证。接下来需要：

1. 拿到合作方模型名称、接口约定、认证方式、速率及上下文/输出限制、用量字段含义和公开价格。接口“可能类似”只是当前假设。
2. 按实际协议接入窄范围的真实传输层和准入检查，实现安全取密钥、超时、响应大小限制及保守费用计算，并对接项目现有累计预算。不能把模拟价格或模拟数据库直接用于收费请求。
3. 核实以上保障后，在用户已有授权和剩余预算内做有边界的端到端验证。日常授权范围内的调用不另设人工审批门槛；但接口不明或预算风险未解决时仍必须停止准入。
4. 输出真实的总分、分类分数和语言拆分，再按同题目、同参考标签、同评分版本等条件决定能否与历史成绩比较。旧 MiniMax 评委结果不混入，模拟的 50 分也不是可用于排名的模型成绩。

希望在纽约时间 **2026 年 11 月 10 日下午 5 点前**取得接口资料及访问条件，以便在 **11 月 12 日晚 8:24**的 beta 目标前完成最后接入。临床专家审查仍按约定后置，本阶段不作临床有效性声明。具体测试范围与保存校验见[验证记录](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/partner_gemini_v2_controller_verified.json)。
