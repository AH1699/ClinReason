# Five call recovery plan

The five approved calls were never sent. Their closed unit and audit history remain unchanged. Recovery should use a separate journal with a one-time claim for each original job, not reopen the closed writer or regenerate the completed initial answer.

The offline proof and protocol tests pass. No live recovery executor is enabled, no money has been newly reserved, and no provider calls were made during this work.

## What can be recovered

All five jobs belong to the same synthetic English medication-safety case, `HC-MT-MEDSAFE-013`. Each has a planning-reservation event followed by a documented never-dispatched closure at zero, no payload-binding or dispatch event, and no request, response or partial job files. The closeout, manifest, source hashes and ledger agree. An empty job folder alone would not establish this.

| Order | Work remaining | Model | Proposed reservation |
| --- | --- | --- | --- |
| 1 | Judge the saved initial answer | Gemini 3.8 Flash | $3 |
| 2 | Independently judge that same answer | MiniMax M3 | $5 |
| 3 | Produce the follow-up answer using the saved initial history | MiniMax M3.1 Flash | $2 |
| 4 | Judge the accepted follow-up answer | Gemini 3.8 Flash | $3 |
| 5 | Independently judge the follow-up answer | MiniMax M3 | $5 |

The first MiniMax initial-answer request already completed successfully. Its visible answer is imported once; its original request ID is explicitly forbidden in recovery. Its delivery is known, but billing is unresolved, so its full $5 reservation stays.

Exact original IDs, proposed recovery attempt IDs, and the three already-prepared payload hashes are in [the recovery evidence](../data/audit/partner_beta_recovery_plan_v1.json). The final two payload hashes remain empty until the real follow-up answer exists and has been inspected. Mock answers cannot fill those slots.

## How duplicate prevention works

1. Keep the closed run, terminal, source code, six existing accounting rows and their events intact. Do not reset or delete anything.
2. Create a separate recovery journal. Preserve each original logical request ID. Derive one stable accounting attempt ID from that original ID and the closed-unit ID; do not include a random run ID or changing plan version.
3. In the same aggregate budget database, reserve the five commitments in one transaction and insert a unique recovery claim keyed by each original logical ID. New attempt rows carry the cost; the old zero-closure rows remain zero. Existing ledger totals therefore see every commitment without a separate hidden budget.
4. Before any network send, atomically claim the next job once, bind its exact payload and commit the dispatch-intent barrier. Concurrent workers cannot both claim it. The original order and one-in-flight-request rule apply.
5. Once a claim exists, a crash or uncertain delivery is a reconciliation stop, never permission to resend. This is an at-most-once client policy, not a promise of exactly-once provider delivery. No retry, alternate model, refill, sixth request or automatic successor is included.
6. Store complete captures and parse them with the unchanged scoring contract. Only an accepted, inspected real follow-up answer unlocks its two judges. A rejected follow-up skips both judges without replacements. Missing scores stay missing, never zero.

The disposable prototype tests these state and accounting rules. It has no HTTP or credential entrypoint. A production executor still needs to connect these rules to exact payload generation, capture persistence and the existing one-attempt transport before any calls can run.

## Running budget

This is the same $50 authorization from November 5 at 8:24:33 p.m. New York time, equivalent to November 6 at 01:24:33 UTC. It is not a new $50 allowance.

| Budget state | Amount |
| --- | --- |
| Total project allowance | $50 |
| Current retained liability for the completed MiniMax call | $5 |
| Current available budget | $45 |
| Proposed five-call reservation, not yet made | $18 |
| Aggregate commitment if admitted unchanged | $23 |
| Available after that proposed admission | $27 |
| Partner-testing allocation protected within that $27 | $25 |

The $18 uses cached conservative planning amounts, not verified all-in provider charges. No invoice is claimed. Refresh applicable price evidence and validate cost exposure before live admission; do not treat an internal ledger threshold as a provider-enforced spending ceiling or infer permission for an overrun. Recheck all existing liabilities within the reservation transaction. Uncertain attempted calls retain their commitments; only proven unsent dependency skips can close at zero.

## Verification and next work

The targeted suite passed 38 tests: 20 recovery tests and 18 existing budget/transport tests. Tests cover concurrent claim races, duplicate admission, a crash after a claim, uncertain delivery, expired policy, changed payloads, wrong order, the excluded completed request, a sixth job, rollback after a simulated fifth-insert failure, extra liabilities and rejected-update skips. All mutation tests use temporary simulation databases. This is not the full repository test suite or a new model benchmark.

Read-only verification:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_recovery_plan verify
```

Offline tests:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_partner_beta_recovery_plan tests.test_partner_beta.BoundAndTransportTests -q
```

Next, implement the separate scoped executor, verify its payload/capture integration and current budget evidence, then recheck the production ledger immediately before any admission. Do not use the old `step-once` command, reopen the closed unit, or add a live switch to this offline prototype. Until those checks pass, live recovery remains disabled.

The owner has directly authorized CC to coordinate ClinReason and communicate with this chat. Routine work within that authority does not require another approval loop. Significant scope, cost or safety blockers still go to the owner. Scoring, labels, exposed confirmation restrictions and clinical-review status remain unchanged.

See [the verification receipt](../data/audit/partner_beta_recovery_verification_v1.json) and [direct coordination authority](../data/audit/partner_beta_recovery_authority_v1.json).
