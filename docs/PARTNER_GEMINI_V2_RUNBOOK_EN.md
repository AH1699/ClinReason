# Partner beta: the versioned Gemini-v2 runner

This is the operator guide for `scripts.partner_beta_gemini_v2`. It routes a configurable candidate through the frozen Gemini-primary-v2 judge and existing S36/S99 score/report logic. **Only local mock execution is enabled.** A successful rehearsal is not evidence that a real partner API works.

## Which runner should I use?

| Component | Role and status |
|---|---|
| `scripts.partner_beta_gemini_v2` | New public operator entrypoint: plan, mock run, saved replay, export and bilingual analysis |
| `benchmark/partner_beta/controller_gemini_v2.py` | Shared scheduling, payload construction, decoding, guarded orchestration, journal verification and scoring route |
| `benchmark/partner_beta/partner_gemini_v2_mock.py` | Concrete local transport and isolated accounting profile; its rehearsal helper delegates to the shared controller |
| `scripts.partner_gemini_mock_v1` | Earlier standalone fixture rehearsal, retained for audit; not the final integration route |
| `scripts.partner_beta` and historical controller/runner | Unchanged legacy S85/two-judge entrypoint; **not silently upgraded** |

The shared controller composes the frozen candidate adapter, v2 catalog-ID judge payload/decoder, practical Gemini reserve/usage calculations, transactional exposure primitives and original scorecards. Its configuration pins the controller version and judge protocol. There is no optional legacy-judge switch or second-judge fallback.

## Run locally

Run these commands from `/Users/guanyunhe/Documents/ChatGPT/ClinReason`. No key or `.env` file is read.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 plan --candidate-config config/partner_beta_gemini_v2.example.json
```

To execute another local rehearsal, choose a **new** directory name. The following example name must not already exist:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 run-mock --directory work/partner-beta-gemini-v2-controller-v1/operator-example-001 --candidate-config config/partner_beta_gemini_v2.example.json
```

To inspect the delivered, closed rehearsal without executing any jobs:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 report --directory work/partner-beta-gemini-v2-controller-v1/rehearsal-001
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 export --directory work/partner-beta-gemini-v2-controller-v1/rehearsal-001
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 analysis --directory work/partner-beta-gemini-v2-controller-v1/rehearsal-001 --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_gemini_v2 analysis --directory work/partner-beta-gemini-v2-controller-v1/rehearsal-001 --language zh
```

Replay reconstructs requests from frozen inputs and checks saved captures, outcomes, usage and ledger events. It does not trust the saved report alone. A source-hash change fails closed; do not fix that by editing a frozen manifest.

## Configuration and output

The [example configuration](/Users/guanyunhe/Documents/ChatGPT/ClinReason/config/partner_beta_gemini_v2.example.json) is non-secret. It requires `offline_fixture`, the exact controller/judge versions, `chat_completions`, a `fixture-` model identity, and null endpoint, credential-variable and partner-pricing fields. Real endpoints, secrets, live mode, unknown fields and alternative judge versions are rejected. Candidate timeout and response-size fields are validated, but the mock does **not** demonstrate a real transport enforcing these limits. The adopted output ceiling remains 32,768.

Each fresh candidate has 34 families × 2 languages × 2 stages: **136 new candidate stages plus 136 Gemini judgments, or 272 primary mock jobs**. No saved MiniMax answers are imported. The prior real v2 inventory of 236 was a different, reference-completion run that reused 36 answers; it is not this inventory.

The run saves `manifest.json`, `freeze.json`, per-job request/capture/outcome/billing records, `simulation-only.sqlite`, `terminal.json`, `fixture-report.json` and `fixture-export.json`. The normalized export excludes volatile journal identities; the full journal retains them. No overwrite or resume is supported. Closed or uncertain attempts remain in place.

## Scoring and safety rules

The judge descriptor remains the frozen Gemini `v1beta/interactions` route, `gemini-3.8-flash`, standard tier, no storage, medium thinking, 32,768 output-token setting and exact v2 catalog schema. It is a descriptor only in this runtime, not a network connection.

Both stages are required for a scored case cell. The original equal-category, fixed-family and bilingual weights, safety caps, hard-fail flags and interval semantics remain unchanged. Missing scores are not zero; intervals are not converted to midpoints. The prospective coverage policy is **inactive**. Catalog membership, stage and identity checks establish structural validity—not clinical truth or semantic correctness.

Confirmed malformed new judge output may receive the existing finite exception: one byte-identical linked request per slot, at most six across this entire manifest/version, first valid result retained. Candidates, completed/valid/low-scoring answers, disagreements, uncertain delivery and unknown usage are not retried. There is no window reset, automatic successor, fallback or refill.

## Money: real baseline versus simulation

Real estimated-and-reserved project exposure remains **$28.708905**, leaving **$21.291095** under the same $50 allowance. The existing $23 of historical holds, including the original $5 reservation, remain included and unchanged. These are conservative estimates/reserves, not invoices; billing exports are not a prerequisite.

This runner cannot write a real ledger. It uses an isolated mock ledger seeded with that baseline to test reserve-before-dispatch, atomic identities, pending liabilities, unknown-usage retention and the cumulative $50 guard. The default simulated unit limit is $5. Gemini calculations reuse pinned evidence; candidate rates are explicitly invented fixture inputs. Neither is a current partner quote. Simulated usage and reserves are **not added to real spending**. Unexpected usage is retained, not clamped down to make a cap appear respected.

## What is still needed for a real partner run?

The shared configurable planning/scoring route is implemented; a live partner execution path is **not yet implemented or verified** in this successor. Remaining work is concrete:

1. Obtain the partner's model identity, endpoint/API contract, authentication method, rate/context/output limits, token-usage semantics and published prices. Chat-completions similarity is only an assumption.
2. Implement the narrow live transport/admission and real-ledger binding for this controller, using the supplied contract and current cumulative exposure. Enforce time/response limits, exact model identity, safe credential handling and conservative usage accounting. Do not use fixture prices or open the mock ledger to paid traffic.
3. Run bounded end-to-end verification under the owner's existing authority and remaining budget after those safeguards are verified. Routine in-scope calls do not require a new manual approval gate; unknown compatibility or unsafe exposure must still stop admission.
4. Produce the real overall/category/language report and a comparison only where case, rubric, candidate-history and judge versions align. Keep historical MiniMax judgments separate. Do not compare fixture 50s with real model scores.

The target is partner access by **November 10, 2026, 5 p.m. New York**, with the beta milestone by **November 12, 8:24 p.m. New York** (November 13, 01:24 UTC). Clinical review remains deferred for the beta; no clinical validation claim is made. The [verification receipt](/Users/guanyunhe/Documents/ChatGPT/ClinReason/data/audit/partner_gemini_v2_controller_verified.json) records the tested scope, preservation checks and budget.
