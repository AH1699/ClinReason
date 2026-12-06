# Current increment: provider-shaped quote observations, offline

November 10, 2026 (California).

Implemented pure versioned request composition and strict response decoding for Google Interactions (gemini-3.8-flash) and MiniMax chat/completions (M3, M3.1 Flash). Official source URLs and capability limitations are recorded in `data/audit/semantic_quote_provider_v3_official_evidence.json`. Google gets a documented schema subset; MiniMax schema-required mode refuses, with prompt-only available only by explicit selection. No fallback.

The adapter calls the unchanged exact-quote/occurrence/stance compiler and preserves input/reviewer bindings. It separates reported token usage from usable observations. Truncated, malformed, unsupported or uncertain responses remain rejected/unresolved, with null total/category scores. No score tuning or historical Google repair.

Run the inert software example with `python3 -m scripts.semantic_quote_provider_example_v3`. It uses fabricated API envelopes and token counts, not new clinical cases or model performance evidence. Focused validation and historical category/missing-score regression are recorded in `data/audit/semantic_quote_provider_v3_verified.json`. Bilingual explanations: `docs/SEMANTIC_QUOTE_PROVIDER_V3_EN.md` and `_ZH.md`.

Preserved: frozen v1 study and raw failure, evaluator/anchors/equivalences, original prompt, prior sealed artifacts, historical scores, real ledger and live scanner. New paid calls, spending and reservations: zero. Fresh allowance remains $2 held/$48 available, with old liabilities and the original $5 hold retained.

Actual boundary: no live compliance/semantic reliability evidence and no maintained-runner installation of this new protocol. Neither requires blocking on the partner API. Next offline step is a separately versioned isolated runner binding with existing budget, no-resend, incomplete-review and missing-score safeguards; no paid unit or historical acceptance change.
