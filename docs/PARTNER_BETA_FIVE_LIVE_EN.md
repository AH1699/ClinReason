# Five-call live unit — prepared, but execution blocked

Run ID: `96ef12e7-d3f7-48ec-a046-3872a32c79a4`.

The versioned live workflow and its safeguards are implemented. **34 targeted tests passed** (16 unit tests and 18 existing transport tests). The first live command was then rejected by the execution approval system **before its process started**. It did not accept the relayed approval as trusted, specific approval for this five-request unit. This was not a Google or MiniMax rejection.

**No new provider request, credential read, answer or judgment occurred.** No alternate execution route or retry was attempted. The original captured initial answer was not resent.

## Accounting closeout

Before requesting execution, the existing aggregate ledger reserved $18 for all five slots: $3 per Google judgment, $5 per MiniMax M3 judgment and $2 for the MiniMax M3.1 Flash update. Together with the old $5 commitment, this temporarily committed $23 and left $27 available. Existing internal buckets covered the unit without changing their ceilings; the $25 partner allocation was untouched.

After the known-not-started rejection, verification found no new dispatch intents and an empty live job directory. All five new slots were closed as **proven never dispatched**, releasing only their $18. The original request still has its full $5 unresolved billing commitment. **Current committed amount: $5; available: $45.**

The ledger now contains the audited reservation-and-closure history, so its bytes changed. Six ledger rows do **not** mean six API calls: one is the original captured call; five are closed, never-dispatched planning slots. No original liability was reduced, and no provider invoice is claimed.

## What was verified

- Exact scope, source, payload, model, endpoint, 32,768 output setting and original request IDs are bound before sending.
- All five planning commitments are reserved atomically before the first send, including pending slots for the two not-yet-known update judgments.
- Those pending slots cannot dispatch until an actual accepted update is inspected and exact dependent payloads are bound. No fixture substitution.
- Each attempted slot is one-shot. Partial/uncertain attempts stop without retry; missing or unexpected usage retains the captured-call commitment and stops the unit.
- Invalid candidate updates skip dependent judgments; they do not create replacement calls. A rejected judgment does not block an independent candidate update.
- Proven never-dispatched slots can close at zero without settling any attempted call. The closed unit cannot send a sixth call or automatically restart.

The refreshed primary-source review supports practical conservative commitments, not verified contractual maxima. Fees/account-specific terms remain unverified; the commitments include explicit uncertainty allowances. Actual usage would provide a conservative token-cost estimate, not an invoice. The old single-request $5 was not treated as a price for every new request.

## Current result and next dependency

Real progress remains one initial answer and zero new judgments. No conversation, category or overall score was produced. All 136 reference conversation/judge points remain missing; 407 reference requests remain unexecuted. Frozen sources, import receipts, mock journal, historical A/B results, excluded request 470 and existing holds are preserved.

The execution reviewer requires **direct trusted approval for the new five-job provider/model/destination/payload scope**. The intended scope is one MiniMax M3.1 Flash candidate update plus four judgments by Google Gemini 3.8 Flash and MiniMax M3, sending the synthetic case, visible answers and rubric to the existing named endpoints, under the same cumulative $50 cap, with no retries or sixth call.

Do not rerun the closed writer, reset the ledger or create replacement identities. If the required authorization is supplied, recovery must first verify that these five slots were never dispatched and preserve their reservation/closure audit trail; refresh expired evidence before any new admission. This document does not authorize that recovery or another paid attempt.

[Verified blocked closeout](../data/audit/partner_beta_five_live_closeout_v1.json) · [Saved result](../data/audit/partner_beta_five_live_result_v1.json)
