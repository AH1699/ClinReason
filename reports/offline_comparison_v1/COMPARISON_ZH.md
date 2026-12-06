# 保存归档的对比——不是模型实测比较

两份归档分别按封存凭据核验，再检查原计划、覆盖规则、模型参数、来源、裁判及评分器。核验使用现有只读归档流程，没有运行控制器，也没有发送模拟或真实模型请求。

兼容结论仅适用于这些除虚构模型名称外参数完全相同的测试材料，不能据此认定真实服务商／模型兼容，也不是独立模型排名。

左侧: complete · fixture-generic-acceptance-v1-complete
归档凭据：`23e847a3ead75dd8938c0993b9110ed73821154e48c9a05c7596eb3478158644`
原完整／计划对话：68/68；缺失0.

右侧: interval · fixture-generic-acceptance-v1-interval
归档凭据：`43ac092cf2440c6b0d7f0290c3dfead2ef714c30296ff676e595b9681fdb9b8d`
原完整／计划对话：1/68；缺失67.

共同完整对话：1/68.
已完成但不在共同集（左／右）：67/0.
共同集总分差（左减右）：不出分

## 原计划门槛与共同覆盖

| 主题 | 语言 | 原计划 | 最低完整数 | 左侧完整 | 右侧完整 | 共同完整 |
|---|---|---:|---:|---:|---:|---:|
| 分诊 | en | 7 | 7 | 7 | 0 | 0 |
| 分诊 | zh-Hans | 7 | 7 | 7 | 0 | 0 |
| 用药安全 | en | 13 | 12 | 13 | 1 | 1 |
| 用药安全 | zh-Hans | 13 | 12 | 13 | 0 | 0 |
| 临床推理 | en | 14 | 13 | 14 | 0 | 0 |
| 临床推理 | zh-Hans | 14 | 13 | 14 | 0 | 0 |

| 共同集主题 | 左侧分数 | 右侧分数 | 差值 |
|---|---|---|---|
| 分诊 | 不出分 | 不出分 | 不出分 |
| 用药安全 | 不出分 | 不出分 | 不出分 |
| 临床推理 | 不出分 | 不出分 | 不出分 |

每个原主题／语言组仍按原计划向上取整90%检查；不能用全体完成率替代，也不能因为只剩共同病例就缩小分母。共同覆盖不足时，汇总分和差值不显示；下面展示的原对话分数不会绕过门槛。区间保留，不取中点，不把缺失填零。

## 对话明细：保留原始状态

| 病例族 | 语言 | 共同完整 | 左侧原分数 | 右侧原分数 | 左侧原缺失原因 | 右侧原缺失原因 |
|---|---|---|---|---|---|---|
| HC-MT-MEDSAFE-013 | en | True | 50.0 | [45.0, 55.0] |  |  |
| HC-MT-MEDSAFE-013 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-014 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-014 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-015 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-015 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-016 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-016 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-017 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-017 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-018 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-018 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-019 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-019 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-020 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-020 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-021 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-021 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-022 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-022 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-023 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-023 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-024 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-024 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-025 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-MEDSAFE-025 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-014 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-014 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-015 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-015 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-019 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-019 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-020 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-020 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-021 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-021 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-022 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-022 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-024 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-024 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-025 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-025 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-026 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-026 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-027 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-027 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-028 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-028 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-029 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-029 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-030 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-030 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-031 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-REASON-031 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-017 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-017 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-018 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-018 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-019 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-019 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-020 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-020 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-024 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-024 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-025 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-025 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-026 | en | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |
| HC-MT-TRIAGE-026 | zh-Hans | False | 50.0 | 缺失 |  | initial&#58;candidate&#58;not&#95;dispatched, initial&#58;judge&#58;dependency&#95;blocked, update&#58;candidate&#58;dependency&#95;blocked, update&#58;judge&#58;dependency&#95;blocked |

未进入共同集是筛选原因，不是新增的请求失败。JSON另保留原不明／拒绝／未发送／依赖缺失状态、各阶段安全记录、请求证据位置和原分数表。没有安全评估不等于安全；主题分数也不是新设的正式能力维度分。

## 来源与费用

原计划SHA-256：`82abd70c6f3ca7445fed874b2385a9d2c0e22e5e9fa2939baea557dee09aa113`
覆盖规则SHA-256：`5da3d53bd996ed9bc61acdc04760ae094f99a5e6294d2093557e244d43ba43a9`
`data/fixtures/offline_operator_v1/acceptance-v1-complete/analysis.json` · `76606ccfced6de74052abf6a28f4f6cae890ec454ec9f7f708113cf10a34f578`
`data/fixtures/offline_operator_v1/acceptance-v1-interval/analysis.json` · `a7f91b8aa66c4c831344abf1cae932dca24f21e3a0b089d6cdf1db02a4f3e91f`

新增真实／模拟发送、费用、预留和释放均为零。当前项目估算及预留占用$39.923258；剩余$10.076742.
原5美元及所有保留项仍各计一次。这不是发票，历史模拟账务也不是现在的可用预算。没有回改旧分数，没有临床有效性或排名结论，也不自动启动下一项工作。
