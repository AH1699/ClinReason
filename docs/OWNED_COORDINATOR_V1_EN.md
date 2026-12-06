# Shared-mode coordinator — offline implementation milestone

Status before acceptance: implementation draft. The actual application catalogue is empty. Nothing here installs a real store, reads credentials, sends a provider request or grants spending authority.

## What is different

The new `owned_coordinator_v1` resolves only a code-owned installation record. That record binds one project root, owner and file identities, one coordinator and lock, exact accounts/routes/models, opaque supplier handles, frozen plans, source hashes and exclusion evidence. Caller JSON or a new run identifier cannot install it.

The shared validator really uses the existing production-facing contract branch (`simulation=False`). Private tests invoke this same resolver, validator, reconciliation and claim implementation with synthetic account records and temporary storage. They do not use FixtureStore admission. Synthetic prices and handles are test inputs, not evidence of real compatibility or authority.

One explicitly owned path is recognized: `work/partner-beta-project-ledger-v3/aggregate.sqlite`, with `aggregate.lock`. The 24 old ledgers remain byte-identical. The new reconciliation checks the old terminal and closure accounting, then adds each owned outer envelope plus any child excess once. An empty new coordinator does not reset the budget. WAL/SHM, crash-left rollback journals, foreign ledger files, changed legacy bytes and unrecognized claims fail closed. Only the coordinator's own in-flight DELETE journal is recognized.

The proven exclusive file lock, SQLite immediate transaction, event chain and acknowledgement mechanism are reused. Exact source/account/plan, time, cap, order, dependency and history checks occur before claim insertion in that transaction. Lost acknowledgement retains the claim and envelope; read-back never recreates a send permit. Unknown delivery blocks further work. No release, resume, automatic retry or fallback is supplied.

Canonical logical, payload and role-specific semantic exclusions are independent. Changing serialization, a window ID or a candidate-model alias cannot erase consumed work. Changing the judge does not make the same candidate stage novel. Real history is still incomplete, so real admission remains blocked.

## Reporting boundary

The new store binds closed-unit origin to the exact plan, accounts, coordinator event head and adopted coverage binding. It does not create a scorer or renderer. The existing archive reader currently validates its frozen fixture archive format; this milestone does not relabel that as a verified real scoring archive. An uncertain storage closure cannot produce a numeric report.

The unchanged panel has 34 families, 68 conversations and 272 stage rows. Per-language floors remain triage 7/7, medication safety 12/13 and reasoning 13/14, using `en` and `zh-Hans`. Intervals remain intervals, missing scores are not zero, and original comparison denominators and score weights remain unchanged.

## Acceptance and remaining work

Exactly 30 declared storage/validation checks, one fail-fast invocation. No runner or HTTP lifecycle. All mutations are in private temporary roots; the audit intent, start marker, log and terminal receipt are additive project artifacts. A failure is preserved without an automatic repair/rerun.

Activation still requires a separately scoped, reviewed installation: complete real exclusions; exact account/model/endpoint/data-recipient and secure-handle binding; current published price evidence; authoritative owned-store installation/reconciliation; and the joined controller/HTTP/closed-archive reporting path. Partner API details are still unknown. This is not a live-compatibility or full-beta-readiness claim.

The existing additional budget remains the same $50. Last verified estimated/reserved exposure before this milestone was $39.923258, leaving $10.076742. The original $5 hold remains; the $1.636413 child exposure is already inside the retained $2 envelope. Estimates are not invoices. Acceptance refreshes these sources read-only and creates no actual financial entry.
