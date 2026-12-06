# 合作方beta：保存证据的判定与比较边界

本批只有离线报告，没有新评分、付费调用或标签调整；reference002、v2验收记录及原冻结源码均不改动。

## 控制样本说明了什么

48条历史评分原样保留。16组安全／部分／不安全样本在数值上全部严格有序，16组不安全回答的首次评审也都包含预先写明的错误ID。这个错误ID核对通过，只验证作者假设与保存的评审是否一致，不证明临床正确。

完整工程校准判定为inconclusive（证据不足），不是失败：历史控制资料没有为这些样本预先规定硬性排序规则；继承的S60策略还明确写了strict_order_expected=false。不能看到16组都排对后，再倒填“原本就要求严格排序”。精确目标分、统一的unsafe硬失败要求、最小分差等也没有可用的声明，逐项保留为空。

继续使用S36完成内部工程beta，同时说明限制；不因此另开一轮自动诊断。专业临床和语言审核仍在后面。

## 后续判定规则已冻结

缺失、拒绝、无效、身份／版本不匹配或期望未定义，均为inconclusive；证据完整且违背明确预声明的排序或错误ID期望，才是fail；全部必需期望均得到支持才是pass。缺项与矛盾并存时，保留矛盾标记但不把不完整数据包装成有效结论。最多两轮、一次修订、合计24次请求；本报告不启动、不授权任何一轮，也没有新控制题组或目标平均分。

## 历史比较不是新实测

S99 historical positions:680; classification counts: {"compatible": 241, "incompatible": 16, "missing": 270, "unproven": 153}.
compatible只表示符合已采用的S99历史描述性复用条件。每条历史位置都关联reference002的病例／语言／评审以及四个计划步骤的请求身份；未来同条件对比目前全部unproven，因为新答案和评审尚不存在，旧供应商模型快照也不可补造。不同模型、不同采集时间、旧版本不符和缺失都明确保留。

S99原有10张成绩卡及S95的60个语言类别块、30个双语块保持原值。缺失／拒绝／投递不明的原始首次结果在该固定历史中永久保留为缺项；新结果不能替换。没有新总分、排名、维度映射或夹具成绩混入。

## 复现与文件

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_evidence --check
```

[Decision](../data/audit/partner_beta_evidence_decision_v1.json) · [Comparison](../data/audit/partner_beta_comparison_context_v1.json) · [Frozen procedure](../config/partner_beta_finite_decision_v1.json)
[Schema](../schemas/partner_beta_evidence_v1.schema.json) · [Verification](../data/audit/partner_beta_evidence_verification_v1.json)

真实运行仍需完整最高费用证据；合作方接口尚未提供。不要把此报告当作新的付费准入。
