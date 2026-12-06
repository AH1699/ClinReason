# Settlement aware accounting readout

November 6, 2026. The separate read-only accounting path is implemented and fixture-tested. It verifies **six complete deliveries**, retains **$23**, and reports **$27 remaining** under the same cumulative $50 owner cap. No charge has been settled, no hold released, and no new request reserved or sent.

## What changed

The old recovery replay intentionally requires its original accounting state. It remains untouched. The new path preserves a pinned pre-settlement snapshot of the ledger metadata, eleven request rows, 39 audit events and five permanent recovery claims. It independently reconstructs the six saved payloads and responses, checks their source hashes and single-dispatch identities, and validates their saved decoded results without grading them again.

Later billing information belongs in a separate, additive receipt journal. The new interpreter derives liabilities from that journal while leaving historical delivery and accounting evidence unchanged. It does **not** make an in-place call to `Ledger.settle()` compatible with old replay; changing the old ledger still fails preservation checks. There is no settlement, release, reservation or dispatch command in this implementation.

## Read the current report

From the project directory:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.partner_beta_settlement
```

An optional `--evidence /absolute/path/to/journal.json` reads a supplied journal and its source bytes. This is inspection only. It cannot import a trusted-review registry, authenticate a document, change the ledger or authorize spending. Malformed chains fail the command; invalid or ambiguous receipts block downward adjustments. Independently supported excess charges remain visible and halt spending. Remaining-budget arithmetic never overrides the `paid_admission: false` result.

## Evidence required for each request

The narrow receipt contract is defined by `RECEIPT_KEYS` in [the interpreter](../benchmark/partner_beta/settlement_readout_v1.py). Each receipt must bind:

- The original logical job and actual attempt, provider, endpoint, model, payload/raw-response hashes, provider response ID when present, exact captured usage, billing time window, and account/project attribution.
- USD metered charges, known fees, taxes, attributable credits and total liability. A final all-component charge has no residual. A supported partial reconciliation must include a positive residual upper amount, the components it covers and separately hashed residual evidence. Missing or ambiguous coverage retains the full hold.
- Immutable source bytes and their digest, including account-attribution evidence. The supported billing period must cover the captured request. Google captures lack a provider response ID, so an authenticated project/usage record and a uniquely supportable correlation are essential; aggregate usage alone is insufficient.
- A separately trusted review of that exact receipt and snapshot: reviewer and authority references, acquisition/provenance record, origin verification, attribution basis, fees/taxes/credits treatment and residual basis.

A digest proves which bytes were reviewed, not whether a bill is genuine. An `authenticated: true` field does not grant trust. The production trusted-review registry is deliberately empty and cannot be supplied through the command line or evidence JSON. Only a future separately reviewed and versioned provenance decision may add actual reviewed evidence. This is an explicit external trust boundary, not an offline invoice-authentication claim.

The journal binds every event to the previous event and the historical snapshot. Duplicate receipts cannot release twice. A final receipt may explicitly supersede a supported partial disposition; conflicting charges block reductions. Every receipt in the scoped trusted registry must remain in the journal, including superseded or adverse receipts, so truncating a reviewed tail cannot hide liability.

## Verification and limits

Run the focused suite:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_partner_beta_settlement_readout -q
```

**38 tests passed.** They use clearly labeled synthetic reviewed receipts in temporary SQLite journals, with network, credential lookup and ledger-writer entry points blocked. Tests cover supported subset/full reconciliation, residual-to-final progression, missing fees/residual sources, forged or untrusted evidence, wrong identities/provider/model/project/time/usage, changed source/payload/raw bytes, duplicate/truncated journals, contradictory/excess charges, budget-baseline changes, pending liabilities and no-resend/closed-unit behavior. They do not establish any real billed amount. The full repository suite was not run.

The production ledger, closed run trees, six captures, frozen code, prior readouts and historical checkpoints remain unchanged. The current preservation check includes 72 previously audited artifacts and 59 frozen reference sources. Internal budget allocations remain unchanged; they are delivery planning limits, not an additional owner spending cap.

## How real evidence enters later

The billing-access investigation is closed: no usable authenticated settlement source or supported secure-login handoff was available. The missing external input is a genuine provider bill or settled-usage export attributable to these calls, with full fee/tax/credit treatment and account/project provenance. No password, cookie or API key should be pasted into chat.

Once supplied, preserve its original bytes, verify its origin and unique request attribution through an authorized source-review process, record the review and account-binding evidence, and prepare an additive receipt. A separately reviewed production trust-registry version can then enable a **read-only** evidence-adjusted view. Actual settlement/release or connecting that view to future admission requires its own verified integration and authority; this milestone neither implements a writer nor authorizes a release. Until then, the original $5 and subsequent $18 stay retained.

Implementation readiness is therefore separate from billing proof. The independent readout work is complete. The next reference unit still needs its finite admission binding and a valid allocation plan, and actual partner API testing still needs partner endpoint/access details. No new panel, calibration, ranking, price lookup, login attempt or paid successor was performed.

Artifacts: [historical accounting snapshot](../data/audit/partner_beta_settlement_snapshot_v1.json), [current report](../data/audit/partner_beta_settlement_report_v1.json), [verification receipt](../data/audit/partner_beta_settlement_verification_v1.json).
