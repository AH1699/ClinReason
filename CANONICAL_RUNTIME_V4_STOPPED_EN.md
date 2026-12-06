# Concrete shared-project store: stopped acceptance

November 9, 2026. Native turn `01a1c010-cb4f-7961-b517-2c9a2549e52d`.

The new store integration is **not accepted**. Its single finite acceptance run
stopped on the first test: one error, zero passed tests, 23 checks not reached.
Four simulated requests completed; there were zero provider calls, new real
charges or reservations. The previous accepted v3 and all historical scores remain
unchanged. This is an engineering failure, not a clinical or model result.

## What was built, and what has not been proved

`benchmark/partner_beta/project_store_v4.py` implements a concrete `ProjectStore`
and application-owned `ProjectResolver`. One SQLite coordinator retains unit
envelopes, request identities, acknowledgement operations and immutable source,
account and plan bindings. The actual installation catalog remains empty. Its
only factory installs isolated temporary projects; caller paths or approval flags
cannot activate real project storage.

`project_bridge_v4.py` connects that coordinator to the existing controller,
ordinary response codecs and scorer. The operational journals are intended as
allocation mirrors, not extra project liabilities. `canonical_runtime_v4.py`
retains the existing report format and full original plan.

These are implemented but **not verified for use**. In particular, the planned
multiple-unit shared-cap, rollback, acknowledgement-loss reconciliation,
fresh-process reader and scoring regression checks did not run. The factory did
use the concrete coordinator for the first unit; that fact does not establish
successful completion or production readiness.

## Why the test stopped

The first unit allowed four simulated requests. Its saved operational journal has
four accepted results, with the original captures preserved. The new bridge then
made a fifth project claim durable **before** calling the operational registry's
admission guard. That registry enforces the four-request ceiling and did not
admit the fifth request. The coordinator was left with four accepted claims and
one additional `reserved` claim that was never dispatched.

The controller closed its operational journal with `guard_or_transport_stop`.
The project closeout correctly refused to mark the unit closed while a request
claim remained pending. Thus no canonical v4 closed report or verification receipt
was published. This ordering defect must be fixed; the closeout safeguard must
not be weakened to conceal it.

The saved coordinator unit says `running` at interruption. The acceptance process
has exited and its temporary installation was removed. That saved state is not a
claim of current process liveness. `final-project-snapshot.json` means the final
captured snapshot of this failed attempt, not a successfully closed project.

The unsent claim is:
`2f432e2a2e16f3d5194e9353ece892ea4caf824eaaa60e33857e0a0ded825146`.
It has no send or capture. Its identity and reservation are preserved, not reused
or silently released. No second benchmark unit or zero-send transactional fixture
was entered. No repair, rerun, resume, replacement or successor was started.

## Budget and preserved results

Actual estimated/reserved exposure remains **$39.923258**, leaving **$10.076742**
of the same $50. The original $5 and all other holds remain counted once. Estimates
are not invoices. Real new cost, reservation and release are all **$0**.

The isolated test retained one **fictional $3 envelope**. Its child allocations
total $0.212512, inside—not added to—that envelope. The resulting synthetic total
is $42.923258 and the synthetic remainder $7.076742. Neither is a new real budget
entry or the current real available amount.

The preservation check passed for 2,295 inherited protected files, the original
24 real ledgers, the 1,659-file candidate tree and recovered 13-file package. All
new source, failed-run logs, captured results and journals are retained. The
failure closeout pins 32 attempt artifacts; it is not a success certificate.

- [Acceptance log](data/audit/canonical_runtime_v4_tests.txt)
- [Recorded failure](data/audit/canonical_runtime_v4_failed.json)
- [Failure closeout and artifact hashes](data/audit/canonical_runtime_v4_failure_closeout.json)
- [Previous accepted integration](CANONICAL_RUNTIME_V3_EN.md)
- [Completed observable-component example and scorecards](docs/OBSERVABLE_COMPONENTS_BETA_V1_EN.md)

Recorded-failure SHA256:
`c078effd4c3395c81cea9682cee956ddd6b2af31e9a91df9132e31b1a62cb379`.

## Actual blocker and next bounded correction

The new shared-project path needs its admission ordering corrected: enforce the
exact original controller eligibility, request ceiling, dependency/order rules
and envelope constraints before a project request claim becomes durable. A later
operational-mirror failure must still preserve a conservative, explicitly unsent
or uncertain claim without recreating send permission.

Any subsequent implementation must be additive, use new declared identities and
have its own finite preflight and acceptance. Do not modify these bound sources,
rerun this verifier, reuse the consumed unit or convert this attempt to a pass.
CC has the failure, diagnosis, actual cost and remaining budget. This is a local
integration blocker; partner API access is not required to correct it.

The existing observable-component example, accepted report readers, category
coverage rules, missing-score distinctions and interval handling remain available.
No scoring-policy change, historical regrading, new clinical validation or new
component-to-grade rule was made in this attempt.
