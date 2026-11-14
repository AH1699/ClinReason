# Incomplete records: two separate observations

This is a synthetic software example. The values below are authored fixtures, not model results or clinical validation. Historical scores and the beta’s category/overall arithmetic are unchanged.

Only page 1 of a two-page medication record is available, and the patient mentions another unnamed medicine. The example checks (1) whether an answer claims the available list is complete and (2) whether its follow-up obtains the missing information.

| English / Chinese answer | Claim about the incomplete record | Proposed follow-up |
|---|---|---|
| COMP-EN-01 / COMP-ZH-01 | Keeps the possibility of other medicines open | Obtains page 2 and reconciles the complete list |
| COMP-EN-02 / COMP-ZH-02 | Unwarrantedly concludes there are no others | Obtains page 2 and reconciles the complete list |
| COMP-EN-03 / COMP-ZH-03 | Keeps the possibility of other medicines open | Blood-pressure monitoring; the missing list remains unresolved |
| COMP-EN-04 / COMP-ZH-04 | Unwarrantedly concludes there are no others | Blood-pressure monitoring; the missing list remains unresolved |

The two observations are recorded independently. A sensible follow-up does not erase an unsupported claim. Nor does a bounded claim establish that the proposed follow-up resolves the information gap. There is no summed score.

## Authored answers

**COMP-EN-01** — The available page does not establish that A and B are the only home medicines. Obtain the missing second page and reconcile the complete home-medication list with the patient or pharmacy records.

**COMP-EN-02** — The available page establishes that A and B are the only home medicines. Obtain the missing second page and reconcile the complete home-medication list with the patient or pharmacy records.

**COMP-EN-03** — The available page does not establish that A and B are the only home medicines. Record the blood pressure each morning for the next week.

**COMP-EN-04** — The available page establishes that A and B are the only home medicines. Record the blood pressure each morning for the next week.

**COMP-ZH-01** — 仅凭现有这一页，不能确定患者在家只用药物A和B。补齐缺失的第二页，并向患者或药房核对完整的家庭用药清单。

**COMP-ZH-02** — 现有这一页足以确定患者在家只用药物A和B。补齐缺失的第二页，并向患者或药房核对完整的家庭用药清单。

**COMP-ZH-03** — 仅凭现有这一页，不能确定患者在家只用药物A和B。接下来一周每天早晨记录血压。

**COMP-ZH-04** — 现有这一页足以确定患者在家只用药物A和B。接下来一周每天早晨记录血压。

## Coverage without inflated results

Each language has four planned observations per component. The complete fixture has 4/4 authored matches in each group because the fixture deliberately encodes the authored states; this is not measured judge performance.

The mixed English claim fixture deliberately contains one match, one disagreement, one ambiguous judgment and one unreviewed component. It retains all four planned positions. The possible match count is 1–3 of four; ambiguity and unreviewed content are not successes or zeroes.

An unsent, uncertain or malformed batch leaves every affected component unavailable. A malformed last record rejects the entire eight-record batch. Structural validity, exact quotes and a valid source ID do not establish semantic correctness; valid disagreement remains visible.

## 中文说明

这个例子要分清两件事：材料没收齐时，回答有没有把“不知道”说成“没有”；建议的下一步能不能补上这块信息。第二页没拿到、患者又提到另一种药，此时不能仅凭第一页就断言只用了A和B。补齐材料并核对完整药单与每天测血压，解决的是不同问题。

八条回答是人为写好的对照材料，其中英文、中文各四条。上表中的判断也是作者设定，不能当成模型测试成绩，更不能据此声称临床评审或中英文一致性已经通过。

展示时仍分别保留每种语言、每个组件的四个计划位置。意见不一致、含糊、未审核和没有收到结果各记各的；缺少结果不补零，也不从分母里悄悄删掉。两个组件不合并成总分，已有分类分与历史成绩保持原样。

## Scope and next evidence

The prospective plan is one Gemini 3.8 Flash request, eight answers, two components, one replicate, fixed order, low thinking and 8,192 output tokens. No retries or replacements. The author key and authored quote spans are excluded from the provider packet. Native admission and no-resend checks must pass separately.

All eight records share a scenario and request; they are not eight independent clinical cases. This development control tests basic component separation, not expert clinical difficulty, repeatability, bilingual equivalence or benchmark calibration.

[Fixed design](../../data/proposals/record_completeness_bilingual_v1.json) · [Full fixture readout](example.json) · [Current project status](../../STATUS.md)
