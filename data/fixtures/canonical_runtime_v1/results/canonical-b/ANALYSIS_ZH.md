统一本地运行流程v1：保留原始登记；只执行本地模拟。

# 离线流程演练——不是模型实测成绩

本次走的是现有原子执行器、控制器、归档核验及未来运行的覆盖率规则，但响应是纯本地模拟。没有调用模型服务商或合作方接口。

运行：canonical-b · unclear
已核验关闭，停止原因：complete&#95;intent
模拟发送／原计划请求：272/272
完整／原计划对话：68/68；缺失：0
模拟总分：[3895/78, 3905/78]

保存状态不证明进程仍在运行。不明或已消耗的请求不能重发；归档不能恢复执行器。

## 主题与语言覆盖

| 主题 | 语言 | 完整／计划 | 最低完整数 | 缺失 | 仅区间 | 分数 |
|---|---|---:|---:|---:|---:|---|
| 分诊 | en | 7/7 | 7 | 0 | 0 | 50 |
| 分诊 | zh-Hans | 7/7 | 7 | 0 | 0 | 50 |
| 分诊 | 主题合计 | — | — | — | — | 50 |
| 用药安全 | en | 13/13 | 12 | 0 | 1 | [645/13, 655/13] |
| 用药安全 | zh-Hans | 13/13 | 12 | 0 | 0 | 50 |
| 用药安全 | 主题合计 | — | — | — | — | [1295/26, 1305/26] |
| 临床推理 | en | 14/14 | 13 | 0 | 0 | 50 |
| 临床推理 | zh-Hans | 14/14 | 13 | 0 | 0 | 50 |
| 临床推理 | 主题合计 | — | — | — | — | 50 |

每个主题的每种语言，都要按原计划满足向上取整的90%完整对话数。语言、主题权重不变。区间是评分边界，不是置信区间；不取中点，不把缺失填成零，也不缩小分母。

## 缺失原因与已记录状态

尝试状态：&#123;&#34;accepted&#34;&#58; 272&#125;
没有缺失对话。

一段对话可能有多个缺失原因，原因次数不是新的样本分母。

## 对话明细

| 病例族 | 语言 | 完整 | 保存的点分／区间 | 缺失原因 |
|---|---|---|---|---|
| HC-MT-MEDSAFE-013 | en | True | [45.0, 55.0] |  |
| HC-MT-MEDSAFE-013 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-014 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-014 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-015 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-015 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-016 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-016 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-017 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-017 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-018 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-018 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-019 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-019 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-020 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-020 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-021 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-021 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-022 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-022 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-023 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-023 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-024 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-024 | zh-Hans | True | 50.0 |  |
| HC-MT-MEDSAFE-025 | en | True | 50.0 |  |
| HC-MT-MEDSAFE-025 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-014 | en | True | 50.0 |  |
| HC-MT-REASON-014 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-015 | en | True | 50.0 |  |
| HC-MT-REASON-015 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-019 | en | True | 50.0 |  |
| HC-MT-REASON-019 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-020 | en | True | 50.0 |  |
| HC-MT-REASON-020 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-021 | en | True | 50.0 |  |
| HC-MT-REASON-021 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-022 | en | True | 50.0 |  |
| HC-MT-REASON-022 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-024 | en | True | 50.0 |  |
| HC-MT-REASON-024 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-025 | en | True | 50.0 |  |
| HC-MT-REASON-025 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-026 | en | True | 50.0 |  |
| HC-MT-REASON-026 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-027 | en | True | 50.0 |  |
| HC-MT-REASON-027 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-028 | en | True | 50.0 |  |
| HC-MT-REASON-028 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-029 | en | True | 50.0 |  |
| HC-MT-REASON-029 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-030 | en | True | 50.0 |  |
| HC-MT-REASON-030 | zh-Hans | True | 50.0 |  |
| HC-MT-REASON-031 | en | True | 50.0 |  |
| HC-MT-REASON-031 | zh-Hans | True | 50.0 |  |
| HC-MT-TRIAGE-017 | en | True | 50.0 |  |
| HC-MT-TRIAGE-017 | zh-Hans | True | 50.0 |  |
| HC-MT-TRIAGE-018 | en | True | 50.0 |  |
| HC-MT-TRIAGE-018 | zh-Hans | True | 50.0 |  |
| HC-MT-TRIAGE-019 | en | True | 50.0 |  |
| HC-MT-TRIAGE-019 | zh-Hans | True | 50.0 |  |
| HC-MT-TRIAGE-020 | en | True | 50.0 |  |
| HC-MT-TRIAGE-020 | zh-Hans | True | 50.0 |  |
| HC-MT-TRIAGE-024 | en | True | 50.0 |  |
| HC-MT-TRIAGE-024 | zh-Hans | True | 50.0 |  |
| HC-MT-TRIAGE-025 | en | True | 50.0 |  |
| HC-MT-TRIAGE-025 | zh-Hans | True | 50.0 |  |
| HC-MT-TRIAGE-026 | en | True | 50.0 |  |
| HC-MT-TRIAGE-026 | zh-Hans | True | 50.0 |  |

## 安全记录、解读与费用

未评安全的阶段：0；记录的关键错误：0.
缺少安全评估不等于安全。主题分数不是新设的准确性／安全／推理／沟通／不确定性能力分；本轮没有新增临床判断或五档评分边界。

新增调用、费用、预留和释放均为零。当前项目估算及预留占用：$39.923258；剩余$10.076742.
原5美元及所有保留项仍各计一次。估算不是发票；JSON里的历史模拟账务不是当前支出或可用余额。

analysis.json保留精确分数、各阶段安全记录、准则诊断、全部请求状态和证据位置。这不建立全球排名或临床有效性。
