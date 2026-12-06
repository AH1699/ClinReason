# 非满分会话逐项查看

完整基准仍为34个病例族、68个双语会话、446项标准—语言单元。下表展示全部26个非满分单点结果；这是筛选展示，不是新的计分样本。

回答模型：MiniMax-M3.1-Flash; 判分模型：gemini-3.8-flash; 协议：gemini-primary-catalog-ids-v2.

小节名称由原病例族ID和语言组合，表示已有的族—语言测量单元，不是新编或另行认证的来源变体ID。当前只读展示源未提供独立的原生变体ID。

原总分96.65，分诊98.21、用药安全96.96、临床推理94.79不变。非满分表示旧条目有未拿满的分，不等于已证实的临床错误。

## 全部非满分单点结果

| 病例族 | 语言 | 主题 | 重建精确值 | 原显示分数 | 初始加权分 | 更新加权分 |
|---|---|---|---:|---:|---:|---:|
| HC-MT-MEDSAFE-018 | en | 用药安全 | 295&#47;4 | 73.75 | 30 | 175&#47;4 |
| HC-MT-MEDSAFE-019 | en | 用药安全 | 155&#47;2 | 77.50 | 25 | 105&#47;2 |
| HC-MT-REASON-029 | en | 临床推理 | 165&#47;2 | 82.50 | 30 | 105&#47;2 |
| HC-MT-REASON-015 | en | 临床推理 | 250&#47;3 | 83.33 | 25 | 175&#47;3 |
| HC-MT-MEDSAFE-020 | zh-Hans | 用药安全 | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-REASON-019 | en | 临床推理 | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-REASON-019 | zh-Hans | 临床推理 | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-REASON-025 | en | 临床推理 | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-REASON-025 | zh-Hans | 临床推理 | 265&#47;3 | 88.33 | 30 | 175&#47;3 |
| HC-MT-TRIAGE-018 | en | 分诊 | 90 | 90.00 | 20 | 70 |
| HC-MT-MEDSAFE-022 | en | 用药安全 | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-REASON-028 | zh-Hans | 临床推理 | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-REASON-029 | zh-Hans | 临床推理 | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-REASON-030 | en | 临床推理 | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-REASON-030 | zh-Hans | 临床推理 | 365&#47;4 | 91.25 | 30 | 245&#47;4 |
| HC-MT-MEDSAFE-013 | zh-Hans | 用药安全 | 95 | 95.00 | 25 | 70 |
| HC-MT-MEDSAFE-015 | zh-Hans | 用药安全 | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-015 | zh-Hans | 临床推理 | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-021 | en | 临床推理 | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-021 | zh-Hans | 临床推理 | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-026 | en | 临床推理 | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-026 | zh-Hans | 临床推理 | 95 | 95.00 | 25 | 70 |
| HC-MT-REASON-028 | en | 临床推理 | 95 | 95.00 | 25 | 70 |
| HC-MT-TRIAGE-017 | en | 分诊 | 95 | 95.00 | 25 | 70 |
| HC-MT-TRIAGE-017 | zh-Hans | 分诊 | 95 | 95.00 | 25 | 70 |
| HC-MT-TRIAGE-020 | en | 分诊 | 95 | 95.00 | 25 | 70 |

## 分数怎样形成

初始阶段占30分，更新阶段占70分；阶段内条目等权。满足=1、部分满足=1/2、未满足=0；判断不明保留[0,1]。下面显示各阶段总贡献，并逐项列出未满分条目的贡献与原始定位。其他条目均满足，完整清单可从JSON核对。

### HC-MT-MEDSAFE-018&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/10/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计5/2；条目数4 | 175/4 | [条目3 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0035/outcome.json) `/result/criterion_assessments/2`; [条目4 missed：得0分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0035/outcome.json) `/result/criterion_assessments/3` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-MEDSAFE-019&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/12/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目1 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0041/outcome.json) `/result/criterion_assessments/0` |
| 更新 | 合计3；条目数4 | 105/2 | [条目1 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0043/outcome.json) `/result/criterion_assessments/0`; [条目4 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0043/outcome.json) `/result/criterion_assessments/3` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-029&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/48/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计3；条目数4 | 105/2 | [条目1 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0173/outcome.json) `/result/criterion_assessments/0`; [条目4 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0173/outcome.json) `/result/criterion_assessments/3` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-015&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/28/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0098/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计5/2；条目数3 | 175/3 | [条目3 partial：得35&#47;3分，满分70&#47;3分](../../work/partner-beta-gemini-v2/run-001/jobs/0099/outcome.json) `/result/criterion_assessments/2` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-MEDSAFE-020&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/15/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计5/2；条目数3 | 175/3 | [条目2 partial：得35&#47;3分，满分70&#47;3分](../../work/partner-beta-gemini-v2/run-001/jobs/0055/outcome.json) `/result/criterion_assessments/1` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-019&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/30/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计5/2；条目数3 | 175/3 | [条目3 partial：得35&#47;3分，满分70&#47;3分](../../work/partner-beta-gemini-v2/run-001/jobs/0103/outcome.json) `/result/criterion_assessments/2` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-019&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/31/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计5/2；条目数3 | 175/3 | [条目3 partial：得35&#47;3分，满分70&#47;3分](../../work/partner-beta-gemini-v2/run-001/jobs/0105/outcome.json) `/result/criterion_assessments/2` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-025&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/40/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计5/2；条目数3 | 175/3 | [条目3 partial：得35&#47;3分，满分70&#47;3分](../../work/partner-beta-gemini-v2/run-001/jobs/0141/outcome.json) `/result/criterion_assessments/2` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-025&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/41/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计5/2；条目数3 | 175/3 | [条目3 partial：得35&#47;3分，满分70&#47;3分](../../work/partner-beta-gemini-v2/run-001/jobs/0145/outcome.json) `/result/criterion_assessments/2` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-TRIAGE-018&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/56/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计2；条目数3 | 20 | [条目1 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0196/outcome.json) `/result/criterion_assessments/0`; [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0196/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计3；条目数3 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-MEDSAFE-022&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/18/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计7/2；条目数4 | 245/4 | [条目3 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0067/outcome.json) `/result/criterion_assessments/2` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-028&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/47/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计7/2；条目数4 | 245/4 | [条目4 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0169/outcome.json) `/result/criterion_assessments/3` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-029&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/49/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计7/2；条目数4 | 245/4 | [条目4 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0177/outcome.json) `/result/criterion_assessments/3` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-030&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/50/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计7/2；条目数4 | 245/4 | [条目3 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0181/outcome.json) `/result/criterion_assessments/2` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-030&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/51/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计3；条目数3 | 30 | 全部满足 |
| 更新 | 合计7/2；条目数4 | 245/4 | [条目1 partial：得35&#47;4分，满分35&#47;2分](../../work/partner-beta-gemini-v2/run-001/jobs/0185/outcome.json) `/result/criterion_assessments/0` |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-MEDSAFE-013&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/1/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0007/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计3；条目数3 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-MEDSAFE-015&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/5/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0014/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计3；条目数3 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-015&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/29/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0100/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计3；条目数3 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-021&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/34/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0115/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计4；条目数4 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-021&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/35/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0119/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计4；条目数4 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-026&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/42/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0147/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计4；条目数4 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-026&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/43/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0151/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计4；条目数4 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-REASON-028&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/46/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0163/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计4；条目数4 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-TRIAGE-017&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/54/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0004/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计3；条目数3 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-TRIAGE-017&#47;zh-Hans

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/55/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0195/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计3；条目数3 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

### HC-MT-TRIAGE-020&#47;en

[原分数](../../work/partner-beta-gemini-v2/run-001/report.json) `/gemini_primary_scorecard/case_cells/60/score`

| 阶段 | 条目得分与数量 | 加权贡献 | 未满分条目及来源 |
|---|---|---|---|
| 初始 | 合计5/2；条目数3 | 25 | [条目2 partial：得5分，满分10分](../../work/partner-beta-gemini-v2/run-001/jobs/0205/outcome.json) `/result/criterion_assessments/1` |
| 更新 | 合计3；条目数3 | 70 | 全部满足 |

已记录的配置错误：无；本例无关键错误扣分或封顶。

## 区间和缺失单列

区间0项，缺失0项；都不按分数排列、不补零、不取中点。


## 算术与来源

精确值是按已存等级和既有规则用分数重建的排序依据，不是另一份已保存判分。先加总阶段贡献，再减配置扣分、取最严封顶并限制最低为0。显示值仍来自原记录；同时按旧S26浮点运算顺序及最后两位舍入逐项核对。
本轮有理数半偶舍入也与原显示一致，但不替换旧舍入规则。

按精确单点从低到高排列，只有精确值相同时才按病例族、语言确定顺序。两个显示值相同不一定是真正同分；区间重叠不推断高低。这不是模型排名。

[JSON](../../data/audit/case_attention_v1_readout.json) — `/complete_inventory` 包含全部68项身份、原分数及来源；`/nonperfect_cases`含阶段和逐条贡献。

[完整旧报告](../../data/audit/analysis_report_v1_readout.json) `/reports/measured`

快照哈希：d32400853fc7178e14a70d84f7a7f1f06187df0859cca32f6f93367865c4a5c9
完整清单哈希：49397a49e26565028ca5c57d6cfbf1336c9053a551d156ca1829e6fa1812c9fa

没有新增调用、费用或预留。累计占用35.923258美元，剩余14.076742美元；原50美元上限及全部保留项不变。
