# Finer judge v3: one finite offline validation plan

Preparation and tests only: no model call or new reservation. V3 corrects output-contract structure, not clinical labels or desired grades. Both closed pilots, rejections and costs remain intact; none becomes a v3 result.

## Fixed experiment

Google Gemini 3.8 Flash judges saved synthetic answers; no new candidate generation or MiniMax calls. Three fixed families × two languages × two stages yield 12 primaries, followed by four repeats of positions 0,3,5,10. REASON-029 initial and TRIAGE-019 update in both languages are four negative controls: unsupported anchors must stay ungraded.

Endpoint: `https://generativelanguage.googleapis.com/v1beta/interactions`. Store/stream false, no tools, thinking_level=low, max_output_tokens=8192; sampling omitted, with no determinism claim. The JSON freezes every payload, source hash, position and new linked identity. Predeclared repeats have identical body bytes and distinct prospective identities.

## Conservative planning envelope

The same $50 allowance currently has $28.823258 estimated/reserved and $21.176742 available. All $23 historical holds, including the original $5, remain.

Saved public Standard rates: $0.75/M input and $3.75/M output including thinking. Each exact serialized UTF-8 body gets an input scenario of 4×bytes+8192 and an output scenario of 32,768, above the requested 8,192 limit; then 30% plus $0.10 per request. The 16 reserves total $6.003633; a further $1.096367 contingency makes the proposed unit envelope $7.100000.

Hypothetical exposure after future admission: $35.923258; remaining $14.076742. Nothing is reserved now, and the closed v2 $6 envelope is not reused.

These are practical conservative scenarios—not a tokenizer theorem, invoice or provider hard cap. Coherent actual usage would be priced with thinking included, plus 30% and $0.01; reservation and usage must not be added twice. Unknown/inconsistent/out-of-scenario charges retain at least the full request reserve and stop further dispatch. No billing export is required.

| Position (zero-based) | Role | Bytes | Request scenario USD |
|---:|---|---:|---:|
| 0 | primary_anchorable_packet | 29391 | 0.382357 |
| 1 | primary_anchorable_packet | 30708 | 0.387493 |
| 2 | primary_anchorable_packet | 29517 | 0.382848 |
| 3 | primary_anchorable_packet | 32749 | 0.395453 |
| 4 | unsupported_negative_control | 19529 | 0.343895 |
| 5 | primary_anchorable_packet | 31889 | 0.392099 |
| 6 | unsupported_negative_control | 22247 | 0.354495 |
| 7 | primary_anchorable_packet | 38620 | 0.418350 |
| 8 | primary_anchorable_packet | 24429 | 0.363005 |
| 9 | unsupported_negative_control | 22898 | 0.357034 |
| 10 | primary_anchorable_packet | 22189 | 0.354269 |
| 11 | unsupported_negative_control | 20622 | 0.348157 |
| 12 | preselected_repeat | 29391 | 0.382357 |
| 13 | preselected_repeat | 32749 | 0.395453 |
| 14 | preselected_repeat | 31889 | 0.392099 |
| 15 | preselected_repeat | 22189 | 0.354269 |

## Acceptance and stops

All 16 must meet the v3 identity/order/stage/evidence contract. Every point needs current-answer evidence and support under its frozen adjacent anchors; valid JSON is not semantic validation. At least 3/4 repeat vectors must match exactly, with every criterion in any fourth differing by at most 1; configured errors and safety/revision decisions must match. Missing, rejected, unknown, unresolved boundaries or absent semantic review are not a pass.

Stop at the first transport, structure, identity, evidence or usage failure: no patch-and-retry, refill, replacement, resume or automatic successor. Before each send, the full 240-second timeout must fit inside the one-hour window and admission/evidence expiry; any $50 exposure risk blocks the next request. Completed or uncertain dispatches are never resent after interruption.

## Prepared, not executable

Saved evidence expired for dispatch at 2026-11-07 04:00 UTC. This offline work neither refreshes it online nor creates admission from stale evidence. Before any future send, verify fresh public pricing/current budget, bind these exact payloads, and verify atomic unit reservation plus durable at-most-once identities under the project lock. Even a passing rehearsal check grants no dispatch authority. Partner access is not a prerequisite for this preparation.

Even success supports engineering usability only for the anchorable subset of this exposed three-family sample—not clinical validity, aggregate model scores or canonical scorer adoption. No mean/distribution target or forced lower grades is used.
