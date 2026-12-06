# Finer-response reporting: valid uncertainty is not malformed output

This offline reporting correction separates what a response contains from whether
the fixed pilot was allowed to accept it. It changes no score, response, frozen
validator, stop rule or budget record.

## What changed

The existing local v3 contract permits a point, a valid interval and several
unresolved states. The fixed pilot is intentionally stricter: proposed graded
criteria must return `graded`; predeclared unsupported controls must return
`unresolved_anchor`. A different locally valid state still fails that pilot.

The sealed decoder can label that failure `format_identity_or_provider`. Its
acceptance projection also derives `local_output_and_evidence_valid` from whether
the request was accepted. Those historical fields remain intact. The new view
runs the same local validator independently and shows the distinction beside them.

| Captured result | Independent local validation | Unchanged pilot/report interpretation |
|---|---|---|
| Valid point on a proposed graded criterion | Valid | State rule passes; provider, usage and historical acceptance still matter. |
| Valid `unclear_evidence` interval | Valid | Strict state rule fails. Keep both bounds and the null point; no midpoint. |
| Valid boundary or applicability uncertainty | Valid | Strict state rule fails for a proposed graded criterion; keep the explanation and null grade. |
| Unsupported control returns `unresolved_anchor` | Valid | Its predeclared state rule passes; this is not a scored point. |
| Unsupported control returns another locally allowed state | Valid | Its stricter control rule still fails. |
| Invalid model JSON, schema or evidence reference | Invalid | Distinct from legitimate uncertainty; no invented assessment. |
| Unknown, empty or partial capture | Not assessable | No inferred provider completion, output validity or zero score. |
| Known not sent | Not assessable | Retain its allocation; do not call it an unknown provider charge. |
| Valid output with uncertain or unexpected usage | Valid | Billing uncertainty remains separate and the strict rejection remains. |
| JSON array, null or scalar instead of provider envelope | Not assessable | Record the sealed helper's projection error separately; do not crash or edit that helper. |
| Valid body after a recorded integrity rejection | Valid | Body validity cannot override the historical rejection. |

Capture integrity, provider identity/completion, local validation, assessment
content, strict decoder eligibility and usage are separate fields. In particular,
`provider_and_local_contract_valid` is not score eligibility or semantic approval.
The original state, failure, value, billing, payload hash and capture hash are
retained. A valid local result does not prove clinical correctness or that the
provider enforces every schema keyword.

## What the real closed unit shows

The new route reuses the existing read-only closeout and reproduces its historical
output exactly. Of 16 planned slots, 13 were accepted, one is unknown and two were
never reached. Independent local validation finds 13 valid responses, no invalid
responses and three unassessable slots. Slot 13 has an empty capture with no HTTP
status or usage; its missing exception cannot be reconstructed, and it must not
be relabelled definitely unsent or retried.

Across all captured responses there are 12 graded criterion observations and 31
`unresolved_anchor` observations. This includes the completed repeat; these are
not 43 independent samples. The original primary-only result remains 10 graded
and 30 unmeasured out of 40. No actual response in this unit demonstrates a valid
interval rejected solely by the pilot rule. Twenty finite response fixtures
exercise that distinction; they do not estimate its frequency in real models.

Overall **96.65**, triage **98.21**, medication safety **96.96** and clinical
reasoning **94.79** are unchanged. Pilot success and repeatability remain
inconclusive; no finer aggregation, regrading or policy adoption occurred.

## Read it locally

From the project root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m scripts.finer_live_v3_closeout_v2 --language en
```

Use `zh` for Chinese or `json` for the full diagnostic fields. This route reads
only the exact closed unit. It blocks execution, credentials and network access,
and pins its two permitted SQLite paths to immutable read-only connections.
The old closeout and full-panel reports remain unchanged; the older full-panel
renderer describes a different protocol and is not used to reinterpret this unit.

- [Measured response report](../reports/finer_outcome_v1/MEASURED_EN.md)
- [Real replay and diagnostic JSON](../data/audit/finer_outcome_diagnostics_v1_readout.json)
- [Clearly marked response fixtures](../data/audit/finer_outcome_diagnostics_v1_fixtures.json)
- [Focused test log](../data/audit/finer_outcome_diagnostics_v1_tests.txt)
- [Preservation receipt](../data/audit/finer_outcome_diagnostics_v1_verified.json)

## Verification, cost and remaining decisions

Twenty focused test methods passed in 0.286 seconds; this is not a full repository
suite, clinical review or independent semantic validation. The actual closed
replay used eight read-only connections. Its first attempt stopped on an overly
strict new-wrapper connection check: the old inventory reader supplies `mode=ro`.
Only the new wrapper was corrected to pin that connection to `immutable=1` as
well. The subsequent replay succeeded; no historical source was patched.

New calls, cost and reservations: **zero**. The same cumulative $50 allowance has
**$35.923258 estimated/reserved exposure** and **$14.076742 available**. The full
$7.10 envelope and all $23 historical holds, including the original $5, remain.
Known unit token cost $0.069456, cushioned estimate $0.220296 and unknown-request
reserve $0.395453 are inside that retained envelope, not added again. These are
estimates and reservations, not invoices; billing exports are not a prerequisite.

This finite correction ends at evaluation. It does not authorize reopening,
retrying, production activation or a successor unit. The ceiling effect, semantic
anchors, incomplete repeat evidence and a second compatible measured model remain
open. Partner and expert review dependencies remain deferred, not satisfied by
these mechanical tests. The writing workflow shaped the separate English and
Chinese explanations; neither is a bilingual expert sign-off.
