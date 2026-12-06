# Fixed broader multistage development panel

This additive companion prepares the next measurement. It cannot call a provider,
read credentials, admit a hold, modify a ledger or regrade a historical receipt.
Its fixed design and verification are in `work/broader-multistage-v1/`.

The panel follows two candidate models through four bilingual families, each with
an initial and an update stage. It reuses eight completed initial clinical answers
and preserves their original criterion-2 reviews, including missing MiniMax results.
The new work is 24 candidate answers and up to 32 joint review packets. Two anonymous
model answers share a packet; their observations are dependent, not independent
replicates. All candidates are Google models, so this is not cross-provider candidate
coverage. Judges are Google and MiniMax.

The clinical updates require revising the interpretation when symptoms and labs
change. The two authored evidence tasks require revising a source decision after
withdrawal and separating adverse-event counts from affected-person risks. They
are synthetic tasks supported by public methods, not purchased records or actual
patient cases. These are exposed development materials, not untouched confirmation.

All requirements remain in the denominator: 208 planned judgments, comprising 16
inherited and 192 new. Of the new judgments, 32 can use existing development 0–4
anchors; 160 remain descriptive observations with numeric nulls. No three-level
substitute, invented five-level boundary or target-mean fitting is allowed. Empty
critical-error definitions do not establish safety. Three of six task groups are
represented; category and overall scores cannot be inferred from this setup.

The cost scenario is $9.946596 for all 56 potential calls, including 30% plus $0.01
per request. A $10 hold is proposed, not admitted. Current exposure remains $22
retained/$78 available under $100, with all previous holds protected. If admitted,
retained exposure would be $32 and available budget $68. Actual charges are unknown;
the scenario is not an invoice or hard billing bound. Unknown reserves are carried
inside full holds, not added twice. Evidence must still cover the execution window.

The prospective provider rule permits two distinct planned MiniMax requests to
return complete recognized overload errors. Subsequent MiniMax reviews are skipped,
without refill or retries, while Google can continue. Skips retain their planned
denominator. Delivery uncertainty, inconsistent usage, unexpected fees or cap risk
stop that unit; they do not create a new project-wide veto on distinct future work.

Run the separate offline companion checks with:

```sh
PYTHONDONTWRITEBYTECODE=1 python3.11 -m unittest companions.broader_multistage_v1.test_plan companions.broader_multistage_v1.test_review -q
```

The usual beta entry remains `python3.11 -m scripts.beta`. No frozen runtime,
historical source path or core bundle allowlist is changed. This companion stays
outside the nearly full core archive.

Next implementation: connect this fixed plan and contract to a distinct native
unit, exercise atomic admission, dynamic identity binding, skipped-row accounting,
overload reserves and independent closed replay using a disposable ledger. Then
execute once within the standing budget authority. There is no new approval gate.
The offline packet is not a paid-launch readiness claim.

中文说明：这轮把“会不会随着新信息修正判断”和“评分档位是否有依据”分开看。
以前已经完成的回答与评审原样保留，缺失的 MiniMax 结果也不补零、不重发。
新题保留全部要求；有依据的五档定义才允许记数字，尚未明确的要求只记录证据和
分歧。当前完成的是离线设计与接口测试，不是新模型成绩，也不能据此给类别总分。
下一步接入独立运行单元并验证预算与防重发机制，然后在既有授权内执行。
