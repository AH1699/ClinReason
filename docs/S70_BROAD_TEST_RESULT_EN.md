# Broad test stopped on a Google service error

**Subsequent update:** The owner authorized offline recovery preparation. [S71 now implements and rehearses that continuation](S71_BROAD_RECOVERY_READINESS_EN.md), preserving this closed run and its results. Further paid calls still require fresh approval; the report below describes S70, not a resumed run.

The approved broad Google/MiniMax run **stopped at request 55** after Gemini 3.5 Flash-Lite returned **HTTP 503, `service_unavailable`**. It retained **54 accepted responses, eight complete conversation scores and $0.421722 in known usage estimates**. The failed request has unknown cost, so the final charge is not known. The $35 threshold was not reached. No retry or resume occurred; the approval is consumed.

The run began on **October 28, 2026 at 8:07 p.m. New York time** and stopped around **8:22 p.m.** (October 29, 00:07–00:22 UTC). The owner had approved up to 1,116 paid requests with a $35 recorded-spending stop threshold and possible final-request overrun. The [frozen setup](S69_BROAD_TEST_READINESS_EN.md) also required a global stop on unknown cost/delivery; that rule caused this early closure.

## What failed and what was preserved

Request 55 was the Chinese update answer for `HC-MT-MEDSAFE-013`, using Gemini 3.5 Flash-Lite. Google returned a complete 90-byte error response in 156 ms: “The service is currently unavailable.” There was no candidate answer or token-usage record in that response. This was not a judge-format rejection, a MiniMax failure or evidence of a token-limit error. The underlying service-side cause and charge remain unverified.

| Saved work | Accepted requests |
|---|---:|
| Gemini 3.5 Flash-Lite candidate answers | 6 |
| Gemini 3.8 Flash candidate answers | 8 |
| MiniMax M3.1 Flash candidate answers | 8 |
| MiniMax M3 candidate answers | 8 |
| Gemini 3.8 Flash first judgments | 24 |
| **Total** | **54** |

All 54 accepted records passed reconstruction from saved raw responses. The HTTP error is preserved as the 55th attempted request, not silently dropped or counted as free. There are **1,061 unreached jobs**; that number is not permission to resume.

Only the first family, `HC-MT-TRIAGE-017`, has complete scores: all four models in both languages received provisional **95**. The remaining **208 of 216** planned conversation scores are missing. No author controls or repeats were reached. One completed family cannot establish broad difficulty, model discrimination, repeatability or progress toward the ~80 aspiration. No model average or ranking is published.

The [public readout](../data/audit/s70_broad_test_result.json) preserves the model/language/category denominators, known costs, missing counts, failure and review status. All 88 saved evidence entries remain pending content review; none belonged to the preselected required-control/repeat/flagged subset reached so far. That does not make them clinically validated. The [read-only summary tool](../scripts/broad_result_s70.py) passed six new tests and reproduced the completed offline fixture without relabeling it as live data.

## Scope and safeguards

The panel contains 27 existing patient-facing families, English and Chinese versions, and four candidates: Gemini 3.5 Flash-Lite, Gemini 3.8 Flash, MiniMax M3.1 Flash and MiniMax M3. Gemini 3.8 Flash judges the answers. There are 216 planned two-turn conversations, with same-answer repeats on nine fixed families and embedded author controls. Grok is not included.

Only the approved public synthetic material is sent. Private Xi'an records and purchased originals stay local. Output limits, reasoning settings, scoring arithmetic, labels and review holds remain frozen. There is one request in flight, no automatic retry and no resume under this approval. Unknown cost/delivery, changed inputs or the configured stop conditions end dispatch. The $35 threshold is not a provider billing cap.

The consumed approval and raw journal are kept in ignored local folders. The run identifier is `a1c8892f-070e-401b-8ebd-60c50ab38fce`; the protocol hash is `b0c8771f4deff30ace071ec5c7f5a0b286cb68de1dbb863813506998c1a26910`. The prior offline rehearsal remains a separate record and does not supply live answers or scores.

## Next decision to keep the broad test moving

This exposed a broad-run availability limitation: the frozen zero-retry/unknown-cost policy stops the entire panel on one service error. [Google recommends bounded backoff for transient errors such as HTTP 503](https://ai.google.dev/gemini-api/docs/troubleshooting). That general guidance does not establish that this failed request was free or authorize changing this run retrospectively.

Recommend a **new, explicitly approved continuation protocol**, not another small paid diagnostic:

1. Preserve this closed run and hash-bind the 54 accepted records. Do not regenerate successful answers or alter their labels to obtain different scores.
2. Define finite recovery for selected transient service errors, including delay/backoff, a maximum per job and a maximum overall. Authentication/access errors and scoring disagreement must not become retry triggers.
3. Track every extra attempt and unknown-charge request. Agree on conservative unknown-cost reserves and a shared accounting boundary that includes the known $0.421722 and the unresolved request; never turn unknown cost into zero or describe an estimate as a hard cap.
4. Freeze and rehearse that recovery/import path offline, then obtain fresh approval for its exact paid scope. Preserve the original 216-conversation denominators and distinguish carried-forward results from newly generated results.

No continuation code or additional paid execution is authorized by this recommendation. The unknown-charge handling and retry policy are the next owner decision. The background-monitoring question is no longer needed for this already closed run; no recurring monitor was created.

The 348 criterion-language review positions remain in force. Clinical/bilingual review is deferred, not waived. Scoring arithmetic, the 135-family inventory and the 500-family target are unchanged; the 60–70 / around 80 / around 90 aspirations remain diagnostics, never fitted targets.
