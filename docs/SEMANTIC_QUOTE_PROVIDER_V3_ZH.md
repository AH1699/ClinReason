# 把模型评审拆成可核对的观察：本地接口适配

2026 年 11 月 10 日。本轮只做离线软件验证，没有调用付费模型，没有重算旧成绩，也没有启用新的正式测试。

## 现在能做什么

以前让评审模型直接填写字符位置，容易出现“引文看起来对，但位置不对”的问题。新适配器让评审明确提交三项内容：原文引句、这是第几次出现、这句话支持还是反对某项要求。程序再按原文精确计算位置，不做模糊匹配。

这只是把证据表达得更可核对，并不证明评审的医学理解正确。适配器输出的是各项观察状态，不生成总分或分类分。没审完、意见冲突、适用性不明，都继续保留为未解决；不会当成零分，也不会自动解释成“答案漏了这一点”。

## 两家接口不能按同一种能力处理

Gemini 文档支持结构化 JSON，但字符串长度、数组元素唯一性等约束不由生成端保证，复杂结构也可能被拒绝。因此，发送端只保留文档支持的结构，收回后仍执行原来的本地检查。[Google 说明](https://aistudio.google.com/docs/structured-output)。

MiniMax 的目标接口 `/v1/chat/completions` 没有列出 `response_format`。我们不能因为它兼容 OpenAI 格式，就假设它也支持强制 JSON Schema。要求强制结构时，适配器会直接拒绝；只有明确选择 `prompt_only` 才能生成提示词请求，不会自动降级。[MiniMax 接口定义](https://platform.minimax.io/docs/api-reference/text-chat-openai.md)。这不等于 MiniMax 不能回答 JSON，而是我们没有把未核实的能力当成保障。

## 怎样在本地看例子

在项目目录运行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.semantic_quote_provider_example_v3
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_semantic_quote_provider_v3 tests.test_beta_saved_scores_v1 -v
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_saved_scores_v1 --language zh-Hans
```

例子复用已有软件样本，含中文、emoji 和重复英文句子。三个“供应商响应”及 token 数都由程序构造，不是真实模型成绩，也不是临床标准答案。它验证的是请求与解析链路。

检查包括：输入和评审身份是否对应、模型名称是否正确、引文是否逐字存在、重复位置和立场是否有效、是否漏掉某项评审，以及截断、拒答、工具调用、多份输出、JSON 包装和 token 记录异常。不会剥掉 Markdown 后强行接收，也不会修复那份已失败的 Google 评审。

评审失败不代表没有费用：只要 usage 有效，仍单独保留。usage 缺失或矛盾则标为未知，不能记成零。这里没有账单推断、预算扣款或发送权限。

## 对 Beta 进度的意义

本轮补上了“可核对观察”到真实接口格式之间的一层，但尚未接入正式执行器。旧评估规则、临床锚点、可接受的等价表达、封存提示词、失败原文、审计记录和真实账本都不变。历史分类分继续按已有覆盖率显示；Gemini 的 108 个评审位置中仍有 3 个缺失，不补零、不缩小分母，不据不同条件下的结果排名。

本轮新增费用和预留均为 **0 美元**。新增额度仍是 **预留 2 美元、可用 48 美元**；旧的不确定费用及原有 5 美元预留继续保留。

下一项有用工作是把新协议接到隔离的软件执行链路，验证去重、预算和缺分处理能一起工作；不需要合作方 API，也不需要新一轮付费测试。真正仍待证明的是模型能否稳定给出语义正确的观察，以及新协议在受控执行器中的兼容性，不能用本轮软件测试替代。

实现：`benchmark/partner_beta/semantic_quote_provider_v3.py`。证据与验证：`data/audit/semantic_quote_provider_v3_official_evidence.json`、`semantic_quote_provider_v3_verified.json`。旧版本不覆盖。
