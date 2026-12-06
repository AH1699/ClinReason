# S99 内部beta结果：规则已实现，证据覆盖仍不完整

采用34族／68个中英文版本；沿用原S36分数，未重新评分。模型与评审分列，顺序不是排名。

| 模型 | 评审 | 符合复用规则／68 | 34族总分 |
|---|---|---:|---|
| gemini-3.5-flash-lite | gemini-3.8-flash | 36/68 | 不可用 |
| gemini-3.5-flash-lite | MiniMax-M3 | 18/68 | 不可用 |
| gemini-3.8-flash | gemini-3.8-flash | 38/68 | 不可用 |
| gemini-3.8-flash | MiniMax-M3 | 13/68 | 不可用 |
| gemini-4-argon | gemini-3.8-flash | 18/68 | 不可用 |
| gemini-4-argon | MiniMax-M3 | 15/68 | 不可用 |
| MiniMax-M3.1-Flash | gemini-3.8-flash | 37/68 | 不可用 |
| MiniMax-M3.1-Flash | MiniMax-M3 | 14/68 | 不可用 |
| MiniMax-M3 | gemini-3.8-flash | 38/68 | 不可用 |
| MiniMax-M3 | MiniMax-M3 | 14/68 | 不可用 |

总分空缺是兼容证据不足，不是范围／算法未批准。缺失不算零、不缩分母，也不要求自动花钱补满。

## 原历史类别成绩（完整保留）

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

上表仍是历史16族：分诊5、用药安全5、推理6。括号是原可用／计划题族，不是34族分母。60个语言类别块、30个配对块、320个原位置及安全标记均在JSON中原样保存；不能把1/5覆盖的95分当作完整类别成绩。

临床／双语审核后置；来源限制、同厂商／同模型评审和确认题曝光仍需注意。无临床验证、全球排名或发布许可。

[JSON结果](../data/audit/s99_beta_results_v1.json) · [逐位置台账](../data/audit/s99_reporting_compatibility_v1.json) · [交付说明](S99_REPORTING_HANDOFF_ZH.md)
