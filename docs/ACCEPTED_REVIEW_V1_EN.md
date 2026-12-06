# One saved-answer review: separate development evidence

This increment adds a one-review contract to the maintained runner. It does not
change the historical scorer, category mappings, response records or scores.

The source is the accepted public synthetic answer in
`semantic-development-unit-v1-001`. Its original MiniMax review has no request
claim or exchange event. The answer, task, original review identity and retained
exclusions are checked against the immutable original archive and origin.
Changing a unit name, protocol version or payload does not make work new.

## What happens

The proposed unit sends only that saved answer, its public context and the fixed
qv3 observation instructions to MiniMax-M3. It creates no candidate answer and
makes no Google request. It uses the existing atomic coordinator, controller,
HTTP attempt, connection observer and authenticated archive reader. A separately
scoped opaque credential handle is available only after an exact durable claim.

The old unit stays **0 usable reviews out of 2 planned**. The new unit has its
own **1 planned review**. Its result is not backfilled into the old unit or
pooled across protocols. A machine-readable observation is not a validated
clinical judgment. Overall score, category scores and ranking stay null for this
development unit. Missing or unclear evidence is never converted to zero.

## Budget and stop conditions

The original allowance cutover remains fixed; the latest closed parent is a
separate complete journal snapshot. All prior liabilities, including the original
$5 unresolved-charge hold and $2 new-allowance hold, remain intact.

The proposed envelope is $0.23 for at most one request, not a $2 allocation.
It retains the existing 200,000-input / 32,768-output planning scenario, adds 30%
and a $0.10 fee/uncertainty allowance, and rounds the resulting estimate upward.
Actual token usage is recorded separately; estimates are not invoices. Unexpected
usage or missing charges keep the relevant exposure and stop further work.
There is no retry, fallback, automatic resume or successor.

Current standard M3 prices were checked on November 10 Pacific time: $0.30 input
and $1.20 output per million tokens within the stated input tier. No priority
tier is requested. [MiniMax pricing](https://platform.minimax.io/docs/pricing/overview)
and [API contract](https://platform.minimax.io/docs/api-reference/text-openai-api)
support the bound proposal; account balances and billing exports are not required.

## Verification and limits

Run `python3 -m scripts.verify_accepted_review_v1` for the offline checks.
`--seal` additionally writes a new immutable proposal and verification receipt;
it does not send a request. Network, credential reads and writable real-ledger
connections are denied by the verification harness. Inert responses exercise the
same maintained path, including rejection, unknown usage, uncertain delivery,
overflow, duplicate prevention, concurrent admission and supplier substitution.

The one-shot live entry remains unavailable until its exact proposal and
verification receipt are independently pinned. It must recheck all source,
history, role, price, time and atomic budget conditions immediately before use.
Any live outcome needs its own closeout. This is targeted development evidence
on an already exposed answer, not clinical/general validation or model ranking.
