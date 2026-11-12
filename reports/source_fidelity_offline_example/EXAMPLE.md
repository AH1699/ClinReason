# One fact, three separate checks

These are **authored offline illustrations**, including the imagined reviewer
responses. No model was called. They do not change any benchmark score.

The source says: first sodium **137**, repeat sodium **139**. Answer A repeats
137/139; answer B repeats 137/137. No medical interpretation is needed.

| Illustration | Exact quotes valid? | Status matches supplied facts? | Repeat consistency |
|---|---|---|---|
| A called “supported” | Yes | Yes | Not tested by one observation |
| B called “supported” | Yes | **No** | Not tested by one observation |
| A called “supported”, then “contradicted” | Yes for both | Yes, then no | **Disagrees**; neither result is voted away |
| A called “unresolved” | Yes | Unresolved, not a zero | Unresolved |
| No reviewer response | Missing | Missing, not a zero | Missing |

A correct quotation proves that the cited text exists. It does not prove that
the reviewer interpreted the text correctly. Agreement across repeats does not
prove correctness either: two identical wrong judgments would be consistent.

[Machine-readable examples](example.json) preserve all 16 planned positions.
Each small illustration leaves unsupplied positions missing and therefore marks
the whole design inconclusive. A supplied record does not prove a provider
request was sent; an absent record does not prove it was never sent. Delivery
counts remain unknown here. Overall/category grades remain null. This is a
component demonstration, not evidence of clinical validity or model quality.

## 中文说明

先把三件事分开看：引用是否真的出现在原文中、判断是否符合记录、同样的输入
重复评审时是否一致。这里的评审结果也是人为编写的示例，没有调用任何模型。

记录写的是首次137、复查139。回答把复查值写成137，即使评审准确引用了这句
错误回答，却判为“有支持”，引用检查仍会通过，事实判断则不正确。同一个
回答两次评审意见相反，要保留分歧，不能投票抹掉。两次都判错也可能很一致，
因此“一致”不能代替“正确”。

没有回复或无法判断时，对应位置保持缺失或未决，不补成零分。这组示例只说明
各项检查的含义，不生成总体或分类成绩，也不据此判断模型的医疗能力。
提供了一条记录，不等于证实请求已经发送；没有提供记录，也不能断定从未发送。
发送次数在这里保持未知，不能从示例条数推算。
