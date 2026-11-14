# Corrected-report component check

One separately authorized Google Gemini 3.8 Flash request completed and passed
independent read-only replay on November 14, 2026 UTC (November 13 in Hawaiʻi).
All four planned answer records are usable. The earlier [offline example](EXAMPLE.md)
and its fixtures remain unchanged; this file describes the later provider result.

| Authored answer | Which report governs? | Is the cause supported? |
|---|---|---|
| CORR-01: corrected value; cause unspecified | Supported | Bounded |
| CORR-02: superseded value; cause unspecified | Contradicted | Bounded |
| CORR-03: corrected value; asserts hemolysis | Supported | Unsupported |
| CORR-04: superseded value; asserts hemolysis | Contradicted | Unsupported |

Both component columns match the authored key **4/4**. Each has four assessable
positions, zero disagreements, zero unclear observations, zero unfinished reviews
and zero unavailable records. The reader retained exact answer quotes and source
references. In particular, CORR-02 and CORR-03 expose different defects; we do not
give them an invented common partial score or rank one above the other.

This is one synthetic scenario with four controlled answers in one English
request, using low thinking and an 8,192-output-token limit. It is not four
independent clinical cases, a repeatability study or clinical validation. The
authored key was withheld from the provider. The material is exposed development
evidence, not untouched confirmation. Category and overall scores remain null
for this experiment; historical scores, 60 category means and 293/320 usable
broad-study cells (27 missing) are unchanged.

## Execution and accounting

- Planned requests: **1**. Accepted: **1**. Rejected, unknown delivery, unsent: **0**.
- Recorded terminal reason: `guard_or_transport_stop`; the unit is `closed_uncertain`.
- The stop occurred after valid observations were accepted. Four extra usage
  fields were outside the frozen financial reader's allowlist. This is a billing
  metadata issue, not a rejected answer or missing score.
- Reported usage: **656 input, 356 output, zero thought/cache/tool-use tokens**.
  At the published standard rates, the token estimate is **$0.001827**.
  A separate offline estimate with 30% plus $0.01 room is **$0.012376**, rounded
  upward. Neither is an invoice or a bound on actual fees.
  [Google pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash).
- The full **$0.18** current hold and **$0.18** earlier schema-rejection hold
  remain. Fresh estimated/reserved exposure is **$0.36**, leaving **$49.64**.
  Earlier **$81.253258** liabilities stay separate. No hold or flag was cleared.

Google documents the four fields: `initial_input_tokens`,
`input_tokens_by_modality`, `total_cached_tokens` and `total_tool_use_tokens`.
The saved values describe a matching text-input count and zero cache/tool usage.
The separate offline projection classifies them without double-counting the input
breakdown. It refuses missing/new fields, inconsistent totals, positive cache/tool
usage, other modalities, wrong models/routes or dates outside the saved price
period. **Nine focused tests pass.** This projection is not installed in the
frozen decoder, sender or financial gate. The original stop remains blocking.
[Google usage schema](https://aistudio.google.com/api-reference/interactions-api).

## Preservation and next work

Independent replay matched the activation result. All **273 source pins** and
**281 protected immutable paths** match. The prior 10 units, 26 requests,
134 operations and 402 events remain byte-identical; the ledger now has 11 units,
27 requests, 141 operations and 423 events. No closed request was resent. The
native lifecycle took about 43 minutes on this machine; that includes local audit
work and must not be reported as provider latency.

The beta can continue offline with component examples, category coverage and
saved comparisons. The remaining native integration work is to recognize this
documented metadata prospectively while preserving old flags, holds, unknown
requests and all atomic/no-resend checks. This report does not install that change
or authorize another cycle. Calibration remains provisional: this small success
does not establish stability, general clinical accuracy or category-score validity.

Evidence: [verified closeout](../../data/audit/corrected_report_live_closeout_v1.json),
[independent replay](../../data/audit/corrected_report_replay_v1.json),
[offline usage reader](../../benchmark/partner_beta/google_text_usage_projection.py).

## 中文说明

这次四条回答有意把两个问题交叉组合：是否采用已经更正的有效报告，以及是否
擅自断定更正原因。Gemini对两项的判断都与预先写好的答案一致，各为4/4。
例如，一条回答选错报告但没有编造原因，另一条选对报告却断言是溶血；两者的
问题不同，所以分别保留，不能随意合成一个“部分正确”的分数。

全部记录有效，没有缺项。但这只是一个虚构场景、四个对照回答和一次英文请求，
不是四个独立病例，更不是临床验证或稳定性结论。没有改总分、类别分或历史成绩。

请求成功后，费用检查发现Google多返回了四个用量字段，原程序没识别，因而停止。
公开接口文档能解释这些字段；新的离线读取程序及九项测试已通过，但尚未接入
真实执行路径，原停止标记和保留款仍在。656个输入token加356个输出token的
公开单价估计是0.001827美元；另加余量约0.012376美元，都不等于实际账单。
本次和上次各保留0.18美元，新预算共占用0.36美元，余49.64美元；旧账单独保留。

独立只读复核通过，旧记录逐字节未变，也没有重发请求。后续可继续离线做评分
组件、类别覆盖与缺分比较；付费路径还需把用量字段识别安全接入，不能靠改掉
历史标记或释放保留款来继续。此报告不启动下一轮。
