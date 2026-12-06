# 在哪里找病例和答案，以及下一批怎么扩充

S88后公开作者目录为 **142个病例ID／284个语言版本**，合并已知重叠后 **141个机制组**。注册开发集仍125／250，独立草稿共17个ID。S85两个保留组不变，其余139组。[T批次](S88_BATCH_T_AUTHORING_ZH.md)新增三个原创双语作者草稿，不进入冻结集或S87拟议确认集。这不是全库语义去重或临床批准，未处理西安私人记录，也未扩大默认注册名单。

## 查找病例和答案

在项目目录运行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.authoring_batch_s88 catalog
```

输出逐项列出ID、已知机制组、注册状态、语言、病例哈希及答案文件位置。冻结的S85目录仍139／278，更早作者目录仍135／270；不改旧文件。[注册配置](../config/benchmark.json)仍控制125个已注册家庭。

| 病例方向 | 现有数量 | 去哪里看答案标准 |
|---|---:|---|
| Alpha 单轮问答 | 32 个已登记病例族 | JSONL 中每条病例的 `reference_answer`、`critical_requirements`、`critical_errors` |
| 患者多轮对话 | 51 个已登记病例族 | 每一轮的必答要求和严重错误；真正评分时，还必须明确选择并冻结与病例版本匹配的评分边界 |
| 专业临床任务 | 42 个已登记病例族 | 各语言版本的 `reference_elements` 和 `critical_errors`；暂未开放专业任务评分 |
| O、P、Q、R 独立草稿 | 10 个未登记病例族 | 病例、评分边界、参考回答、对照回答和来源映射分别保存，见下方链接 |
| S 独立草稿 | 4 个编号，净增 3 个族组 | [病例](../data/authoring/batch_s_cases.json)、[锚点](../config/multiturn_criterion_anchors_batch_s_v1.json)、[参考回答](../data/authoring/batch_s_contrasts_v1.json)、[来源](../data/authoring/batch_s_provenance.json)；其中两组保留作确认 |
| T独立草稿 | 3个ID／3个拟新增组 | [病例](../data/authoring/batch_t_cases.json)、[锚点](../config/multiturn_criterion_anchors_batch_t_v1.json)、[参考](../data/authoring/batch_t_contrasts_v1.json)、[来源](../data/authoring/batch_t_provenance.json)；不进入冻结／确认集 |

[O 批次](BATCH_O_STANDALONE_ZH.md)讨论液体负荷与肾功能之间的取舍，以及营养补充后的电解质变化。[P 批次](S54_LIVE_ADMISSION_AND_BATCH_P_ZH.md)讨论血小板计数不可靠、诊室与家中血压不一致。这些答案目前都是作者草稿，不代表已有临床专家认可；它们也没有自动进入当前评分实验。

## 下一批具体做什么

长期目标仍是 **500个不同机制组**，按当前已知重叠核对还差 **359组**。翻译和对照回答不增加家庭。T批次已完成，不自动开启下一批。[S87 v2](S87_CALIBRATION_FINISH_LINE_ZH.md)明确下一项仍是拟议S86诊断；60家庭只是未批准的后续规模例子，不授权准备案例、复用这些草稿作确认或花费。

[S64／R 批次](S64_DEVELOPMENT_CALIBRATION_ZH.md)新增低钠检测偏差伴真实血脂风险，以及疑似 ACE 抑制剂肠道水肿后的再用药边界。[题目](../data/authoring/batch_r_cases.json)、[锚点](../config/multiturn_criterion_anchors_batch_r_v1.json)、[对照回答](../data/authoring/batch_r_contrasts_v1.json)和[来源记录](../data/authoring/batch_r_provenance.json)放在旧实验扫描范围之外。H153／H154 未结案；运行 `python3 -m scripts.audit_batch_r` 只能检查结构，不产生模型分数或难度结论。

[Q 批次](S59_BATCH_Q_CASE_EXPANSION_ZH.md)已完成原定四个新问题。S60／S61 绑定并演练了 O／P／Q 八族；单独获批的 S62 现已收束，见 [S63 结果](S63_STANDALONE_PILOT_RESULTS_ZH.md)。目前有 39 格首评总分和六格完整复评，输出耗尽及引用格式失败均保留。这些工作没有自动登记或增加病例族。扩题继续独立推进：根据读数找需要核查的答案要求，不回头改已测病例，也不为显得困难而凑分。重点仍是多种解释、病程变化、治疗利弊和改变行动的新证据。患者问题不要点破结论，并保留应当克制处理的场景，避免“一律急诊”成为得分捷径。

每个病例交付一套完整材料：自然的中英文对话、分轮次的预期行为、可接受的其他答法、拟定严重错误、参考回答及有控制的遗漏示例，并逐项说明答案要求由哪条公开证据支持。真实发表病例用于提取临床机制和决策过程，不直接充当新病例的标准答案。来源本身不能解决的问题、语言歧义和临床不确定性，边写边记入后续专家审阅清单。公开草稿不带患者身份信息，也不复制原始病历图片。

新批次进入实验前，先核对是否与已有开发集或预留集重复，再检查病例与答案的版本绑定，并单独冻结实验材料。不修改旧实验，也不为了让低档模型落在 60–70 分、平均约 80 分、高档约 90 分而倒推标签。这些数字仍是观察目标。临床和双语专家审阅可以后置，但没有取消。

目录检查只证明数量、编号、语言配对和文件位置等结构正确，不证明病例医学正确、足够困难或可以发布。

## 原定四族扩充已经写成草稿

[S59／Q 批次](S59_BATCH_Q_CASE_EXPANSION_ZH.md)新增四个方向：补铁后的低磷问题、术后炎症性伤口与感染、高钙诊断未清时的手术决策，以及混合试验即刻纠正但出血加重。八份中英对话配有 28 个要求位置、八份首轮参考回答和 24 份完整／删项／危险追问示例。

原来这里只列了两条线索，现在它们和另外两条公开病例机制都已写成完整草稿。[题目](../data/multiturn/batch_q_cases.json)、[评分边界](../config/multiturn_criterion_anchors_batch_q_v1.json)、[参考回答](../data/multiturn/batch_q_contrasts_v1.json)和[来源映射](../data/multiturn/batch_q_provenance.json)仍在默认名单之外；H149–H152 记录专家需核查的问题。本次不产生分数，也不能宣称已经证明题目更难。

运行 `python3 -m scripts.audit_batch_q` 可以复查结构、版本及公开开发／预留题中的报告标识重合情况。相关题的语义分组仍需人工核查。S60 采用 O 的 S52 衍生版，本目录仍指向原编写文件；版本变化不增加病例族。S62 的参数、门槛及一次性授权只适用于已经收束的那次运行，不能借这些草稿或剩余额度重开 S58 或 S62。
