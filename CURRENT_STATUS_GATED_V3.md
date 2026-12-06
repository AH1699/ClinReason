# Partner beta gated integration status

Updated November 6, 2026. The successor public command is `python3 -m scripts.partner_beta_gated_v3`. It composes frozen Gemini-v2 candidate/payload/decoder/scoring pieces with implemented intent validation, exact aggregate-ledger binding, cross-unit accounting and a single HTTP-attempt engine. The public production facade and mock entrypoint use that common engine.

Live gate: CLOSED. Trusted production intents and secure credential-provider registrations are empty. No real run was admitted, no credentials were looked up, and no real ledger was created, reserved or released. The old $5 execution envelope remains closed.

Final full mock flow: 272/272 accepted primary jobs; 136 fresh candidate stages +136 v2 judgments; 68/68 complete fixture cells; no recovery, rejection, unknown or missing jobs. The corrected final full flow was run in a temporary ledger and copied after closure for read-only evidence; the earlier pre-fix draft and exact source snapshot are retained as superseded evidence. New targeted tests33, selected retained tests75 and read-only report-view tests4 passed. Full repository suite unrun.

Actual additional spending/reservation this milestone: $0. Same $50 project cap; real estimated/reserved exposure $28.708905; remaining $21.291095. All $23 historical holds, including original $5, remain unchanged. Mock exposure $2.777120 is separate and is not an invoice or real charge.

The production-facing contract validators, storage and credential-provider interfaces are implemented behind the closed gate. Genuine remaining inputs: actual partner endpoint/model/API behavior, limits, prices/fees, usage semantics and secure account access/provider implementation; then bounded live E2E verification under existing authority and remaining exposure budget. No new routine manual approval gate. No fake compatibility or clinical-calibration-complete claim.

Scoring, cases, rubrics, weights, exposure/holdout and complete-input policy remain frozen. Coverage proposal inactive. Historical model/judge scores are not pooled with fixtures. Clinical review deferred for beta.

Access target: November10 22:00UTC. Beta target: November13 01:24UTC. CC coordinates private delivery; no upload, publication, commit or push in this milestone.

- [English operator guide](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTNER_BETA_GATED_V3_RUNBOOK_EN.md)
- [中文操作说明](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTNER_BETA_GATED_V3_RUNBOOK_ZH.md)
- [Verification receipt](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/partner_beta_gated_v3_verified.json)
- [Read-only score report command](/Users/guanyunhe/Documents/ChatGPT/ClinReason/scripts/partner_beta_gated_v3_analysis.py)
