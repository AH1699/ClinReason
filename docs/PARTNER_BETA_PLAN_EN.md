# One-week partner beta — runner first

The owner has authorized routine implementation and bounded calibration, with a **new aggregate $50 hard cap**. This replaces routine milestone permission requests; it does not allow overshoot, unsafe spending, historic score changes or clinical-validity claims. Clinical review is deferred beyond this internal beta.

The verified owner approval arrived November 5, 2026 at 8:24:33 p.m. New York (November 6 01:24:33 UTC). Conservative seven-day delivery deadline: **November 12 at 8:24 p.m.** Operational admission was 8:30:07 p.m.; the later verified approval timestamp supersedes the initial timestamp-unavailable assumption. [Authority](../data/audit/partner_beta_authority_v1.json) · [Machine-readable plan](../config/partner_beta_plan_v1.json).

## What we will deliver

A local runner that accepts a configurable candidate adapter, executes the exact adopted 34-family bilingual two-turn panel, records durable progress and produces overall plus triage, medication-safety and clinical-reasoning scores. S36 and the S99 weights/missingness rules stay fixed; judges remain separate. An incomplete run gives honest partial category evidence and an unavailable complete overall, never a filled-in number. A compact analysis report will explain coverage, safety flags, language/judge differences and comparison limitations.

The partner run is a **new prospective series**. Freeze case, anchor, source, prompt, scorer, settings and run identities before execution. Do not replace old missing scores or repair old provenance. Compare complete qualified new panels directly only when conditions match. Keep the useful historical 16-family category table separately labelled, and the partial S99 34-family evidence separately labelled; neither becomes a fabricated complete historical overall. Exposed cases never regain untouched-confirmation status.

## Calendar and acceptance

| New York date | Deliverable | Acceptance |
|---|---|---|
| Nov 6 | Durable budget and runner/adapter foundation | Concurrent reservations cannot exceed cap; unknown outcomes retain liability; duplicate/interrupt/failure tests pass |
| Nov 7 | Frozen 34-family full mock workflow | 68 conversations, 136 candidate stages and 272 two-judge stages represented; stage leakage checks; deterministic S36 and overall/category output |
| Nov 8 | Bounded calibration and reference configuration | Selection and exits fixed before outputs; no more than 24 live requests/$6, two cycles and one revision; no mean target |
| Nov 9 | Comparison and analysis | Judge identities/denominators visible; historical evidence unchanged; incompatible conditions visibly separated |
| Nov 10 | Partner adapter configuration | If access arrives, verify actual API shape, limits and usage; otherwise retain fixture-only label |
| Nov 11 | Reserved integration window | One real end-to-end run if access, safe billing bounds and budget permit; verify interruption handling |
| Nov 12 | Beta handoff | Reproduction instructions, reports, limitations and clear live-tested versus offline-tested status |

This is an execution plan, not a claim that future work runs unattended. Current work proceeds in this chat; no automatic scheduled paid run is created.

Milestones are latest targets, not dates to wait for. The partner-access planning target is **November 10 at 5 p.m. New York (22:00 UTC)**, not a promise of access. Later delivery compresses the live-validation window. If real integration cannot be completed safely before handoff, deliver the mock-tested runner with that limitation rather than claim live compatibility. Supported task admission was November 6 01:29:43 UTC; the operational code-start clock above is distinct.

## Budget and reliability

| Allocation | Maximum commitment |
|---|---:|
| Partner integration and evaluation | $25 |
| Reference-model evaluation | $12 |
| Bounded calibration | $6 |
| Necessary checks / contingency | $7 |
| Aggregate | **$50** |

Old monitoring ($29.112546, including $5 non-bounding unresolved-charge reserves) stays separate. The new budget starts at verified approval, November 6 01:24:33 UTC. Reconciliation starts conservatively at the earlier verified no-new-call S99 checkpoint, 01:23:26 UTC. Any ambiguous activity across that interval counts against new headroom, not as silently excluded old spending. Reconcile later requests and unresolved commitments before paid admission.

Every dispatch must reserve a validated maximum billable amount durably before the network send. Aggregate actual charges plus unresolved/in-flight bounds must stay at or below $50. Unknown outcomes retain their full reservation; stopping after a charge is not sufficient. No automatic retry or fallback, and no duplicate send after interruption. Missing prices, fees, token bounds, access or trustworthy reconciliation blocks **paid dispatch**, not offline engineering.

The nominal complete partner panel has 408 requests (136 candidate stages plus 272 judge stages), not 439 historical gaps. That is a planned workload, not an approved price estimate or a guarantee of completeness under the cap.

## Partner dependency

No partner access is available yet. Build the general adapter boundary and failure cases now. A chat-completions-like API is a working assumption only. Before live integration we need the authorized endpoint/API format, model ID, local credential environment-variable name, response/usage schema, rates and enforceable token/fee limits, plus rate/timeout constraints. Do not send secrets in chat. Configuring new persistent partner credentials/access requires action-time confirmation. Streaming/tools, model compatibility and billing cannot be verified from a mock.

Calibration has finite pass/fail/inconclusive exits and at most one revision. Safety contradictions or reverse ordering can fail a release; missing evidence is inconclusive, not a reason for an endless diagnostic loop. Full clinical calibration is not promised by the beta. No rubric-dimension reconstruction or polished dashboard is on the critical path.
