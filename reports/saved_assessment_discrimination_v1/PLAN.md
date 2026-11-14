# Harder saved-answer panel — offline design

This panel asks whether the existing finer rubric can explain differences between
full model answers that receive the same coarse label. It can also find ties,
judge disagreement or unresolved interpretation. No outcome is preferred.
**No new judgments have been requested. This is not a live-ready packet.**

The [machine-readable design](../../data/proposals/saved_assessment_panel_v1.json)
contains the exact original answers, source receipts, unchanged requirement and
proposed ordinal anchors, and all 14 composed request bodies. The
[unrun readout](UNRUN_READOUT.json) keeps all 14 positions as `not_dispatched`,
with null levels rather than zeros.

## What will be examined

One previously exposed development case, `HC-MT-MEDSAFE-019`, initial requirement
3: prompt treating-team assessment and monitoring. The unchanged rubric observes
five components: prompt assessment, toxicology input, serial drug levels,
acid-base monitoring and renal monitoring. Three existing qualifiers remain
separate and add no credit. The original context, acceptable equivalents and
five proposed ordinal anchors are preserved; no new medical requirement is added.

These are complete saved model answers of 636–4,015 characters, with explanations,
clinical options and qualifications. They are more demanding than the short
authored incomplete-record control. Greater length does not itself earn credit.
This one case cannot establish broad clinical difficulty or validation.

The source is the closed S86 run
`work/s86-runs/3f9f69d2-c2fb-4801-900d-daf7a670306e`.
All ten accepted initial answers were inventoried before new results. Seven are
eligible; none was selected for an expected score or desired ordering.

| Original event | Language | Candidate (local provenance only) | Original requirement-3 labels: Google / MiniMax |
| --- | --- | --- | --- |
| 0441 | Chinese | Gemini 4 Argon | partial / partial |
| 0442 | English | Gemini 4 Argon | met / met |
| 0443 | Chinese | MiniMax M3.1 Flash | met / met |
| 0444 | English | MiniMax M3.1 Flash | partial / partial |
| 0445 | Chinese | MiniMax M3 | met / met; original MiniMax full-conversation score remains missing |
| 0447 | Chinese | Gemini 3.5 Flash-Lite | partial / partial |
| 0449 | Chinese | Gemini 3.8 Flash | partial / unavailable; rejected MiniMax judgment and missing full score preserved |

English answers 0446 and 0448 are excluded in their entirety because they were
used in the consumed finer pair. Answer 0450 is also excluded conservatively
because its original MiniMax judgment is uncertain request 470. None of those
requests, including unsent positions in a consumed unit, is reopened.

The audit authenticated 2,939 original request payloads, all 84 positions in five
older fine-review plans, and the 12 current closed units, 28 requests and 30
source-bound proposal files. Embedded JSON and chunked assistant answers are
inspected, so an unsent request is not missed merely because its body is nested.
This finite source audit does not replace atomic native history/no-resend checks.

## Fixed measurement and exit

- Seven answers × two reviewers = **14 serial requests**, with no candidate
  generation or repeats. Original answer order; Google then MiniMax per answer.
- Google: Gemini 3.8 Flash, low thinking, JSON schema, output cap 8,192.
- MiniMax: M3, default thinking, standard tier, prompt-only JSON, output cap
  32,768 including reasoning. The larger cap is a prospective setting; it does
  not repair the old truncated call or guarantee sufficient output.
- Each provider gets its exact context, answer, rubric and review instructions.
  Candidate names, historical grades and selection rationale stay local. Model
  style can still reveal provenance; blinding and independence are not proven.
- Show all components, qualifiers, quoted evidence and ordinal possibilities
  separately by judge and language. Compare every same-language answer pair:
  one English pair and ten Chinese pairs per judge. These comparisons share
  answers and are not independent observations.
- Preserve ties, valid ambiguity, unreviewed items and missing responses. No
  averaging judges, midpoint imputation, pooled ranking, 0–100 conversion,
  historical regrading or change to category/overall scores.
- End at 14 requests or the first rejection, uncertain delivery, inconsistent
  usage, unexpected fee, cap/source/duplicate/time stop. Planned maximum is
  eight hours between requests, with a 240-second request timeout; actual timing
  remains to be verified. No retry, fallback, replacement, refill, resume or
  automatic successor.

## Budget and readiness

The proposed outer hold is **$2.66**; its 14 padded request scenarios total
**$2.574124**. This would bring fresh estimated/reserved exposure from **$0.54 to
$3.20**, leaving **$46.80** of the unchanged $50 allowance. At present the new
reservation is **$0** and **$49.46 remains available**. The existing $0.54 stays
held, including the original $0.36; actual charges remain unknown. Older
$81.253258 liabilities and the original $5 hold remain separate and unchanged.

Prices were checked publicly on November 14 UTC: Google standard $0.75/$3.75 per
million input/output tokens; MiniMax standard $0.30/$1.20. The planning estimate
uses MiniMax's higher $0.45/$1.80 priority rates while requesting standard service,
plus 30% and per-request fee room. These are estimates, not invoices or hard
billing bounds. [Google pricing](https://aistudio.google.com/docs/pricing#gemini-3.8-flash)
· [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview).

MiniMax's published interface explains that generation limits include thinking
and that omitted service tier means standard. Its example reports cache counters.
The new cost reader treats reasoning counters as a completion breakdown using the
published compatible schema, charges the complete output count once and assumes
no cache discount. This is an explicit compatibility interpretation, not
itemized MiniMax billing evidence. Unknown fields, inconsistent totals and new
fees still stop. [MiniMax interface](https://platform.minimax.io/docs/api-reference/text-openai-api)
· [MiniMax response example](https://platform.minimax.io/docs/api-reference/text-chat-openai.md)
· [Compatible usage definitions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/retrieve).

The original loop was confirmed to halt after its first accepted request whenever
the inherited financial-risk map was nonempty. A separate, uninstalled adapter
now passes repeatable tests with the real loop: it preserves that map and all
holds, allows the exact approved retained risks, and stops on new uncertainty.
It delegates historical plans and closed projections unchanged. The strict new
outcome/accounting function also passes tests for both providers.

**Remaining execution boundary:** bind the new finite plan to the complete
12-unit parent and original allowance cutover, integrate the tested progress and
accounting adapters, then verify native transactions, no-resend, archive readback,
catalogue size and timing. No paid entry is installed. This is implementation
and verification work, not a request for routine per-call consent or billing
exports. The partner API is not a dependency.

## 中文说明

这次准备看的是模型以前实际生成的完整答案，而不是继续编几句很短的测试话术。
我们选定同一个已用于开发的病例，只检查原来第 3 条评分要求中的评估与监测内容。
五项观察和三个限制条件都沿用现有版本，不加新的医学要求，也不预设哪个模型应当
得分更高。新结果可能把原来的同分答案区分开，也可能仍然同分；两位评委意见不同、
证据不足或没有拿到结果，都需要如实呈现。

原始记录共有十个初始答案。两个英文答案已经参加过结束的细分评分测试，另一个
英文答案关联到送达情况不明的第 470 次请求，因此整条排除。剩下五个中文、两个英文
答案，各交给 Gemini 和 MiniMax 看一次，共十四次请求。中英文数量不均是排除规则的
结果，不会通过补抽答案来改变。旧的缺失分数继续缺失；这次测试不能替它们补分。

目前只完成离线设计、来源核对、结果展示和部分运行保护测试，还没有发起十四次请求。
拟预留 2.66 美元，尚未实际占用。现有预留仍为 0.54 美元，可用余额 49.46 美元。
下一步是把新方案接入本机原有的预算和防重复发送机制，并验证完整执行与归档流程。
不需要您逐次批准，也不需要等合作方接口。这个小样本只能帮助判断细分规则是否有用，
不能证明临床正确性、重复稳定性或整个基准已经完成校准。
