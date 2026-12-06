# HTTPS observation correction — offline integration complete

November 10, 2026. No provider calls, new paid unit, reservations, releases,
historical regrading or partner-API changes in this work.

## Concrete change

The maintained `shared_operator_v1` / `HTTPAttempt` path now constructs the
unchanged standard HTTPS class and attaches observation to that connection
instance. It no longer replaces `http.client.HTTPSConnection` with a subclass.
This avoids the Python 3.9 constructor recursion reproduced in the prior closeout.

Only the exact registered shared runtime can use the new internal factory and
observer hooks. A real installation still requires the original standard HTTPS
class. Nonstandard inert factories remain confined to registered temporary test
installations. There is no new public factory argument, alternate sender or runner.
The production catalogues remain empty.

The sequence is unchanged: durable admission, claim, secure supplier, dispatch,
send-permission consumption, exact wire observation, then the original class's
request method. Account/profile, route, limits, source checks, one-use identities,
financial uncertainty and no-retry rules remain enforced.

## Verification and preserved history

Eight focused tests passed: the four small observer regressions, plus four new
same-path checks. The integration tests use this host's real HTTPS constructor
with sockets and real credential reads forbidden. They cover four ordered inert
exchanges with no duplicate wire, an exception after wire observation, accepted
semantic output with uncertain fees, and refusal of an unregistered runtime.

The first test invocation found the legacy reader's strict original HTTP-source
pin. Original source bytes were archived before each edit. The correction adds
explicit historical-source matching, without changing expected historical hashes
or relaxing data/journal/ledger checks. The second invocation passed all eight
tests in 34.207 seconds. This initial failure is retained in the verification note.

The actual failed probe still replays successfully. Its 19 sealed artifacts and
23 execution-source pins are preserved directly or, only for changed source files,
by their exact pre-edit archive. The closeout remains
`90a796e298a39a84aa94861cecc3a4573f42ca7ced9330af482b675fcd0d5b26`.
The frozen `BETA_START_HERE.md` is unchanged. The existing beta status viewer also
works after its one current-source pin update; scores and missingness did not change.

A separate older fixture's source identity check passed, but its full artifact
check could not find its saved `admission.sqlite`. That is not the actual probe's
replay result. No old fixture was recreated, repaired or searched more broadly.

## What the original saved phases establish

| Saved boundary | Evidence | Meaning |
|---|---|---|
| Claim | `reserved` | Request identity and conservative amount were retained |
| Dispatch guard | `dispatched` | Durable dispatch permission was issued |
| Send permission | `sent`; `single_use_send_consumed` | One-use permission was consumed, not proof of network delivery |
| Observed wire | No `wire_entered` event | No recorded wire entry; not by itself proof of zero delivery |
| Closed outcome | `unknown` | A1 remains uncertain; no relabel or retry |

There are four intended judgments, zero accepted judgments, unknown A1 and three
unattempted slots B1/B2/A2. All four judgments remain missing, not zero. The
constructor reproducer does not replace the original generic exception record.

## Budget and the remaining decision

Combined estimated/reserved exposure remains **$41.923258**, with **$8.076742**
remaining from the existing $50. The full new $2 outer hold stays retained; the
$0.469206 unknown child reserve is included within it, not added twice. All older
holds, including the original $5, remain. No invoice or zero-charge claim is made.

The code fix is complete offline; it does not reopen the four-slot study. A2 uses
the same wire as unknown A1, so neither may be resent under a new nonce. B1 and B2
were unattempted, but the closed unit cannot resume. The smallest remaining
decision is about the study/recovery policy: retire the incomplete comparison, or
separately review a reduced B-only descriptive study, explicitly abandoning the
original A/B-repeat question. No such change or new admission has been made. Any
future live work must retain the uncertainty and full holds, respect the history
gate and receive applicable scoped authority; routine budget/provider approval
or billing exports are not being requested again.

Evidence: `data/audit/https_observation_integration_v1_verified.json`.

Read-only closed probe:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m benchmark.partner_beta.triage_probe_readout_v1
```
