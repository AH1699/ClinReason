# Partner beta progress and practical budget

November 6, 2026. The owner has authorized routine Google Gemini and MiniMax calls for synthetic benchmark material within the **existing cumulative $50 allowance**, using conservative estimates and reserves. Billing exports are not required for progress. Estimates are not invoices.

**Completed:** 30 new calls, 29 accepted results and one rejected judgment. All six prior results remain intact. New token estimate **$0.301025**; total recorded token estimate **$0.375830**, covered by **$23.691346** of combined estimates/reserves. **$26.308654 remains.** [Full results and coverage](PARTNER_BETA_BREADTH_RESULT_EN.md).

## Current bounded test

The 30-call batch covered five conversations: medication safety MEDSAFE-013 in Chinese, and reasoning REASON-014 and triage TRIAGE-017 in English and Chinese. The English medication conversation's earlier six calls were not resent. The reference panel now contains all candidate stages for six language conversations across three bilingual families, with **11 of 12** judge-specific scores available for those conversations. The missing judgment remains rejected.

This is a scheduling decision within the frozen 34-family panel, not a new panel or a rubric change. It chooses the first family in each category by manifest order, before observing its results. Original logical request IDs are retained. MiniMax M3.1 Flash remains the candidate; Gemini 3.8 Flash and MiniMax M3 remain separate judges. S36 scoring, S99 aggregation and existing exposure labels are unchanged.

The full panel still requires 408 accepted stages/judgments and 136 judge-specific conversation points. Partial coverage does not produce a full overall or category headline; missing scores remain null. The next useful reporting work is to integrate these saved results and expand the same frozen panel, not adjust scoring to force a target average.

## Budget rules

The old ledger and its **$23 reserves remain unchanged**, including the original $5. The six old calls have a captured token-cost estimate of $0.074805 before fees, already covered by those reserves; it must not be added again. This unit may add at most **$2 of estimated plus reserved exposure**, preserving at least **$25** for partner testing. The owner’s external cap is $50; internal allocations are planning choices, not a second owner-imposed cap.

Published per-million input/output rates used are Google $0.75/$3.75, MiniMax Flash $0.15/$0.60 and MiniMax M3 $0.60/$2.40. M3 uses the higher-context standard rate conservatively, and no free-tier, cache or credit savings are assumed. Sources: [Google pricing](https://ai.google.dev/gemini-api/docs/pricing), [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview).

Before each call, the executor sizes the actual complete JSON payload. Its input scenario is four tokens per UTF-8 byte plus 8,192 framing tokens; output scenarios are 131,072 for Google and 65,536 for MiniMax. These are generous planning assumptions, not tokenizer guarantees. They do not change the frozen 32,768-token generation setting. The resulting token estimate receives a 30% cushion plus $0.10 while in flight. Once complete, coherent usage is saved, the new-call exposure becomes the measured token estimate plus 30% and $0.01. Google thinking is added to visible output; MiniMax completion already includes thinking. [MiniMax parameter documentation](https://platform.minimax.io/docs/api-reference/text-openai-api).

Missing or abnormal usage keeps at least the full call reserve and stops the unit. The system never releases an old reserve through this path. It stops before a new call if the next reserve would exceed either limit, on provider errors, after one hour, or when this price evidence expires at 22:00 UTC. An unexpected final charge can exceed an estimate; any evidence of that risk stops further calls and increases recorded exposure. No billing estimate is described as a hard provider-enforced ceiling.

## Preservation and verification

The new implementation is separate from every closed executor. An exclusive launch marker, permanent unique request IDs, durable pre-dispatch intents, source hashes and chained events prevent automatic resend. There are no retry, fallback, resume or successor commands. Unknown delivery is not treated as an unsent request. Generated answers remain untrusted data and are screened before forwarding; private clinical records are out of scope.

The focused practical-executor and historical-settlement suites passed **62 tests**. They cover successful traversal, invalid responses, missing usage, interrupts/timeouts, concurrent duplicates, budget overflow, expired evidence, changed accounting/inputs and read-only replay. Fixtures use temporary journals and block sockets and credential reads. The full repository suite was not run.

A further **71 tests passed**: 61 preserved S36/reference-mix/S99 regressions and ten new summary tests. That is **133 distinct scoped tests**, not a full-repository run. The summary tests check fixed denominators, null scores, separate judges, historical comparison boundaries, budget double-counting, bilingual rendering and the distinction between an unsent and an uncertain dispatched request.

Read the new result without sending requests:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_practical report
```

After the unit closes, `python3 -m scripts.partner_beta_summary_v2` renders the compact English report; add `--language zh` for Chinese or `--json` for structured output. This reader verifies saved evidence and computes the existing score arithmetic only; it does not send requests or create new grades.

The journal is `work/partner-beta-v2/breadth-001`. Its readiness and authority are recorded in `data/audit/partner_beta_practical_ready_v2.json` and `data/audit/partner_beta_practical_policy_v2.json`. The historical settlement readout still reports only its old $23/$27 snapshot; **do not use that historical-only number as the current combined budget** after new calls.

## Remaining beta work

Saved-data replay matches the closed report, and the historical preservation checkpoint is unchanged. Continue the same frozen panel's **372 never-dispatched jobs**, preserving the rejected judgment without resend. This will extend category/overall coverage; a complete Gemini headline remains possible, while the MiniMax missing score must stay visible unless a separately versioned evidence policy is adopted. No new paid unit has started. Partner endpoint/model access is still needed for a real partner compatibility test. Expert clinical and bilingual review remains deferred; this beta is provisional and is not clinical validation. CC receives the outcome and combined budget, not an invoice request.

## Result validation observation

The Chinese MEDSAFE-013 initial MiniMax judgment was rejected: the response supplied an evidence-span endpoint that is not in the request's source-bound reference catalog. Its first criterion also supplied a null reference. The saved response was complete HTTP 200 with coherent usage, so this is a judgment-format/evidence-binding failure, not a transport or billing failure. The invalid result is preserved and not retried; that judge's conversation score stays missing. Other independent judgments and cases continue under the same frozen rules. No clinical correctness conclusion follows from this parser rejection.
