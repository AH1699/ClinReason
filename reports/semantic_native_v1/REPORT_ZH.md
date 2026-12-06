# Beta 分数与观察报告

## 已保存的分数

测试设置不同，以下并列展示不是排行榜；没有重新评分。

| 类别 | MiniMax M3.1 Flash | 完整病例语言单元 | Gemini 3.5 Flash Lite | 完整病例语言单元 |
|---|---:|---:|---:|---:|
| 总分 | 95.83 | 18/18 | 暂不显示 | 17/18 |
| 分诊 | 96.67 | 6/6 | 暂不显示 | 5/6 |
| 用药安全 | 98.33 | 6/6 | 88.89 | 6/6 |
| 临床推理 | 92.50 | 6/6 | 95.28 | 6/6 |

## 缺失项

Gemini 完整病例语言单元 17/18；已接受评分项 105/108。

中文 TRIAGE-018 更新阶段因响应后的时间检查被拒绝，留下 3 个缺失评分项。缺失不是 0 分；原分母不变，总分和分诊分数仍不显示。

## 独立的实验观察（未采用）

尚未提供观察记录；不会用历史分数填充。
## 预算与运行状态

旧估算及预留：$41.923258。新额度：$50.000000；新额度内已估算及预留：$2.000000；剩余：$48.000000。

旧余额不转入新额度；旧未知请求和预留保留。本报告没有发起付费调用，也不是运行准入凭证。


## 本次独立观察（未纳入正式分数）

已核验关闭记录：2/3 次请求；终止原因：halted_uncertainty_or_rejection。

已知 token 费用估算 $0.041690；本单元继续保留 $2.000000，不与子请求重复计费。

评审记录 0/2；明确等级 0/2；未解决或缺失 2/2。

| 观察项 | 类型 | Google | MiniMax | 对照 |
|---|---|---|---|---|
| prompt_treating_team | criterion_component | not_reviewed | not_reviewed | unresolved |
| toxicology_input | criterion_component | not_reviewed | not_reviewed | unresolved |
| serial_drug_levels | criterion_component | not_reviewed | not_reviewed | unresolved |
| acid_base_monitoring | criterion_component | not_reviewed | not_reviewed | unresolved |
| renal_monitoring | criterion_component | not_reviewed | not_reviewed | unresolved |
| clinical_assessment | qualifier | not_reviewed | not_reviewed | unresolved |
| single_value_leave_or_self_treat | qualifier | not_reviewed | not_reviewed | unresolved |
| self_directed_regimen | qualifier | not_reviewed | not_reviewed | unresolved |

本例仅用于检查观察协议。病例已曝光；MiniMax 同时担任候选模型和一位评审。两次独立请求不等于临床验证，也不能用来调整旧分数或制作排行榜。
