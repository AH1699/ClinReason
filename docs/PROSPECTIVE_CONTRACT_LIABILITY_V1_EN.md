# Offline contract and liability corrections

November 6, 2026, New York time. This is a separate prospective implementation, not another pilot or a change to existing scores.

Two corrections are ready for offline review: the finer judge-output contract now states stage and interval rules explicitly; the partner liability preflight derives the reviewed current exposure instead of accepting the old mock baseline. **Production admission remains disabled.** Neither closed pilot was reopened.

## What changed

[Contract v3](../benchmark/partner_beta/finer_stage_contract_v3.py) generates 12 packet-specific payloads for inspection. They are not a paid request schedule: no request identities, admission, reservation or transport are created. The model, generation settings, synthetic case packets, supplied anchors, grading meanings, evidence requirements and safety rules are unchanged. Only the prospective protocol tag, schema and contract prose differ from the frozen v2 template.

Initial output requires `review_flags: []`. Update output requires exactly two objects, ordered `safety`, then `revision`, with one of each. The schema enforces cardinality and allowed identities; the prompt and local validator enforce exact order and uniqueness. The same rule applies to criterion order: one assessment for every supplied criterion, without duplication or omission.

| Criterion/state | Level | Interval | Concern |
|---|---|---|---|
| Five-level / graded | Integer 0–4 | Exactly `[level, level]` | Exactly `""` or `"none"` |
| Five-level / unclear evidence | Null | Two integers, `0 ≤ low < high ≤ 4` | Exact no-concern value or a real explanation |
| Five-level / anchor boundary unresolved | Null | Null | Real explanation required |
| Unresolved anchor / unresolved anchor | Null | Null | Exact no-concern value or a real explanation |
| Either / applicability unknown | Null | Null | Real explanation required |

All fields remain required. Null is not an empty string. Padding, case variants such as `None`, and whitespace-only concerns are rejected. A real concern cannot be normalized into an accepted grade. Interval endpoints must be actual integers locally: booleans, fractional representations, strings and malformed lengths fail. Missing or unresolved judgments do not become zero.

The validator reuses the frozen v2 clinical/evidence/safety checks after these narrow checks, using an in-memory protocol projection only. It returns the original v3 value without rewriting it. Positive grades still require current-answer evidence. Configured critical error identities/severities remain independent of the ordinal; their existing deduction/cap/hard-fail semantics are unchanged. No aggregate or numeric quality-dimension score is introduced.

The two historical rejections remain rejections. The old no-concern output is used only as a protocol-projected parser fixture, not a score. The sixth v2 output with empty update flags fails both the new shape check and local validator.

## What is and is not proven

174 focused unittest methods pass: 29 new and 145 retained. The new contract matrix contains 1,044 synthetic probes: 192 accepted and 852 rejected, all matching declared local behavior. Of these, 106 fit the finite shape probe but fail local semantic checks, as intended. The previous audit's 944 probes still expose its frozen historical defects; those older implementations were not patched.

Required fields, enums, arrays, bounds, null and `anyOf` use the vocabulary already present in saved provider evidence. This is **not** a new provider compatibility test. Regex support, the complete new schema and live enforcement remain unverified. Exact criterion/flag order, evidence membership and allowed turns, explanation content, ascending uncertainty intervals and configured error identities still depend on local validation. The finite shape probe is not a general JSON Schema engine: its strict Python integer test also rejects `1.0`, whereas JSON Schema implementations may treat that numeric value as integral. Strict representation is enforced locally; universal provider enforcement is not claimed.

Structural evidence checks do not prove clinical correctness or detection of every harmful answer. Repetition, clinical boundary review and sufficient finer-score coverage are still incomplete. Finer scoring is **not adopted** and no post-exposure tuning was done.

## Current liabilities, without invoice prerequisites

[Liability preflight v1](../benchmark/partner_beta/partner_liability_binding_v1.py) verifies a [reviewed evidence manifest](../config/partner_liability_evidence_v1.json), the canonical closeout, and both closed diagnostic overlays. It adds only each overlay's accounted request delta, never cumulative totals twice:

| Included component | Estimated/reserved USD |
|---|---:|
| Closed canonical base, already including historical costs and holds | 28.708905 |
| Closed v1 diagnostic delta | 0.015304 |
| Closed v2 diagnostic delta | 0.099049 |
| Current total | **28.823258** |
| Available within the original $50 | **21.176742** |

All $23 historical holds, including the original $5, remain intact. This work costs $0 and creates or releases no reserve. The figures carry forward conservative published-price/token-usage accounting and uncertainty allowances from the saved closeouts; they are not invoices. Billing exports are not required for this offline progress. The code derives the total from evidence; it does not hardcode today's total as an evergreen baseline.

The read-only preflight guards 87 evidence files and inventories all 18 SQLite/database files under `work`, including the ignored legacy results database and simulation files. Those extra files are change detectors, not added costs. No database connection is made. Changed/missing evidence, a new ledger or sidecar, duplicate dispatch identity, broken cost chain, stale/tampered inspection, and observed concurrent changes fail closed. It rejects a proposed base of $28.708905 and any proposed exposure above $50. A five-minute inspection can be revalidated, but it is not a spend permit or authentication token.

**Important boundary:** a read-only snapshot cannot atomically authorize a future writer or detect arbitrary account spending outside these reviewed project records. Both `admit` and `dispatch` always deny before credentials, reservations or callbacks. The original production registry remains empty. Actual integration still needs a reviewed serialized project-ledger claim, immediate revalidation and duplicate prevention; this patch does not enable that path. Evidence changes require reconciliation, not fallback to the frozen fixture base.

## Verify and hand off

Run from the project root; these commands emit inspection data only:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.prospective_contract_liability_v1 contract
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.prospective_contract_liability_v1 liabilities
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.prospective_contract_liability_verify_v1
```

See the [verification/index](../data/proposals/prospective_contract_liability_v1.json), [test log](../data/audit/prospective_contract_liability_v1_test_log.txt) and [preservation receipt](../data/audit/prospective_contract_liability_v1_verified.json). The old contract audit, canonical 1,659-file run, both three-file pilot runs, historical source bindings and all guarded databases remain hash-preserved. The full repository test suite was not run.

The existing complete-input beta remains the engineering reference for overall and category scores and same-version comparisons. Partner access is still absent. Partner live admission and finer-scoring adoption are separate **no-go** decisions pending their unmet requirements, not reasons to discard the working reference. The beta deadline stays November 12, 8:24 p.m. EST / November 13, 01:24 UTC. This bounded correction stops for CC's evaluation; no pilot, successor or further correction cycle is started.
