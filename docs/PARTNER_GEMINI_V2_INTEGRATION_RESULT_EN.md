# Offline partner integration fixture

**FIXTURE ONLY: not model performance, clinical validation or live partner testing.**

complete_mock_panel: 272/272 primary mock jobs; 0 recovery mock jobs; 0 provider calls.

Fixture candidate: fixture-partner-alpha; frozen judge contract: gemini-primary-catalog-ids-v2. No saved candidate answers were imported.

Mechanical overall display: 50.00; point coverage 68/68, interval-only 0, missing 0.

| Category | Bilingual | English | Chinese | Point coverage |
|---|---:|---:|---:|---:|
| triage | 50.00 | 50.00 | 50.00 | 14/14 |
| medication_safety | 50.00 | 50.00 | 50.00 | 26/26 |
| clinical_reasoning | 50.00 | 50.00 | 50.00 | 28/28 |

The existing complete-input rules remain authoritative; the coverage proposal is inactive. Original intervals and safety flags remain in fixture-report.json. Missing scores are not zero; low fixture scores do not trigger recovery.

Real baseline unchanged: USD28.708905; real remaining: USD21.291095; historical holds: USD23.000000.

SIMULATED unit exposure: USD2.777120; SIMULATED combined exposure: USD31.486025.

Simulated amounts are not real spending, partner prices or invoices. Real compatibility still requires the partner model/API contract, usage and pricing limits, secure access and a later live end-to-end check.

## What this verifies

The public successor CLI uses `controller_gemini_v2` for the candidate configuration, 272-job schedule, exact judge payload, response validation, reserve/usage guard calls, journal replay and S36/S99 reporting. The fixture harness delegates to that same controller. The old `scripts.partner_beta` still follows its historical route and was not modified.

Two named successor runs—`rehearsal-001` and `repro-001` under `work/partner-beta-gemini-v2-controller-v1`—each completed 136 fresh candidate stages and 136 judgments, with no recoveries, rejections, unknowns or missing jobs. Their normalized exports are checked byte-for-byte in the verification receipt. No historical candidate answer or MiniMax judge result is included.

The displayed 50.00 values are deliberate partial-status fixtures: they test arithmetic and report plumbing, not the difficulty of the benchmark or a real candidate. They must not be put on a model leaderboard or compared to the prior real 96.65. That real reference remains separately documented in the [v2 results](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/GEMINI_PRIMARY_V2_RESULT_EN.md).

## Tests and audit boundary

- 40 successor-controller/public-CLI tests passed in 65.462 seconds: 32 controller-boundary tests and 8 CLI/seam tests.
- 32 earlier standalone mock tests passed in 38.176 seconds; those now describe the preserved preliminary module, not a substitute for successor testing.
- 93 selected existing adapter, S36 scoring, S99 reporting and Gemini-v2 tests passed in 99.969 seconds during this milestone.
- These are scoped executions with overlapping behaviors. The full repository test suite was not run. Earlier exploratory assertions about serialized key order and which stage carried a severity-3 fixture were corrected before the final passing runs; no scoring rule was changed.

The tests include wrong model/packet/turn/severity rejection, semantic-validation limits, complete two-stage accounting, intervals without midpoints, severity-2/3 caps, duplicate/unknown protection, one-per-slot/six-per-version malformed-judge recovery, valid low-score retention, budget-before-dispatch, real-path rejection and source/payload tamper rejection. Network and credential paths are blocked in the direct execution tests.

The real v2 closed journal and original historical checkpoints were replayed read-only: 236 accepted physical calls remain preserved, with no new paid requests or real reservations. The old historical modules, frozen source bindings, completed responses and $23 holds are unchanged.

## Remaining limitation and next step

This milestone closes the shared configurable *offline route*, not live partner compatibility. The successor still needs its live transport/admission and real-ledger binding implemented against the actual partner contract, published prices, usage limits and secure access, followed by a bounded live end-to-end check. No billing export is required as a routine prerequisite. The owner’s existing authority is retained; this mock result itself does not enable paid dispatch.

No scoring tuning, threshold activation, clinical review or comparison population change occurred. The known high-score/ceiling concern remains; the beta must not claim clinical calibration is finished.

See the [runbook](/Users/guanyunhe/Documents/ChatGPT/ClinReason/docs/PARTNER_GEMINI_V2_RUNBOOK_EN.md) and [verification receipt](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/partner_gemini_v2_controller_verified.json).
