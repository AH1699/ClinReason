# Protocol-freeze lookup correction — scoped verification passed

November 9, 2026 (Los Angeles). Native turn
`01a1c357-0210-7a83-b534-6641b63abfc8`.

The missing writer-authority lookup is corrected in the maintained reader.
The two previous failed attempts remain failed and preserved, including their
sources, partial records, receipts and consumed markers. The immediately prior
attempt has 18 hash-verified archive copies; the earlier 12-copy archive remains
unchanged. Completed scoring contrasts were preserved, not repeated.

## What changed

Each of the existing 19 journal manifests has an explicit, fixed protocol-freeze
path and version. S94 windows 1–5 use the original freeze; windows 6, 7, 8 and 9
use r1, r2, r3 and r5 respectively. The base S94 manifest version does not override
its distinct renewal protocol. S62's two inherited writer pins use `s61.files`.

The chain is: authenticated journal membership → exact manifest bytes → declared
protocol/version/window → canonical protocol hash → original frozen files map →
writer bytes. Conflicts and ambiguity fail closed. No caller-selected alternative,
search for a matching hash, or current-file hash alone establishes authority.
Saved-file and canonical-payload hashes remain separate typed identities.

The extraction, scoring, historical statuses and fixed 50-source selection did
not change. New attempt names/markers distinguish this correction from both
consumed failures; no failed receipt was relabelled.

## Actual verification

One guarded preflight passed all **7 grouped checks**, covering all **19 contracts
and 83 writer bindings**. All **176 deliberate negative cases** were rejected,
including altered manifest/protocol bytes, wrong paths/versions, pin/byte changes,
conflicting authority, duplicate JSON keys and inherited-pin ambiguity. Duration:
6.077 seconds. Four forbidden callbacks recorded zero calls; no audit violations.

Only then did the single unchanged-scope verification/extraction run. **12/12
checks passed**, in 47.850 seconds. It used exactly 24 immutable, read-only ledger
connections. All 25 forbidden callbacks, four import callbacks and the scoring
callback recorded zero calls. No stopped importer, profile, witness or outcome
harness was imported or retried.

| Inspected representation | Count |
|---|---:|
| Original journal events | 2,619 |
| Original bank attempts/metadata objects | 319 |
| Quarantined unanchored logical rows | 5 |
| Initial operational attempt with partial context | 1 |
| Selected ledger rows, including opaque exclusions | 5,233 |
| Total representations | 8,177 |

These are representation counts, **not unique executions, paid calls, independent
answers or new scores**. Ledger rows include mixed/uncertain or synthetic scope.
The source register preserves uninspected tables rather than certifying them.

Reservation-hash verification covered 1,864 saved-file-byte and 755 canonical-JSON
events. Four additional wrong-hash/unknown-version cases were rejected. The known
S69/S86 initial MiniMax duplicate has the same file and canonical hashes; the
accepted update records remain separate. No preferred answer or outcome was chosen.

## What remains blocked or unresolved

- 49 of 50 selected source byte memberships are authenticated. The forward-live
  bank remains externally unanchored. All five rows are conservative exclusions;
  all three declared payload hashes are retained, with two explicit hash gaps.
  Declared hashes are not misrepresented as verified payload bytes.
- Original uncertain request 470 remains blocked. Its hold is not released.
- All existing v5 913 ID blocks and 260 payload-hash blocks are retained. The
  additive register contains 6,512 IDs/aliases, 1,419 original-format opaque hashes,
  2,100 file hashes and 2,630 canonical hashes. These overlapping types are not
  interchangeable or additive request counts.
- 36 imported-answer references and 90 source-scoped reported skip identities
  remain qualified; reported skips do not prove global absence of dispatch.
- All 8,177 representations retain unresolved qualifications, including account
  identity or ledger/event-context joins. The shallow inventory's 289 workspace
  entries are not declared globally reconciled.

The outputs are a **scoped inspection and conservative exclusion record**, not a
project-wide novelty certificate or live request permission.
`project_history_complete=false`, `runtime_adopted=false`, and `real_send_eligible=false`
remain explicit. Historical outcomes cannot become current-protocol grades.

## Outputs and preservation

Saved files under `data/audit/real_history_protocol_lookup_v1_`:

- `preflight.json`: exact closure and negative-test evidence.
- `sources.json`: fixed inspected sources and authenticated protocol bindings.
- `requests.json`: original states and linked representations, without raw prompts,
  answers or authentication headers.
- `exclusions.json`: typed hashes, IDs/aliases, duplicate links and unresolved gaps.
- `summary.json`: bounded counts and required-case results.
- `verified.json` and `closeout.json`: verification and preservation records.

Verification receipt SHA256:
`5bb22751a11cb57f66f62f0bef5e582bf56b2cd99b8a2a5ab71c25f853678973`.

All actual 24 ledgers, original candidate/recovery identities, inherited protected
history, shared-operator artifacts, failed archives and completed contrast package
are preserved. No paid call, lifecycle, credential access, financial action or
historical score change occurred. The fresh read-only estimate plus reserves is
**$39.923258**, leaving **$10.076742** from the same $50. The original $5 remains;
the child $1.636413 is inside the retained outer $2 once. These are not invoices.

## Next boundary

The specific lookup blocker is resolved. The scoped reader is verified, but its
incomplete register is not installed into a runtime and cannot authorize dispatch.
Any later use must preserve the source/account limitations and explicit blocks;
this increment does not authorize broader discovery, activation, regrading or a
successor run. Offline scoring/category/missing-score reporting remains usable.
CC has the verified result and remaining gaps.
