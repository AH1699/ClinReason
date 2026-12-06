# Real-history inventory — incomplete, stopped at a reader defect

No provider calls, regrading, ledger changes or production adoption took place.
This pass made useful source-level progress, but **did not produce a verified
request register or exclusion manifest**. The one verification invocation stopped
at its first material failure; it was not repaired or repeated.

## What is established

| Scope | Observed result |
|---|---|
| Shallow `work/` inventory | 289 entries: 209 directories; 129 depth-two directories and 1,516 child metadata entries. No private clinical contents were inspected. |
| Actual ledgers | All 24 expected file hashes matched. Schema-only discovery counted 18,388 stored rows; that is not a paid-call count. |
| Selected detailed domain | 50 sources: 19 original event journals, five job banks, one initial attempt, 24 ledgers and the v5 exclusion snapshot. |
| Source authentication | All 19 journal trees matched their accepted anchors. 49/50 selected byte memberships authenticated; 30,939 files inventoried in the selected directories. |
| Verification | 2/12 checks passed: guarded syntax/imports and source authorities/membership. Ten checks were not reached. |
| Partial traversal | Six earlier journals traversed, 1,394 in-memory event representations. Those rows were not exported or acceptance-verified and must not be used as a certified register. |

The source with no complete membership anchor in the selected authority is
`work/partner-beta-v1/reference-002-forward-live-v1`. Its five observed members are
`admission.json`, `freeze.json`, `manifest.json`, `terminal.json` and `writer.lock`.
That gap does not prove the source is invalid or that no request occurred; it means
this source's provenance was not established by the selected evidence.

## Exact blocker: the new reader conflated two hash contracts

The failure occurred at S94 window 3, event `0001`, in
`work/s94-runs/245b0cda-5396-4cb1-8261-c32848f74592`.

| Representation | Bytes | SHA-256 |
|---|---:|---|
| Saved `payload.json` file | 1,553 | `b52ba59c90f004a1cfcc576e070b14e4885e13ff2d10c99cef14cdd3ef067a82` |
| Canonical compact JSON | 1,463 | `546e8381afaafb6e61e1aef54e4356530f335c8f531574268fcb70b87b50e85a` |

The reservation contains the **canonical** hash. The original S94 reservation
constructor delegates to the saved S90 constructor, which hashes the payload
object. The new inspection code wrongly required every reservation hash to match
the saved file bytes. This is an inspection-code defect, **not evidence that the
original request was altered**. The original tree authentication had passed.
The fixed-record diagnosis did not rerun extraction or modify any source.

The next correction should explicitly select each source version's documented
serialization contract, retain both hashes with their type, and test file-hash,
canonical-hash and mismatch examples. It must not accept “whichever hash matches”
as a substitute for verifying the source contract. The failed code and receipt
remain frozen; no corrected successor was started here.

## What remains unverified

The failure happened before processing the remaining 13 journals, six later
job/attempt sources, 24 ledger request tables and the v5 exclusion content. Their
source bytes were checked; their request semantics were not reconciled.

The required S69/S86 pair checks, unknown-470 check, v5 exclusion-union checks,
role-scoped semantic checks, duplicate/status checks and export-safety checks were
not reached. Earlier manual observations are not promoted to passed tests.
Original uncertain request 470 remains blocked under existing history; the
existing 913-ID/260-payload v5 snapshot remains unchanged and incomplete. No old
`evidence_refs_s65` judgment becomes a current catalog-ID judgment.

Other earlier diagnostics, synthetic/rehearsal copies, source-claim directories,
standalone workspace files and later banks remain explicitly outside completed
semantic reconciliation. The discovery artifact lists the exact shallow paths;
the selection artifact lists the precise 50-source boundary. Neither is a global
source-completeness certificate. Known source hashes alone do not establish account
identity, event-chain correctness, no-send status or novel-request eligibility.

Smallest remaining steps: correct the source-specific hash contract in a separately
bounded inspection; finish the named request/status/duplicate checks; establish the
five-file source's authority; then reconcile the exact uninspected workspace scope
or explicitly restrict any future eligibility domain. Missing context/account or
ambiguous delivery must stay unresolved. Actual runtime activation remains denied.
This is local engineering work, not a blocker requiring the partner API.

## Preservation and budget

The separate closeout performs only preservation and current-budget reads. It
preserves accepted scoring/shared-operator sources and all 36 accepted artifacts,
the stopped profiling receipt, prior failed/stopped history, 24 actual ledgers,
the 1,659-file candidate tree and recovered 13-file identity. The receipt records
the fresh snapshot: $39.923258 estimated/reserved, $10.076742 remaining of the same
$50. Original $5 retained; $1.636413 child amount remains inside the $2 outer hold
once. New spending, reservations and releases are zero; estimates are not invoices.

Artifacts under `data/audit/real_history_reconciliation_v1_*`:
`discovery.json`, `selection.json`, `verification_intent.json`, `failed.json`,
`failed_partial.json` (source-level progress only), and `closeout.json`.
No complete `requests.json` or `exclusions.json` was emitted. No automatic successor.
