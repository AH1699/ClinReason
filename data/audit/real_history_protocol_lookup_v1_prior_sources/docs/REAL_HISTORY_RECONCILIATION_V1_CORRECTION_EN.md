# Historical hash-reader correction — stopped, not accepted

November 9, 2026 (Los Angeles). Native continuation:
`01a1c34c-adb0-7d12-847a-6293bba4a1cc`.

The existing correction was resumed after confirming that neither its guarded
preflight nor its single verification had run. The source, helper, predeclared
plan and frozen selection were unchanged. The original plan's turn ID remains
in its generated records; the additive admission record binds this continuation
to the original declaration without rewriting it. No later conflicting direct
user message was authenticated; the preceding supersession claim is not relied on.

## Actual result

- Guarded preflight: **4/4 passed**, one invocation. Syntax, import, interfaces and
  the 12 archived failed-source copies checked; all four forbidden callbacks zero.
- Finite verification: **1/12 passed**, one invocation. The second check failed;
  the remaining ten checks were not reached. The receipt's `checks_unrun` lists
  all eleven not-completed checks, including the failed second check.
- Failure: `Writer contract lacks original authority: scripts/broad_envelope_s94.py`
  at reader line 693, during `source_authorities_and_membership`.
- Elapsed verification: 20.357 seconds. Ledger SQL connections: **0**. Extracted
  request representations: **0**. Scoring calls: **0**.
- The exception retained all 25 main forbidden-callback counters and all four
  import counters, each zero. Audit violations: none.

The reader selects the S94 canonical-JSON convention explicitly, but its declared
writer-authority lookup cannot authenticate the S94 writer file. A newly computed
hash is not an original source anchor. The selected S94 manifest does not contain
that writer-file hash. No alternate authority was adopted, no check was weakened,
and the reader was not repaired or run again. This is a local provenance-verification
blocker, not a partner API, provider-credit or clinical-scoring failure. It is not
evidence that historical request data was corrupted.

## Scope retained, not certified complete

The partial register records the same 50 selected sources, with 49 byte memberships
matched and one unanchored bank. These are partial source-binding observations,
not a passed complete source-authority check. All 19 journal trees remain in the
same bounded selection. No new discovery or scope expansion occurred.

There is no successful correction request register, exclusion manifest, source
manifest or reconciliation summary. The five-row quarantine, three declared
payload hashes/two gaps, S69/S86 duplicate checks, uncertain 470 and v5 913-ID/260-hash
union were **not reached** by this invocation. Their original evidence and blocks
remain unchanged; none becomes eligible, reusable or released because of this stop.

`project_history_complete=false` and `runtime_adopted=false` remain mandatory.
The failure cannot authorize a new request, live recovery or reuse of old grades.

## Preservation and next step

The failure receipt, partial register and callback log are preserved. The separate
closeout checks only preservation and current budget; it does not import the
failed reader, extract requests, replay verification or retry any stopped product.
Original failed history, 12 source copies, shared-operator artifacts, actual 24
ledgers and the completed 23-test contrast package remain protected.

No paid calls, financial actions or historical score changes. Recorded exposure
is $39.923258 with $10.076742 remaining from the same $50. The original $5 and other
holds remain; the child reserve is included once in its outer reserve. These are
estimates, not invoices. The closeout receipt records the fresh read-only check.

Both allowed invocations are now consumed. The remaining prerequisite is a
separately scoped original-writer authority binding, if an independent historical
anchor exists. No permissive fallback, repair loop, second verification, new
discovery or automatic successor was performed. CC has the exact blocker.
The already completed offline score/category/missing-score report remains usable.

Records:

- `data/audit/real_history_reconciliation_v1_correction_admission.json`
- `data/audit/real_history_reconciliation_v1_correction_preflight.json`
- `data/audit/real_history_reconciliation_v1_correction_failed.json`
- `data/audit/real_history_reconciliation_v1_correction_failed_partial.json`
- `data/audit/real_history_reconciliation_v1_correction_verification_log.json`
- `data/audit/real_history_reconciliation_v1_correction_closeout.json`
