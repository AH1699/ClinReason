# Partner Gemini-v2 controller status — 2026-11-06

The new operator entrypoint is `python3 -m scripts.partner_beta_gemini_v2`. It uses the separately versioned shared controller for configurable candidate scheduling, exact frozen v2 judge requests/decoding, practical-accounting guard calls, journals and complete-input scoring/reporting. Its fixture harness delegates to the same route. The historical generic runner remains unchanged.

Completed: two 272/272-job successor mock rehearsals; 40 controller/CLI tests passed. Earlier preliminary fixture32 and selected existing93 tests also passed this milestone. These are scoped/overlapping test executions, not a full repository suite.

Real cost this offline milestone: $0. No real reservation or hold release. Same cumulative allowance: $50; estimated/reserved exposure: $28.708905; remaining: $21.291095. Existing $23 holds include original $5. Estimates are not invoices.

Scope boundary: built-in mock runtime only, no credentials/network; live partner transport/admission and real-ledger binding remain unimplemented/unverified in this successor. Partner endpoint/model/API contract, limits, published prices and secure access are still needed. The complete-input S36/S99 contract stays active; prospective coverage policy stays inactive. No clinical validation, calibration-complete or model-comparison claim comes from fixture scores.

Next: obtain partner contract/access (target November10 22:00UTC); finish narrow live integration and bounded end-to-end verification within existing authority/budget. Beta target November13 01:24UTC. No new routine manual approval gate; unsafe/unknown admission remains blocked.

- [English operator guide](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTNER_GEMINI_V2_RUNBOOK_EN.md)
- [中文运行说明](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTNER_GEMINI_V2_RUNBOOK_ZH.md)
- [English result](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTNER_GEMINI_V2_INTEGRATION_RESULT_EN.md)
- [中文结果说明](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTNER_GEMINI_V2_INTEGRATION_RESULT_ZH.md)
- [Verification receipt](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/partner_gemini_v2_controller_verified.json)

CC is authorized to coordinate and handle the private handoff. No Library upload, publication, commit or push was performed in this milestone. This additive page does not overwrite earlier hash-bound status pages.
