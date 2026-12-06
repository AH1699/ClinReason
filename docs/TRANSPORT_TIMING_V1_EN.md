# Separate transport time from local validation

The prospective adapter measures the HTTP request through complete response
capture separately from local integrity and output validation. It is implemented
and tested offline, but cannot run in production without a future explicitly
bound version. Existing scores, captures and exclusions are unchanged.

## Why the clocks are separate

The last extension judgment returned a complete HTTP 200 response but was rejected
under the old timing rule. Saved check times bound capture availability at no more
than 219.757278 seconds, followed by 32.990442 seconds of local verification.
The old 240-second post-dispatch check included that verification. These are
record-derived bounds, not an exact historical capture timestamp or pure provider
latency. The rejection remains correct under its sealed version and is not reversed.

The new adapter samples wall and monotonic clocks immediately before the HTTP
request and after the bounded response read. It records a separate endpoint after
fresh source, identity, account, budget and output checks. Timing is tied to the
actual attempt, request identity, payload and captured raw-body hash; a supplied
duration is not trusted.

| Situation | Prospective behavior |
|---|---|
| Capture within 240 seconds, slower local validation | Eligible only if every other check passes and the unit deadline still holds |
| HTTP transport exceeds 240 seconds | Reject; preserve response and charge evidence |
| Unit deadline expires during integrity or output validation | Reject, even when capture was timely |
| Missing, reversed, unzoned or inconsistent clock evidence | Fail closed; do not invent timestamps |
| Incomplete response or unknown outcome | Preserve captured bytes, consumed identity and conservative reservation; no resend |

Both clock durations must meet the unchanged transport limit. The one-second
wall/monotonic agreement tolerance detects inconsistent evidence; it does not
extend a timeout or deadline. Capture metadata stores nanoseconds as decimal
strings. The transport measurement includes client/network work and scheduling,
not only provider time. Local validation includes capture encoding and checking;
the final journal write is outside the recorded validation interval. This is an
eligibility check, not a hard real-time interruption mechanism.

## Verification and scope

Seventeen distinct focused tests pass, including the observed boundary geometry,
real overruns, expiry during both validation phases, bad clocks, untrusted timing,
source and budget failures, incomplete capture, unknown usage, no resend, and the
unchanged side-effect order with seven fresh boundaries. Tests use fictional
clocks, inert HTTP/credentials and isolated temporary journals. The historical
memory fixture and its simulated budget are not today's live liability view.

An initial constructor lookup recursed when the fixture replaced a module slot.
Binding the original base class fixed that new, unsealed code. One geometry smoke
check passed, then the final 17-test suite passed in 46.891 seconds. No sealed
module or real journal was edited.

The adapter remains default-denied and rejects a production runtime before I/O.
It supplies no live enrollment, credential provider or paid executor. A future
run must explicitly bind the new timing version and account for its changed
eligibility protocol; old records cannot silently adopt it.

New real spending and reservations: **$0**. Existing estimated/reserved exposure
remains **$39.923258**, leaving **$10.076742** of the same $50. All earlier holds,
including the original $5, remain counted once. These estimates are not invoices.

Implementation: `benchmark/partner_beta/transport_timing_v1.py`.
Tests: `tests/test_transport_timing_v1.py` and `tests/transport_timing_fixtures_v1.py`.
