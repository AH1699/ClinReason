# Gemini primary scoring protocol v2

November 6, 2026. This separately labeled protocol tests whether catalog-constrained Gemini judgments can support a complete partner-beta reference score. It preserves every historical result, including rejected outputs. MiniMax M3 judgments remain separate; scores from different protocols are not pooled.

The owner approved a six-saved-answer pilot and contingent completion through CC. The authenticated owner message is `Sentinel_e0f489ed4adc81918b24ec8e2563fcbf`; its exact send time was not supplied. The relay was observed at 20:26:36 UTC. These are different facts from the execution admission time, which is recorded only when a run actually starts.

## Fixed study scope

The original 34 families, English and Chinese variants, clinical criteria, source bindings, safety caps, initial/update weighting, category weights, exposed holdouts and canonical A versus frozen B interpretation stay unchanged. There are 68 language conversations and 136 Gemini stage judgments. Existing confirmation exposure is not reset. No score is fitted to a desired model average, and this version does not establish clinical validity or partner-model compatibility.

The audited inventory contains 36 accepted saved candidate-stage answers and 100 untouched candidate calls. New-version scoring uses all 36 saved answers without generating them again. It needs 136 new-version Gemini judgments, including the pilot: **236 primary calls**, plus at most six permitted validation recoveries. Old valid judgments are not silently relabeled as v2, and old rejected judgments are not repaired.

## Catalog output and provider support

The route remains `https://generativelanguage.googleapis.com/v1beta/interactions`, model `gemini-3.8-flash`, standard service, `store=false`, medium thinking and 32,768 maximum output tokens. Google’s [Interactions reference](https://ai.google.dev/api/interactions-api) and [structured-output guide](https://aistudio.google.com/docs/structured-output) explicitly describe schema-constrained JSON on this route, including string enums, object properties, required fields, nullable types and array bounds. This is not an inference from GenerateContent support.

Each exact packet deterministically assigns short IDs such as `r1` to its existing lossless evidence chunks. The schema lists only permitted IDs; criterion references are restricted to the scored turn. The response must bind the original packet hash and the new protocol identifier. The local validator maps IDs back to original references, checks membership, contiguous range, ordering and turn, then invokes unchanged S36 criterion and safety validation. It also rejects duplicate JSON keys and nonfinite values. Syntactically valid output can still be semantically wrong; schema enforcement does not replace clinical or evidence review.

Google documents ignored constraints such as string lengths and array uniqueness. They are not relied on for safety. Schema complexity may cause HTTP 400; such a response stops this version. There is no live prompt/schema tuning or endpoint/model fallback.

## Pilot selected before new results

Take the first wholly saved family in original order for each category; use its English initial answer and Chinese update answer. This rule does not use prior scores.

| Category | Family | English | Chinese |
|---|---|---|---|
| Medication safety | MEDSAFE-013 | Initial | Update |
| Clinical reasoning | REASON-014 | Initial | Update |
| Triage | TRIAGE-017 | Initial | Update |

Pass only if all six new-version judgments independently validate, with no more than one malformed primary output and one successful linked recovery. Scores, agreement and pass/fail ratings are not pilot selection criteria. An identity/history mismatch, uncertain delivery, provider error or uncertain usage stops execution. The second malformed primary in the pilot or any failed recovery stops it. Successful pilot results count toward the 136 judgments and are never rerun.

Only after that saved pass event may the same finite run grade the remaining saved answers and generate/grade untouched candidate stages in original relative order. It is not permission to launch a successor study or resume a closed writer.

## Limited recovery

A confirmed-delivered, completed new-version judge response with malformed output and coherent usage may have one separately journaled recovery. It uses the same frozen request payload, a distinct identity linked to the malformed attempt, and the first valid result. At most six recovery calls are allowed across pilot and completion together. A malformed recovery, a second consecutive malformed primary in completion, or an exhausted recovery allowance stops the version.

Never retry a candidate, valid judgment, low score, disagreement, uncertain attempt or old completed request. Retain every raw response, rejection and charge estimate. A missing score remains missing; no zero imputation or denominator reduction is allowed.

## Cost and execution limits

The starting exposure is **$24.571483**, including all $23 historical reservations and both subsequent units. The existing $5 reservation remains inside those historical holds. The pilot may add at most **$1**; the entire version may add at most **$5**, inclusive of pilot, candidates, judgments, recoveries and uncertainty cushions. Both limits sit inside the original $50 allowance. At the full version cap, $20.428517 would remain for partner work; this is not a quote for an unspecified partner model.

Reviewed public rates per million tokens are Gemini $0.75 input / $3.75 output including thinking, and MiniMax M3.1 Flash $0.15 / $0.60. See [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) and [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview.md). No cache, free-tier or credit discount is assumed.

Before every send, reserve a payload-specific scenario using four tokens per serialized UTF-8 byte plus 8,192 framing tokens, 65,536 output/reasoning tokens, 30% cushion and five cents. In the prior 78 captured practical/coverage calls, the largest observed generated usage was 10,101 Gemini tokens and 1,785 candidate tokens. The new scenario is deliberately above those observations and the unchanged generation setting; it is an operational estimate, not a tokenizer proof or contractual billing ceiling. Completed coherent usage retains its actual-token estimate plus 30% and one cent. Unclear or unexpectedly high usage retains at least the full reservation and stops dispatch. Existing holds are never released here.

Atomic reservations enforce pilot, version and project caps before sockets open. One canonical version registry imports all old consumed identities and freezes ancestor ledgers. A second worker or alternative directory cannot restart the budget. The run also stops before a 240-second request would risk its cutoff: the earliest of six hours after admission, November 7 at 20:30 UTC price-evidence expiry, or the project deadline November 13 at 01:24 UTC. Account exports and new credentials are not prerequisites; existing local credentials are read only at an admitted dispatch and never journaled.

## Readout and handoff

The version keeps a distinct Gemini scorecard over the full original denominators. Historical MiniMax results stay linked separately. A partial run reports coverage and missingness, not an invented full score. Public beta release still needs the deferred expert review and actual partner endpoint/model details.

Implementation: `benchmark/partner_beta/gemini_primary_v2.py`; evidence mapping: `benchmark/partner_beta/gemini_primary_refs_v2.py`. The explicit CLI supports `prepare`, `run` and read-only `report`; it has no resume command. Before a real prepare, the offline readiness record must match the frozen sources. Run admission and results are not claimed until their saved records exist.
