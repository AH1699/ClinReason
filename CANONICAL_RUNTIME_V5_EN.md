# Beta update: shared-project admission ordering corrected

November 9, 2026. Native turn `01a1c036-5227-7a72-a649-da59aed9e9ea`.

All **32 checks passed in one acceptance run**, in 591.868 seconds: zero failed,
errored, skipped or unrun checks. Two full-plan synthetic lifecycles produced
exactly 10 inert sends. There were no provider calls, real budget changes or
historical score changes. The previous v4 failure remains sealed and unchanged.

## What changed

The new concrete project store now decides request eligibility and inserts the
claim in the **same exclusive project write transaction**. It does not accept a
bridge readiness flag. From the bound original plan and current authoritative
project state, it checks unit/intent request limits, order and dependencies,
deadlines, accepted answers, exact payload and settings, history exclusions,
account/transport profile, source/policy bindings, quoted prices and envelopes.

The payload is reconstructed using the ordinary context builder and authoritative
accepted outcomes. Caller inputs are copied before use. The original controller
keeps its own defenses. The project transaction completes before the operational
mirror write starts; a later mirror failure leaves the committed project claim
reserved and stops, rather than freeing an identity or recreating send permission.

The concrete `ProjectStore` and `ProjectResolver` are used directly in the isolated
tests. This is not a second toy accounting algorithm. One coordinator retains all
units, envelopes and consumed request identities; resolving another store object
does not reset its project budget. The only installed authority is temporary and
synthetic. Actual production installation, provider transport and credentials
remain absent/default-denied.

Implementation:

- [Concrete store and transactional eligibility](benchmark/partner_beta/project_store_v5.py)
- [Controller bridge](benchmark/partner_beta/project_bridge_v5.py)
- [Canonical lifecycle and saved reader](benchmark/partner_beta/canonical_runtime_v5.py)
- [Read-only CLI](scripts/canonical_runtime_v5.py)

## The specific v4 defect is covered

The normal lifecycle admits four requests. When the controller considers a fifth,
the project transaction refuses it at the original limit. Saved project state is
identical before and after that refusal: **four claims before, four after**. The
unit then closes normally. The v4 orphan-claim failure did not recur.

A separate zero-send race used two actual writer threads competing for the final
slot. Exactly one claim committed and one writer received a busy denial. The
following slot was refused without mutation. No waiting writer retried.

Rollback, committed-but-unacknowledged admission, unacknowledged request claim and
post-claim mirror failure were tested separately. Explicit read-back distinguishes
an absent rolled-back operation from a committed consumed operation. It never
recreates a send permit. Transaction fixtures were sealed conservatively with
their committed claims retained; sealing is not a successful benchmark result.
These are controlled fault injections, not hardware-crash or live-provider tests.

## What actually ran

Both canonical lifecycles retained all 34 families, 68 conversations and 272 stage
rows. The send limit bounds traversal; it does not shrink the denominator.

| New run | Simulated sends | Accepted / unknown stages | Complete conversations |
|---|---:|---:|---:|
| `project-v5-neutral` | 4 | 4 / 0 | 1/68 |
| `project-v5-unknown` | 6 | 5 / 1 | 1/68 |

The normal conversation's mechanical score is 50; the other retains its 45–55
interval without a midpoint. Both runs have 67 missing conversation scores and
withhold category/overall headlines. Their compatible common subset is 1/68, so
the comparison also withholds a numeric difference. These are workflow fixtures,
not measured model performance or clinical validation.

Six additional declared transaction identities sent nothing: rollback, outer
acknowledgement loss, request acknowledgement loss, mirror failure, final-slot
race and over-cap refusal. Two leave no admitted unit (rollback and over-cap
refusal); the final isolated coordinator has six retained units and 13 request
claims: nine accepted, one unknown and three reserved/unsent.

Original per-language coverage floors remain triage 7/7, medication safety 12/13,
and clinical reasoning 13/14. Stage/critical-error rules, equal category/language
weighting and interval arithmetic are unchanged. Missing is not zero. Four
existing S36 scoring regressions passed. The earlier
[observable-component example](docs/OBSERVABLE_COMPONENTS_BETA_V1_EN.md) remains
separate from grades; no new component weights or scoring policy were adopted.

## Actual money versus isolated test accounting

Actual project exposure is unchanged at **$39.923258 estimated/reserved**, leaving
**$10.076742 of the same $50**. All existing holds, including the original $5,
remain counted once. New real spending, reservations and releases are all **$0**.
An estimate is not an invoice.

Only the isolated test coordinator retained $10 of fictional outer envelopes.
Its $1.386598 child allocation sits inside those envelopes, not on top. Its final
synthetic total is $49.923258, leaving $0.076742; a proposed $0.10 envelope was
refused. These are test amounts, not new real financial events or real headroom.

Saved reports keep the project snapshot from their own closure: $41.923258 for
the first synthetic unit and $43.923258 for the second. Later test admissions do
not overwrite those snapshots. A fresh process reopened the saved report with
25 execution/current-budget entry points forbidden and no authority enrollment.

## Evidence and use

- [32-check log](data/audit/canonical_runtime_v5_tests.txt)
- [Structured readout](data/audit/canonical_runtime_v5_readout.json)
- [Verification receipt](data/audit/canonical_runtime_v5_verified.json)
- [Preserved v4 failure closeout](data/audit/canonical_runtime_v4_failure_closeout.json)

Receipt SHA256:
`bcca2c87d068c545efaf26ff73f3c42b9e7019d5ff53a6ee3a754d5fa8e15514`.
It binds 57 new artifacts and verifies 2,328 inherited protected files, all 24 real
ledgers, the 1,659-file candidate tree and recovered 13-file package unchanged.
The v4 reserved-unsent identity was not released, deleted, replayed or reused.
No stopped witness/outcome product or harness was imported or run.

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v5 report --name project-v5-neutral --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v5 report --name project-v5-unknown --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v5 compare --left project-v5-neutral --right project-v5-unknown
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v5 current-budget
```

These are read-only commands. Do not rerun the one-shot verifier or reuse its
consumed identities. [English saved report](data/fixtures/canonical_runtime_v5/results/project-v5-neutral/ANALYSIS_EN.md)
and [Chinese saved report](data/fixtures/canonical_runtime_v5/results/project-v5-unknown/ANALYSIS_ZH.md)
remain independently reopenable.

## Remaining boundary

No blocker remains for this bounded offline correction. Real installation and
secure account/credential transport are still disabled and require their own
reviewed integration; synthetic success grants no production authority or
live-provider compatibility. Trust remains the local application and host, not
hostile-host attestation. CC has the result, cost, remaining budget and this
handoff. No additional lifecycle, paid call or automatic successor was started.
