# S94 window 8 — original-slice proposal

This is the preserved proposal made after [window 7 closeout](S94_WINDOW7_CLOSED_READOUT_EN.md), before W8 admission readiness. **It is not paid approval and cannot launch a run.** Its readiness status is superseded only by the separately versioned [ready packet](S94_WINDOW8_READY_FOR_APPROVAL_V1_EN.md); these original proposal bytes stay intact.

## Scope, without refill

The original frozen W8 slice contains **60 logical slots**: 52 candidate-answer repeat judgments and eight control repeat judgments. Six candidate repeats are already blocked by missing accepted first judgments. Therefore the current source state permits **54 actual calls: 46 candidate repeats and eight controls**, with six no-call skips and no replacement. There is no candidate generation.

Eligible calls split into **29 Gemini 3.8 Flash /25 MiniMax M3**, **29 English /25 Simplified Chinese**, and **46 already-exposed confirmation /8 development-control jobs**. Every repeat uses the identical saved first-request payload; no prompt, answer, reference label, model setting, anchor, split or scoring change is permitted.

The unchanged original envelope is at most **60 new physical requests and 2,306 cumulative**, starting from 2,246. These are ceilings, not targets or authorization to fill skipped slots. With the six existing blockers, the effective maximum is **54 calls /2,300 cumulative**. Any further stop or skip can reduce completion. Window 9 remains a separate, unapproved decision.

Exact original scope hash: `a27c31e7663a6ccd7e08b592c55a454825e79ee24500ecc1ff38f0c5f69d9bc9`.

## Budget and time

Starting monitoring is **$27.566561**: $22.566561 known estimate plus $5 in non-bounding unknown-charge reserves. Headroom to the unchanged $35 stopping threshold is **$7.433439**.

| Saved-rate scenario for 54 eligible calls | Additional estimate | Cumulative monitored scenario |
|---|---:|---:|
| Central | $0.507750 | $28.074311 |
| Expanded reasoning | $0.934125 | $28.500686 |
| Long-output stress | $1.736250 | $29.302811 |

The JSON separately retains all-60-slot original estimates ($0.551700 /$1.014750 /$1.885500), so skipped work is not mistaken for a changed design. Estimates are not billing caps. Unknown charges can exceed reserves. The 20k-input stress scenario does not change the retained 16k reported-input guard.

Stop between requests after one hour from admission, at $35 cumulative monitoring, at approval/evidence expiry or an existing safety stop. A final in-flight request may overrun time/cost. The saved price evidence expires **November 3, 2026 at 1:48:19 p.m. New York EST (18:48:19 UTC)**; this offline work neither refreshes nor extends it. Fresh consent must expire by that time or approval+24 hours, whichever is earlier. Stale evidence requires a separate renewal decision, not a bypass.

## Required before a paid launch

At this proposal checkpoint, a narrow W8-only adapter, exact seven-journal state binding and bounded offline readiness tests remain to be completed. The W7 adapter rejects W8. The later readiness document must supply actual test/rehearsal evidence, not just a proposal.

After readiness, the owner must explicitly authorize W8's public-material disclosure and paid scope, confirm both providers are funded/ready, and accept time/cost overrun, unresolved charges, incomplete coverage and executor interruption. No credentials or provider/account preflight were used to infer funding in this preparation.

No retry, fallback, resume, replacement, refill or automatic next window. Preserve all rejections/nulls, excluded470, holds and confirmation-exposure restrictions. Confirmation cannot be tuned after exposure or reused as untouched confirmation. Clinical validation, category implementation, a new panel and visualization are outside this decision.

**Current live allowance: 0. No paid approval created; no writer started.**

[Exact proposal JSON](../data/audit/s94_window8_decision_packet.json) · [中文](S94_WINDOW8_APPROVAL_ZH.md)
