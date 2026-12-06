# Beta checkpoint: allowance enforced by the existing runner

The refreshed allowance is now checked inside the maintained coordinator's transactions—not just displayed in a report. There is no second ledger or alternate execution runner.

## What changed

- Admission checks the independent authority, exact installed plan and immutable cutover before reserving a unit. The check runs under the existing file lock and SQLite `BEGIN IMMEDIATE` transaction.
- Claim, dispatch and send check the allowance again. A source change, pending commit acknowledgement, unknown new delivery, fee uncertainty or uncovered excess stops further work.
- Each new unit counts the larger of its outer reservation or child exposure. Contained child costs are not added twice. Closed units retain their holds.
- Old metadata, rows and the full cutover event prefix remain immutable. No new request may be attached to an old closed unit.
- A valid new epoch uses its fresh $50 allowance. An unbound legacy plan still has its old $50 cumulative contract. The separate semantic unit remains limited to three calls and $2.
- An unexpectedly large recorded bill remains recordable for an epoch-bound unit, including above $50. It is retained and blocks subsequent requests; it is not rejected merely because the liability is larger than the admission cap. This does not authorize such spending.

The five modified source files have exact prior copies under `data/audit/allowance_enforcement_v1_prior/`. Previous receipts continue to identify their original bytes. Historical scores, scoring rules, frozen prompts and confirmation sets were not changed.

## Tests and their meaning

Final result: **9 focused tests passed in 212.223 seconds**. Six existing allowance tests also passed during compatibility checking. The prior 69 evidence bindings verify: five changed source files are preserved byte-for-byte in the explicit archive; the other 64 bindings remain at their original paths.

Run the focused offline suite:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_allowance_enforcement_v1 -v
```

These tests use the existing isolated installer and the same coordinator, controller and HTTP-attempt path. Credentials and HTTP responses are inert fixtures. No admission, history, no-resend or transaction method is mocked. The original baseline evidence is copied to temporary storage; actual project ledgers are hash-checked for preservation.

The checks cover concurrent duplicate admission, pending acknowledgement without permit recreation, cutover evidence changes before sending, unknown fees/delivery, usage beyond both the unit estimate and epoch cap, immutable old history, malformed epoch bindings and a refused $40 semantic envelope. A five-unit test crosses the old cumulative $50 line while remaining within the new allowance; it does not authorize five real tests. Another runs the frozen three-stage settings with mock transport and preserves unavailable observations as unavailable.

The saved overall/category report and missing-score denominators are regression-checked. MiniMax's historical 95.83 is not rescaled. Gemini's unavailable overall/triage scores are not filled with zeros or experimental observations. See the [existing report](../reports/beta_observations_v2/EXAMPLE_EN.md).

## Actual money and execution state

At this offline checkpoint:

| Item | USD |
|---|---:|
| Prior estimated/reserved exposure, retained | 41.923258 |
| New allowance | 50.000000 |
| New-epoch estimated/reserved exposure | 0.000000 |
| New allowance remaining | 50.000000 |

Old unused headroom of $8.076742 is not transferred. Original $5, old $2 outer hold, and unknown A1 remain; the old $0.469206 child is inside the $2. These are conservative estimates/reservations, not invoices. No paid requests, provider/account queries, credential reads, real reservations or hold releases occurred.

No real semantic unit has been admitted. The production catalogue remains closed. Tested isolated enrollment is not real supplier or history clearance.

## Next engineering boundary

The remaining live-admission boundary is the exact real semantic installation: independently establish its finite history scope, bind the existing opaque Google/MiniMax suppliers and current evidence, then admit through this same coordinator. The prepared source mapping/handoff is not promoted to a completeness certificate by this change. No uncertain/completed request may be resent, including A1/A2.

This is engineering work, not a missing partner API, account-balance proof, billing export or request for repeated user consent. Existing authorization remains recorded; no additional authority is inferred from the tests. The current continuation is offline only. The verification receipt records the completed test results and exact source generations.
