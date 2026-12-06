# Prospective boundary concern repair

November 6, 2026, New York time. This is one offline representation repair in a separate version. It does not admit a live run, reserve money, reopen v1 or accept its rejected judgment. The closed v1 design and records remain unchanged.

## The correction

The schema, instructions and local validator now share one rule for `boundary_concern`. The field is required and must be a string.

| Representation | Meaning and treatment |
|---|---|
| `""` or exactly `"none"` | No concern. Either is allowed on a graded row. |
| A nonempty explanation with no outer whitespace | A concern. It is preserved verbatim and blocks a grade. |
| Missing field, JSON `null`, boolean, number, array or object | Invalid; never converted to no concern. |
| Whitespace-only, padded strings, `"None"`, `"NONE"` or other case-only variants | Invalid; no trimming or case-folding. |

`anchor_boundary_unresolved` and `applicability_unknown` still require a concern explanation. `unresolved_anchor` and `unclear_evidence` may contain either a valid explanation or an exact no-concern value. A phrase such as `"none but the boundary overlaps"` remains an explanation, not a sentinel. Whether an explanation is substantively justified remains a separate semantic review.

The schema expresses these state-specific alternatives. The instructions say the same thing explicitly. The new validator makes a narrow, temporary projection of the two no-concern values to the old validation convention, calls the unchanged v1 checks, and returns the v2 input unchanged. It does not rewrite saved responses or broadly normalize strings.

All case packets, five gradeable criterion positions, remaining unresolved criteria, mixed mappings, original anchors, evidence/identity rules, intervals, safety caps and fixed repeat design are unchanged. No score totals, dimension totals, production adoption, coverage threshold or clinical rule were introduced.

## Historical regression is not a score

The closed response remains byte-identical, SHA-256 `8193e95d9c26b35ac2e4051991917b52a555e2baa6f1c18e65b5280fe24f8427`. It still fails v1 validation. For the labelled offline fixture only, an in-memory copy uses the new protocol tag; it passes the new parser without changing the original concern strings or ordinals.

That demonstrates representation compatibility only. It does not accept a paid judgment, repair historical scores or establish clinical calibration. The v1 result remains **one completed/rejected request, zero accepted, 15 never dispatched**.

## Proposed requests and costs

The [frozen proposal](../data/proposals/finer_anchor_representation_v2_manifest.json) contains 12 primary judgments and four preselected repeats: **16 fresh possible calls** with prospective v2 identities. They are not unused v1 continuation slots. A complete future series would mean **17 total sends** across the closed v1 call and the new series. Candidate calls and retries remain zero. Repeated payloads within the proposed series remain byte-identical.

No provider settings changed: proposed Gemini 3.8 Flash Interactions, low thinking, 8,192 output-token setting, no tools/storage/streaming, 240-second timeout and one-hour unit. This proposal supplies no live controller registration. Its CLI has only offline build/check operations; dispatch always raises before I/O.

Cost arithmetic carries the already-incurred **$0.015304**. Current aggregate exposure stays **$28.724209**, available **$21.275791**, with all **$23 historical holds** retained within the same $50. No real reservation or release occurred.

Using the [saved price evidence](../data/audit/finer_anchor_pilot_v1_public_evidence.json) and the unchanged conservative calculation, the corrected exact payloads total **$5.516524** in request scenarios. A hypothetical **$6** unit envelope leaves $0.483476 contingency. If separately admitted later, that full envelope would raise monitored exposure to $34.724209 and leave $15.275791. These are proposed estimates, not invoices or a new live quote; future current-price and cumulative-liability checks remain necessary.

## Verification and execution boundary

**82 tests passed:** 26 new repair tests and 56 retained v1 tests. Fixtures cover all five states, absent/null/empty/explicit-no-concern/real-concern inputs, whitespace/case/type ambiguity, malformed JSON, duplicate fields, unintended coercion, intervals, unresolved criteria, evidence, identity and safety safeguards. Offline schema fixtures cover the emitted schema vocabulary; they do not certify provider-side live schema compatibility. The full repository suite was not run.

The earlier combined repair/live handoff was rejected before delivery. This work neither retries nor routes around it. There are no model/account calls, credentials, live admissions, real ledger mutations, uploads, new cases or paid successor operations. The proposal cannot serve as execution authority. Existing complete-input S36/v2 beta results remain canonical.

Implementation: [policy](../config/finer_anchor_representation_v2_proposed.json), [new parser and builder](../benchmark/partner_beta/finer_representation_v2.py), [offline CLI](../scripts/finer_representation_v2.py), [focused tests](../tests/test_finer_representation_v2.py). The preserved live closeout is [here](FINER_ANCHOR_PILOT_V1_CLOSED_EN.md).
