# Billing review addendum

This note follows the [offline implementation checkpoint](PARTNER_BETA_PROGRESS_EN.md); it does not change frozen cases, code, scores or budget authority. No paid request was sent.

MiniMax's public standard pay-as-you-go documentation does explain USD balance deductions and how usage is multiplied by the applicable rate. Its model guide lists a 1M-token context and maps thinking-enabled OpenAI-compatible requests to the output-limit parameter. A conservative global envelope is therefore a legitimate route; an exact tokenizer is not automatically required. [Billing](https://platform.minimax.io/docs/pricing/overview), [model invocation](https://platform.minimax.io/docs/guides/text-generation).

The narrow unresolved point is the combined billing contract: does that limit cap all billable thinking plus visible generation, and does returned `completion_tokens` include every such token so that a reservation can safely be reduced? The API example is consistent with that interpretation, but is not by itself an explicit all-components enforcement/accounting statement. [API reference](https://platform.minimax.io/docs/api-reference/text-chat-openai).

This supersedes the earlier generic list of wholly unverified fee/limit fields. It does not claim MiniMax cannot work or ask for another routine approval. The MiniMax reference preparation remains unlaunched, and the next Gemini judge also needs its complete bound. Current real spend/commitment is zero; $50 remains. No account login, funding action, support request, extra paid diagnostic or scoring change was made. [Machine-readable findings](../data/audit/partner_beta_billing_addendum_v1.json).
