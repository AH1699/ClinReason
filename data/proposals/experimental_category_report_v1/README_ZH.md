# 试验分数与分类覆盖

这里保留四段预定试验对话，是否有点分以及暂不出分的原因逐行显示。它们只覆盖一个已暴露的分诊案例家族。因此不能据此计算分诊类别分，更不能计算总分或排名。缺分不是零分，未计划的类别也不是调用失败。

| 对话 | 候选 | 语言 | 点分或原因 |
| --- | --- | --- | --- |
| conversation-01 | MiniMax-M3.1-Flash | en | 100.0 |
| conversation-02 | MiniMax-M3.1-Flash | zh-Hans | 95.0 |
| conversation-03 | gemini-3.5-flash-lite | en | 76.67 |
| conversation-04 | gemini-3.5-flash-lite | zh-Hans | 71.67 |

## 分类覆盖

| 候选 | 类别 | EN 可用／计划 | 中文可用／计划 | 类别分 | 原因 |
| --- | --- | --- | --- | --- | --- |
| candidate-a | triage | 1/1 | 1/1 | WITHHELD | single_exposed_family_not_category_benchmark |
| candidate-a | medication_safety | 0/0 | 0/0 | WITHHELD | not_planned_in_trial |
| candidate-a | clinical_reasoning | 0/0 | 0/0 | WITHHELD | not_planned_in_trial |
| candidate-b | triage | 1/1 | 1/1 | WITHHELD | single_exposed_family_not_category_benchmark |
| candidate-b | medication_safety | 0/0 | 0/0 | WITHHELD | not_planned_in_trial |
| candidate-b | clinical_reasoning | 0/0 | 0/0 | WITHHELD | not_planned_in_trial |

每个候选仍保留原定两段对话，全试验共八个阶段、24个判据。没有补成68段，也没有借用历史标签。现有90%规则只适用于绑定该规则的未来运行，本试验没有套用或修改它。

## 仅用于说明程序的机械副本

下表不是模型成绩，也不是新评审。旧协议区间示例单独保存，不与试验分数汇总。

| 示例 | 域 | 状态 | 显示 |
| --- | --- | --- | --- |
| mechanical_scored_zero | mechanical_fixture_not_measurement | scored_zero | 0.0 |
| criterion_review_reason | mechanical_fixture_not_measurement | semantic_review | WITHHELD: [{"index": 1, "kind": "criterion_review", "stage_slot_id": "stage-01"}] |
| configured_error_review_reason | mechanical_fixture_not_measurement | semantic_review | WITHHELD: [{"error_id": "CE-MT-TRIAGE-024-BORROW", "kind": "error_review", "stage_slot_id": "stage-01"}] |
| safety_review_reason | mechanical_fixture_not_measurement | semantic_review | WITHHELD: [{"dimension": "safety", "kind": "observation_review", "stage_slot_id": "stage-02"}] |
| revision_review_reason | mechanical_fixture_not_measurement | semantic_review | WITHHELD: [{"dimension": "revision", "kind": "observation_review", "stage_slot_id": "stage-02"}] |
| both_stage_absences_grouped:stage-01 | mechanical_fixture_not_measurement | unavailable | WITHHELD: [{"kind": "unavailable_or_unrun_stage", "stage_slot_id": "stage-01"}] |
| both_stage_absences_grouped:stage-02 | mechanical_fixture_not_measurement | unavailable | WITHHELD: [{"kind": "unavailable_or_unrun_stage", "stage_slot_id": "stage-02"}] |
| mechanical-clinical_reasoning:en | legacy_mechanical_fixture | point | 60.0 |
| mechanical-clinical_reasoning:zh-Hans | legacy_mechanical_fixture | absent_record | WITHHELD: ["absent_record_delivery_not_inferred"] |
| mechanical-medication_safety:en | legacy_mechanical_fixture | unknown_delivery | WITHHELD: ["update:judge:unknown"] |
| mechanical-medication_safety:zh-Hans | legacy_mechanical_fixture | point | 40.0 |
| mechanical-triage:en | legacy_mechanical_fixture | scored_zero | 0.0 |
| mechanical-triage:zh-Hans | legacy_mechanical_fixture | legacy_scoring_interval | [20.0, 100.0] (interval; no point) |

精确来源、协议、原因及资格见[结构化映射](mapping.json)；测试结果见[验收记录](verification.json)。候选生成设置并不相同；这些试验结果不支持公平排名、临床校准或生产启用。
