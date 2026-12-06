# S94 window 2 — exact next paid decision

**Subsequent status: the separately approved window 2 is closed and verified.** See the [terminal readout](S94_WINDOW2_CLOSED_READOUT_EN.md) and [window-3 decision](S94_WINDOW3_APPROVAL_EN.md). The proposal below is historical, and its consent is consumed; it grants no authority for windows 3–9.

## What this window would do

At most **60 new paid Google/MiniMax requests**, in the original order: **12 candidate answer stages, 36 first judgments and 12 first control judgments**. Cumulative physical requests may reach **1,946**, starting from 1,886.

There are 58 MEDSAFE-023 jobs and two MEDSAFE-024 initial-answer jobs. Forty are immediately dependency-eligible; twenty depend on successful new candidate answers. Failed dependencies are skipped without refill. The last two jobs begin **reserved confirmation**; cases, labels, scoring and splits must remain unchanged, with no tuning after confirmation exposure.

Candidate roster remains Gemini 3.5 Flash Lite, Gemini 3.8 Flash, Gemini 4 Argon, MiniMax M3.1 Flash and MiniMax M3. Judges remain Gemini 3.8 Flash and MiniMax M3. Public benchmark material only; no private Xi’an records or purchased raw source files.

## Limits, costs and expiry

Stop between requests after **one hour from admission**, at the unchanged **$35 cumulative monitoring threshold**, at approval/public-price expiry, or at another existing stop condition. An already-started final request may overrun time or cost. No completion-time guarantee.

Starting bank: **$18.271661 known estimate + $5 non-bounding unresolved-charge reserves = $23.271661 monitored**. Headroom: **$11.728339**. Provider invoices are not verified; $35 is not a hard billing cap.

| Scope | Central | Expanded reasoning | Long-output stress |
|---|---:|---:|---:|
| Window 2: additional estimate | $0.551610 | $1.024700 | $1.934200 |
| Window 2: resulting monitored estimate | $23.823271 | $24.296361 | $25.205861 |
| All 462 remaining eligible jobs: additional | $4.361160 | $8.090450 | $15.237700 |
| All 462: resulting monitored estimate | $27.632821 | $31.362111 | $38.509361 |

The full-remaining stress scenario exceeds $35. It assumes 20k input tokens, beyond the retained 16k reported-input guard, so it is sensitivity analysis, not permission or an executable completion forecast. No probabilities or cost bounds are implied. The 32,768 output setting and reasoning settings stay fixed.

The [public price evidence](../config/broad_price_check_s94_2026-11-01.json) was verified November 1 at 16:07:23 UTC and remains fresh at preparation. It expires **November 2, 2026, 11:07:23 a.m. New York EST** (16:07:23 UTC). Any fresh consent expires no later than that or 24 hours after approval. If the decision arrives after expiry, stop for fresh evidence and a new decision—do not extend it silently. No authenticated funding or model preflight was performed; current funding/readiness must be confirmed by the owner.

## Exact saved-state binding and readiness

[Machine-readable proposal](../data/audit/s94_window2_decision_packet.json) contains all 60 ordered IDs, source chain, rates and cost line items. It intentionally lacks executable consent, approval ID and run ID.

- Protocol: `69f0efa37bcda039a7c4be2527f722fc5ff80a23a4513dfec210643514a57e07`.
- Window-2 scope: `133a3ddbe12f2ed8900ec4dd013b07db413bc247df2e3d09024e3d86d1f4a96b`.
- Actual starting state: `1a38a7b5d70cbfed3ff6457c849850b8c0af7822ebb146be1f39e6856b657bfa`.
- Predecessor: window 1, run `44315779-f7e2-46f4-afd2-f9facf9ca21d`, verified tree `431f2e1d524939350ad614632874fc8afd38b1b5d7a0f3516b282a51f9ff9b80`.

Current raw replay, report/accounting conservation, original scope/dependency order, in-memory successor binding and unexpired evidence pass. All 462 frozen files and historical journals match. The prior 44-test and nine-window mock/interrupt readiness evidence remains hash-matched; it was reused, not rebuilt or treated as human consent. Only minimal new saved-report/decision checks were added. Admission will revalidate bindings, expiry and existing readiness before any authorized dispatch.

## What happens after this window

After normal completion, rejection, inconclusive evidence or early stop: preserve everything, produce one saved offline readout, and return to the owner. Execution success is not calibration or clinical validation. Unknown cost/delivery, funding/auth/rate trouble, expiry, time/spending boundary or interruption stops execution. Historical 17 rejections, uncertain request 470, holds and missing scores remain unchanged.

No retries, fallback, automatic resume, refill, replacement panel or automatic next window. **Windows 3–9 remain unapproved**; each requires a separate fresh decision and verified closed predecessor. Even optimistic full completion cannot exceed 160/142 first scores and 40/36 repeat scores by judge. Expert review remains later.

## Approval wording

> I authorize S94 window 2 only: up to 60 new paid Google/MiniMax requests and 1,946 cumulative requests, in the unchanged frozen order, starting at $23.271661 monitored including $5 non-bounding unresolved-charge reserves. Stop between requests after one hour from admission, at the unchanged $35 cumulative stopping threshold, or at approval/public-price expiry (no later than November 2, 2026, 11:07:23 a.m. New York EST). Google and MiniMax are funded and ready. I permit sending public benchmark materials and accept possible final-request cost/time overrun, unresolved charges, incomplete coverage, dependency skips without refill, executor interruption and provisional two-judge reporting. Preserve cases, labels, scoring, holds and confirmation rules; do not tune after confirmation exposure. No retries, fallback, resume, replacement jobs or next window. This does not authorize windows 3–9.

Until the owner provides fresh consent and current funding confirmation, this packet grants **zero paid requests**.
