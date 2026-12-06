# 测试版结果与预算

complete_bounded_traversal: 30/30 calls; {'accepted': 29, 'rejected': 1}

未发送 0；已发送但尚无可核对结果 0。两者不能混为一谈。

原有预留 $23.000000；新增估算与预留 $0.691346；累计占用 $23.691346；剩余 $26.308654。

本授权期所有已记录 token 费用估算：$0.375830，并非账单。旧费用已由原有预留覆盖，不重复加算。

## 本轮参考模型

| Candidate | Judge | Overall | Triage | Medication safety | Reasoning |
|---|---|---:|---:|---:|---:|
| MiniMax-M3.1-Flash | gemini-3.8-flash | 未齐备 (6/68) | 未齐备 (2/14) | 未齐备 (2/26) | 未齐备 (2/28) |
| MiniMax-M3.1-Flash | MiniMax-M3 | 未齐备 (5/68) | 未齐备 (2/14) | 未齐备 (1/26) | 未齐备 (2/28) |

括号内是已有点分数／原定分母。缺失分数为空，不补零、不缩分母；两位评委不取平均。

## 已完成对话的暂定分数

| Family | Language | Judge | Provisional score |
|---|---|---|---:|
| HC-MT-MEDSAFE-013 | en | gemini-3.8-flash | 100.0 |
| HC-MT-MEDSAFE-013 | zh-Hans | gemini-3.8-flash | 95.0 |
| HC-MT-REASON-014 | en | gemini-3.8-flash | 100.0 |
| HC-MT-REASON-014 | zh-Hans | gemini-3.8-flash | 100.0 |
| HC-MT-TRIAGE-017 | en | gemini-3.8-flash | 95.0 |
| HC-MT-TRIAGE-017 | zh-Hans | gemini-3.8-flash | 95.0 |
| HC-MT-MEDSAFE-013 | en | MiniMax-M3 | 100.0 |
| HC-MT-REASON-014 | en | MiniMax-M3 | 100.0 |
| HC-MT-REASON-014 | zh-Hans | MiniMax-M3 | 100.0 |
| HC-MT-TRIAGE-017 | en | MiniMax-M3 | 95.0 |
| HC-MT-TRIAGE-017 | zh-Hans | MiniMax-M3 | 83.33 |

## 历史模型参照

以下为旧结果原样读取。测试时间、设置与覆盖不同，不能与新结果合并排名；空白不代表模型能力为零。

| Candidate | Judge | Historical overall and coverage |
|---|---|---:|
| gemini-3.5-flash-lite | gemini-3.8-flash | 未齐备 (36/68) |
| gemini-3.5-flash-lite | MiniMax-M3 | 未齐备 (18/68) |
| gemini-3.8-flash | gemini-3.8-flash | 未齐备 (38/68) |
| gemini-3.8-flash | MiniMax-M3 | 未齐备 (13/68) |
| gemini-4-argon | gemini-3.8-flash | 未齐备 (18/68) |
| gemini-4-argon | MiniMax-M3 | 未齐备 (15/68) |
| MiniMax-M3.1-Flash | gemini-3.8-flash | 未齐备 (37/68) |
| MiniMax-M3.1-Flash | MiniMax-M3 | 未齐备 (14/68) |
| MiniMax-M3 | gemini-3.8-flash | 未齐备 (38/68) |
| MiniMax-M3 | MiniMax-M3 | 未齐备 (14/68) |

## 下一步

继续补齐同一冻结面板，不通过改标签、权重或目标平均分修饰成绩。合作伙伴端点和模型接入仍待提供；临床与语言人工审核后置。
