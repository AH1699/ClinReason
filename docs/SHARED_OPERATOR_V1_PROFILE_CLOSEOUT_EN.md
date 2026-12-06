# Offline profiling closeout — stopped, no optimization claimed

The accepted scoring/report implementation is unchanged. This increment preserved
all 36 accepted artifacts and their receipt, then stopped at the first unexpected
failure of its read-only profiling harness. It made no model calls or financial
changes and did not rerun a benchmark lifecycle.

## What actually ran

Five startup checks passed: syntax, guarded module imports, interfaces, empty
installation/runtime catalogues and accepted-file preservation. The first target,
`_load(reference('owned-shared-join-a'))`, raised
`AssertionError: Read-only operation attempted write` before any SQL connection.
The second target and after phase were not run. Neither target produced a complete
profile, output hash or timing; no before/after speedup is available. All 25
forbidden callback counters were zero. The whole failed phase, including startup,
lasted about 0.60 seconds; that is **not** a report performance measurement.

The guard prevented a write; it did not detect a provider failure. Static inspection
finds a likely local cause: `producer_domain()` calls `tempfile.gettempdir()`, and
Python 3.9's first-use directory discovery attempts to create/write/delete a probe
file. The harness did not retain the attempted path or traceback, so this is a
source-supported explanation, not a confirmed captured call stack. No file-access
guard was relaxed, no fix was applied and the consumed profiling phase was not
repeated. A later narrowly scoped correction should record the denied operation
and remove implicit write-on-read discovery without trusting a caller's path or
weakening original producer identity checks.

The prior accepted suite's 2,323.406 seconds and 3,897 private coordinator SQL
connections remain the observed performance concern. They do not identify the
dominant function. No cache or incremental validator was added without that evidence.

## Preservation and accounting

Historical copies and their explicit original-path/hash mapping are under
`data/audit/shared_operator_v1_accepted_sources/`. These copies are evidence, not
new registered producer origins. Original archive identities were not moved,
rewritten or relabelled. The original failed import, its 12 historical copies,
accepted OwnedCoordinator, 2,416 protected files, 24 actual ledgers, 1,659-file
candidate tree and recovered 13-file identity are checked in the closeout receipt.

The new closeout receipt records a fresh read-only budget snapshot. The retained
estimate/reservations are $39.923258, leaving $10.076742 of the same $50 allowance.
The original $5 remains; the $1.636413 child estimate remains inside its $2 outer
reservation, counted once. New cost, reservation and release are all zero. These
are conservative accounting estimates, not invoices or new spending permission.

## Finite history work that can proceed offline

This is a plan, not an exclusion manifest or a claim that all history is reconciled.
The stopped M3 importer was not imported, executed, edited or repaired.

| Evidence group | Supported scope and remaining gap |
|---|---|
| S97/S97A accepted records | Bounded S94/S83/S63 history. S97A reports 1,035 request reconstructions and 515 accepted candidate text matches; it did not rescore judges. Its proposed grid still contains 394 unaudited positions, 16 incompatible-only positions and 270 without usable first scores in those named histories. These historical counts are not current beta coverage or required calls. |
| M3 proposal and failed receipt | Proposed S69 events 0038/0054 for MEDSAFE-013 English, plus 19 anchored journals / 2,619 events. Acceptance ran 0/28 tests and stopped on `Unapproved journal root`. Neither a completed readout nor an exclusion manifest exists. The proposed totals are not certified reconciliation results. S86 alternative attempts must remain separate. |
| Actual 24-ledger map and closed accounting | Exact bytes are preserved and liabilities remain retained. A file hash/inventory does not by itself classify every request's semantic identity or prove complete history. |
| Earlier diagnostics and later protocol banks | Not exhaustively semantically reconciled. Their existing opaque exclusions remain; absence from the bounded checked group is not evidence of novelty. |

A later finite reconciliation assignment can deliver four reviewable artifacts,
without any send, credential, installation or financial operation:

1. **Source register:** enumerate the exact ledger/journal roots from accepted
   receipts and the 24-ledger map. For each, record its byte-hash anchor, original
   scope, known closure and whether membership is complete. Separate the S97A
   anchored set, the M3 *proposed* expansion and all remaining/ambiguous roots.
   Do not broaden the existing `work/s*` reader to silently accept a different
   `work/partner-beta-*` archive; use each source's reviewed provenance contract.
2. **Attempt register:** retain original request and event IDs, provider/model,
   settings, language, case/stage, candidate-versus-judge role and raw saved-file
   hash. Also derive a separate canonical payload hash, supported logical aliases
   and a versioned semantic identity including relevant context/settings. Never
   substitute one hash for another or treat a new UUID as a new measurement.
3. **Exclusion/ambiguity matrix:** preserve accepted/completed, rejected, consumed
   and unknown attempts as blocked. Keep original uncertain request 470 blocked.
   Distinguish never-dispatched skips from uncertain sends; do not infer no-send
   from a missing response. Flag incomplete account, context, transport or source
   bindings rather than filling them in. Never choose the better S69/S86 answer.
4. **Coverage reconciliation:** account for every member of the finite source
   register exactly once (or explicitly link duplicate representations), keep an
   unresolved list and verify exclusion union with the existing sealed history.
   Only after evidence covers the chosen domain may a later reviewed change
   claim complete exclusions for that domain. No current completion flag changes.

## Activation is separate from scoring/report work

Existing overall/category/missing-score mechanics remain available offline. Missing
is not zero, intervals are not midpoints, original denominators and exposure rules
are unchanged, and synthetic fixture scores are not measured model performance.

Actual execution still requires a complete scoped history register, an
application-owned project/store installation, authenticated account and secure
supplier identity, exact endpoint/model/API/settings/transport compatibility,
fresh official pricing/usage/uncertainty treatment, account readiness and fresh
liabilities under the same cap. The Google native candidate API compatibility
question must be resolved rather than inferred from historical judge calls. Partner
API details remain unknown and are **not** prerequisites for the offline work.
Current catalogues stay empty; no live or fully partner-ready beta claim is made.

Records: `data/audit/shared_operator_v1_profile_plan.json`,
`shared_operator_v1_profile_before.json`,
`shared_operator_v1_profile_closeout.json`. No automatic successor was started.
