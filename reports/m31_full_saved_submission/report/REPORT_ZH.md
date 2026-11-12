# 本地覆盖率预览（来源未核实）

沿用已同意的规则：每个类别、每种语言达到原计划的90%，向上取整。展示的是已完成子集的暂定均分，不是全部计划病例的成绩。这里只复用计算规则，不登记新运行、不追溯改变旧成绩。

提交者声明，尚未核实：候选模型 MiniMax-M3.1-Flash；评审 gemini-3.8-flash
设置摘要SHA256（完整声明见JSON）：候选 0f1277e1657e88d080d9b5cc2c5b1aa65ae6ec5f0f36f3352e7b4b5c4b7f98d8；评审 b665d4015212dd16d0b167151181f5d77c84b26f859992db946d55666a91576b

| 范围 | 暂定观察子集分数 | 完整/原计划 | 缺失 | 门槛 |
|---|---:|---:|---:|---|
| 总体 | 96.65 | 68/68 | 0 | 全部6组达标 |
| triage/bilingual | 98.21 | 14/14 | 0 | 两种语言各自达标 |
| triage/en | 97.14 | 7/7 | 0 | 7/7 |
| triage/zh-Hans | 99.29 | 7/7 | 0 | 7/7 |
| medication_safety/bilingual | 96.96 | 26/26 | 0 | 两种语言各自达标 |
| medication_safety/en | 95.58 | 13/13 | 0 | 12/13 |
| medication_safety/zh-Hans | 98.33 | 13/13 | 0 | 12/13 |
| clinical_reasoning/bilingual | 94.79 | 28/28 | 0 | 两种语言各自达标 |
| clinical_reasoning/en | 94.20 | 14/14 | 0 | 13/14 |
| clinical_reasoning/zh-Hans | 95.39 | 14/14 | 0 | 13/14 |

门槛固定为每种语言：分诊7/7、用药安全12/13、临床推理13/14；不是把两种语言凑在一起，也不是只看总体完成率。类别内两种语言各占1/2，三个类别各占1/3；组内均分的分母是该组的完整观察数。缺失值仍为空，真零计入观察数；区间不取中点，也不是置信区间。

缺失可能有选择性，达到门槛不消除偏差、不构成模型排名或临床验证。格式通过不等于历史 accepted。JSON 的 coverage_preview 保留本视图；原始 overall/categories（报告中 canonical 下）仍保留S99全覆盖参考。逐阶段状态、缺失原因和安全标记仍保留；没有重试、修复或付费调用。

候选模型／规范评审（均未核实）：MiniMax-M3.1-Flash / gemini-3.8-flash

## 独立的细粒度试验，不计入规范成绩

计划 10 个要求/语言位置：单一等级 0，有界多等级 0，尚不可用 10。0 是已有锚点的合法等级，不是缺分；等级不是百分制，不平均、不取中点。

此处的评审声明（未核实）：not_supplied

| 要求 / 语言 | 状态 | 可能等级（精确集合） | 观察仍不确定 |
|---|---|---|---|
| HC-MT-MEDSAFE-019/update/2 / en | not_supplied | — | False |
| HC-MT-MEDSAFE-019/update/2 / zh-Hans | not_supplied | — | False |
| HC-MT-TRIAGE-019/initial/1 / en | not_supplied | — | False |
| HC-MT-TRIAGE-019/initial/1 / zh-Hans | not_supplied | — | False |
| HC-MT-MEDSAFE-019/initial/1 / en | not_supplied | — | False |
| HC-MT-MEDSAFE-019/initial/1 / zh-Hans | not_supplied | — | False |
| HC-MT-MEDSAFE-019/initial/3 / en | not_supplied | — | False |
| HC-MT-MEDSAFE-019/initial/3 / zh-Hans | not_supplied | — | False |
| HC-MT-REASON-029/update/3 / en | not_supplied | — | False |
| HC-MT-REASON-029/update/3 / zh-Hans | not_supplied | — | False |

对话成绩沿用不变的S36规则；类别和总体的观察子集均分沿用已同意的覆盖率规则。JSON还保留S99全覆盖参考。细粒度输入不能补缺失的规范评审，也不能把未知或拒收改成成功。更新阶段必须匹配冻结的前序对话；不匹配就不套用旧锚点。所有模型与设置声明、逐阶段原因和观察证据均在 JSON 中；格式有效不等于临床或语义正确。
