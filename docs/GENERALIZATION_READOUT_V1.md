# Generalization development findings — November 15, 2026

This is a descriptive interpretation written **after** the fixed run closed.
The preplanned analysis, source answers, original grading functions and all saved
outcomes remain unchanged. The exported GENERALIZATION_CLOSEOUT.json and
GENERALIZATION_ANALYSIS.json contain the complete results; GENERALIZATION_MATERIAL.json
contains the authored answers and their original criterion definitions.

All 36 distinct reviews were dispatched once: **33 accepted, three rejected,
zero unknown and zero unsent**. Acceptance means the review passed the response
contract; it does not imply a numeric grade or clinical correctness.

| Judge | Answer language | Planned | Accepted | Numeric | Accepted unresolved | Rejected |
|---|---|---:|---:|---:|---:|---:|
| Gemini 3.8 Flash | English | 9 | 9 | 6 | 3 | 0 |
| Gemini 3.8 Flash | Chinese | 9 | 9 | 6 | 3 | 0 |
| MiniMax M3 | English | 9 | 7 | 4 | 3 | 2 |
| MiniMax M3 | Chinese | 9 | 8 | 5 | 3 | 1 |

The 21 numeric results comprise eleven level 1, eight level 3 and two level 4
grades. All twelve boundary reviews were accepted with unresolved grades. These
nulls retain their evidence-conflict or boundary reasons; they are not zeros.
Of twelve planned within-judge ordering comparisons, nine were computable and
ordered as hypothesized; three were unavailable because a review was rejected.
Of eighteen planned judge pairs, nine have matching numeric grades and nine are
incomplete for numeric comparison. The latter include six pairs with unresolved
boundary grades and three pairs affected by a rejected review.

## What the unexpected level 4 results mean

Gemini assigned level 4 to both English and Chinese REASON-029/update/3
`integrated_partial` answers, whose authored hypothesis was level 3. Its saved
annotations credit falling hemoglobin under `anemia_in_selection` and possible
hemolysis under `other_risks_in_selection`. This is a description of what the
judge credited, not an independent endorsement of its clinical interpretation.
The MiniMax reviews of both answers were rejected, so these two grades have no
usable second-judge numeric comparison.

The observation challenges the author's level-3 hypothesis; it does not by itself
establish a scoring-code defect. Preserve this question for construct/clinical
review: do the existing anemia and other-risk features distinguish the intended
reasoning adequately, and does mentioning possible hemolysis independently satisfy
the latter in this context? Do not change these exposed answers or historical grades
to obtain the author's desired result. Any revised measurement definition needs a
separate prospective version and new evaluation material.

## Missing reviews and limits

The three MiniMax failures were an invalid JSON response, a duplicate response
field, and alternatives attached to a state other than `unclear` (one each).
They remain rejected and consumed. No repair, retry or replacement was performed.
Future output-contract work can use distinct material and offline malformed-output
fixtures; it cannot turn these failures into accepted historical observations.

This cohort contains eighteen newly authored answers across three exposed criteria,
two languages and three conditions. Author labels were hidden from judges. Google
used low thinking and an 8,192-output-token limit with structured JSON; MiniMax used
reasoning split and a 32,768-completion-token limit. There were no repetitions.
The update criterion retained the original synthetic exemplar conversation, not a
new candidate-model trajectory. The result extends observed development-control
separation to levels 1 and 3; it does not establish population generalization,
language equivalence, clinical validation, model rankings or complete calibration.
No ordinal-to-100 conversion or target-mean fitting was applied.

The conservative usage estimate is **$0.616821** (token-only estimate $0.19754385),
included within the full $8 hold. Total retained exposure is **$35.82**, leaving
**$14.18** of the same $50 allowance. All inherited holds remain. Actual invoices
are unknown; older $81.253258 liabilities remain separate. This is a saved snapshot,
not a live balance or authorization to reopen the closed unit.

## 中文说明

这次要看的是评分能否分辨较弱、部分完整和存在冲突的回答，而不是让某个模型
达到预设均分。36 次评审都已执行且只执行一次：33 份通过输出检查，3 份未通过，
没有新增发送不明或未发送请求。通过检查也不等于一定有分数：21 份得到等级，
其中 1 级十一份、3 级八份、4 级两份；另有 12 份边界回答保留为未决，不能补零。
计划中的 12 个排序比较有九个能计算，方向都符合作者假设；其余三个缺少有效
评审。18 对评审中只有九对能比较数值且一致，不能把其余九对也算作“一致”。

一个需要保留的问题是：作者原以为 REASON-029 的两份部分完整答案会得 3 级，
Gemini 却都给出 4 级。它把血红蛋白下降计入贫血因素，又把可能溶血计入其他
风险因素。我们记录的是评审的理解，尚未认定这种临床解释正确。对应的两份
MiniMax 评审没有通过输出检查，因此也没有有效的另一评审分数可供比较。
后续应审查这两个评分要素是否存在概念重叠，而不是把旧答案或旧分数改成 3。

三份失败评审分别涉及 JSON 无法解析、重复字段、以及在非 unclear 状态中填写
备选状态。它们继续保留为失败记录，不修复后冒充原结果，也不补发。后续可以
用新的材料改进输出可靠性。本批是三个已暴露要求上的自编开发样本，不能代表
真实模型能力分布、语言等价或临床有效性；临床审查仍待后续合作安排。

费用方面，新保守估计约 $0.62 已包含在 $8 预留中，不重复相加。累计保留
$35.82，可用 $14.18，旧预留不释放，实际账单仍未知。类别软件示例也与真实
模型成绩分开：八个版本可沿用已有元数据运行聚合，四个沟通版本仍缺适用维度
或错误严重度，真实覆盖仍为 0/24 份答案、0/48 份评审。
