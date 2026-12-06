# 已关闭测试的响应分类

这是实际已关闭单元的只读重放，不是新实验。旧状态、失败原因、判分和费用原样保留。

计划16项，13项原先接受、1项不确定、2项未执行。13份完整响应均通过既有本地验证；其余3项不可评估，不算无效输出或零分。

| 位置 | 历史状态 | 捕获 | 供应商完成及身份 | 本地合同 | 严格响应规则 | 用量状态 |
|---|---|---|---|---|---|---|
| 0 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 1 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 2 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 3 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 4 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 5 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 6 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 7 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 8 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 9 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 10 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 11 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 12 | accepted | complete_capture | 是 | 是 | 是 | known_conservative_estimate |
| 13 | unknown | empty_capture | 不可评估 | 不可评估 | 不可评估 | unknown_charge_no_complete_capture |
| 14 | never_reached | not_reached_in_closed_unit | 不可评估 | 不可评估 | 不可评估 | not_assessable |
| 15 | never_reached | not_reached_in_closed_unit | 不可评估 | 不可评估 | 不可评估 | not_assessable |

诊断条目状态（包含一次已完成重复评审，不是独立样本）：
`{"graded": 12, "unresolved_anchor": 31}`

本次真实响应没有出现“本地有效但严格试验不接受”的区间／边界待定结果。该区别由有限内存样例检验，不能把样例数量当作实测发生率。

位置13仍不确定，没有状态码、用量或正文。不能补推当时捕获的异常，也不能改说确定未发送。位置14–15未执行，不构成补发权限。

本地验证只检查既有格式、身份、证据范围和条目约束，不证明语义、临床正确或服务商强制执行所有schema。严格试验、全轮成功及重复一致性结论均未改变。

总分96.65及分类成绩不变。新增调用、费用和预留为零；同一个累计50美元上限下，占用35.923258美元、剩余14.076742美元。所有旧保留项及7.10美元整轮预留不释放。

[JSON](../../data/audit/finer_outcome_diagnostics_v1_readout.json)
