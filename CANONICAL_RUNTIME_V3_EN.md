# Beta progress: isolated admission, account and storage integration

November 9, 2026. Native turn `01a1bff6-6973-7b91-9c30-e1e4a635cb9e`.

**All 26 checks passed in one acceptance run**, in 497.480 seconds. Four declared
synthetic lifecycles produced 10 simulated send entries, zero provider calls and
zero real financial events. No historical scores or scoring rules changed.

## The delivered integration

The existing atomic admission writer and request registry now have an additive
isolated adapter. It writes an account/transport contract in the **same SQL
transaction** as the outer reservation, and a matching contract in the same
transaction as each request claim. Before the simulated send, the runtime verifies
that its durable dispatch intent and request contract agree with that authority.

These contracts bind the exact synthetic account, transport, original full plan,
model/settings, judge/scorer/source/policy identities, producer registration and
original admission budget snapshot. Saved-report reopening checks the contracts
again against the immutable journals and observed wire evidence.

This remains the canonical execution → ordinary codecs/scorer → saved closure →
bilingual report → compatible comparison path. There is no new renderer, scorer,
credential store or production storage factory. The scoped adapters use only the
existing exact registered temporary `FixtureStore`. Their private runtime
registrations and in-memory substitutions are removed on exit.

Implementation: `benchmark/partner_beta/canonical_storage_v3.py`,
`benchmark/partner_beta/canonical_runtime_v3.py` and `scripts/canonical_runtime_v3.py`.
Accepted v1/v2 sources and artifacts remain frozen. Stopped witness/outcome
implementations were not imported, repaired or executed.

## What actually ran

Every lifecycle retained the original 34 families, 68 conversations and 272 stage
rows. The small send ceiling limited traversal, not the original denominator.

| New isolated run | Simulated sends | Verified outcome |
|---|---:|---|
| `storage-v3-neutral` | 4 | Closed; four accepted stages, 1/68 complete conversations |
| `storage-v3-unknown` | 6 | Closed; five accepted stages and one unknown, 1/68 complete; envelope remains uncertain/retained |
| `storage-v3-outer-ack` | 0 | Fault after outer claim commit, before acknowledgement; durable claim preserved, interrupted and no closed report |
| `storage-v3-request-ack` | 0 | Fault after request claim commit, before acknowledgement; closed with one reserved unsent claim and 0/68 complete |

The acknowledgement-loss faults deliberately occurred after a successful private
commit. They test the conservative response when the caller does not receive its
acknowledgement, not hardware crash durability or a real billing incident.
The request-ack run's outer `fixture_completed` state means the controller closed;
it does **not** mean the request completed. Its request stays `reserved`, no send
was observed, all 68 conversation scores are missing, and its envelope is retained.
None of these consumed identities can resume or resend.

The neutral lifecycle also exercised a conflicting outer lock, conflicting child
SQLite `BEGIN IMMEDIATE`, duplicate outer claim and duplicate first request claim.
All four attempts were refused on the shared integration path without extra sends.

The mechanical first-conversation scores remain 50 and an interval of 45–55.
Neither closed partial run meets category or overall coverage. Their common-case
comparison is 1/68 and withholds differences. These are not measured model scores.
The earlier [full-panel workflow](CANONICAL_RUNTIME_V1_EN.md) remains preserved.

## Accounting: actual budget versus a fictional envelope

The freshly read actual budget is still **$39.923258 estimated/reserved**, leaving
**$10.076742** of the same $50. The original $5 and all other held liabilities
remain counted once. Estimates are not invoices.

Each isolated scenario separately tested an $8 **fictional** envelope against that
snapshot. Its hypothetical total was $47.923258. Child allocations stayed inside
that envelope instead of being added a second time. These scenarios are separate
test contexts: do not add their envelopes together or treat their hypothetical
$2.076742 remainder as the real available balance. Actual new cost, reservation
and release were all **$0**.

Fresh evidence is checked inside the transaction before a new outer claim commits.
Historical reports continue to validate their original snapshot without fetching
today's budget. Unreviewed changes to actual ledger inventory stop new admission;
there is no automatic baseline refresh or implied financial grant.

## Verification and preservation

The finite suite included fresh-process reopening with 24 execution/current-budget
callbacks denied; account/transport substitution, false provenance and tampered
join rejection; duplicate/concurrent writer protection; cap and envelope arithmetic;
missing-score handling; and four existing S36 regressions.

Original per-language floors remain triage 7/7, medication safety 12/13, clinical
reasoning 13/14. Language/category weighting, stage weights, critical-error rules
and interval arithmetic are unchanged. Missing/unknown is not zero. Pure cap and
full-plan coverage fixtures are labelled as mechanics, not executed outcomes.

- [Test log](data/audit/canonical_runtime_v3_tests.txt)
- [Structured results](data/audit/canonical_runtime_v3_readout.json)
- [Verification receipt](data/audit/canonical_runtime_v3_verified.json)

Receipt SHA256:
`82ab0a515b1922d4bc5941469a2d116f201eea7cf6e32e8a975bf4eb82201c08`.
It binds 77 new artifacts and verifies 2,217 inherited protected files, the original
24 real ledgers, 1,659-file candidate tree and recovered 13-file package unchanged.
There were no failed/skipped acceptance checks, repairs or reruns.

## Read locally

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v3 report --name storage-v3-neutral --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v3 report --name storage-v3-request-ack --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v3 compare --left storage-v3-neutral --right storage-v3-unknown
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v3 current-budget
```

These commands only read saved data/current non-secret budget metadata. The CLI
has no live runner or credential option. Do not rerun the one-shot verifier or
reuse its consumed IDs.

[Neutral report](data/fixtures/canonical_runtime_v3/results/storage-v3-neutral/ANALYSIS_EN.md)
· [Unknown-delivery report](data/fixtures/canonical_runtime_v3/results/storage-v3-unknown/ANALYSIS_EN.md)
· [Unacknowledged request-claim report](data/fixtures/canonical_runtime_v3/results/storage-v3-request-ack/ANALYSIS_EN.md).

## Remaining live handoff

No blocker remains for this bounded offline delivery. Production activation is
still disabled. The next live boundary requires a reviewed production storage
authority and common project coordination/locking, current-liability
reconciliation, and securely bound provider/account/credential transport. The
isolated adapter does not authorize or implement those grants.

Trust remains the local application/host. This is not remote attestation,
hostile-host protection, arbitrary partner provenance, clinical validation or
production readiness. CC has the result and this remaining handoff. No paid or
implementation successor was started.
