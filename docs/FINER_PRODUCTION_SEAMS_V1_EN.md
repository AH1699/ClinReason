# Finer scorer provider integration

The finer scorer now has a production-shaped runtime, bound storage and an actual HTTPS adapter connected to the existing budget, journal and v3 validator. The public route has been rehearsed with fictional registration and mocked credential and network boundaries. **Production is still unconditionally disabled before I/O.** No account configuration, credential, paid call or real reservation was used.

## What the implementation now does

The public operator resolves an exact registration, validates the frozen plan and source hashes, binds a stable project store, checks current liabilities and then claims the unit under an exclusive lock. The complete non-secret registration and its digest are retained in the admitted journal, so renewal cannot erase the old authorization/storage/source context. Each request receives a durable dispatch-intent record before connection construction. The HTTP adapter performs exact JSON serialization, HTTPS construction, POST, response retrieval, bounded reading and connection closure. The tests replace `HTTPSConnection` and the secure credential boundary, not the adapter or higher-level executor.

This is an additive extension of the reviewed gated HTTP interface. It reuses its provider profile, limits and capture helpers; the atomic writer’s lock, transaction, evidence, audit and transition primitives; the finer journal’s transitions; and the shared v3 decoder and usage calculation. A narrow new reservation method carries the registration’s execution scope instead of a fixed fixture-only label. Existing sealed modules and closed pilots are untouched.

The 16-slot design is unchanged: 12 primary packets, four preselected blind repeats and four unsupported controls. Payloads, linked identities, model and settings remain exactly those in the sealed proposal. Repeats are planned measurements, never retries. Invalid format, unresolved boundaries, unsupported grades, bad evidence, usage uncertainty or integrity failure stops the unit. Missing results stay missing, not zero.

## One project store across renewed registrations

The project-store identifier is independent of a run’s authorization expiry or implementation hash. A separate trusted storage binding fixes its directory, ownership and filesystem identity. A run registration cannot select a fresh directory to escape previous claims. Tests renew fictional authorization against the same store and verify retained reservations, cumulative cap accounting and refusal to resend the completed or uncertain plan.

Storage checks reject broad roots, symlinks, replaced files, unsafe permissions and partial initialization. Existing stores are audited rather than reset. The project lock coordinates writers using that same store; it cannot control arbitrary external programs. File identity and journal checks are not a guarantee against rollback across a process restart or adversarial filesystem replacement. Real production storage and the corresponding ledger inventory have not been enrolled.

## Timing, responses and cost

The full 240-second timeout must fit the current 300-second liability inspection and the earlier immutable unit, authorization and public-evidence deadlines. Checks use the clock after verification and again immediately before the actual HTTP request, including after connection construction. Renewing an inspection does not extend the one-hour unit deadline. Tests cover advancing clocks, slow verification, slow construction and post-response overrun. Socket timeout behavior is not claimed as a tested hard wall-clock guarantee.

Accepted, rejected and incomplete responses retain their captured bytes, status, digest and completeness. The provider response/capture limit stays 2 MiB. The new audit reader allows an 8 MiB event envelope because base64 encoding and decoded content can exceed the raw-body size; the sealed historical reader is unchanged. Complete responses are preserved even if another future request would no longer fit. Unknown dispatch outcomes retain exposure and cannot be resent.

Usage accounting remains conservative: input plus visible output and thinking tokens at the sealed prices, with the existing margin and fee cushion. The two earlier diagnostic cost increments are included once. Child allocations are inside the retained unit envelope, not counted a second time; other claims in the same store remain included. Unexpected overage is visible. Estimates are not invoices, and no billing export is required.

Actual estimated/reserved exposure is still **$28.823258**, leaving **$21.176742** of the original $50. All **$23 historical holds**, including the original $5, remain. This milestone added **$0** cost and **$0** real reservation. The proposed **$7.10** unit remains conditional and unreserved.

## Disabled and unverified

The actual intent, storage and credential-provider registries are empty. Default registration resolution raises before reading files or opening storage, credentials or HTTP. Flags or configuration files cannot enable it. The credential seam has no environment or local-file fallback. Positive tests inject fictional trusted bindings and inert credentials into temporary storage only.

The concrete runtime/storage/HTTP code now exists; actual enrollment and provider behavior do not. Exact provider acceptance of the frozen regex, nested conditional schema and cardinality combination remains unverified. The previous public-evidence review checkpoint and its retrieval limitations are unchanged; this implementation did not refresh or extend it. No claim of real network availability, schema enforcement, provider billing accuracy or clinical calibration follows from a mocked rehearsal.

Separate semantic review is still required to establish that evidence supports the proposed grade boundaries. Existing overall/category scores, cases, weights and mapping eligibility remain unchanged. There is no target-fitting, publication or automatic successor.

## Verification and next step

All 197 scoped tests passed: 38 new production-boundary tests and 159 retained regressions. The saved rehearsal contains all 16 mocked HTTP responses and 115 inspection checks, supports independent decoding and cost replay, and confirms cleanup of the temporary store. The nine prior sealed artifacts and all 18 historical ledger hashes are unchanged. The full repository suite was not run. Use `PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.finer_production_v1 verify` from the project directory for saved-only verification.

The remaining activation work is to resolve exact schema compatibility, review real storage and ledger-inventory enrollment, and bind the actual authorization and secure credential provider. A future bounded provider test must use those reviewed bindings and fresh evidence. This milestone does not activate them or launch a paid test. Partner endpoint access is not a blocker for this Google-only finer-scorer implementation.
