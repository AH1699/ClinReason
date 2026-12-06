# Safe failure phases for future requests

The new offline-tested transport adapter can retain a small, non-sensitive
failure marker for future requests. It does not recover the missing exception
from the closed v3 request at position 13. That request remains unknown.

Production is still disabled. No provider call, real credential access, new
project admission, reservation or ledger change was made for this increment.

## What a marker means

Markers describe observed control flow, not delivery to a provider. A connection
object can be constructed before the actual connection is attempted; an exception
during `request` can occur after some data has been sent.

| Observed phase | What it identifies |
|---|---|
| `pre_credential_guard` | Local checks before the enrolled credential lookup. |
| `connection_constructor` | Construction of the connection object, after durable dispatch intent. |
| `post_intent_guard` | The final fresh checks before the request. |
| `request` | The HTTP request operation. |
| `getresponse` | Waiting for the response object. |
| `response_read` | Reading the bounded body, including incomplete reads. |
| `capture_validation` / `capture_encode` | Checking or preparing the existing capture. |
| `post_response_guard` | Fresh integrity checks after receiving the response. |

Only fixed phase, category, version and legacy-failure codes enter the new marker.
Categories such as `timeout`, `incomplete_read`, `local_guard_failed` and
`other_exception` contain no exception text or custom type name. The marker
contains no URL, credential header, prompt, answer, capture body or stack local.
The original capture mechanism remains separate and unchanged.

The marker uses the existing request `failure` field and the existing atomic
journal transition. There is no second log store. The outer stop reason may
remain generic; the request record supplies the more specific evidence when
available. The reader returns explicit `unavailable` / `unknown` values for old,
absent or invalid diagnostics, rather than guessing a cause.

## The reservation and no retry rules do not change

The existing state machine decides `not_sent`, `dispatched`, `unknown`, `rejected`
or `accepted`. Phase names cannot override it. In particular, a guard or
constructor failure after durable dispatch intent remains conservative: the
request is unknown, its allocation stays held and it is not eligible for resend.

If preparing optional metadata fails, the adapter uses the original safe failure
code before the single normal transition. If saving the failure record fails,
it does not repeat that write or retry the request. The durable dispatch/claim
can remain in place with unavailable diagnostics and retained exposure.

Cleanup exceptions cannot leak raw text or replace a primary failure marker. If
cleanup fails after an accepted response was saved, that accepted request remains
consumed while the loop stops safely. No accepted record is rewritten to add a
cleanup explanation; durable phase evidence may therefore be unavailable.

## What was checked

All **20 focused test methods passed in 34.778 seconds**. Seventeen saved scenario
summaries are explicitly fictional and use temporary stores. The tests exercise
the actual adapter and runtime, mocking only inert lower credential/HTTP seams
and selected local fault boundaries. Real sockets and credential-file access are
blocked; SQLite writes are restricted to temporary fixture directories.

The checks cover pre-credential and post-intent guards; constructor, request,
response-wait and read failures; partial/invalid capture; post-response integrity;
secret-bearing exceptions and cleanup; absent metadata; preparation failure;
an actual temporary SQLite failure while saving the failure record; source drift;
coordinator locking; and consumed-identity refusal. The successful path retains
all seven fresh checks and exactly matches the old capture, decoded value, billing
and exposure. This is not a full repository suite or a performance benchmark.

The Runtime reuses the existing optimized checks and adds its source binding.
The adapter preserves the exact endpoint, enrolled credential boundary, request
limits, decoder, state machine and accounting. Its small versioned exchange and
completion methods are separate because the sealed methods have no phase hooks.
A future production integration must explicitly bind this version; the default
resolver denies before I/O. No production enrollment was added.

## Files and current budget

- [Implementation](../benchmark/partner_beta/failure_phase_v1.py)
- [Temporary lower boundary fixtures](../tests/failure_phase_fixtures_v1.py)
- [Focused tests](../tests/test_failure_phase_v1.py)
- [Passing test log](../data/audit/failure_phase_v1_tests.txt)
- [Fictional scenario summaries](../data/audit/failure_phase_v1_fixtures.json)
- [Preservation receipt](../data/audit/failure_phase_v1_verified.json)

New calls, cost and reservations are **zero**. Estimated/reserved exposure remains
**$35.923258**, leaving **$14.076742** under the same cumulative $50 cap. All $23
historical holds, including the original $5, and the full $7.10 latest envelope
remain; child costs stay inside that envelope. These estimates are not invoices.

Overall **96.65** and category scores **98.21 / 96.96 / 94.79** are unchanged.
Partner endpoint and expert review remain deferred. This finite implementation
ends at evaluation, without activation, closed-run recovery or a successor batch.
