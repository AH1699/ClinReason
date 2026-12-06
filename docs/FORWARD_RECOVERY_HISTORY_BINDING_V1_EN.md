# Five-call history binding — corrected offline

The maintained history reader now distinguishes two events that must not be
confused: the original five-call unit never started; those same five jobs later
completed in a separate recovery unit. **None is available to resend.**

## What changed

`scripts/real_history_reconciliation_v1.py` now authenticates both saved banks
against their existing sealed closeouts. The original bank's five files match
its closeout exactly; the later recovery bank's 41 files match its own closeout.
The reader no longer relies on a downstream source list that omitted the original
five files. The old incomplete register and its verification remain unchanged.

The existing `Inspector.bind_sources` and `extract` path now joins each original
job to its later recovery attempt using the original writers' identity rules,
manifest links, request/outcome identities and captured-payload hashes. All five
later outcomes are accepted saved results—not new calls or measurements.

The last two payloads were still pending in the original unit. Their original
hash fields remain null. Their later captured payloads stay in the recovery
scope; they are not backfilled into history. All five original logical IDs,
five recovery attempt IDs and the already-completed initial request remain
excluded. UNKNOWN470 and the previous opaque exclusions also remain unchanged.

## Verification and preservation

Four focused checks passed against the actual maintained binding/join. Negative
checks reject changed closeouts, changed/missing files, missing recovery rows,
wrong IDs, conflicting payloads/outcomes and altered pending markers. A missing
recovery bank leaves a recorded gap; it never makes the original jobs eligible.

All 13 prohibited callbacks were zero, including network, credentials, SQLite,
budget refresh and old one-shot audit entry points. A pre-test indentation error
was recorded and corrected before any test invocation. No consumed acceptance
was replayed. All 136 protected paths, including old receipts, the two banks and
existing ledger files, remain byte-identical.

Saved scores and missingness are unchanged: 18 planned conversations, 108 criterion
positions, three unavailable Gemini criteria, and withheld Gemini overall/triage
scores. This change is provenance repair, not scoring calibration improvement.

## Remaining boundary and next useful action

This resolves the named source-membership and recovery-link error only. It does
not certify complete project history or install a real account/supplier/grant.
The runtime's complete-history gate remains unchanged; no paid probe is admitted.

Existing coverage evidence already mapped S54/S57's reservation format; that work
should not be repeated. A concrete remaining reader gap is S45/S46: the saved
requests use `{row, context_sha256}`, results use `result.json`, and transport
records are under `capture/`, unlike the later bank format. A limited metadata
check found seven S45 and 61 S46 job directories; those counts are **not paid-call
counts**. The next supported action is mapping that exact original producer and
capture format, preserving cached, skipped, rejected and uncertain states—not
another whole-workspace audit. No additional user permission is needed for this
offline reader work; no new key or billing export is requested.

New calls, cost, reservations and releases: **zero**. The last saved exposure is
$39.923258 and remaining allowance $10.076742 under the same $50; these figures
were not refreshed and are not an invoice. All holds remain, including $5.

[Scoped readout](../data/audit/forward_bank_binding_v1_readout.json) ·
[Four-check verification](../data/audit/forward_bank_binding_v1_verification.json) ·
[中文说明](FORWARD_RECOVERY_HISTORY_BINDING_V1_ZH.md)
