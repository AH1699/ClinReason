# Closed-outcome report adapter: implementation and blocked validation

November 9, 2026. This is a separate offline increment. It does not repair,
import or activate the stopped local-producer-witness work.

## Current result

The adapter is implemented but **not validated or ready for use**. One finite
18-method suite was invoked once. Its setup failed before any test method and
before the new report interface was exercised. There is no passing receipt,
end-to-end result or generated analysis report for this increment.

The setup tried to make a smaller original panel. The ordinary scorer correctly
rejected it with `Exact planned membership required, including missing cells`.
The new adapter's optional smaller-plan input is therefore unsupported too; it
must not be advertised as working. No second grading system or weakened check
was substituted. No correction or rerun followed the failure.

## Implemented interface

- [Adapter](benchmark/partner_beta/closed_outcome_report_v1.py): immutable bytes
  for binding, closed request outcomes and stored scores. Checks exact models,
  settings, original stage identities, raw/capture origins, known closure and
  pre-claim policy-binding consistency.
- [Read-only command](scripts/closed_outcome_report_v1.py): separate `synthetic`
  entry; real run-ID lookup remains default-denied. Do not bypass the failed
  acceptance gate by treating this command as a validated release.
- [Tests](tests/test_closed_outcome_report_v1.py) and
  [one-shot verifier](scripts/verify_closed_outcome_report_v1.py): preserved as
  attempted, without post-failure repair.

The planned data path uses existing candidate/judge codecs, `runner.scorecards`,
the pure `generic_coverage_v1.result_material` join and the adopted coverage
arithmetic. Stored scores must match ordinary replay; recomputation cannot fill
an absent stored score. Missing requests remain missing, and intervals have no
midpoint. These are implemented checks, **not acceptance claims**.

The consistency validator is not an authority service. Hashes, a synthetic flag
or pre-dispatch fields cannot authenticate a real run. Synthetic records are
explicitly not measured model outcomes or evidence of live admission. A future
trusted runtime must independently authenticate its original binding and closed
journal before any real reporting integration can be enabled. This version also
does not implement multi-attempt histories or model comparisons.

## Exact blocker and bounded next step

Retain the full original 34-family / 68-conversation panel. Test missingness in
that panel, not a smaller substitute. Existing per-language denominators are:

| Category | Original conversations per language | Required complete |
|---|---:|---:|
| Triage | 7 | 7 |
| Medication safety | 13 | 12 |
| Clinical reasoning | 14 | 13 |

These are `ceil(9 × N / 10)`, applied separately to each original category and
language. One missing triage conversation must withhold that category and the
overall score even when 67/68 conversations remain. One missing medication
conversation can still meet its floor; two in the same language cannot. Category
scores require both languages, and overall requires all six groups.

CC received this concrete correction proposal. No automatic successor is running.
The stopped witness remains stopped. Even a future passing report suite would
not establish live admission, credential handling or partner API compatibility.

## Evidence and preservation

- [Actual test log](data/audit/closed_outcome_report_v1_tests.txt): zero methods,
  one setup error; suite duration 1.130 seconds.
- [Evidence](data/audit/closed_outcome_report_v1_evidence.json): one invocation,
  all 20 forbidden callback counters zero.
- [Failure record](data/audit/closed_outcome_report_v1_failed.json), SHA256
  `f0bb09efd1c85d4ffc74cc5de1382999f8449b2c94c59b0f7de1aff53dfbde01`.

All 1,518 protected files, the original 24-ledger inventory, 1,659-file candidate
tree and recovered 13-file package passed preservation checks. No historical
scores, sources, results, exclusions, witness files or budget ledgers changed.
There were no dispatches, runtime registrations, claims, provider calls or
financial actions. Existing estimated/reserved exposure remains **$39.923258**,
with **$10.076742** available from the same $50 budget. The original $5 reserve
and all other holds remain retained, without double counting. This is an estimate,
not an invoice.
