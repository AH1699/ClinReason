# 费用核查补充：把剩余问题说具体

[离线工程检查点](PARTNER_BETA_PROGRESS_ZH.md)已经完成。本补充不改冻结代码、题目、评分或预算授权，也没有发送付费请求。

MiniMax公开资料已说明按使用量和对应单价扣减美元余额；模型说明列出了100万token上下文，并把思考模式对应到输出限制参数。因此，不能再把这些内容统称为“完全没有费用和上限资料”。使用供应商明确规定的全局上界，可以不依赖精确分词器。[计费说明](https://platform.minimax.io/docs/pricing/overview)、[模型调用说明](https://platform.minimax.io/docs/guides/text-generation)。

现在剩下的核查点更窄：这个限制是否覆盖全部计费思考与可见输出；返回的 `completion_tokens` 是否包含这些token，足以据此缩小最高预占。示例与这一解释相符，但单个示例不能独立证明全部计费口径和强制上限。[接口参考](https://platform.minimax.io/docs/api-reference/text-chat-openai)。

这不是说MiniMax不能用，也不是再次索要例行授权。参考模型仍处于离线准备状态，随后所需的Gemini评审也尚未完成费用档案准入。真实账本仍为零请求、零承诺费用、剩余50美元；没有登录账号、充值、联系支持、增加付费诊断或改分。[详细核查记录](../data/audit/partner_beta_billing_addendum_v1.json)。
