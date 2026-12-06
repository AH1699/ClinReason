# Beta progress: synthetic provider boundary and retained budget snapshots

November 9, 2026. Native turn `01a1bfdf-6381-76f0-a0fa-2ccad88b221c`.

The next offline integration is verified: **24 checks passed in one acceptance
run**, with 10 simulated request entries and zero provider calls. No historical
scores, rubrics, category weights or missing-score rules were changed.

The earlier [observable-component example](docs/OBSERVABLE_COMPONENTS_BETA_V1_EN.md)
and [category scorecard](docs/BETA_TOPIC_SCORECARD_V1_EN.md) remain intact. This
increment connects request/outcome evidence and budget snapshots to the same
local execution → saved evidence → scoring → report → comparison workflow.

## What changed

New inert admission reads the current actual 24-ledger inventory and freshly
reads the latest reviewed closed accounting evidence twice. It derives exposure
as `$37.923258 + max($2.000000 retained envelope, $1.636413 child exposure)`:
**$39.923258 estimated/reserved; $10.076742 remaining** of the same $50.
It does not count the child twice, release holds, create a reserve or treat this
estimate as an invoice. The original $5 remains included once.

The producer retains this original snapshot before its private synthetic claim.
Later v2 reports validate the retained snapshot and registered closure; they do
not fetch today's budget or relabel the old remaining amount as current headroom.
A separate read-only command below shows the current snapshot.

The transport boundary records the exact ordinary codec request bytes, model,
stage identity, settings/protocol and measurement-policy binding. Closed replay
joins those observations to raw captures, provider-format synthetic usage,
ordinary codec outcomes and stored scores. Headers are not persisted. Only the
fixed fake credential and concrete inert transport are supported.

This is an additive version of the accepted canonical lifecycle. It reuses the
same generic/atomic controller, immutable archive replay, scorer, bilingual
formatter and original-denominator comparison machinery. The accepted v1 sources,
626 artifacts and receipt are unchanged; its original reader semantics are not
retroactively rewritten. Stopped witness/outcome implementations were not used.

## What actually ran

Each lifecycle kept the original 34-family, 68-conversation, 272-stage plan. A
small request ceiling limited traversal; it did not shorten the denominator.

| New inert run | Request entries | Saved result |
|---|---:|---|
| `boundary-v2-neutral` | 4 | Closed; four accepted stages, 1/68 complete conversations |
| `boundary-v2-interval-unknown` | 6 | Closed; five accepted stages and one unknown; 1/68 complete |
| `boundary-v2-interrupted` | 0 | Controlled interruption after private fictional claim; no closed report |

Both closed runs record `guard_or_transport_stop`. Each has 67 missing
conversations. The first complete conversation is 50 in the neutral mechanical
fixture and an interval of 45–55 in the second. These are **not real model scores**.
Neither run has enough coverage for category or overall aggregates. Their common
comparison has 1/68 complete conversations and correctly withholds differences.
The uncertain request was not retried; all three run identities are consumed.

The other checks covered:

- Reopening in a fresh process with all 20 execution/current-budget callbacks
  denied; the saved result and both report languages stayed identical.
- Stale, tampered, concurrently changed or unreviewed budget evidence; source,
  model/settings, judge/scorer and policy mismatch; false closure and concurrency.
- Original per-language floors: triage 7/7, medication safety 12/13, reasoning
  13/14; equal language/category weighting; missing and unknown never zero.
- Four existing S36 tests for stage credit, uncertainty intervals, arithmetic
  change refusal and critical-error handling. No scorer adjustment was made.

Pure contract tests used a fictional $1 increase to show that a stale new
admission is refused while the original snapshot remains unchanged. This did
**not** refresh the real budget or create any financial authority. Full-plan
coverage/weighting fixtures were also labelled pure mechanics, not executed model
results. Before acceptance, a wrong existing test-class import was corrected;
that initial static load ran no tests or lifecycles. Acceptance itself ran once.

## Read locally

From `/Users/guanyunhe/Documents/ChatGPT/ClinReason`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v2 report --name boundary-v2-neutral --language en
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v2 report --name boundary-v2-interval-unknown --language zh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v2 compare --left boundary-v2-neutral --right boundary-v2-interval-unknown
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.canonical_runtime_v2 current-budget
```

These are read-only commands. There is no live runner, credential option, caller
budget override or automatic successor. Do not rerun the one-shot verifier or
reuse the consumed IDs.

- [Neutral report](data/fixtures/canonical_runtime_v2/results/boundary-v2-neutral/ANALYSIS_EN.md)
- [Interval/unknown report](data/fixtures/canonical_runtime_v2/results/boundary-v2-interval-unknown/ANALYSIS_EN.md)
- [Structured readout](data/audit/canonical_runtime_v2_readout.json)
- [24-check log](data/audit/canonical_runtime_v2_tests.txt)
- [Verification receipt](data/audit/canonical_runtime_v2_verified.json)

Receipt SHA256:
`5e07c4b59f287c25fc724cba6596e9540a5f27fddbbfd2c3cfa5dcc251e2019e`.
It binds 59 new artifacts and confirms 2,157 protected files, all 24 original real
ledgers, the 1,659-file candidate tree and the recovered 13-file package unchanged.

## Remaining live handoff

No blocker remains for this delivered offline increment. Genuine live integration
is still disabled: it needs a concrete authorized production runtime with atomic
financial admission and a securely bound provider/account/credential transport.
If actual ledger inventory or accounting evidence changes, new admission stops
for reviewed reconciliation; this version does not auto-adopt a new baseline.

Trust remains the local application and host—not remote attestation or protection
against coherent malicious rewriting. No arbitrary partner provenance, real-model
compatibility, clinical validation or completed scoring calibration is claimed.
CC has the result and remaining handoff. No paid or implementation successor was
started. New cost, reservations and releases: **$0**.
