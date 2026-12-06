# Atomic admission integration

November 6, 2026, New York time. The prospective admission seam is implemented and tested with temporary fixture storage. Production activation remains disabled. No provider calls, credential lookups, real reservations or scoring changes were made.

The existing complete-input beta remains the reference for overall and category scores and same-version comparisons. This milestone improves how a future partner run enters the budget ledger; it does not change those scores or adopt finer scoring.

## One shared transaction path

The public [admission facade and writer](../benchmark/partner_beta/atomic_admission_v1.py) use this sequence:

1. Resolve an authorized storage capability. Today, only a registered temporary fixture store can resolve; the default production resolver denies before I/O.
2. Take an exclusive, nonblocking project file lock, then start SQLite `BEGIN IMMEDIATE` with full synchronous commits. A busy lock fails without automatic retry.
3. Audit existing claims and events, then invoke the existing current-liability preflight inside the transaction. Verify the prior implementation evidence and historical exclusions too.
4. Bind the current liability snapshot, inspection hash and validity times. Refuse duplicate unit/request/logical/payload identities. Add the new claim to the saved base and all prior fixture claims exactly once, within the same $50 cap.
5. Stage the claim and event, revalidate evidence and expiry immediately before commit, audit the transaction, then commit. A failed check rolls back the entire change.

The tests exercise `admit_unit → FixtureRuntime.resolve → AdmissionWriter.admit → liability.verify_binding + SQLite transaction`. This is the intended shared integration core, not a separate budgeting calculation. Frozen controllers, the old fixture baseline and production registries are untouched.

Before any callback probe, a second transaction durably changes the claim to `claimed`. Evidence is checked again before the inert credential callback and before the inert dispatch callback. These fixture callbacks only append in-memory events; they are not account or network adapters. The callback path retains the project lock throughout. A durable claim prevents a second attempt even if the process stops before a callback actually runs: this is **at-most-once execution, not guaranteed delivery**.

## Recovery and uncertainty

| Observed interruption | Recovery behavior |
|---|---|
| Failure before admission commit | SQLite rolls back the staged claim, event and baseline binding together. Read-back confirms absence; nothing retries automatically. |
| Commit succeeds but acknowledgement is lost | Read back the existing unit. Its identity and full reservation remain consumed; do not submit it again. |
| Process stops after the durable callback claim | State remains `claimed`; retain the full envelope, refuse callback replay and block new admissions. |
| Fixture credential or dispatch callback fails | Mark uncertainty when possible. If that recording fails, the already committed `claimed` state still prevents replay. |
| Evidence changes before a callback | Do not call the next callback. Preserve the claim and reservation; require reconciliation. |

Recovery never resets a database, changes unit identity, releases a hold or automatically resumes a request. SQLite may repair its hot journal in the temporary store; missing/replaced storage is not recreated. A recovery read-out labels its baseline as a saved snapshot, not a freshly reverified spending allowance. This version does not implement settlement or release of a real reservation.

## Trust and concurrency boundaries

The project file lock and write transaction serialize cooperating writers using the **same store and same lock inode**. The fixture capability binds those inodes; file replacement is refused. Unique SQL constraints, event replay and state checks protect against ordinary duplicate attempts and partial failures. The historical exclusions include completed requests, frozen pilot identities and unresolved original request 470. The current liability chain retains both closed diagnostic deltas and all historical holds.

File snapshots cannot atomically constrain an arbitrary external writer. The tests demonstrate detection of injected changes at the defined checkpoints, not control of changes occurring after the final check. Before any real activation, every writer sharing this budget must use the same coordinator/lock and enrolled ledger. Other legacy paid writers must not run independently. A reviewed production storage/evidence binding must identify its own overlay so it is counted once without weakening detection of unknown ledgers. The current preflight deliberately rejects any new real project ledger; no production enrollment was added here.

The fixture process and operator are trusted. The event hash chain detects inconsistent or partial edits; it is not a signed, adversary-proof audit log against someone who can rewrite both the database and code. The implementation uses SQLite full synchronous commits, but physical power-loss durability and platform/filesystem behavior beyond the tested local POSIX environment remain unverified.

## Verification and readiness

The focused suite passes **203 test methods: 29 new integration tests and 174 retained tests**. New checks cover shared-core execution, transaction ordering, thread/process contention, SQLite lock contention, stale/missing/tampered evidence, expiry and state changes before commit, duplicate identities, historical exclusions, cap boundaries, callback ordering, commit acknowledgement loss and actual child-process exit before/after commit and after the durable callback claim. The new tests forbid network and credential access and permit SQLite connections only under isolated temporary storage.

The [rehearsal](../data/audit/atomic_admission_v1_rehearsal.json) creates two fictional claims totaling $0.35, completes one callback probe, injects uncertainty in the other, and verifies that neither a duplicate admission nor uncertain callback replay succeeds. **That $0.35 is simulated, not added to the real budget.** Temporary stores are removed after inspection. Real evidence is verified before and after the rehearsal.

| Area | Status |
|---|---|
| Shared preflight-to-transaction integration | Implemented and verified with fixture stores |
| Production resolver, intents and credential providers | Disabled; registries remain empty |
| Actual partner endpoint/model/account compatibility | Unverified; access has not been received |
| Real provider dispatch and settlement | Not enabled or tested in this milestone |
| Existing beta scores, finer pilot results and frozen audit | Preserved |

The original 50-dollar budget remains **$28.823258 estimated/reserved, with $21.176742 available**. All $23 historical holds, including the original $5, remain intact. This milestone adds **$0** in real spending or reservations. These are conservative accounting estimates and reserves, not invoices; billing exports are not a prerequisite.

## Reproduce and hand off

From the project root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.atomic_admission_v1 verify
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.atomic_admission_v1 rehearse
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_atomic_admission_v1
```

`verify` is read-only. `rehearse` writes only to newly created temporary fixture storage; it has no live mode. Its fixed clock is a simulation input, not current price evidence or consent. The [full focused test log](../data/audit/atomic_admission_v1_test_log.txt) records the larger regression command. The [preservation receipt](../data/audit/atomic_admission_v1_verified.json) binds the new files and prior evidence. The full repository suite was not run.

The integration milestone stops here for CC's evaluation. Real partner activation still needs endpoint/model/access details, reviewed production storage/evidence enrollment and adoption of the shared lock by every budget writer. The deadline remains November 12 at 8:24 p.m. EST / November 13 at 01:24 UTC. No paid test, pilot, successor or further implementation cycle is started automatically.
