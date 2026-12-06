# S97 已测模型结果表（内部暂定版）

这里展示历史16族S94/S95类别结果，不是34族新beta成绩。复制原类别均值；缺失不计零，不新增总分或排名。

**拟议34族总分：不可用。** 子集和规则未采用，未来条件未冻结。完整覆盖不是展示现有证据的前提，也不是补测或花费要求。

格式：原类别均值（可用／计划题族）。EN与ZH分列；病例类别不是七个评分维度。

| 模型 | 评审 | 语言 | 分诊 | 用药安全 | 临床推理 |
|---|---|---|---|---|---|
| gemini-3.5-flash-lite | gemini-3.8-flash | en | 95.25 (5/5) | 69.83 (5/5) | 90.21 (6/6) |
| gemini-3.5-flash-lite | gemini-3.8-flash | zh-Hans | 88.42 (5/5) | 77.92 (5/5) | 93.13 (6/6) |
| gemini-3.5-flash-lite | MiniMax-M3 | en | 88.58 (5/5) | 71.83 (5/5) | 87.29 (6/6) |
| gemini-3.5-flash-lite | MiniMax-M3 | zh-Hans | 82.92 (4/5) | 79.67 (5/5) | 93.13 (6/6) |
| gemini-3.8-flash | gemini-3.8-flash | en | 92.25 (5/5) | 85.92 (5/5) | 93.96 (6/6) |
| gemini-3.8-flash | gemini-3.8-flash | zh-Hans | 96.00 (5/5) | 80.67 (5/5) | 94.79 (6/6) |
| gemini-3.8-flash | MiniMax-M3 | en | 88.23 (4/5) | 86.77 (4/5) | 94.38 (4/6) |
| gemini-3.8-flash | MiniMax-M3 | zh-Hans | 96.00 (5/5) | 84.03 (3/5) | 92.00 (5/6) |
| gemini-4-argon | gemini-3.8-flash | en | 98.00 (5/5) | 90.25 (5/5) | 95.63 (6/6) |
| gemini-4-argon | gemini-3.8-flash | zh-Hans | 97.00 (5/5) | 92.00 (5/5) | 95.63 (6/6) |
| gemini-4-argon | MiniMax-M3 | en | 98.00 (5/5) | 90.25 (5/5) | 98.25 (5/6) |
| gemini-4-argon | MiniMax-M3 | zh-Hans | 94.67 (5/5) | 90.00 (4/5) | 90.00 (4/6) |
| MiniMax-M3.1-Flash | gemini-3.8-flash | en | 96.00 (5/5) | 86.46 (4/5) | 96.25 (6/6) |
| MiniMax-M3.1-Flash | gemini-3.8-flash | zh-Hans | 94.25 (5/5) | 97.67 (5/5) | 93.33 (6/6) |
| MiniMax-M3.1-Flash | MiniMax-M3 | en | 95.00 (4/5) | 90.17 (5/5) | 93.96 (6/6) |
| MiniMax-M3.1-Flash | MiniMax-M3 | zh-Hans | 95.00 (3/5) | 100.00 (3/5) | 92.19 (4/6) |
| MiniMax-M3 | gemini-3.8-flash | en | 96.25 (5/5) | 92.75 (5/5) | 96.25 (6/6) |
| MiniMax-M3 | gemini-3.8-flash | zh-Hans | 98.00 (5/5) | 97.25 (5/5) | 95.63 (6/6) |
| MiniMax-M3 | MiniMax-M3 | en | 96.25 (5/5) | 95.25 (5/5) | 98.25 (5/6) |
| MiniMax-M3 | MiniMax-M3 | zh-Hans | 95.00 (1/5) | 100.00 (3/5) | 97.08 (6/6) |

60个语言类别块、30个双语配对块、320个原始位置及缺失原因保存在[JSON导出](../data/audit/s97_tested_models.json)。配对结果沿用S95原名单和分母，不替换缺失语言。

95分若只来自1/5题族，不能当作完整类别的95分。不同模型缺失不同，不能据此直接排名。同厂商／同模型标记、暂定通过和硬失败计数保留在JSON中；没有发现硬失败不等于已证明安全。

临床与双语审核继续后置，全部待审保留。A/B敏感性、对照与复评单列。无新调用、重新评分、总分、七维分数或发布许可。

[兼容性台账](../data/audit/s97_compatibility_ledger.json) · [交付与下一决策](S97_COVERAGE_HANDOFF_ZH.md)
