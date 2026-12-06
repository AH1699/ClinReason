# Request-check optimization — offline evaluation

2026-11-07 · `finer-boundary-v1-offline` · native turn
`01a1b720-8f5f-7263-bd0c-2348f87dad2e`

This is one additive, offline-only engineering change. It reduces repeated
historical evidence work inside each safety check. All seven fresh checks on a
normal completed request remain. It does not change any prompt, answer, scoring
rule, semantic anchor, timeout, budget limit or closed run.

## What changed

Previously, one fresh check collected and derived the same historical liabilities
twice: once for the inspection and again while verifying that inspection. The new
implementation compares two complete snapshots and two identity/exclusion reads,
then derives the historical amount once. Every later boundary starts again from
the current files; no result is cached across boundaries.

The existing admission, claim store, HTTP exchange, response validator and cost
accounting are reused. Active own-ledger claims also receive a fresh audit at each
boundary. The newly issued inspection is installed before the inherited time
guard runs, so that guard checks the current inspection rather than an old TTL.
Time spent collecting evidence still consumes the available timeout room.

## Measurement scope and results

The comparison times the first complete existing `HTTPAttempt.exchange`, using
the same public payload and evidence. Credentials and HTTPS are inert; setup,
admission, closure and the deliberate second-slot credential failure are outside
the timed interval. The mock clock does not advance with real wall time.

| Work within that request | Existing | Additive version |
|---|---:|---:|
| Fresh safety boundaries | 7 | 7 |
| Full historical snapshots | 28 | 14 |
| Historical liability derivations | 14 | 7 |
| Historical reader calls | 2,597 | 1,498 |
| Historical bytes read | 519,432,732 | 298,373,964 |
| Historical inventory enumerations | 56 | 28 |

Payload hash, validated value hash, accepted state, one lower mocked HTTP send and
cost-accounting output matched exactly in every pair.

| Evidence reader | Paired trials | Before (seconds) | After (seconds) | Observed change |
|---|---:|---:|---:|---|
| Real disk and inventory | 1 | 231.406 | 114.541 | 50.50% less time |
| Saved memory evidence | 2, median | 0.55444 | 0.57794 | 4.24% more time |

Raw [disk results](../data/audit/finer_boundary_v1_disk_measurement.json) and
[memory results](../data/audit/finer_boundary_v1_memory_measurement.json) are
preserved. Memory trials ran AB then BA; the disk pair ran AB once. The disk
process overlapped the focused tests and memory measurements during its lifetime.
UTC start/end times for the timed intervals were not captured, so isolation of
those intervals cannot be established. These are observed measurements, not a
controlled causal speedup estimate. No second long pair was launched to improve
the result. Deterministic snapshot/read counts do not depend on wall-time noise.

The original disk process used its already-loaded helper, with disk reads during
setup and closure too, although those phases were not timed. A brief untested
helper/CLI refinement was made while it ran, then exactly reversed before delivery;
the runtime implementation never changed. The original helper/CLI source hashes
were not captured at launch. The delivered files restore that original recipe,
but their receipt hashes identify delivery-time files, not independently proven
process-start source hashes. No current-source timing regeneration is claimed.

Disk mode uses real non-secret file reads and the full real inventory enumeration.
Its hypothetical fixture uses the pinned 18 historical ledgers plus its own
temporary coordinator. The two real, closed coordinator ledgers are excluded
**only from that fixture**, not from actual budget accounting: all 20 real ledger
paths and their preserved hashes must remain unchanged. This is not a new live
admission or a reset of the budget.

## Checks and remaining limits

The [focused test log](../data/audit/finer_boundary_v1_tests.txt) records 20 test
methods passing in 46.327 seconds, including subcases. This is not the whole
repository test suite. Coverage includes exact binding/exclusion equivalence;
file, metadata, identity and inventory changes; no cross-boundary cache; own-claim
tampering and exact-once exposure; clock reversal, expiry and timeout room;
fresh inspection after 61 and 301 seconds; and credential, transport, partial
capture, response and usage failures. Unknown outcomes retain the full fixture
envelope and cannot be retried. Default production entry denies before I/O.

Two-pass reading is not an operating-system snapshot or a proof against a
privileged process changing and restoring data invisibly. Existing advisory locks
coordinate cooperating writers, not arbitrary external processes. Full file
hashing, source identities, inventory checks, own-ledger checks and seven fresh
boundaries remain; this is not an mtime-only shortcut. Setup/admission overhead
is unoptimized. Inert HTTP timing excludes provider latency and cannot establish
a live throughput guarantee or prove that 16 calls fit in an hour.

The additive resolver remains unconditionally disabled. The constructor's source
consistency check is not production authority. Any future activation requires a
separately reviewed, source-bound integration; it cannot reuse the closed unit.
This finite optimization ends at evaluation, with no paid successor or tuning.

## Preservation, cost and handoff

The [new preservation receipt](../data/audit/finer_boundary_v1_verified.json) binds
this delivery. The prior [closed-unit receipt](../data/audit/finer_live_v3_closed_verified.json),
all 244 protected paths and the 20-path real ledger inventory are checked before
and after measurement. Original completed and uncertain identities remain intact;
no sealed source, ledger, receipt or saved result is rewritten.

New real calls, credentials read and reservations: **zero**. Estimated/reserved
project exposure remains **$35.923258**, leaving **$14.076742** within the same
cumulative $50 cap. All $23 historical holds, including the original $5,
and the latest $7.10 envelope remain held. Known child costs are already inside
that envelope, not added again. These are conservative estimates and reservations,
not invoices; no billing export is required to evaluate this engineering work.

The genuine remaining beta gaps are semantic discrimination, incomplete repeat
evidence and a second compatible measured model. This optimization changes none
of those conclusions or the existing overall/category/comparison report outputs.
CC receives the measurements, verification receipt and unchanged budget.
