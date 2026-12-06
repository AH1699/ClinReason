# Quote observations: offline provider adapter

November 10, 2026. This is a software integration, not another benchmark or a clinical review. No paid calls, score changes or production activation.

## What works now

`semantic_quote_provider_v3.py` composes a versioned request, decodes an API-shaped response, then calls the unchanged v2 quote compiler. The evidence chain is:

`saved answer + source-bound definition → explicit quote/occurrence/stance → exact local offsets → observable component states`

The adapter does not assign a headline or category score. Exact matching proves where a quote occurs, not whether the reviewer interpreted it correctly. Blank, partial, conflicting and uncertain reviews remain unresolved. Missing observations never turn into zero or inferred absence.

## Provider boundary

| Target | New adapter mode | Important limit |
|---|---|---|
| Google Interactions / gemini-3.8-flash | Documented schema subset | Local quote, binding, stance and completeness checks remain mandatory. |
| MiniMax chat/completions / M3 or M3.1 Flash | Explicit `prompt_only` | Schema-required mode fails before composition; no automatic fallback. |

Google documents schema output but ignores string-length and array-uniqueness constraints; complex schemas can be rejected. We remove those wire constraints, convert bound string constants to singleton enums, and retain local checks. [Structured output](https://aistudio.google.com/docs/structured-output).

MiniMax's target request schema does not document `response_format`. The adapter therefore does not send it. It uses `max_completion_tokens` and `reasoning_split`; maximum documented output is 524,288 tokens. This is a support boundary, not evidence that the model cannot produce JSON. [Target endpoint](https://platform.minimax.io/docs/api-reference/text-chat-openai.md).

Gemini's documented output limit is 65,536 tokens; this adapter chooses supported low thinking. [Model card](https://aistudio.google.com/docs/models/gemini-3.8-flash). Both adapter examples request 8,192 output tokens, not the maximum. Token limits do not guarantee cost or sufficient final text. The local 2 MiB byte bound is not a token estimate. No token-count endpoint is called.

## Runnable example and tests

From the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.semantic_quote_provider_example_v3
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_semantic_quote_provider_v3 tests.test_beta_saved_scores_v1 -v
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.beta_saved_scores_v1
```

The example reuses an already-disclosed software fixture, including repeated English text and Chinese/emoji characters. All three response envelopes and token counts are fabricated. They verify composition/decoding, not provider compliance or clinical accuracy. The tested quote occurrence resolves to the intended repeated passage without asking the model to calculate character offsets.

Tests cover exact request/input/reviewer binding; wrong model; malformed JSON; Markdown/think wrappers; unknown or inconsistent usage; refusals, truncation, tools and multiple outputs; exact quotes/occurrences/stances; omitted features; partial reviews and uncertainty. No repair, concatenation, normalization, retries or fallback. Valid usage remains visible even when a review fails; usage mismatch remains unknown, never zero. Usage is not an invoice or spending authorization.

## Preserved state and next work

The original evaluator, anchors, acceptable equivalents, frozen v1 instructions, failed Google review, closed actual unit, receipts and real ledger are preserved. The live scanner is unchanged. The historical score command still shows withheld scores when coverage is incomplete: Gemini has 105/108 accepted criterion positions, not three artificial zeros. Existing model conditions still preclude ranking.

New cost/reservation: **$0**. Fresh allowance remains **$2 held / $48 available**; older liabilities and the original $5 hold remain unchanged.

The remaining boundary is live semantic reliability and maintained-runner admission of this new protocol, not partner-API access. This pure codec has no sender or credentials and is not installed into the frozen runner. Next useful offline increment: a separately versioned isolated runner binding that routes these payloads and observations through the existing no-resend, budget and missing-score controls, without opening a paid unit or changing old acceptance rules.

Evidence: `data/audit/semantic_quote_provider_v3_official_evidence.json`. Example: `data/proposals/semantic_quote_provider_v3_example.json`. Verification: `data/audit/semantic_quote_provider_v3_verified.json`.
